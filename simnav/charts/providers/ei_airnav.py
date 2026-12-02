"""Ireland eAIP charts (AirNav Ireland).

AirNav Ireland publishes the IAA eAIP package under a monthly folder. The AIM
page lists editions newest-first, so the first AIRAC link is the effective one.
AD 2 pages are ``eAIP/EI-AD-2.<ICAO>-en-IE.html`` and the chart PDFs live under
``graphics/eAIP/``.
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .eu_table import parse_table

HISTORY_URL = (
    "https://www.airnav.ie/air-traffic-management/"
    "aeronautical-information-management"
)
EDITION_RE = re.compile(
    r"""href=["'](https://www\.airnav\.ie/AIRAC[^"']*?/html/index\.html)["']""",
    re.IGNORECASE,
)


class EiAirnavProvider(ChartProvider):
    name = "ei_airnav"
    label = "eAIP Ireland (AirNav Ireland)"
    country_tag = "EI"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or HISTORY_URL)
        self.page_ttl = float(self.config.get("cache_seconds") or 21600)
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._pages = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("EI")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.history_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        match = EDITION_RE.search(response.text)
        if not match:
            return None
        return match.group(1).rsplit("index.html", 1)[0]

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.page_ttl:
            return self._root
        try:
            root = await self._discover_root(client)
        except httpx.HTTPError:
            return self._root
        if root:
            self._root = root
            self._root_fetched = now
        return self._root

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.page_ttl:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return cached[1] if cached else None
        if response.status_code != 200:
            return cached[1] if cached else None
        self._pages[url] = (now, response.text)
        return response.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = urljoin(root, f"eAIP/EI-AD-2.{icao}-en-IE.html")
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_table(page, url, self.name, icao)
