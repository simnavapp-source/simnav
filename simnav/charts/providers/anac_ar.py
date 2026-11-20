"""ANAC Argentina AIP chart provider.

The ANAC AIP web app (``ais.anac.gob.ar``) loads its "Aeródromos" (AD) section
over AJAX from ``/aip/ad`` (the request must carry ``X-Requested-With``). That
page lists every published aerodrome document as a table row::

    <td class="col-xs-9">SAEZ-AD-2.A Cartas relativas al aeródromo - Plano de
        aeródromo/helipuerto - OACI</td>
    <td class="col-xs-3 text-right">
        <a href="/descarga/aip-651ec6aea3d78" target="_blank">...</a></td>

Each ``/descarga/aip-<id>`` link serves the PDF (``application/pdf``). The
labelled sections follow the ICAO AIP layout (AD 2.A … 2.M), so we map the
letter to the SimNav chart type. The index is ~6 MB, so it is cached in memory
and reused for every Argentine airport query.

Unlike most states, ANAC packs **one PDF per section**: the "AD-2.M" file, for
instance, holds every instrument approach chart of the aerodrome (ILS, RNP,
VOR …) as separate pages of a single document. To present them individually the
provider reads the page count of each section PDF (bytes cached for a short
while) and marks the chart with ``pages``; the service then explodes it into one
entry per page. The proxy extracts the requested page on the fly, so no copy of
the source is ever stored.
"""

import html
import re
import time
from typing import Dict, List

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from ..pdfutil import page_count

AD_URL = "https://ais.anac.gob.ar/aip/ad"
BASE = "https://ais.anac.gob.ar"

LABEL_RE = re.compile(r"^([A-Z]{4})-AD-2\.([A-Z0-9]+)\s*(.*)$", re.IGNORECASE)
ROW_LABEL_RE = re.compile(r'<td class="col-xs-9">(.*?)</td>', re.DOTALL | re.IGNORECASE)
ROW_LINK_RE = re.compile(r'href="(/descarga/aip-[^"]+)"', re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
DESC_PREFIX_RE = re.compile(
    r"^Cartas relativas al aer[oó]dromo\s*-\s*", re.IGNORECASE
)

# ICAO AIP AD 2 letter designators → SimNav chart types.
SECTION_TYPES = {
    "A": "ADC",    # Aerodrome/heliport chart
    "B": "PDC",    # Aircraft parking/docking chart
    "C": "AGMC",   # Aerodrome ground movement chart
    "D": "AOC",    # Obstacle chart type A
    "E": "AOC",    # Obstacle chart type B
    "F": "VAC",    # Visual approach chart
    "G": "OTHER",  # Precision approach terrain chart
    "H": "OTHER",  # Area chart
    "I": "SID",    # Standard instrument departure
    "K": "STAR",   # Standard instrument arrival
    "M": "IAC",    # Instrument approach chart
}

# Sections whose PDF bundles hold many individual charts (approach plates,
# departures, arrivals). Single-page sections (A, D, G …) are left untouched.
MULTI_CHART_SECTIONS = {"I", "K", "M", "B"}


def _clean(text: str) -> str:
    text = TAG_RE.sub("", text or "")
    text = html.unescape(text)
    return " ".join(text.split())


def parse_index(page: str) -> Dict[str, List[dict]]:
    """Return ``{ICAO: [chart dict, ...]}`` from the ANAC AD index HTML."""
    entries: Dict[str, List[dict]] = {}
    pos = 0
    while True:
        start = page.find("<tr", pos)
        if start < 0:
            break
        end = page.find("</tr>", start)
        if end < 0:
            break
        block = page[start:end]
        pos = end + 5
        label_match = ROW_LABEL_RE.search(block)
        link_match = ROW_LINK_RE.search(block)
        if not label_match or not link_match:
            continue
        label = _clean(label_match.group(1))
        parts = LABEL_RE.match(label)
        if not parts:
            continue
        icao = parts.group(1).upper()
        section = parts.group(2).upper()
        chart_type = SECTION_TYPES.get(section)
        if not chart_type:
            continue
        description = DESC_PREFIX_RE.sub("", parts.group(3)).strip()
        href = link_match.group(1)
        entries.setdefault(icao, []).append(
            {
                "id": href.rsplit("-", 1)[-1],
                "name": f"AD-2.{section} {description}".strip(),
                "type": chart_type,
                "url": BASE + href,
                "icao": icao,
                "section": section,
            }
        )
    return entries


class AnacArProvider(ChartProvider):
    name = "anac_ar"
    label = "AIP Argentina (ANAC)"
    # Titles are section names ("AD-2.M ..."), so do not guess a runway from them.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.base = self.config.get("base", BASE).rstrip("/")
        self.index_url = self.config.get("index_url", f"{self.base}/aip/ad")
        self.ttl = float(self.config.get("cache_seconds", 6 * 3600))
        self.bundle_ttl = float(self.config.get("bundle_seconds", 3600))
        self._index: Dict[str, List[dict]] = {}
        self._fetched = 0.0
        self._bundle_pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith("SA")

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[dict]]:
        now = time.monotonic()
        if self._index and (now - self._fetched) < self.ttl:
            return self._index
        headers = dict(DEFAULT_HEADERS)
        headers["X-Requested-With"] = "XMLHttpRequest"
        try:
            response = await client.get(
                self.index_url, headers=headers, timeout=60
            )
        except httpx.HTTPError:
            return self._index
        if response.status_code != 200:
            return self._index
        self._index = parse_index(response.text)
        self._fetched = now
        return self._index

    async def _bundle_page_count(
        self, client: httpx.AsyncClient, url: str
    ) -> int:
        """Page count of a section PDF, cached briefly to avoid re-downloads."""
        now = time.monotonic()
        cached = self._bundle_pages.get(url)
        if cached and (now - cached[0]) < self.bundle_ttl:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return 0
        if response.status_code != 200:
            return 0
        count = page_count(response.content)
        self._bundle_pages[url] = (now, count)
        return count

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        charts: List[Chart] = []
        for item in index.get(icao, []):
            pages = 1
            if item.get("section") in MULTI_CHART_SECTIONS:
                pages = await self._bundle_page_count(client, item["url"]) or 1
            charts.append(
                Chart(
                    id=item["id"],
                    name=item["name"],
                    type=item["type"],
                    url=item["url"],
                    source=self.name,
                    pages=pages,
                )
            )
        return charts
