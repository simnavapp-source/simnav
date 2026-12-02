"""Bhutan AIP charts (Department of Air Transport).

The DoAT publishes the Bhutan AIP as one PDF per aerodrome on the AIP page.
Each ``AD2_1-Aerodromes-<ICAO>.pdf`` contains the AD 2 text and the chart
plates; there is no per-chart index, so the provider exposes the PDF and lets
the local proxy extract the requested page.
"""

import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

INDEX_URL = "https://www.doat.gov.bt/aip/"
AD_RE = re.compile(
    r'href=["\']([^"\']*AD2_1-Aerodromes-(VQ[A-Z]{2})\.pdf(?:\?[^"\']*)?)["\']',
    re.IGNORECASE,
)


class BtDoatProvider(ChartProvider):
    name = "bt_doat"
    label = "AIP Butão (DoAT)"
    country_tag = "VQ"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Dict[str, str] = {}
        self._indexed_at = 0.0
        self._pages: Dict[str, Tuple[float, int]] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("VQ")

    async def _get(self, client: httpx.AsyncClient, url: str, timeout: float) -> Optional[httpx.Response]:
        try:
            response = await client.get(
                url,
                headers=DEFAULT_HEADERS,
                timeout=timeout,
                follow_redirects=True,
            )
        except httpx.HTTPError:
            return None
        return response if response.status_code == 200 else None

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._index and (now - self._indexed_at) < self.ttl:
            return self._index
        response = await self._get(client, self.index_url, 60)
        if response is None:
            return self._index
        found: Dict[str, str] = {}
        for href, icao in AD_RE.findall(response.text):
            found.setdefault(icao.upper(), urljoin(str(response.url), href))
        if found:
            self._index = found
            self._indexed_at = now
        return self._index

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        response = await self._get(client, url, 120)
        if response is None:
            return 0
        count = page_count(response.content)
        self._pages[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        url = index.get(icao)
        if not url:
            return []
        pages = await self._page_count(client, url)
        if pages < 1:
            return []
        return [
            Chart(
                id=f"{icao}-ad2",
                name=f"AD 2 {icao}",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages,
            )
        ]
