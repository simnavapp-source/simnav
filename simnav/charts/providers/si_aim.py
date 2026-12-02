"""Slovenia eAIP charts (Slovenia Control AIM).

The eAIP index is exposed through a protected portal, but each current AD 2
page and its chart PDFs are publicly addressable. The effective edition root
is configurable so it can be advanced at each AIRAC without code changes.
"""

import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .eu_table import parse_table

DEFAULT_ROOT = (
    "https://aim.sloveniacontrol.si/aim/eAIP/Operations/2026-11-04/html/eAIP/"
)


class SiAimProvider(ChartProvider):
    name = "si_aim"
    label = "eAIP Slovenia (Slovenia Control)"
    country_tag = "LJ"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.root = str(self.config.get("root_url") or DEFAULT_ROOT).rstrip("/") + "/"
        self.cache_seconds = float(self.config.get("cache_seconds") or 21600)
        self._pages = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("LJ")

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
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
        url = urljoin(self.root, f"LJ-AD-2.{icao}-en-GB.html")
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_table(page, url, self.name, icao)
