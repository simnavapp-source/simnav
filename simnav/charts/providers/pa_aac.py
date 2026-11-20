"""Panama AIP charts (Autoridad Aeronáutica Civil).

The AAC publishes the AIP as a set of PDF documents on its AIS page. Each
aerodrome's AD 2 section is a single monolithic PDF (text, tables and chart
plates mixed). Individual chart pages are not titled in extractable text, so
the provider exposes each page of the AD 2 document as a separate chart entry
(generic naming) and lets the proxy extract the requested page on demand.

This is a best-effort connector: content is official and served live, but chart
classification/naming is limited because the source does not provide a
per-chart index.
"""

import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

INDEX_URL = "https://www.aeronautica.gob.pa/ais-aip/"
AD_RE = re.compile(r"AD\s*2\.(\d+)-([A-Z]{4})\.pdf", re.IGNORECASE)


class PaAacProvider(ChartProvider):
    name = "pa_aac"
    label = "AIP Panamá (AAC)"
    country_tag = "MP"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["MP"])]
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Dict[str, Tuple[str, str]] = {}
        self._indexed_at = 0.0
        self._pages: Dict[str, Tuple[float, int]] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("MP")

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, Tuple[str, str]]:
        now = time.monotonic()
        if self._index and (now - self._indexed_at) < self.ttl:
            return self._index
        try:
            response = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._index
        if response.status_code != 200:
            return self._index
        found: Dict[str, Tuple[str, str]] = {}
        for href in re.findall(r'href=["\']([^"\']+\.pdf)["\']', response.text, re.IGNORECASE):
            m = AD_RE.search(href)
            if not m:
                continue
            icao = m.group(2).upper()
            url = urljoin(str(response.url), href)
            found[icao] = (url, f"AD 2.{m.group(1)} {icao}")
        if found:
            self._index = found
            self._indexed_at = now
        return self._index

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=120)
        except httpx.HTTPError:
            return 0
        if response.status_code != 200:
            return 0
        count = page_count(response.content)
        self._pages[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        item = index.get(icao)
        if not item:
            return []
        url, label = item
        pages = await self._page_count(client, url)
        if pages < 1:
            return []
        return [
            Chart(
                id=f"{icao}-ad2",
                name=label,
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages,
            )
        ]
