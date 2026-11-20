"""Taiwan eAIP charts (CAA Taiwan).

Taiwan CAA publishes a public eAIP (IDS AIRNAV eAIS package) at
https://ais.caa.gov.tw/eaip/ which links AIRAC AIP amendment editions.
Each aerodrome AD 2 page (eAIP/RC-AD 2 <ICAO> ...html) contains direct links
to official chart PDFs under documents/Root/Taiwan_Rep/Charts/AD/AD 2 <ICAO>/.
Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urldefrag, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://ais.caa.gov.tw/eaip/"
# Effective/index links: "AIRAC AIP AMDT ...\index.html" (backslashes possible)
EDITION_RE = re.compile(r'href=["\']([^"\']*index\.html[^"\']*)["\']', re.IGNORECASE)
EFFECTIVE_RE = re.compile(
    r"Currently\s+Effective.*?</table>|Currently\s+Effective.*?(?=Next Issues|Expired Issues|</body>)",
    re.IGNORECASE | re.DOTALL,
)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RWY_RE = re.compile(r"\b(?:RWY\s*)?(\d{2}[LRC]?)(?:\s*/\s*(\d{2}[LRC]?))?\b", re.IGNORECASE)

TYPE_RULES = [
    (("aerodrome chart", "aerodrome obstacle chart", "adc", "parking", "docking", "aerodrome ground"), "ADC"),
    (("parking", "docking", "apdc", "apron", "aircraft parking"), "APDC"),
    (("sid", "departure", " dep", "dep-"), "SID"),
    (("star", "arrival", " arr", "arr-"), "STAR"),
    (("instrument approach", " iac", " ils ", " vor ", " rnav", " rnp", "gnss", "lnav", "approach"), "IAC"),
    (("visual", " vac"), "VAC"),
    (("aoc", "obstacle", "terrain", "patc", "precision approach terrain", "minimum altitude"), "OTHER"),
]


def _classify(filename: str) -> str:
    low = f" {filename.lower().replace('-', ' ')} "
    # order matters (ADC before generic ground in some names; parking as APDC)
    # explicit APDC
    if any(k in low for k in ("parking", "docking", "apdc", "apron")):
        return "APDC"
    if "aerodrome chart" in low and "obstacle" not in low:
        return "ADC"
    if any(k in low for k in ("dep", "sid ", " departure")):
        return "SID"
    if any(k in low for k in ("star", " arrival")):
        return "STAR"
    if any(k in low for k in ("approach", "iac", " ils", " vor", " rnp", " rnav", " gnss")) and "departure" not in low and "sid" not in low:
        return "IAC"
    if "visual" in low:
        return "VAC"
    for keys, ctype in TYPE_RULES:
        if any(k in low for k in keys):
            return ctype
    return "OTHER"


def _runway(filename: str) -> str:
    m = re.search(r"\bRWY\s*(\d{2}[LRC]?)(?:\s*/\s*\d{2}[LRC]?)*\b", filename or "", re.IGNORECASE)
    if m:
        return m.group(1).upper()
    # filenames like "PATC RWY05L.pdf" or embedded
    m = re.search(r"\b(\d{2}[LRC]?)(?:\s*/\s*\d{2}[LRC]?)+\b", filename or "")
    if m:
        return m.group(1).upper()
    return ""


class TwCaaProvider(ChartProvider):
    name = "tw_caa"
    label = "eAIP Taiwan (CAA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.default_url = str(self.config.get("index_url") or self.config.get("default_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("RC")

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
        # Prefer link inside "Currently Effective" block
        text = r.text
        eff = EFFECTIVE_RE.search(text)
        search_text = eff.group(0) if eff else text
        m = EDITION_RE.search(search_text) or EDITION_RE.search(text)
        if not m:
            return self._edition
        href = m.group(1).replace("\\", "/")
        index_url, _ = urldefrag(urljoin(base, href))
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

    async def _find_ad2_url(self, client: httpx.AsyncClient, edition: str, icao: str) -> Optional[str]:
        menu_url = urljoin(edition, "eAIP/menu.html")
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        # Find AD 2 page for ICAO (zh-TW/en-GB names include place names)
        pat = re.compile(
            r'href=["\']([^"\']*RC-AD 2 ' + re.escape(icao) + r'[^"\']*\.html[^"\']*)["\']',
            re.IGNORECASE,
        )
        links = pat.findall(menu)
        if not links:
            return None
        # prefer en-GB
        href = None
        for lnk in links:
            if "en-GB" in lnk or "en-gb" in lnk:
                href = lnk
                break
        if not href:
            href = links[0]
        href, _ = urldefrag(href)
        return urljoin(menu_url, href)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        edition = await self._edition_base(client)
        if not edition:
            return []
        ad2_url = await self._find_ad2_url(client, edition, icao)
        if not ad2_url:
            return []
        page = await self._page_cached(client, ad2_url)
        if not page:
            return []
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad2_url, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.rsplit("/", 1)[-1]
            try:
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
