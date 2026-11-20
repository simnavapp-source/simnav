"""Cabo Verde charts (ASA eAIP).

The Cabo Verdean AIP is published by ASA (Aeroportos e Segurança Aérea) as an
ICAO-standard eAIP HTML package at ``https://eaip.asa.cv/``. The landing page
lists dated AIRAC packages (e.g. ``2024-04-18-AIRAC/html/index-en-GB.html``);
the provider selects the latest available package.

AD 2 pages use the ``GV`` country code (``GV-AD-2.<ICAO>-en-GB.html``) and
per-row chart descriptions, so the shared :class:`EAIPProvider` parser is
reused. On the source, some rows reference ``html/pdf/`` or package-level
``pdf/`` files that are not fetchable (404); only ``graphics/`` chart PDFs,
which are publicly accessible, are exposed.

Best-effort/partial note: the latest eAIP package published on the portal may
lag behind the current AIRAC cycle; content is official but can be stale.
"""
import re
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page

HISTORY_URL = "https://eaip.asa.cv/"
ROOT_RE = re.compile(r'(\d{4}-\d{2}-\d{2})-AIRAC/html/index-en-GB\.html', re.IGNORECASE)


class CvAsaProvider(EAIPProvider):
    name = "cv_asa"
    label = "eAIP Cabo Verde (ASA)"
    country_tag = "GV"
    AD_SECTION = "AD-2"
    ad_glue = "."
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or HISTORY_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["GV"])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("GV")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.history_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        # pick the latest package by date (YYYY-MM-DD sorts lexicographically)
        candidates = ROOT_RE.findall(response.text)
        if not candidates:
            # also try matching full relative hrefs present as links
            for m in ROOT_RE.finditer(response.text):
                candidates.append(m.group(1))
        if not candidates:
            return None
        latest = max(set(candidates))
        # resolve relative to history page
        href = f"{latest}-AIRAC/html/index-en-GB.html"
        return urljoin(self.history_url, href)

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
        charts = parse_ad_page(page, url, self.name, icao)
        # On this host, only graphics/*.pdf chart files are fetchable; html/pdf
        # and package-level pdf/ links resolve to 404. Keep the working subset.
        return [c for c in charts if "/graphics/" in (c.url or "")]