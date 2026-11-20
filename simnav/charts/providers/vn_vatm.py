"""Viet Nam eAIP charts (Civil Aviation Authority of Viet Nam / VATM).

Viet Nam publishes its AIP as a public, keyless eAIP at
``https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/``.
The history page lists the currently effective issue first; it points at
``<date>/html/index-en-GB.html``, whose menu (``eAIP/VV-menu-en-GB.html``)
links the AD 2 page of every aerodrome. Each AD 2 page lists the charts in the
"Charts related to <aerodrome>" table as individual official PDFs under
``../../graphics/<id>`` (the resource has no file extension but the body is a
PDF, ``%%PDF-``).

No login is required. SimNav serves the PDFs live through the proxy and never
stores copies.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = (
    "https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/"
    "AIPVietNam/AIP/history-en-GB.html"
)
EDITION_RE = re.compile(
    r'href="([^"]*\d{4}-\d{2}-\d{2}[^"]*/html/index-en-GB\.html)"',
    re.IGNORECASE,
)
AD_LINK_RE = re.compile(
    r'href="([^"]*AD-2\.([A-Z]{4})-en-GB\.html)', re.IGNORECASE
)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)
CHART_LINK_RE = re.compile(
    r'<a[^>]+href="([^"]*/graphics/[^"]+)"', re.IGNORECASE
)
TAG_RE = re.compile(r"<[^>]+>")
RUNWAY_RE = re.compile(
    r"\b(?:RWY|FATO)\s*[-_]?\s*(\d{2})([LRC]?)(?![0-9])", re.IGNORECASE
)
RUNWAY_PAIR_RE = re.compile(
    r"\b(\d{2})([LRC]?)\s*/\s*(\d{2})?([LRC])\b", re.IGNORECASE
)


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", value or "")).strip()


def classify_vn(title: str) -> str:
    low = (title or "").lower()
    if "aerodrome chart" in low:
        return "ADC"
    if (
        "parking" in low
        or "docking" in low
        or "apron" in low
        or "ground movement" in low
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
    if "visual approach" in low or "visual" in low:
        return "VAC"
    return "OTHER"


def runway_of(title: str) -> str:
    """Runway/FATO end covered by a chart, or "" when several/none apply."""
    tokens = set()
    for match in RUNWAY_PAIR_RE.finditer(title or ""):
        number = int(match.group(1))
        if not 1 <= number <= 36:
            continue
        tokens.add(match.group(1) + match.group(2).upper())
        second = match.group(3) or match.group(1)
        if 1 <= int(second) <= 36:
            tokens.add(second + match.group(4).upper())
    for match in RUNWAY_RE.finditer(title or ""):
        if 1 <= int(match.group(1)) <= 36:
            tokens.add(match.group(1) + match.group(2).upper())
    return tokens.pop() if len(tokens) == 1 else ""


def row_charts(html: str) -> List[tuple]:
    """Return ``(title, url)`` for every chart row that links a graphic."""
    found: List[tuple] = []
    seen = set()
    for row in ROW_RE.findall(html):
        cells = CELL_RE.findall(row)
        if len(cells) < 2:
            continue
        link = None
        for cell in cells:
            match = CHART_LINK_RE.search(cell)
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


class VnVatmProvider(ChartProvider):
    name = "vn_vatm"
    label = "eAIP Vietnã (CAAV / VATM)"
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
        return (icao or "").upper().startswith("VV")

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
        menu_url = urljoin(base, "eAIP/VV-menu-en-GB.html")
        html = await self._get(client, menu_url)
        if not html:
            return self._menu
        mapping: Dict[str, str] = {}
        for href, icao in AD_LINK_RE.findall(html):
            mapping[icao.upper()] = urljoin(menu_url, href.split("#", 1)[0])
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
                f"eAIP/VV-AD-2.{icao}-en-GB.html",
            )
        html = await self._get(client, ad_url)
        if not html:
            return []
        charts: List[Chart] = []
        seen = set()
        for title, raw_url in row_charts(html):
            url = urljoin(ad_url, raw_url)
            chart_type = classify_vn(title)
            key = (chart_type, title.upper(), url)
            if key in seen:
                continue
            seen.add(key)
            filename = url.rsplit("/", 1)[-1].split("?")[0]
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
