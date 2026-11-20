"""Dutch Caribbean eAIP charts (DC-ANSP / AIM).

DC-ANSP publishes a public IDS/eAIS-style eAIP for Curacao, Aruba, Bonaire,
Sint Maarten, Sint Eustatius and Saba at https://aim.dc-ansp.org/eAIP/. The
history page (``default.html``) lists the currently effective AIRAC amendment
(e.g. ``AIRAC AMDT 03-26_2026_10_01``). Each issue is a frameset whose menu
(``eAIP/menu.html``) links one AD 2 page per aerodrome; those pages expose
direct official chart PDFs under
``documents/Root_WePub/Repository/Charts/AD/<ICAO>/``.

Public, no login. SimNav serves the PDFs live through the proxy.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin, urldefrag

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aim.dc-ansp.org/eAIP/default.html"
EFFECTIVE_RE = re.compile(
    r"Currently\s+Effective\s+Issue.*?(?=Next\s+Issues|Expired\s+Issues|</body>)",
    re.IGNORECASE | re.DOTALL,
)
INDEX_RE = re.compile(r'href=["\']([^"\']*index\.html[^"\']*)["\']', re.IGNORECASE)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RUNWAY_RE = re.compile(r'\bRWY\s*[-_]?\s*(\d{2}[LRC]?)\b', re.IGNORECASE)
EFF_RE = re.compile(r'\s*[-–]?\s*EFF\s*[-–]?\s*\d{2}[A-Z]{3}\d{2,4}\s*$', re.IGNORECASE)
PREFIX_RE = re.compile(r'^\s*\d+\s*[-–]\s*[A-Z]{4}\s*[-–]\s*', re.IGNORECASE)


def classify_tn(filename: str) -> Optional[str]:
    """Map a DC-ANSP chart file name to a SimNav type (None = not a chart)."""
    name = unquote(filename or "")
    low = name.lower()
    if "coding" in low or "tabel" in low:
        return None
    if "aerodrome chart" in low or "aerodrome/helicopter" in low:
        return "ADC"
    if "ground movement" in low:
        return "AGMC"
    if "parking" in low or "docking" in low:
        return "APDC"
    if "obstacle" in low:
        return "AOC"
    if "star" in low or "arrival" in low:
        return "STAR"
    if "sid" in low or "departure" in low:
        return "SID"
    if any(k in low for k in (" iap", "iap ", "approach", " ils", " rnav", " rnp", " vor",
                              " ndb", " loc", " gnss")):
        return "IAC"
    if "visual" in low or " vfr" in low:
        return "VAC"
    return "OTHER"


def runway_from_name(filename: str) -> str:
    base = unquote(filename or "")
    tokens = {
        m.group(1).upper()
        for m in RUNWAY_RE.finditer(base)
        if 1 <= int(m.group(1)[:2]) <= 36
    }
    if len(tokens) == 1:
        return tokens.pop()
    return ""


def pretty_name(filename: str) -> str:
    base = unquote(filename or "").rsplit("/", 1)[-1]
    stem = base[:-4] if base.lower().endswith(".pdf") else base
    stem = PREFIX_RE.sub("", stem)
    stem = EFF_RE.sub("", stem)
    stem = re.sub(r'\s+', " ", stem).strip(" -_")
    return stem or base


class TnDcanspProvider(ChartProvider):
    name = "tn_dcansp"
    label = "eAIP Caribe Neerlandês (DC-ANSP)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(
            self.config.get("index_url") or self.config.get("history_url") or DEFAULT_URL
        )
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._issue: Optional[str] = None
        self._issue_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("TN")

    async def _issue_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._issue and (now - self._issue_fetched) < self.cache_seconds:
            return self._issue
        try:
            r = await client.get(self.history_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._issue
        if r.status_code != 200:
            return self._issue
        effective = EFFECTIVE_RE.search(r.text)
        block = effective.group(0) if effective else r.text
        match = INDEX_RE.search(block) or INDEX_RE.search(r.text)
        if not match:
            return self._issue
        href, _ = urldefrag(match.group(1))
        href = href.replace("\\", "/")
        index_url = urljoin(str(r.url), href)
        self._issue = index_url.rsplit("/", 1)[0] + "/"
        self._issue_fetched = now
        return self._issue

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

    async def _ad_url(self, client: httpx.AsyncClient, issue: str, icao: str) -> Optional[str]:
        menu_url = urljoin(issue, "eAIP/menu.html")
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pattern = re.compile(
            r'href=["\']([^"\']*AD\s*2\s*' + re.escape(icao) + r'\s*-[^"\']*\.html[^"\']*)["\']',
            re.IGNORECASE,
        )
        match = pattern.search(menu)
        if not match:
            return None
        href, _ = urldefrag(match.group(1))
        return urljoin(menu_url, href)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        issue = await self._issue_base(client)
        if not issue:
            return []
        ad_url = await self._ad_url(client, issue, icao)
        if not ad_url:
            return []
        page = await self._page_cached(client, ad_url)
        if not page:
            return []
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.split("?", 1)[0].rsplit("/", 1)[-1]
            chart_type = classify_tn(filename)
            if not chart_type:
                continue
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{unquote(filename)}",
                    name=pretty_name(filename),
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_from_name(filename),
                )
            )
        return charts
