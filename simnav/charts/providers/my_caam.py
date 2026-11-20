"""Malaysia charts (CAAM eAIP).

The Malaysian AIP is published as an ICAO-standard eAIS HTML package by CAAM.
The edition index is listed at:
    https://aip.caam.gov.my/aip/eAIP/history-en-MS.html

Each edition is under /aip/eAIP/<YYYY-MM-DD[-AIRAC]>/html/index-en-MS.html.
The effective edition is the latest whose date is not in the future.
Aerodrome AD 2 pages are eAIP/WM-AD-2.<ICAO>-en-MS.html (WM prefix is used in
the file naming for both Peninsular/WM and East Malaysia/WB aerodromes).
Chart PDFs are referenced from AD 2 pages under the package graphics/ directory.
"""

import re
import time
from datetime import date
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page as parse_generic_ad_page

INDEX_URL = "https://aip.caam.gov.my/aip/eAIP/history-en-MS.html"

EDITION_RE = re.compile(
    r'href=["\']((\d{4}-\d{2}-\d{2})(?:-AIRAC)?/html/index-[a-zA-Z-]+\.html)["\']',
    re.IGNORECASE,
)


class MyCaamProvider(EAIPProvider):
    name = "my_caam"
    label = "AIP Malaysia (CAAM)"
    country_tag = "WM"
    AD_SECTION = "AD-2"
    ad_glue = "."
    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["WM", "WB"])]
        self._root_fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("WM") or icao.startswith("WB")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=45)
        if response.status_code != 200:
            return None
        today = date.today().strftime("%Y%m%d")
        best = ""
        best_date = ""
        for href, folder in EDITION_RE.findall(response.text):
            stamp = folder.replace("-", "")
            if stamp > today:
                continue
            if not best or stamp > best_date:
                best_date = stamp
                best = urljoin(str(response.url), href)
        if best:
            return best.rsplit("index-", 1)[0]
        return None

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.index_ttl:
            return self._root
        try:
            root = await self._discover_root(client)
        except httpx.HTTPError:
            return self._root
        if root:
            self._root = root
            self._root_fetched = now
        return self._root

    def ad_page_url(self, root: str, icao: str) -> str:
        # Malaysia eAIP uses WM as the file prefix for all aerodromes (WM and WB).
        return urljoin(root, f"eAIP/WM-{self.AD_SECTION}{self.ad_glue}{icao}-en-MS.html")

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_generic_ad_page(page, url, self.name, icao)
