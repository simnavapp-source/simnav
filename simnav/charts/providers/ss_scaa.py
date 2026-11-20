"""South Sudan AIP charts (SSCAA — South Sudan Civil Aviation Authority).

The SSCAA publishes the South Sudan AIP publicly at
``https://sscaa.gov.ss/publications/aip/`` without login. The aerodrome volume
(``AD 2 AERODROMES``) is a single monolithic PDF combining the AD 2 sections
and charts of the country's aerodromes without a per-chart index. The provider
exposes that official bundle as a best-effort chart set exploded by page, with
the content served live through the proxy and never stored.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://sscaa.gov.ss/publications/aip/"
PDF_RE = re.compile(
    r'<a[^>]+href="([^"]+\.pdf[^"]*)"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
TAG_RE = re.compile(r"<[^>]+>")


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", value or "")).strip()


class SsScaaProvider(ChartProvider):
    name = "ss_scaa"
    label = "AIP Sudão do Sul (SSCAA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._ad_url: Optional[str] = None
        self._indexed_at = 0.0
        self._counts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("HS")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    async def _ad_bundle(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._ad_url and (now - self._indexed_at) < self.cache_seconds:
            return self._ad_url
        page = await self._get(client, self.index_url)
        if not page:
            return self._ad_url
        for href, raw_label in PDF_RE.findall(page):
            label = _text(raw_label).upper()
            filename = unquote(href).rsplit("/", 1)[-1].upper()
            if filename.startswith("AD_2") or label.startswith("AD 2"):
                self._ad_url = urljoin(self.index_url, href)
                self._indexed_at = now
                return self._ad_url
        return self._ad_url

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._counts.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            r = await client.get(
                url, headers=DEFAULT_HEADERS, timeout=300, follow_redirects=True
            )
        except httpx.HTTPError:
            return 0
        if r.status_code != 200:
            return 0
        count = page_count(r.content)
        if count > 0:
            self._counts[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        url = await self._ad_bundle(client)
        if not url:
            return []
        pages = await self._page_count(client, url)
        return [
            Chart(
                id=f"{self.name}-AD",
                name="AIP Sudão do Sul - AD 2 Aeródromos (PDF único)",
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages if pages > 0 else 1,
            )
        ]
