"""Namibia AIP charts (NCAA).

The Namibia Civil Aviation Authority publishes the AIP (AIPS) as public PDF
documents at https://www.ncaa.com.na/, including a combined Aerodrome (AD)
volume:
    https://www.ncaa.com.na/publications/aeronautical-information/
        aeronautical-information-publication/aips/Aerodrome.pdf

The Aerodrome volume is a single monolithic PDF covering all Namibian (FY**)
aerodromes; individual charts/plates are not indexed separately per aerodrome.
The provider therefore exposes the combined AD volume, exploded by page (generic
naming), for any supported FY aerodrome query, and lets the proxy extract the
requested page on demand.

Best-effort connector: content is official and served live (public, no login),
but it is a combined country volume (not split per aerodrome) and chart
classification/naming is limited because the source does not provide a
per-chart index.
"""

import time
from typing import List, Optional, Tuple

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

AERODROME_PDF_URL = (
    "https://www.ncaa.com.na/publications/aeronautical-information/"
    "aeronautical-information-publication/aips/Aerodrome.pdf"
)


class NaNcaaProvider(ChartProvider):
    name = "na_ncaa"
    label = "AIP Namibia (NCAA)"
    country_tag = "FY"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.url = str(self.config.get("url") or AERODROME_PDF_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["FY"])]
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._pages: Optional[Tuple[float, int]] = None

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("FY")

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

    async def _page_count(self, client: httpx.AsyncClient) -> int:
        now = time.monotonic()
        if self._pages and (now - self._pages[0]) < self.bundle_ttl:
            return self._pages[1]
        response = await self._get(client, self.url, 180)
        if response is None:
            return 0
        count = page_count(response.content)
        if count > 0:
            self._pages = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        pages = await self._page_count(client)
        if pages < 1:
            return []
        return [
            Chart(
                id=f"{icao}-ad",
                name=f"AIP Namibia AD (aeródromos, {icao})",
                type="OTHER",
                url=self.url,
                source=self.name,
                pages=pages,
            )
        ]
