"""AIP New Zealand (CAA / Airways) aerodrome chart provider.

New Zealand publishes the whole AIP free of charge at ``www.aip.net.nz``
(Silverstripe CMS). Every asset sits behind a click-through disclaimer that
sets a static gate cookie (``disclaimer=1``); once that cookie is present the
PDFs are served directly, so SimNav injects it through ``charts.proxy.headers``
and serves the files live through its local proxy (no copies stored), in line
with the site's conditions of use.

The aerodrome charts are indexed on a single category page::

    <a href="/assets/AIP/Aerodrome-Charts/Wellington-NZWN/NZWN_51.1_51.2.pdf">…</a>

i.e. ``/assets/AIP/Aerodrome-Charts/<Name>-<ICAO>/<ICAO>_<section>…​.pdf``. The
file name encodes the ICAO and the AIP AD 2 section number but **not** the
runway, so ``derive_runway`` is disabled; the section number identifies the
chart type (see ``SECTION_TYPES``). Each file typically bundles two pages
(the two facing plates of one chart), which the service expands per page.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

HOME_URL = "https://www.aip.net.nz/"
# Trailing slash matters: the no-slash form 301-redirects and the redirect
# drops the gate cookie, landing back on the disclaimer page.
CATEGORY_URL = "https://www.aip.net.nz/document-category/Aerodrome-Charts/"
# The disclaimer gate cookie. Static value; see module docstring.
GATE_COOKIE = {"Cookie": "disclaimer=1"}

CHART_RE = re.compile(
    r'href="(/assets/AIP/Aerodrome-Charts/[^"]+?\.pdf)"', re.IGNORECASE
)
# File name: <ICAO>_<section>.<sub>[_<section>.<sub>…].pdf, e.g. "NZWN_51.1_51.2".
FILENAME_RE = re.compile(
    r"^(?P<icao>[A-Z]{4})_(?P<parts>\d{2}\.\d+(?:_\d{2}\.\d+)*)", re.IGNORECASE
)

# AD 2 section number → chart type (and human label). NZ numbering is stable.
SECTION_TYPES = {
    "31": ("OTHER", "Arrival/Departure"),
    "33": ("STAR", "RNAV STAR"),
    "35": ("OTHER", "VFR Arrival"),
    "41": ("IAC", "Instrument Approach"),
    "43": ("IAC", "VOR/NDB Approach"),
    "45": ("IAC", "RNAV Approach"),
    "51": ("ADC", "Aerodrome Chart"),
    "52": ("OTHER", "Operational Data"),
    "53": ("AGMC", "Ground Movement"),
    "54": ("OTHER", "Visual Docking"),
    "61": ("OTHER", "Standard Route Clearances"),
    "62": ("SID", "Standard Instrument Departure"),
    "64": ("OTHER", "VFR Departure"),
}


def classify_section(section: str) -> str:
    """Return the SimNav chart type for an AD 2 section number."""
    return SECTION_TYPES.get(section, ("OTHER", "AD 2"))[0]


def pretty_name(parts: str, icao: str) -> str:
    """Human title such as ``Aerodrome Chart (NZWN AD 2 - 51.1/51.2)``."""
    section = parts.split(".", 1)[0]
    label = SECTION_TYPES.get(section, ("OTHER", "AD 2"))[1]
    return f"{label} ({icao} AD 2 - {parts.replace('_', '/')})"


def parse_category(page: str) -> Dict[str, List[str]]:
    """Index the category page as ``{ICAO: [chart URL, …]}``."""
    index: Dict[str, List[str]] = {}
    for href in CHART_RE.findall(page or ""):
        filename = href.rsplit("/", 1)[-1]
        match = FILENAME_RE.match(filename)
        if not match:
            continue
        icao = match.group("icao").upper()
        index.setdefault(icao, []).append(href)
    return index


class NzAipProvider(ChartProvider):
    name = "nz_aip"
    label = "AIP Nova Zelândia (CAA)"
    # Section numbers (not runways) identify charts, so do not guess a runway.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.category_url = self.config.get("category_url", CATEGORY_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.prefixes = [p.upper() for p in self.config.get("restrict_to", ["NZ"])]
        self._index: Optional[Dict[str, List[str]]] = None
        self._index_fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(p) for p in self.prefixes)

    async def _index_cached(
        self, client: httpx.AsyncClient
    ) -> Optional[Dict[str, List[str]]]:
        now = time.monotonic()
        if self._index is not None and (now - self._index_fetched) < self.cache_seconds:
            return self._index
        headers = dict(DEFAULT_HEADERS)
        headers.update(GATE_COOKIE)
        try:
            response = await client.get(
                self.category_url, headers=headers, timeout=60
            )
        except httpx.HTTPError:
            return self._index
        if response.status_code != 200:
            return self._index
        self._index = parse_category(response.text)
        self._index_fetched = now
        return self._index

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        if not index:
            return []
        charts: List[Chart] = []
        for href in index.get(icao, []):
            url = urljoin(self.category_url, href)
            filename = href.rsplit("/", 1)[-1]
            match = FILENAME_RE.match(filename)
            if not match:
                continue
            parts = match.group("parts")
            section = parts.split(".", 1)[0]
            pages = len(parts.split("_"))
            charts.append(
                Chart(
                    id=filename,
                    name=pretty_name(parts, icao),
                    type=classify_section(section),
                    url=url,
                    source=self.name,
                    pages=pages,
                )
            )
        return charts
