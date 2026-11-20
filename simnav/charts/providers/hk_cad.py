"""Hong Kong charts (Civil Aviation Department / HKAIS eAIP).

The Hong Kong AIP is published as an ICAO-standard eAIP HTML package. The public
landing page ``https://www.ais.gov.hk/`` exposes a small JSON feed
(``https://www.ais.gov.hk/ais.json``) whose ``amdt`` array lists the amendments
(``no``, ``effDate``, ``pubDate``). The package root is built as
``https://www.ais.gov.hk/eaip_<pubDate>/<effDate>-000000/html/`` and the AD 2
pages use the dash glue (``VH-AD-2-<ICAO>-en-US.html``) with per-line chart
descriptions, so the shared :class:`EAIPProvider` parser is reused unchanged.

Coverage: the eAIP lists VHHH (Hong Kong Intl) and VMMC (Macau Intl). Only a
browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS
from .eaip import EAIPProvider

INDEX_URL = "https://www.ais.gov.hk/ais.json"
BASE = "https://www.ais.gov.hk/"
AMDT_RE = re.compile(
    r'"effDate"\s*:\s*"(?P<eff>\d{4}-\d{2}-\d{2})"\s*,\s*'
    r'"pubDate"\s*:\s*"(?P<pub>\d{4}-\d{2}-\d{2})"'
)


class HkCadProvider(EAIPProvider):
    name = "hk_cad"
    label = "AIP Hong Kong (HK CAD / HKAIS)"
    country_tag = "VH"
    AD_SECTION = "AD-2"
    ad_glue = "-"
    lang = "en-US"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("VH")

    def ad_page_url(self, root: str, icao: str) -> str:
        return urljoin(
            root,
            f"eAIP/{self.country_tag}-{self.AD_SECTION}{self.ad_glue}{icao}-{self.lang}.html",
        )

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=45)
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        pairs = []
        for match in AMDT_RE.finditer(response.text):
            try:
                datetime.strptime(match.group("eff"), "%Y-%m-%d")
            except ValueError:
                continue
            pairs.append((match.group("eff"), match.group("pub")))
        if not pairs:
            return None
        folder_pub = pairs[0][1]
        best_eff = ""
        best_date = None
        for eff_raw, _pub in pairs:
            eff = datetime.strptime(eff_raw, "%Y-%m-%d").date()
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best_eff = eff, eff_raw
        if not best_eff:
            return None
        stamp = folder_pub.replace("-", "")
        return urljoin(BASE, f"eaip_{stamp}/{best_eff}-000000/html/")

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
