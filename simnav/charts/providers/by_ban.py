"""Belarus AIP charts (BAN eAIP).

Belarus AIS publishes an eAIP package with AD 2 pages and individual chart
PDFs on ban.by. The public amendment page lists the current and next AIRAC
editions; the first Belarus folder is the effective one.
"""

import re
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider
from .eu_table import parse_table

DEFAULT_HISTORY = "https://www.ban.by/en/aeronautical-information-aip/amdt"
EDITION_RE = re.compile(
    r'href=["\']([^"\']*Belarus\d+/html/index\.html)["\']', re.IGNORECASE
)


class ByBanProvider(EAIPProvider):
    name = "by_ban"
    label = "AIP Belarus (BAN)"
    country_tag = "UM"
    ad_glue = "."
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or DEFAULT_HISTORY)

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("UM")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.history_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        match = EDITION_RE.search(response.text)
        if not match:
            return None
        index_url = urljoin(str(response.url), match.group(1))
        return index_url[: -len("index.html")]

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
        return parse_table(page, url, self.name, icao)
