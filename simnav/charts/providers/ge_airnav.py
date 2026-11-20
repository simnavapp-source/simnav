"""Georgia charts (Sakaeronavigatsia / AirNav Georgia eAIP).

The Georgian AIP is published as an ICAO-standard eAIP HTML package under
``https://airnav.ge/eaip/``. The directory listing is disabled, but the public
history page ``https://airnav.ge/eaip/history-en-GB.html`` enumerates every
edition as ``<YYYY-MM-DD>-000000/html/index-en-GB.html``.

AD 2 pages use a dash glue (``UG-AD-2-<ICAO>-en-GB.html``) and per-line chart
descriptions, so the shared :class:`EAIPProvider` parser is reused unchanged.
Only a browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS
from .eaip import EAIPProvider

HISTORY_URL = "https://airnav.ge/eaip/history-en-GB.html"
EDITION_RE = re.compile(r"(\d{4}-\d{2}-\d{2})-000000/html/index-en-GB\.html")
BASE = "https://airnav.ge/eaip/"


class GeAirnavProvider(EAIPProvider):
    name = "ge_airnav"
    label = "AIP Georgia (AirNav Georgia)"
    country_tag = "UG"
    AD_SECTION = "AD-2"
    ad_glue = "-"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or HISTORY_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("UG")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.history_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        best = ""
        best_date = None
        for stamp in EDITION_RE.findall(response.text):
            try:
                eff = datetime.strptime(stamp, "%Y-%m-%d").date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, stamp
        if not best:
            return None
        return urljoin(BASE, f"{best}-000000/html/")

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
