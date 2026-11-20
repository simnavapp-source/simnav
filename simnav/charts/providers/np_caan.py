"""Nepal AIP charts (CAAN e-AIP).

The Civil Aviation Authority of Nepal publishes the e-AIP at
https://e-aip.caanepal.gov.np/. The AD 2 section for each aerodrome is exposed
as a monolithic PDF (public, no login). Individual chart pages/plates are not
indexed in a reliably extractable, per-chart form, so the provider exposes each
page of the AD 2 document as a separate chart entry (generic naming) and lets
the proxy extract the requested page on demand.

Best-effort connector: content is official and served live, but chart
classification/naming is limited because the source does not provide a
per-chart index.
"""

import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

INDEX_URL = "https://e-aip.caanepal.gov.np/welcome/listall/1"
ICAO_RE = re.compile(r"\b(VN[A-Z]{2})\b")


class NpCaanProvider(ChartProvider):
    name = "np_caan"
    label = "e-AIP Nepal (CAAN)"
    country_tag = "VN"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["VN"])]
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Dict[str, Tuple[str, str]] = {}
        self._indexed_at = 0.0
        self._pages: Dict[str, Tuple[float, int]] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("VN")

    async def _fetch_index(self, client: httpx.AsyncClient) -> Optional[httpx.Response]:
        try:
            response = await client.get(
                self.index_url, headers=DEFAULT_HEADERS, timeout=60, follow_redirects=True
            )
            if response.status_code == 200:
                return response
        except httpx.HTTPError:
            pass
        # Fallback for environments/cert chains that fail verification.
        try:
            async with httpx.AsyncClient(
                verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
            ) as c2:
                response = await c2.get(self.index_url, timeout=60)
            if response.status_code == 200:
                return response
        except httpx.HTTPError:
            return None
        return None

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, Tuple[str, str]]:
        now = time.monotonic()
        if self._index and (now - self._indexed_at) < self.ttl:
            return self._index
        response = await self._fetch_index(client)
        if response is None:
            return self._index
        found: Dict[str, Tuple[str, str]] = {}
        for m in re.finditer(
            r'<a[^>]+href=["\']([^"\']+\.pdf)["\'][^>]*>(.*?)</a>',
            response.text,
            re.IGNORECASE | re.DOTALL,
        ):
            href = m.group(1)
            text = re.sub(r"<[^>]+>", "", m.group(2))
            # Also look in nearby context for the ICAO.
            start = max(0, m.start() - 200)
            ctx = re.sub(r"<[^>]+>", " ", response.text[start : m.end()])
            im = ICAO_RE.search(text) or ICAO_RE.search(ctx)
            if not im:
                continue
            icao = im.group(1).upper()
            if not self.supports(icao):
                continue
            url = urljoin(str(response.url), href)
            found[icao] = (url, f"AD 2 {icao}")
        if found:
            self._index = found
            self._indexed_at = now
        return self._index

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        content = None
        try:
            response = await client.get(
                url, headers=DEFAULT_HEADERS, timeout=180, follow_redirects=True
            )
            if response.status_code == 200:
                content = response.content
        except httpx.HTTPError:
            content = None
        if content is None:
            try:
                async with httpx.AsyncClient(
                    verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
                ) as c2:
                    response = await c2.get(url, timeout=180)
                if response.status_code == 200:
                    content = response.content
            except httpx.HTTPError:
                return 0
        if not content:
            return 0
        count = page_count(content)
        self._pages[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        item = index.get(icao)
        if not item:
            return []
        url, label = item
        pages = await self._page_count(client, url)
        if pages < 1:
            return []
        return [
            Chart(
                id=f"{icao}-ad2",
                name=label,
                type="OTHER",
                url=url,
                source=self.name,
                pages=pages,
            )
        ]
