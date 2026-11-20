"""Macau AIP charts (Civil Aviation Authority of Macao SAR).

The AACM publishes the Macao AIP on its public site at
https://www.aacm.gov.mo/en/industry-page/DataCompilation/AIP behind a
terms-of-use acknowledgement (no login). Once the acknowledgement cookie
``data-compilation-flag=1`` is present, the page exposes direct PDF links for
the AIP parts (GEN, ENR, AD) plus amendments and NOTAM summaries.

Part 3 - Aerodrom (AD) is a single monolithic PDF that combines the
aerodrome section and its charts without a per-chart index. The provider
exposes it as a best-effort bundle exploded by page (generic naming), with
the official content served live through the proxy and never stored.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://www.aacm.gov.mo/en/industry-page/DataCompilation/AIP"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


class MoAacmProvider(ChartProvider):
    name = "mo_aacm"
    label = "AIP Macau (AACM)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._pages: Dict[str, tuple] = {}
        self._counts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("VM")

    async def _page_text(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(self.index_url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        headers = dict(DEFAULT_HEADERS)
        headers["Cookie"] = "data-compilation-flag=1"
        try:
            r = await client.get(self.index_url, headers=headers, timeout=60)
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
        candidates = []
        for href in PDF_RE.findall(html or ""):
            label = unquote(href)
            low = label.lower()
            if "filename=" in low:
                name = label.split("filename=", 1)[1].lower()
            else:
                name = low
            if "aerodrom" in name or "aerodrome" in name or "(ad)" in name:
                candidates.append(href)
        if not candidates:
            return None
        # Prefer the entry with the descriptive filename query (if present).
        for href in candidates:
            if "filename=" in href:
                return href
        return candidates[0]

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        html = await self._page_text(client)
        if not html:
            return []
        href = self._ad_url(self.index_url, html)
        if not href:
            return []
        url = urljoin(self.index_url, href)
        pages = await self._page_count(client, url)
        return [
            Chart(
                id=f"{self.name}-{icao}-AD",
                name=f"AIP Macau - Part 3 Aerodrom (AD) - {icao}",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages if pages > 0 else 1,
            )
        ]
