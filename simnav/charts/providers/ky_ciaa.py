"""Cayman Islands AIP charts (Cayman Islands Civil Aviation Authority).

The CIAA publishes the Cayman Islands AIP on the public Cayman Airports site
without login. Part 3 (Aerodromes) is a *single monolithic PDF* that combines
the AD 2 sections and charts of MWCB (Charles Kirkconnell) and MWCR (Owen
Roberts) without a per-chart index. The provider exposes that official bundle
as a best-effort chart set exploded by page, with the content served live
through the proxy and never stored.

MWCL (Edward Bodden, Little Cayman) has no chart pages in the published AD
bundle, so it yields no charts.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://www.caymanairports.com/aeronautical-information-publication"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


class KyCiaaProvider(ChartProvider):
    name = "ky_ciaa"
    label = "AIP Ilhas Caimão (CIAA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._pages: Dict[str, tuple] = {}
        self._counts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper() in ("MWCR", "MWCB")

    async def _page_text(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(self.index_url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            r = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return cached[1] if cached else None
        if r.status_code != 200:
            return cached[1] if cached else None
        self._pages[self.index_url] = (now, r.text)
        return r.text

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._counts.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=180, follow_redirects=True)
        except httpx.HTTPError:
            return 0
        if r.status_code != 200:
            return 0
        count = page_count(r.content)
        if count > 0:
            self._counts[url] = (now, count)
        return count

    @staticmethod
    def _ad_url(page_url: str, html: str) -> Optional[str]:
        for href in PDF_RE.findall(html or ""):
            name = unquote(href).rsplit("/", 1)[-1].lower()
            if "aerodrome" in name and "amendment" not in name:
                return urljoin(page_url, href)
        return None

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        html = await self._page_text(client)
        if not html:
            return []
        url = self._ad_url(self.index_url, html)
        if not url:
            return []
        pages = await self._page_count(client, url)
        return [
            Chart(
                id=f"{self.name}-AD",
                name=f"AIP Cayman Islands - Parte 3 Aeródromos (AD, PDF único MWCB/MWCR)",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages if pages > 0 else 1,
            )
        ]
