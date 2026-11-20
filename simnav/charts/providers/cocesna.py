"""COCESNA AIP charts (Central American eAIP packages).

COCESNA publishes ICAO-standard eAIP HTML packages per member state under
https://www.cocesna.org/aipca/. Only states with publicly accessible chart PDFs
and no login/registration wall are supported (Belize/MZ, El Salvador/MS,
Honduras/MH; verified by direct HTTP access). Other COCESNA members may use
different distribution channels or lack a public eAIP index.

The site uses Incapsula; access is verified on a best-effort basis. Packages
follow the Eurocontrol eAIP layout (AD 2 pages with graphics/PDF links).
"""

import re
import time
from datetime import date
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page as parse_generic_ad_page

# ICAO prefix -> (history/inicio url, file_prefix, lang)
# file_prefix/lang form: eAIP/{file_prefix}-AD-2.{ICAO}-{lang}.html
STATE_CFG: Dict[str, Tuple[str, str, str]] = {
    "MZ": ("https://www.cocesna.org/aipca/AIPMZ/history.html", "EN", "en-EN"),
    "MS": ("https://www.cocesna.org/aipca/AIPMS/history.html", "ES", "es-ES"),
    "MH": ("https://www.cocesna.org/aipca/AIPMH/inicio.html", "ES", "es-ES"),
}

INDEX_RE = re.compile(r'href=["\']([^"\']+index-[a-zA-Z-]+\.html)["\']', re.IGNORECASE)
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


class CocesnaProvider(EAIPProvider):
    name = "cocesna"
    label = "AIP COCESNA (Centroamérica)"
    country_tag = ""  # per-state
    AD_SECTION = "AD-2"
    ad_glue = "."
    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        prefixes = [p.upper() for p in (self.config.get("restrict_to") or list(STATE_CFG.keys()))]
        self.restrict_to = prefixes
        self._roots: Dict[str, Tuple[float, Optional[str]]] = {}

    def _prefix(self, icao: str) -> Optional[str]:
        icao = (icao or "").upper()
        for p in self.restrict_to:
            if icao.startswith(p) and p in STATE_CFG:
                return p
        return None

    def supports(self, icao: str) -> bool:
        return self._prefix(icao) is not None

    async def _discover_root_for(self, client: httpx.AsyncClient, prefix: str) -> Optional[str]:
        index_url, _fp, _lang = STATE_CFG[prefix]
        candidates = [index_url]
        # Some states expose inicio.html instead of/alongside history.html.
        if index_url.endswith("history.html"):
            candidates.append(index_url.rsplit("/", 1)[0] + "/inicio.html")
        elif index_url.endswith("inicio.html"):
            candidates.append(index_url.rsplit("/", 1)[0] + "/history.html")
        today = date.today().strftime("%Y%m%d")
        for url in candidates:
            try:
                response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45)
            except httpx.HTTPError:
                response = None
            if response is None or response.status_code != 200:
                try:
                    async with httpx.AsyncClient(
                        verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
                    ) as c2:
                        response = await c2.get(url, timeout=45)
                except httpx.HTTPError:
                    continue
            if response.status_code != 200:
                continue
            best = ""
            best_date = ""
            for href in INDEX_RE.findall(response.text):
                m = DATE_RE.search(href)
                if not m:
                    continue
                stamp = "".join(m.groups())
                if stamp > today:
                    continue
                if not best or stamp > best_date:
                    best_date = stamp
                    best = urljoin(str(response.url), href)
            if best:
                return best.rsplit("index-", 1)[0]
        return None

    async def _root_for(self, client: httpx.AsyncClient, prefix: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._roots.get(prefix)
        if cached and (now - cached[0]) < self.index_ttl:
            return cached[1]
        try:
            root = await self._discover_root_for(client, prefix)
        except httpx.HTTPError:
            return cached[1] if cached else None
        self._roots[prefix] = (now, root)
        return root

    def ad_page_url(self, root: str, icao: str) -> str:
        prefix = self._prefix(icao) or icao[:2]
        _hist, file_prefix, lang = STATE_CFG.get(prefix, ("", prefix, "en-EN"))
        return urljoin(root, f"eAIP/{file_prefix}-{self.AD_SECTION}{self.ad_glue}{icao}-{lang}.html")

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        prefix = self._prefix(icao)
        if not prefix:
            return []
        root = await self._root_for(client, prefix)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_generic_ad_page(page, url, self.name, icao)
