"""Brunei eAIP charts (DCA Brunei Darussalam).

The Department of Civil Aviation publishes AIP/eAIP materials at
https://www.dca.gov.bn/eaip/ and /aip-page/, including direct public PDF
links for AD 2 aerodrome documents (e.g. WBSB-AD-2new.pdf, WBAK-AD-2.pdf).

Each AD 2 document is a monolithic PDF combining the aerodrome's AD 2
text and charts without a per-chart index; the provider exposes it as a
best-effort bundle exploded by page (generic naming), with official content
served live via proxy.
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URLS = [
    "https://www.dca.gov.bn/eaip/",
    "https://www.dca.gov.bn/aip-page/",
]
LINK_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)


class BnDcaProvider(ChartProvider):
    name = "bn_dca"
    label = "eAIP Brunei (DCA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        urls = self.config.get("urls")
        if isinstance(urls, list) and urls:
            self.urls = [str(u) for u in urls]
        else:
            self.urls = list(DEFAULT_URLS)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._pages_cache: dict = {}  # url -> (fetched, text)
        self._counts: dict = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("WB")

    async def _page_text(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages_cache.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return cached[1] if cached else None
        if r.status_code != 200:
            return cached[1] if cached else None
        self._pages_cache[url] = (now, r.text)
        return r.text

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._counts.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=180, follow_redirects=True)
        except httpx.HTTPError:
            return 0
        if r.status_code != 200:
            return 0
        count = page_count(r.content)
        if count > 0:
            self._counts[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        seen = set()
        charts: List[Chart] = []
        for page_url in self.urls:
            text = await self._page_text(client, page_url)
            if not text:
                continue
            for href in LINK_RE.findall(text):
                full = urljoin(page_url, href)
                low = full.lower()
                if icao.lower() not in low:
                    continue
                if "ad" not in low or ".pdf" not in low:
                    continue
                if full in seen:
                    continue
                seen.add(full)
                pages = await self._page_count(client, full)
                filename = full.rsplit("/", 1)[-1]
                charts.append(
                    Chart(
                        id=f"{self.name}-{icao}-{filename}",
                        name=f"eAIP Brunei AD 2 - {icao} ({filename})",
                        type="OTHER",
                        url=full,
                        source=self.name,
                        pages=pages if pages > 0 else 1,
                    )
                )
        return charts
