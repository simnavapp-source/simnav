"""Vanuatu AIP chart provider (Airports Vanuatu Limited) — public PDF.

Airports Vanuatu Limited publishes a free, official copy of the Vanuatu AIP as
a single bookmarked PDF on its airport site (``vli.vu``). The copy verified for
this connector is the 17 June 2021 edition, 570 pages, with the AD 2 chart
section starting at page 504. The PDF outline groups the charts by aerodrome
and page::

    CHARTS
      NVVV — PORT VILA
        43.1 — VOR/LOC/DME RWY 11 CAT A,B,C
        51.1 — Aerodrome (1)
        ...

The connector reads that outline, exposes one SimNav chart per outlined page
and serves the page live from the single official PDF through the local proxy
(no copies stored). Because the available edition is old and monolithic, the
catalog classifies it as ``partial``.
"""

import io
import re
import time
from typing import Dict, List, Optional, Tuple

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_PDF_URL = (
    "https://vli.vu/wp-content/uploads/2022/11/"
    "c48a7-aip_vanuatu_bkmk_17jun21.pdf"
)

HEADER_RE = re.compile(r"^(?P<icao>[A-Z]{4})\s*[—–-]\s*(?P<name>.+)$")
ENTRY_RE = re.compile(r"^(?P<section>\d{2}\.\d+)\s*[—–-]\s*(?P<title>.+)$")

SECTION_TYPES = {
    "31": ("OTHER", "Arrival/Departure"),
    "33": ("STAR", "RNAV STAR"),
    "35": ("OTHER", "VFR Arrival"),
    "41": ("IAC", "Instrument Approach"),
    "43": ("IAC", "VOR/NDB Approach"),
    "44": ("IAC", "NDB Approach"),
    "45": ("IAC", "RNAV Approach"),
    "46": ("OTHER", "Visual Guidance"),
    "51": ("ADC", "Aerodrome Chart"),
    "52": ("OTHER", "Operational Data"),
    "53": ("AGMC", "Ground Movement"),
    "61": ("OTHER", "Standard Route Clearances"),
    "62": ("SID", "Standard Instrument Departure"),
    "64": ("OTHER", "VFR Departure"),
}


def classify_section(section: str) -> str:
    """Return the SimNav chart type for a Vanuatu AD 2 section number."""
    return SECTION_TYPES.get(str(section).split(".", 1)[0], ("OTHER", "AD 2"))[0]


def _flatten_outline(outline, reader) -> List[Tuple[str, int]]:
    flat: List[Tuple[str, int]] = []
    for item in outline or []:
        if isinstance(item, list):
            flat.extend(_flatten_outline(item, reader))
            continue
        try:
            page = reader.get_destination_page_number(item)
        except Exception:
            page = -1
        flat.append((getattr(item, "title", "") or "", page))
    return flat


def parse_chart_outline(flat: List[Tuple[str, int]]) -> List[dict]:
    """Turn flattened outline ``(title, page_index)`` pairs into chart records.

    Pages are returned 1-indexed (the proxy extracts pages 1..N). Only the
    ``CHARTS`` section is read; GEN/ENR and the textual AD 2 pages are ignored.
    """
    start = None
    for index, (title, _page) in enumerate(flat):
        if " ".join(title.split()).upper() == "CHARTS":
            start = index
            break
    if start is None:
        return []
    records: List[dict] = []
    seen = set()
    current = None
    airport = ""
    for title, page in flat[start + 1 :]:
        text = " ".join(title.split())
        if "ENROUTE CHARTS" in text.upper():
            break
        header = HEADER_RE.match(text)
        if header and header.group("icao") != "AD":
            current = header.group("icao").upper()
            airport = header.group("name").strip()
            continue
        entry = ENTRY_RE.match(text)
        if not current or not entry or page < 0:
            continue
        section = entry.group("section")
        key = (current, section, page)
        if key in seen:
            continue
        seen.add(key)
        records.append(
            {
                "icao": current,
                "airport": airport,
                "section": section,
                "title": entry.group("title").strip(),
                "page": page + 1,
            }
        )
    return records


def parse_pdf_outline(data: bytes) -> List[dict]:
    """Read the official PDF outline without storing the document."""
    import pypdf

    reader = pypdf.PdfReader(io.BytesIO(data))
    return parse_chart_outline(_flatten_outline(reader.outline, reader))


def build_charts(
    records: List[dict], icao: str, pdf_url: str, source: str
) -> List[Chart]:
    icao = (icao or "").upper()
    charts: List[Chart] = []
    for record in records:
        if record.get("icao") != icao:
            continue
        section = record["section"]
        charts.append(
            Chart(
                id=f"{icao}-{section}-{record['page']}",
                name=f"{record['title']} ({icao} AD 2 - {section})",
                type=classify_section(section),
                url=pdf_url,
                source=source,
                page=record["page"],
            )
        )
    return charts


class VuAipProvider(ChartProvider):
    name = "vu_aip"
    label = "AIP Vanuatu (Airports Vanuatu)"

    def __init__(self, config=None):
        super().__init__(config)
        self.pdf_url = str(self.config.get("pdf_url") or DEFAULT_PDF_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.prefixes = [p.upper() for p in self.config.get("restrict_to", ["NV"])]
        self._records: Optional[List[dict]] = None
        self._fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(prefix) for prefix in self.prefixes)

    async def _records_cached(self, client: httpx.AsyncClient) -> List[dict]:
        now = time.monotonic()
        if self._records is not None and (now - self._fetched) < self.cache_seconds:
            return self._records
        try:
            response = await client.get(
                self.pdf_url,
                headers=DEFAULT_HEADERS,
                timeout=300,
                follow_redirects=True,
            )
        except httpx.HTTPError:
            return self._records or []
        if response.status_code != 200 or not response.content.startswith(b"%PDF"):
            return self._records or []
        import asyncio

        try:
            records = await asyncio.to_thread(parse_pdf_outline, response.content)
        except Exception:
            return self._records or []
        if records:
            self._records = records
            self._fetched = now
        return self._records or []

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        records = await self._records_cached(client)
        return build_charts(records, icao, self.pdf_url, self.name)
