"""AIP Austria (Austro Control) aerodrome chart provider (keyless).

Austria publishes the digital AIP (dAIP) free of charge at
``eaip.austrocontrol.at``. The portal root advertises the current AIRAC
edition as a row with ``class=current`` linking to ``./lo/<cycle>/index.htm``
(e.g. ``lo/261002/`` = 02 OCT 2026); future editions are listed too but ignored.

The AD 2 index (``ad.htm`` → ``ad_2.htm``) lists every aerodrome and links both
its textual AD 2 PDF and a per-aerodrome chart page::

    <a href="ad_2_loww.htm">Karten/Charts</a>

Each chart page pairs a chart description with a direct PDF under
``Charts/<ICAO>/``::

    <td><a href="Charts/LOWW/LO_AD_2_LOWW_13-1-1_en.pdf">LOWW AD 2 MAP 13-1-1</a></td>
    <td>Instrument Approach Chart - ICAO (ILS or LOC RWY 11)</td>

The file name carries the AD 2 **section number** (not a chart-type token); the
section identifies the chart type (see ``SECTION_TYPES``) and the description
carries the runway, so the SimNav runway drill-down works. SimNav serves the
PDFs live through its local proxy (no copies stored); the charts themselves are
published under CC BY 4.0 (GEN 3.2).
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

ROOT_URL = "https://eaip.austrocontrol.at/"
# The current edition row carries class=current and links ./lo/<cycle>/index.htm.
CYCLE_RE = re.compile(
    r'class=["\']?current["\']?[^>]*>.*?href="\./lo/(\d+)/index\.htm"',
    re.DOTALL | re.IGNORECASE,
)
CYCLE_FALLBACK_RE = re.compile(r'href="\./lo/(\d+)/index\.htm"', re.IGNORECASE)
# Chart link: Charts/<ICAO>/LO_AD_2_<ICAO>_<section>-<n>[_...]_en.pdf
CHART_RE = re.compile(
    r'href="(Charts/[^"]+?\.pdf)"', re.IGNORECASE
)
FILENAME_RE = re.compile(
    r"^LO_AD_2_(?P<icao>[A-Z]{4})_(?P<nums>[0-9]+(?:-[0-9]+)*)", re.IGNORECASE
)

# ICAO AD 2 section number → chart type. Austria numbers its AD 2 charts the
# ICAO way; sections without an aviation-chart meaning map to OTHER.
SECTION_TYPES = {
    "1": "ADC",    # Aerodrome Chart
    "2": "PDC",    # Aircraft Parking/Docking Chart
    "3": "AGMC",   # Aerodrome Ground Movement Chart
    "4": "AOC",    # Aerodrome Obstacle Chart - ICAO Type A
    "5": "AOC",    # Aerodrome Obstacle Chart - ICAO Type B
    "6": "OTHER",  # Aerodrome Terrain and Obstacle Chart - ICAO
    "7": "OTHER",  # Precision Approach Terrain Chart - ICAO
    "8": "OTHER",  # (reserved)
    "9": "SID",    # Standard Departure Chart - Instrument - ICAO
    "10": "OTHER",  # Standard Departure Chart - Visual
    "11": "STAR",  # Standard Arrival Chart - Instrument - ICAO
    "12": "OTHER",  # ATC Surveillance Minimum Altitude Chart
    "13": "IAC",   # Instrument Approach Chart - ICAO
    "14": "VAC",   # Chart for VFR flights
    "15": "OTHER",  # (VFR / other)
}

# Description-keyword classification, used as a fallback when the file name
# does not carry the numeric section (order matters).
DESC_RULES = (
    ("visual approach", "VAC"),
    ("obstacle", "AOC"),
    ("terrain", "OTHER"),
    ("precision approach terrain", "OTHER"),
    ("ground movement", "AGMC"),
    ("parking", "PDC"),
    ("docking", "PDC"),
    ("instrument approach", "IAC"),
    ("arrival", "STAR"),
    ("departure", "SID"),
    ("aerodrome chart", "ADC"),
    ("vfr", "VAC"),
)


def parse_cycle(root_html: str) -> Optional[str]:
    """Return the current edition cycle (``261002``) or None."""
    match = CYCLE_RE.search(root_html or "")
    if not match:
        match = CYCLE_FALLBACK_RE.search(root_html or "")
    return match.group(1) if match else None


def classify_section(section: str) -> str:
    """Return the SimNav chart type for an AD 2 section number."""
    return SECTION_TYPES.get(section, "OTHER")


def classify_description(text: str) -> str:
    """Fallback chart type from the English description cell."""
    t = (text or "").lower()
    for needle, chart_type in DESC_RULES:
        if needle in t:
            return chart_type
    return "OTHER"


def pretty_name(description: str, filename: str, icao: str) -> str:
    """Human chart title: prefer the English description, else the file stem."""
    if description and not re.match(r"^[A-Z]{4}\s+AD\s+2\s+MAP\b", description, re.IGNORECASE):
        return description
    stem = filename.rsplit("/", 1)[-1]
    stem = stem[:-4] if stem.lower().endswith(".pdf") else stem
    stem = re.sub(rf"^LO_AD_2_{re.escape(icao)}_", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"_en$", "", stem, flags=re.IGNORECASE)
    return " ".join(stem.replace("_", " ").replace("-", " ").split()) or filename


TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
# The English variant sits inside <I>…</I> after the German text (separated by
# <BR/>). When there is no <I> the cell is English or already descriptive.
ITALIC_RE = re.compile(r"<i[^>]*>(.*?)</i>", re.DOTALL | re.IGNORECASE)


def _text(fragment: str) -> str:
    """Strip tags, unescape entities and collapse whitespace."""
    import html as _html

    return " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def _english_description(cells: List[str]) -> str:
    """Return the English chart description from a row's cells.

    Austrian rows carry the German title then the English title inside
    ``<I>``::

        Flugplatzkarte - ICAO<BR/><I>Aerodrome Chart - ICAO</I>
    """
    for cell in cells:
        italics = ITALIC_RE.findall(cell)
        for candidate in italics:
            text = _text(candidate)
            if text:
                return text
    return _text(cells[0]) if cells else ""


def parse_chart_page(page: str, page_url: str, icao: str) -> List[Chart]:
    """Parse an Austrian AD 2 chart page into its chart list."""
    charts: List[Chart] = []
    seen = set()
    for block in TR_RE.findall(page or ""):
        href_match = CHART_RE.search(block)
        if not href_match:
            continue
        href = href_match.group(1)
        filename = href.rsplit("/", 1)[-1]
        if filename in seen:
            continue
        fmatch = FILENAME_RE.match(filename)
        section = fmatch.group("nums").split("-", 1)[0] if fmatch else ""
        description = _english_description(TD_RE.findall(block))
        chart_type = classify_section(section) if section else classify_description(description)
        if section and chart_type == "OTHER" and description:
            chart_type = classify_description(description)
        seen.add(filename)
        charts.append(
            Chart(
                id=filename,
                name=pretty_name(description, filename, icao),
                type=chart_type,
                url=urljoin(page_url, href),
                source="lo_austrocontrol",
            )
        )
    return charts


class LoAustrocontrolProvider(ChartProvider):
    name = "lo_austrocontrol"
    label = "AIP Áustria (Austro Control)"
    # Descriptions name the runway ("… RWY 11"), so the service may derive it.
    derive_runway = True

    def __init__(self, config=None):
        super().__init__(config)
        self.root_url = self.config.get("root_url", ROOT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.prefixes = [p.upper() for p in self.config.get("restrict_to", ["LO"])]
        self._base: Optional[str] = None
        self._base_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(p) for p in self.prefixes)

    async def _base_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._base and (now - self._base_fetched) < self.cache_seconds:
            return self._base
        try:
            response = await client.get(
                self.root_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._base
        if response.status_code != 200:
            return self._base
        cycle = parse_cycle(response.text)
        if cycle:
            self._base = urljoin(self.root_url, f"lo/{cycle}/")
            self._base_fetched = now
        return self._base

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        self._pages[url] = (now, response.text)
        return response.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        base = await self._base_cached(client)
        if not base:
            return []
        page_url = urljoin(base, f"ad_2_{icao.lower()}.htm")
        page = await self._page_cached(client, page_url)
        if not page:
            return []
        return parse_chart_page(page, page_url, icao)
