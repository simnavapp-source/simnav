"""Mauritius eAIP charts (Civil Aviation Department).

Mauritius publishes a public, keyless eAIP at
``https://civil-aviation.govmu.org/eAIP/eAIPMauritius/``. The landing page
points at the currently effective package (``final/<date>/html/``), whose menu
links the AD 2 page of every aerodrome (FIMA, FIML, FIMP, FIMR). Each AD 2 page
lists its charts in the "Charts related to an aerodrome" table as individual
official PDFs under ``html/Document/``.

Some packages ship only an "extended" variant of the aerodrome pages
(``final/<date>-Extended/``); the menu hrefs already point at the real folder,
so the provider simply follows them.

No login is required. SimNav serves the PDFs live through the proxy and never
stores copies.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = (
    "https://civil-aviation.govmu.org/eAIP/eAIPMauritius/index.html"
)
EDITION_RE = re.compile(r"(final/\d{4}-\d{2}-\d{2}/html/)", re.IGNORECASE)
AD_LINK_RE = re.compile(
    r'href="([^"]*AD-2\.([A-Z]{4})-en-GB\.html)"', re.IGNORECASE
)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)
PDF_LINK_RE = re.compile(
    r'<a[^>]+href="([^"]+?\.pdf[^"]*)"', re.IGNORECASE
)
TAG_RE = re.compile(r"<[^>]+>")
RUNWAY_RE = re.compile(
    r"\b(?:RWY|FATO)\s*[-_]?\s*(\d{2})([LRC]?)(?![0-9])", re.IGNORECASE
)


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", value or "")).strip()


def classify_mu(title: str) -> str:
    low = (title or "").lower()
    if "aerodrome chart" in low:
        return "ADC"
    if (
        "parking" in low
        or "docking" in low
        or "apron" in low
        or "turning guidance" in low
    ):
        return "APDC"
    if "obstacle" in low:
        return "AOC"
    if "sid" in low or "standard departure" in low:
        return "SID"
    if "star" in low or "standard arrival" in low:
        return "STAR"
    if "instrument approach" in low or "iac" in low:
        return "IAC"
    if "visual" in low:
        return "VAC"
    return "OTHER"


def runway_of(title: str) -> str:
    """Runway/FATO end covered by a chart, or "" when several/none apply."""
    tokens = {
        m.group(1) + m.group(2).upper()
        for m in RUNWAY_RE.finditer(title or "")
        if 1 <= int(m.group(1)) <= 36
    }
    return tokens.pop() if len(tokens) == 1 else ""


def row_charts(html: str) -> List[tuple]:
    """Return ``(title, url)`` for every chart row that links a PDF."""
    found: List[tuple] = []
    seen = set()
    for row in ROW_RE.findall(html):
        cells = CELL_RE.findall(row)
        if len(cells) < 2:
            continue
        link = None
        for cell in cells:
            match = PDF_LINK_RE.search(cell)
            if match:
                link = match.group(1)
                break
        if not link:
            continue
        title = ""
        for cell in cells:
            text = _text(cell)
            if not text or text.lower().endswith(".pdf"):
                continue
            title = text
            break
        if not title:
            continue
        key = (title.upper(), link)
        if key in seen:
            continue
        seen.add(key)
        found.append((title, link))
    return found


class MuCaaProvider(ChartProvider):
    name = "mu_caa"
    label = "eAIP Maurício (Civil Aviation Department)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._base: Optional[str] = None
        self._base_fetched = 0.0
        self._menu: Dict[str, str] = {}
        self._menu_fetched = 0.0
        self._charts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("FI")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    async def _edition_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._base and (now - self._base_fetched) < self.cache_seconds:
            return self._base
        html = await self._get(client, self.index_url)
        if not html:
            return self._base
        match = EDITION_RE.search(html)
        if not match:
            return self._base
        self._base = urljoin(self.index_url, match.group(1))
        self._base_fetched = now
        return self._base

    async def _menu_map(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.cache_seconds:
            return self._menu
        base = await self._edition_base(client)
        if not base:
            return self._menu
        menu_url = urljoin(base, "eAIP/menu-en-GB.html")
        html = await self._get(client, menu_url)
        if not html:
            return self._menu
        mapping: Dict[str, str] = {}
        for href, icao in AD_LINK_RE.findall(html):
            mapping[icao.upper()] = urljoin(menu_url, href)
        if mapping:
            self._menu = mapping
            self._menu_fetched = now
        return mapping

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        now = time.monotonic()
        cached = self._charts.get(icao)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        menu = await self._menu_map(client)
        ad_url = menu.get(icao)
        if not ad_url:
            ad_url = urljoin(
                await self._edition_base(client) or self.index_url,
                f"eAIP/AD-2.{icao}-en-GB.html",
            )
        html = await self._get(client, ad_url)
        if not html:
            return []
        charts: List[Chart] = []
        seen = set()
        for title, raw_url in row_charts(html):
            url = urljoin(ad_url, raw_url)
            chart_type = classify_mu(title)
            key = (chart_type, title.upper(), url)
            if key in seen:
                continue
            seen.add(key)
            filename = unquote(url.rsplit("/", 1)[-1])
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{filename}",
                    name=title,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_of(title),
                )
            )
        self._charts[icao] = (now, charts)
        return charts
