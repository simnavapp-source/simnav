"""Slovakia charts (LPS SR / AIM eAIP).

The Slovak AIP is published as an ICAO-standard eAIS HTML package by LPS SR.
The public portal lists the eAIP editions at::

    https://aim.lps.sk/web/index.php?fn=200&lng=en

each as ``.../eAIP_SR/AIP_SR_EFF_<DDMMMYYYY>[_amdt]/html/LZ-frameset-en-SK.html``
(the effective edition listed first). The aerodrome pages live at the package
root (``LZ-AD-2.<ICAO>-en-SK.html``) and the plates are PDFs whose file name
carries the ``<ICAO>_<n>-<m>_en.pdf`` numbering; the chart type is therefore
derived from the table description via :func:`eaip.classify`.

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page as parse_generic_ad_page

INDEX_URL = "https://aim.lps.sk/web/index.php?fn=200&lng=en"

EDITION_RE = re.compile(r'href="([^"]+/AIP_SR_EFF_[^"]+/html/LZ-frameset-en-SK\.html)"')
DATE_RE = re.compile(r"AIP_SR_EFF_(\d{2})([A-Z]{3})(\d{4})")
MONTHS = {
    "JAN": 1,
    "FEB": 2,
    "MAR": 3,
    "APR": 4,
    "MAY": 5,
    "JUN": 6,
    "JUL": 7,
    "AUG": 8,
    "SEP": 9,
    "OCT": 10,
    "NOV": 11,
    "DEC": 12,
}


class SkLpsProvider(EAIPProvider):
    name = "sk_lps"
    label = "AIP Slovakia (LPS SR)"
    country_tag = "LZ"
    AD_SECTION = "AD-2"
    ad_glue = "."
    lang_suffix = "en-SK"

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
        return icao.startswith("LZ")

    def ad_page_url(self, root: str, icao: str) -> str:
        tag = self.country_tag or icao[:2]
        return f"{root}{tag}-{self.AD_SECTION}{self.ad_glue}{icao}-{self.lang_suffix}.html"

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        editions = EDITION_RE.findall(response.text)
        if not editions:
            return None
        # Choose the latest edition whose effective date is not in the future.
        today = datetime.now().date()
        best = ""
        best_date = None
        for url in editions:
            m = DATE_RE.search(url)
            if not m:
                continue
            day, mon, year = m.group(1), m.group(2).upper(), m.group(3)
            if mon not in MONTHS:
                continue
            eff = datetime(int(year), MONTHS[mon], int(day)).date()
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, url
        if not best:
            best = editions[0]  # portal lists the effective edition first
        return best.rsplit("LZ-frameset", 1)[0]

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
