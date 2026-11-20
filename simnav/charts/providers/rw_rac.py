"""Rwanda eAIP charts (RAC).

Rwanda Airports Company publishes a public eAIP (IDS AIRNAV "eAIS Package") at
https://rac.co.rw/eAIP%20Rwanda/default.html which links the currently effective
edition (e.g. 1ST EDITION_2024_01_25). Each aerodrome AD 2 page
(eAIP/HR-AD 2 <ICAO>-en-GB.html) contains direct links to official chart PDFs
under documents/Root_WePub/Rwanda_Rep/Charts/AD/AD-2/<ICAO>/ (ADC, parking,
obstacle/terrain, SID/STAR, IAC/VAC, etc.). Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import quote, urljoin, urldefrag

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://rac.co.rw/eAIP%20Rwanda/default.html"
EDITION_RE = re.compile(
    r'href=["\']([^"\']*EDITION[^"\']*index\.html[^"\']*)["\']', re.IGNORECASE
)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RWY_RE = re.compile(r"\bRWY\s*(\d{2}[LRC]?)(?:\s*/\s*\d{2}[LRC]?)*\b", re.IGNORECASE)

# (keywords in lowercased filename, chart type)
TYPE_RULES = [
    (("aerodrome chart", "adc"), "ADC"),
    (("parking", "docking", "apdc"), "APDC"),
    (("sid", "departure"), "SID"),
    (("star", "arrival"), "STAR"),
    (("instrument approach", " iac", " ils ", " vor ", " rnav", " rnp", "gnss"), "IAC"),
    (("visual approach", "vac"), "VAC"),
    (("aerodrome obstacle", "terrain", "minimum altitude", "surveillance minimum", "atc surveillance"), "OTHER"),
]


def _classify(filename: str) -> str:
    low = f" {filename.lower()} "
    for keys, ctype in TYPE_RULES:
        if any(k in low for k in keys):
            return ctype
    return "OTHER"


def _runway(filename: str) -> str:
    # Prefer explicit RWY mentions; take the first distinct end.
    m = RWY_RE.search(filename or "")
    if m:
        return m.group(1).upper()
    return ""


class RwRacProvider(ChartProvider):
    name = "rw_rac"
    label = "eAIP Rwanda (RAC)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.default_url = str(self.config.get("index_url") or self.config.get("default_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("HR")

    async def _edition_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._edition and (now - self._edition_fetched) < self.cache_seconds:
            return self._edition
        try:
            r = await client.get(self.default_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._edition
        if r.status_code != 200:
            return self._edition
        base = str(r.url)
        m = EDITION_RE.search(r.text)
        if not m:
            return self._edition
        href = m.group(1).replace("\\", "/")
        index_url, _ = urldefrag(urljoin(base, href))
        # edition folder is the directory containing index.html
        if "/" in index_url:
            self._edition = index_url.rsplit("/", 1)[0] + "/"
            self._edition_fetched = now
        return self._edition

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        self._pages[url] = (now, r.text)
        return r.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        edition = await self._edition_base(client)
        if not edition:
            return []
        # AD 2 page name: "HR-AD 2 <ICAO>-en-GB.html" (spaces)
        ad2_name = f"HR-AD 2 {icao}-en-GB.html"
        ad2_url = urljoin(edition, f"eAIP/{quote(ad2_name, safe='')}")
        page = await self._page_cached(client, ad2_url)
        if not page:
            # try without extra encoding quirks
            page = await self._page_cached(client, urljoin(edition, f"eAIP/{ad2_name.replace(' ', '%20')}"))
            if not page:
                return []
            ad2_url = urljoin(edition, f"eAIP/{ad2_name.replace(' ', '%20')}")
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad2_url, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.rsplit("/", 1)[-1]
            # decode percent escapes for classification/name
            try:
                from urllib.parse import unquote
                fname = unquote(filename)
            except Exception:
                fname = filename
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{fname}",
                    name=fname.rsplit(".", 1)[0] if "." in fname else fname,
                    type=_classify(fname),
                    url=url,
                    source=self.name,
                    runway=_runway(fname),
                )
            )
        return charts
