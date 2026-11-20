"""Syrian eAIP charts (GACA — General Authority of Civil Aviation).

The Syrian AIP is published as a public, keyless eAIP at
``https://eaip.gaca.gov.sy/eaip``. The landing page resolves the current
edition and exposes one HTML section per AIP part; the sections of the larger
aerodromes (OSDI, OSAP) list their charts as individual official PDFs (SID,
STAR, IAC, obstacle and apron charts) in ``/document/document-<hash>.pdf``
files. Smaller aerodromes mark their charts as "Not included in this edition"
and therefore yield no chart entries.

No login is required. SimNav serves the PDFs live through the proxy and never
stores copies.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://eaip.gaca.gov.sy/eaip"
SECTION_RE = re.compile(
    r'<a[^>]+href="([^"]*/section/(\d+))"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
ICAO_IN_TITLE_RE = re.compile(r"\b(OS[A-Z]{2})\b")
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)
LINK_RE = re.compile(r'<a[^>]+href="([^"]+?\.pdf[^"]*)"', re.IGNORECASE)
ANCHOR_RE = re.compile(r"<a[^>]*>.*?</a>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
RUNWAY_RE = re.compile(r"\bRWY\b", re.IGNORECASE)


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", value or "")).strip()


def classify_sy(title: str) -> str:
    low = (title or "").lower()
    if "terrain" in low or "vss" in low:
        return "OTHER"
    if "obstacle" in low:
        return "AOC"
    if "apron" in low or "marking" in low or "ground movement" in low or "stand" in low:
        return "AGMC"
    if "sid" in low or "departure" in low:
        return "SID"
    if "star" in low or "arrival" in low:
        return "STAR"
    if "landing chart" in low or "aerodrome chart" in low or "ad chart" in low:
        return "ADC"
    if "visual" in low:
        return "VAC"
    if any(
        k in low
        for k in ("iac", "iap", "ils", "vor", "ndb", "rnav", "gnss", "approach")
    ):
        return "IAC"
    return "OTHER"


def runway_of(title: str) -> str:
    """Runway end of a chart, or "" when the plate covers several/none."""
    tokens = set()
    for match in RUNWAY_RE.finditer(title or ""):
        tail = (title or "")[match.end():]
        first = re.match(r"[\s\-_/]*(\d{2})([LRC]?)(?![0-9])", tail)
        if not first:
            continue
        value = int(first.group(1))
        if 1 <= value <= 36:
            tokens.add(first.group(1) + first.group(2).upper())
        second = re.match(
            r"(?:\s*[/,&-]\s*|\s+)(\d{2})([LRC]?)(?![0-9])", tail[first.end():]
        )
        if second:
            value2 = int(second.group(1))
            if 1 <= value2 <= 36:
                tokens.add(second.group(1) + second.group(2).upper())
    return tokens.pop() if len(tokens) == 1 else ""


def row_charts(html: str) -> List[tuple]:
    """Return ``(name, url)`` for every chart row that links an individual PDF."""
    found: List[tuple] = []
    for row in ROW_RE.findall(html):
        cells = CELL_RE.findall(row)
        if not cells:
            continue
        link_cell = None
        link_url = None
        for index, cell in enumerate(cells):
            link = LINK_RE.search(cell)
            if not link:
                continue
            url = link.group(1)
            if "/document/document-" not in url:
                # Skip the full-AIP PDF and its page anchors.
                continue
            link_cell = index
            link_url = url
            break
        if link_cell is None or not link_url:
            continue
        # Chart tables have a bare link cell ("Open PDF"/file name). Rows from the
        # narrative procedure tables carry extra text ("AD 2 OSDI SID - 1") and
        # duplicate the same PDF, so they are skipped.
        leftover = _text(ANCHOR_RE.sub(" ", cells[link_cell]))
        leftover = re.sub(r"(?i)\b(open\s+pdf|pdf)\b", " ", leftover)
        if re.search(r"[A-Za-z0-9]", leftover):
            continue
        title = ""
        for cell in cells[:link_cell]:
            text = _text(cell)
            if not text or text.isdigit() or text.lower() == "open pdf":
                continue
            title = text
        if not title:
            title = _text(cells[link_cell])
        if title and title.lower() != "open pdf":
            found.append((title, link_url))
    return found


class SyGacaProvider(ChartProvider):
    name = "sy_gaca"
    label = "eAIP Síria (GACA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._sections: Dict[str, tuple] = {}
        self._charts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("OS")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    async def _section_map(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        cached = self._sections.get("map")
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        html = await self._get(client, self.index_url)
        if not html:
            return cached[1] if cached else {}
        mapping: Dict[str, str] = {}
        for href, _num, raw_title in SECTION_RE.findall(html):
            title = _text(raw_title)
            if "AD 2" not in title.upper():
                continue
            match = ICAO_IN_TITLE_RE.search(title)
            if not match:
                continue
            mapping[match.group(1).upper()] = urljoin(self.index_url, href)
        if mapping:
            self._sections["map"] = (now, mapping)
        return mapping

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        now = time.monotonic()
        cached = self._charts.get(icao)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        sections = await self._section_map(client)
        section_url = sections.get(icao)
        if not section_url:
            return []
        html = await self._get(client, section_url)
        if not html:
            return []
        charts: List[Chart] = []
        seen = set()
        for title, raw_url in row_charts(html):
            url = urljoin(section_url, raw_url)
            chart_type = classify_sy(title)
            key = (chart_type, re.sub(r"\s+", " ", title).strip().upper())
            if key in seen:
                continue
            seen.add(key)
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{url.rsplit('/', 1)[-1]}",
                    name=title,
                    type=classify_sy(title),
                    url=url,
                    source=self.name,
                    runway=runway_of(title),
                )
            )
        self._charts[icao] = (now, charts)
        return charts
