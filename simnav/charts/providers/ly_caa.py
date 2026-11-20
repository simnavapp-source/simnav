"""Libya AIP charts (LCAA — Libyan Civil Aviation Authority).

Libya publishes its AIP publicly at
``https://caa.gov.ly/ais/AeronauticalInformationService`` without login. The
AIP menu loads each part on demand from
``/ais/AeronauticalInformationService/LoadSection?section=<PART>``; the
Aerodromes part lists one official PDF per aerodrome (AD 2 and AD 3) through
``/ais/AD/DownloadPDF?pdfId=<id>``. Each file combines the AD section and the
aerodrome charts without a per-chart index, so the provider exposes the
official bundle as a best-effort chart set exploded by page. The content is
served live through the proxy and never stored.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://caa.gov.ly/ais/AeronauticalInformationService"
SECTION_URL = DEFAULT_URL + "/LoadSection"
PDF_ANCHOR_RE = re.compile(
    r'<a[^>]+href="([^"]*?/DownloadPDF\?pdfId=(\d+))"', re.IGNORECASE
)
ICAO_RE = re.compile(r"\b(HL[A-Z]{2})\b")


class LyCaaProvider(ChartProvider):
    name = "ly_caa"
    label = "AIP Líbia (LCAA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._airports: Dict[str, str] = {}
        self._indexed_at = 0.0
        self._counts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("HL")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    @staticmethod
    def airports_from_section(html: str) -> Dict[str, str]:
        """Map each ICAO ident in the AD section to its official PDF."""
        found: Dict[str, str] = {}
        previous = 0
        for match in PDF_ANCHOR_RE.finditer(html or ""):
            segment = html[previous:match.start()]
            previous = match.end()
            codes = ICAO_RE.findall(segment)
            if not codes:
                continue
            icao = codes[-1].upper()
            if icao not in found:
                found[icao] = match.group(1)
        return found

    async def _airport_map(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._airports and (now - self._indexed_at) < self.cache_seconds:
            return self._airports
        html = await self._get(client, f"{SECTION_URL}?section=AD")
        if not html:
            return self._airports
        mapping = {
            icao: urljoin(self.index_url, href)
            for icao, href in self.airports_from_section(html).items()
        }
        if mapping:
            self._airports = mapping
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
        airports = await self._airport_map(client)
        url = airports.get(icao)
        if not url:
            return []
        pages = await self._page_count(client, url)
        return [
            Chart(
                id=f"{self.name}-{icao}-AD",
                name=f"AIP Líbia - AD {icao} (PDF único do aeródromo)",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages if pages > 0 else 1,
            )
        ]
