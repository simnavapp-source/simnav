"""Estonia charts (EANS eAIP).

The Estonian AIP is published as an ICAO-standard eAIS HTML package by EANS.
The edition index is listed at::

    https://aim.eans.ee/eaip/

linking the effective and next editions as
``https://eaip.eans.ee/<YYYY-MM-DD>/html/index-en-GB.html``. The effective
edition is the latest whose date is not in the future. Each aerodrome has a page
``eAIP/EE-AD-2.<ICAO>-en-GB.html`` and the charts are PDFs whose file name
carries the type token (``AD_2_<ICAO>_IAC_26_1_en.pdf``) with the description as
a fallback.

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

import re
import time
from datetime import date
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page as parse_generic_ad_page

INDEX_URL = "https://aim.eans.ee/eaip/"

EDITION_RE = re.compile(
    r'href="(https?://eaip\.eans\.ee/(\d{4}-\d{2}-\d{2})/html/index-[a-zA-Z-]+\.html)"',
    re.IGNORECASE,
)


class EeEansProvider(EAIPProvider):
    name = "ee_eans"
    label = "AIP Estonia (EANS)"
    country_tag = "EE"
    AD_SECTION = "AD-2"
    ad_glue = "."

    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self._root_fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("EE")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = date.today().strftime("%Y%m%d")
        best = ""
        best_date = ""
        for url, folder in EDITION_RE.findall(response.text):
            stamp = folder.replace("-", "")
            if stamp > today:  # future edition, not effective yet
                continue
            if not best or stamp > best_date:
                best_date, best = stamp, url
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
