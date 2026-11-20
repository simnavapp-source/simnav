"""Latvia charts (LGS / AIS eAIP).

The Latvian AIP is published by Latvijas Gaisa Satiksme (LGS) as an
ICAO-standard eAIP HTML package. The public portal at
``https://ais.lgs.lv/aiseaip`` lists the available editions, each as::

    eAIPfiles/<YYYY_NNN>_<DD-MMM-YYYY>[-Non-AIRAC]/data/<YYYY-MM-DD>/html/index.html

The effective edition is the one whose date is the latest not in the future.
The aerodrome pages live under ``html/eAIP/EV-AD-2.<ICAO>-en-GB.html`` and the
plates are PDFs, so the shared :mod:`eaip` parser applies unchanged.

Only a browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page

INDEX_URL = "https://ais.lgs.lv/aiseaip"
EDITION_RE = re.compile(r"(eAIPfiles/[A-Za-z0-9_\-]+/data/(\d{4})-(\d{2})-(\d{2})/html/)")
index_ttl = 21600.0


class LvLgsProvider(EAIPProvider):
    name = "lv_lgs"
    label = "AIP Latvia (LGS)"
    country_tag = "EV"
    AD_SECTION = "AD-2"
    ad_glue = "."
    root_ttl = index_ttl

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("EV")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        best = ""
        best_date = None
        seen = set()
        for path, year, month, day in EDITION_RE.findall(response.text):
            if path in seen:
                continue
            seen.add(path)
            try:
                eff = datetime(int(year), int(month), int(day)).date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, path
        if not best:
            return None
        return "https://ais.lgs.lv/" + best

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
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
        return parse_ad_page(page, url, self.name, icao)
