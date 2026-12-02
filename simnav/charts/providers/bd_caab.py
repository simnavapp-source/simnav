"""Bangladesh AIP charts (CAAB).

The Civil Aviation Authority of Bangladesh publishes AIP aerodrome data as
per-aerodrome PDF files at:
    http://new.caab.gov.bd/aip/aerodromes/

Each file is named <icao>.pdf (lowercase, e.g. vghs.pdf) and contains the AD 2
information and chart plates for that aerodrome as a monolithic PDF. Individual
chart pages/plates are not indexed separately, so the provider exposes each page
as a separate chart entry (generic naming) and lets the proxy extract the
requested page on demand.

Best-effort connector: content is official and served live (public, no login),
but chart classification/naming is limited because the source does not provide a
per-chart index.
"""

import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

INDEX_URL = "http://new.caab.gov.bd/aip/aerodromes/"
ICAO_FILE_RE = re.compile(r'href=["\']([^"\']*/?)(vg[a-z]{2}\.pdf)["\']', re.IGNORECASE)


class BdCaabProvider(ChartProvider):
    name = "bd_caab"
    label = "AIP Bangladesh (CAAB)"
    country_tag = "VG"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["VG"])]
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Dict[str, str] = {}
        self._indexed_at = 0.0
        self._pages: Dict[str, Tuple[float, int]] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("VG")

    async def _get(self, client: httpx.AsyncClient, url: str, timeout: float) -> Optional[httpx.Response]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=timeout, follow_redirects=True)
            if r.status_code == 200:
                return r
        except httpx.HTTPError:
            pass
        try:
            async with httpx.AsyncClient(
                verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
            ) as c2:
                r = await c2.get(url, timeout=timeout)
                if r.status_code == 200:
                    return r
        except httpx.HTTPError:
            return None
        return None

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._index and (now - self._indexed_at) < self.ttl:
            return self._index
        response = await self._get(client, self.index_url, 60)
        if response is None:
            return self._index
        found: Dict[str, str] = {}
        for m in ICAO_FILE_RE.finditer(response.text):
            href = (m.group(1) or "") + m.group(2)
            icao = m.group(2).rsplit(".", 1)[0].upper()
            if not self.supports(icao):
                continue
            found[icao] = urljoin(str(response.url), href)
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
            # The directory listing is incomplete; CAAB publishes one
            # <icao>.pdf per aerodrome at the same path.
            candidate = urljoin(self.index_url, f"{icao.lower()}.pdf")
            pages = await self._page_count(client, candidate)
            if pages < 1:
                return []
            url = candidate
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
