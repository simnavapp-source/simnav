"""Maldives AIP charts (MNATS).

Maldives National Air Traffic Services publishes the AIP at
https://mnats.aero/ais/aip as a public page with embedded Inertia data
containing sections and sub-sections. PART 3 - AERODROME includes one
"AD 2 <aerodrome>" PDF per aerodrome (VR*) with an official download URL
on portal.mnats.aero.

Each AD 2 document is a monolithic PDF covering the aerodrome's AD 2
(text and charts) without a per-chart index; the provider exposes it as a
best-effort bundle exploded by page (generic naming), with official content
served live via proxy.
"""

import html
import json
import re
import time
from typing import List, Optional

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

DEFAULT_URL = "https://mnats.aero/ais/aip"
DATA_RE = re.compile(r'data-page=["\'](.*?)["\']', re.DOTALL)
AD2_RE = re.compile(r"\b(VR[A-Z]{2})\b")


class MvMnatsProvider(ChartProvider):
    name = "mv_mnats"
    label = "AIP Maldives (MNATS)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or self.config.get("url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._index: Optional[tuple] = None  # (fetched, data)
        self._pages: dict = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("VR")

    async def _index_data(self, client: httpx.AsyncClient) -> Optional[dict]:
        now = time.monotonic()
        if self._index and (now - self._index[0]) < self.cache_seconds:
            return self._index[1]
        try:
            r = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._index[1] if self._index else None
        if r.status_code != 200:
            return self._index[1] if self._index else None
        m = DATA_RE.search(r.text)
        if not m:
            return self._index[1] if self._index else None
        try:
            obj = json.loads(html.unescape(m.group(1)))
        except Exception:
            return self._index[1] if self._index else None
        self._index = (now, obj)
        return obj

    async def _page_count(self, client: httpx.AsyncClient, url: str) -> int:
        now = time.monotonic()
        cached = self._pages.get(url)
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
            self._pages[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        data = await self._index_data(client)
        if not data:
            return []
        props = data.get("props") or {}
        charts: List[Chart] = []
        for sec in props.get("sections") or []:
            sec_name = (sec.get("name") or "").upper()
            for sub in sec.get("sub_sections") or []:
                title = sub.get("title") or ""
                if icao not in title.upper():
                    continue
                # AD 2 aerodrome documents
                if "AD 2" not in title.upper() and "AERODROME" not in sec_name:
                    continue
                pf = sub.get("published_file") or {}
                url = pf.get("download_url") or ""
                if not url:
                    view = pf.get("view_url") or ""
                    if view:
                        url = view if view.startswith("http") else f"https://mnats.aero{view}"
                if not url:
                    continue
                pages = await self._page_count(client, url)
                charts.append(
                    Chart(
                        id=f"{self.name}-{icao}-ad2",
                        name=f"AIP Maldives AD 2 - {icao} ({title})",
                        type="OTHER",
                        url=url,
                        source=self.name,
                        pages=pages if pages > 0 else 1,
                    )
                )
        return charts
