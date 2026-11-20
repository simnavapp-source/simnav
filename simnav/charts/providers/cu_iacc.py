"""Cuba AIP charts (IACC — Instituto de Aeronáutica Civil de Cuba).

The Cuban AIP is published publicly at ``https://aismet.avianet.cu/html/aip.html``
without login. Besides GEN/ENR volumes, the page links one AD 2 PDF per
aerodrome (``MUxx.pdf`` or ``MUxxAD_2.pdf``; 19 aerodromes). Those files combine
the AD 2 section and its charts without a per-chart index, so the provider
exposes each official aerodrome bundle as a best-effort chart set exploded by
page. The content is served live through the proxy and never stored.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://aismet.avianet.cu/html/aip.html"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
AIRPORT_FILE_RE = re.compile(r"^(MU[A-Z]{2})(?:[_-]?AD)?", re.IGNORECASE)


class CuIaccProvider(ChartProvider):
    name = "cu_iacc"
    label = "AIP Cuba (IACC)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Dict[str, str] = {}
        self._indexed_at = 0.0
        self._counts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("MU")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    async def _airports(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._index and (now - self._indexed_at) < self.cache_seconds:
            return self._index
        page = await self._get(client, self.index_url)
        if not page:
            return self._index
        mapping: Dict[str, str] = {}
        for href in PDF_RE.findall(page):
            url = urljoin(self.index_url, href)
            filename = unquote(url.rsplit("/", 1)[-1])
            match = AIRPORT_FILE_RE.match(filename)
            if not match:
                continue
            icao = match.group(1).upper()
            mapping.setdefault(icao, url)
        if mapping:
            self._index = mapping
            self._indexed_at = now
        return mapping

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._counts.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            r = await client.get(
                url, headers=DEFAULT_HEADERS, timeout=300, follow_redirects=True
            )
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
        airports = await self._airports(client)
        url = airports.get(icao)
        if not url:
            return []
        pages = await self._page_count(client, url)
        return [
            Chart(
                id=f"{self.name}-{icao}-AD",
                name=f"AIP Cuba - AD 2 {icao} (PDF único do aeródromo)",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages if pages > 0 else 1,
            )
        ]
