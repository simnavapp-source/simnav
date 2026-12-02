"""AIP New Zealand (CAA / Airways) aerodrome chart provider.

New Zealand publishes the whole AIP free of charge at ``www.aip.net.nz``. The
site was rebuilt as a Next.js application: the old Silverstripe category page
(``/document-category/Aerodrome-Charts/``) now returns 404, and the documents
are embedded in the home page's React flight payload as JSON objects with
``currentStorageBlobPath``/``currentStorageFileName``. Each asset is served as
``/files/<blob directory>/<file name>``::

    /files/CHARTS/NZAA/NZAA-Ground/NZAA_51.1_51.2.pdf

Every asset still sits behind a click-through disclaimer. The new gate stores
``aip-disclaimer-accepted=1`` (the old ``disclaimer=1`` cookie is ignored) and
the file endpoint additionally requires navigation fetch metadata, so SimNav
injects the cookie and ``Sec-Fetch-*`` headers through
``charts.proxy.headers`` and serves the PDFs live through its local proxy (no
copies stored), in line with the site's conditions of use.

The file name encodes the ICAO and the AIP AD 2 section number but **not** the
runway, so ``derive_runway`` is disabled; the section number identifies the
chart type (see ``SECTION_TYPES``). Each file typically bundles two pages (the
two facing plates of one chart), which the service expands per page.

The previous Silverstripe HTML parser is kept as a fallback so older cached
pages and the unit-test fixtures continue to work.
"""

import json
import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

HOME_URL = "https://www.aip.net.nz/"
# Kept for reference/compatibility with old configurations; the live site no
# longer serves this page.
LEGACY_CATEGORY_URL = "https://www.aip.net.nz/document-category/Aerodrome-Charts/"
# Disclaimer gate: the new site accepts `aip-disclaimer-accepted=1` and its
# /files/ endpoint only answers when the request looks like a navigation.
GATE_HEADERS = {
    "Cookie": "aip-disclaimer-accepted=1",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Dest": "document",
    "Referer": HOME_URL,
}

CHART_RE = re.compile(
    r'href="(/assets/AIP/Aerodrome-Charts/[^"]+?\.pdf)"', re.IGNORECASE
)
# React flight payload document object: escaped quotes are normalised before
# this pattern is applied (see ``parse_documents``).
DOCUMENT_RE = re.compile(
    r'\{[^{}]*"currentStorageBlobPath"[^{}]*\}', re.IGNORECASE
)
# File name: <ICAO>_<section>.<sub>[_<section>.<sub>…].pdf, e.g. "NZWN_51.1_51.2".
# The trailing letter covers special charts such as "NZAA_70.30Y_70.31Y".
FILENAME_RE = re.compile(
    r"^(?P<icao>[A-Z]{4})_(?P<parts>\d{2}\.\d+[A-Z]?(?:_\d{2}\.\d+[A-Z]?)*)",
    re.IGNORECASE,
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
    "70": ("OTHER", "Special Procedures"),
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
    """Index the legacy category page as ``{ICAO: [chart URL, …]}``."""
    index: Dict[str, List[str]] = {}
    for href in CHART_RE.findall(page or ""):
        filename = href.rsplit("/", 1)[-1]
        match = FILENAME_RE.match(filename)
        if not match:
            continue
        icao = match.group("icao").upper()
        index.setdefault(icao, []).append(href)
    return index


def parse_documents(page: str) -> Dict[str, List[str]]:
    """Index the new Next.js home page flight payload as ``{ICAO: [URL, …]}``.

    The embedded payload escapes its JSON quotes (``\\"``), so the text is
    normalised before the document objects are decoded. Only ``CHARTS/``
    objects are considered; GEN/ENR/ANR documents are ignored.
    """
    index: Dict[str, List[str]] = {}
    if not page or "currentStorageBlobPath" not in page:
        return index
    text = (
        page.replace('\\"', '"')
        .replace("\\/", "/")
        .replace("\\u0026", "&")
    )
    for raw in DOCUMENT_RE.findall(text):
        try:
            document = json.loads(raw)
        except (TypeError, ValueError):
            continue
        blob_path = str(document.get("currentStorageBlobPath") or "")
        filename = str(document.get("currentStorageFileName") or "")
        segments = [part for part in blob_path.split("/") if part]
        if len(segments) < 4 or segments[0].upper() != "CHARTS":
            continue
        icao = segments[1].upper()
        if len(icao) != 4 or not icao.isalpha():
            continue
        if not FILENAME_RE.match(filename):
            continue
        # Drop the document folder and the storage file name, keep the
        # CHARTS/<ICAO>/<Subcategory> directory, then append the public name.
        href = "/files/" + "/".join(segments[:-2]) + "/" + filename
        index.setdefault(icao, []).append(href)
    return {icao: list(dict.fromkeys(hrefs)) for icao, hrefs in index.items()}


class NzAipProvider(ChartProvider):
    name = "nz_aip"
    label = "AIP Nova Zelândia (CAA)"
    # Section numbers (not runways) identify charts, so do not guess a runway.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = self.config.get("index_url") or HOME_URL
        # Old configurations still carry category_url; keep the attribute for
        # compatibility but always parse the current home page first.
        self.category_url = self.config.get("category_url") or LEGACY_CATEGORY_URL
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
        headers.update(GATE_HEADERS)
        try:
            response = await client.get(
                self.index_url, headers=headers, timeout=60
            )
        except httpx.HTTPError:
            return self._index
        if response.status_code != 200:
            return self._index
        index = parse_documents(response.text)
        if not index:
            # Old Silverstripe category HTML / unit-test fixture.
            index = parse_category(response.text)
        if index:
            self._index = index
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
            url = urljoin(self.index_url, href)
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
