"""Afghanistan AIP charts (Afghanistan Civil Aviation Authority / ACAA).

Afghanistan publishes its AIP openly at ``https://www.afgais.com/`` without
login. The home page links the current official PDFs; the Aerodrome part
(``AERODROME EDITION 102``, effective 06 AUG 2026) bundles the AD 2 text and
the charts (AD 2.24) for every aerodrome, and Kabul also has a separate
FAA-style plate bundle (``OAKB charts.pdf``).

The provider reads the official bundle once, maps each aerodrome to its
``AD 2.24`` chart pages and exposes those pages individually. Kabul's separate
bundle is indexed page by page as well. Because the charts live inside a
combined AD document without one file per plate, the source is exposed as a
best-effort (partial) set; the proxy extracts the requested page on demand and
SimNav stores no copies.
"""

import asyncio
import io
import re
import time
from typing import Dict, List, Optional, Tuple

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway

DEFAULT_URL = "https://www.afgais.com/"
SECTION_RE = re.compile(
    r"\b(OA[A-Z]{2})\s+AD\s*2\.1\s*[–-]\s*1\s+\d{1,2}\s+[A-Z]{3}\s*\d{2}",
    re.IGNORECASE,
)
APRON_RE = re.compile(r"apron\s*(\d+)", re.IGNORECASE)
OAKB_APPROACH_RE = re.compile(
    r"\b(ILS|VOR/DME|VOR|NDB|RNAV\s*\(GPS\)|RNAV|RNP)\s+(?:[A-Z]\s+)?RWY\s*(\d{2}[LRC]?)",
    re.IGNORECASE,
)
OAKB_DEPARTURE_RE = re.compile(r"\b([A-Z]{4,6}\s+[A-Z]{3,6})\s+DEPARTURE\b")


def classify_af(title: str) -> str:
    """Chart type for an Afghanistan AIP title."""
    low = (title or "").lower()
    if "parking" in low or "docking" in low:
        return "APDC"
    if "type a" in low or "obstacle" in low:
        return "AOC"
    if "airfield diagram" in low or "aerodrome chart" in low:
        return "ADC"
    if "departure" in low or "sid" in low:
        return "SID"
    if "arrival" in low or "star" in low:
        return "STAR"
    if "approach" in low or "ils" in low or "vor" in low or "rnav" in low:
        return "IAC"
    return "OTHER"


def section_title(text: str) -> str:
    """Readable label for an AD 2.24 chart page, or ``""`` when it is text."""
    low = (text or "").lower()
    if "not available" in low or "not produced" in low:
        return ""
    if "parking/docking" in low or "parking chart" in low or "docking chart" in low:
        apron = APRON_RE.search(text)
        return "ACFT Parking/Docking Chart" + (f" - Apron {apron.group(1)}" if apron else "")
    if "airfield diagram" in low:
        return "Airfield Diagram"
    if "aerodrome chart" in low:
        return "Aerodrome Chart"
    if "helicopter vfr" in low and ("corridor" in low or "arrival" in low or "departure" in low):
        return "Helicopter VFR Corridors"
    if "type a chart" in low:
        return "Type A Chart"
    return ""


def oakb_plate_title(text: str, page: int) -> Tuple[str, str]:
    """Name and type for one page of the separate ``OAKB charts.pdf`` bundle."""
    flat = re.sub(r"\s+", " ", text or "").strip()
    if "take-off minimum" in flat.lower():
        return "IFR Take-off Minimums and Departure Procedures", "OTHER"
    departure = OAKB_DEPARTURE_RE.search(flat)
    if departure:
        return f"{departure.group(1)} Departure", "SID"
    approach = OAKB_APPROACH_RE.search(flat)
    if approach:
        kind = re.sub(r"\s+", " ", approach.group(1)).upper()
        return f"{kind} RWY {approach.group(2)}", "IAC"
    return f"OAKB chart p.{page}", "OTHER"


class AfAcaaProvider(ChartProvider):
    name = "af_acaa"
    label = "AIP Afeganistão (ACAA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._menu: Optional[Tuple[str, str]] = None
        self._menu_at = 0.0
        self._index: Optional[dict] = None
        self._index_at = 0.0

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("OA")

    @staticmethod
    def pdf_links(html: str) -> List[Tuple[str, str]]:
        """Return ``(title, url)`` for the official PDF links on the home page."""
        found: List[Tuple[str, str]] = []
        for match in re.finditer(
            r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', html or "", re.IGNORECASE | re.DOTALL
        ):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(2))).strip()
            found.append((title, match.group(1)))
        return found

    @staticmethod
    def pick_documents(links: List[Tuple[str, str]]) -> Tuple[Optional[str], Optional[str]]:
        aerodrome = None
        oakb = None
        for title, url in links:
            upper = title.upper()
            if "AERODROME" in upper and "EDITION" in upper and aerodrome is None:
                aerodrome = url
            elif "OAKB" in upper and "CHART" in upper and oakb is None:
                oakb = url
        return aerodrome, oakb

    async def _get(self, client: httpx.AsyncClient, url: str, timeout: float = 120.0):
        try:
            return await client.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
        except httpx.HTTPError:
            return None

    async def _documents(self, client: httpx.AsyncClient) -> Tuple[Optional[str], Optional[str]]:
        now = time.monotonic()
        if self._menu and (now - self._menu_at) < self.cache_seconds:
            return self._menu
        r = await self._get(client, self.index_url)
        if r is None or r.status_code != 200:
            return self._menu or (None, None)
        documents = self.pick_documents(self.pdf_links(r.text))
        if documents[0] or documents[1]:
            self._menu = documents
            self._menu_at = now
        return self._menu or documents

    @staticmethod
    def bundle_index(texts: List[str]) -> Dict[str, List[dict]]:
        """Map each aerodrome to its individual AD 2.24 chart pages."""
        pages: Dict[str, List[dict]] = {}
        current = ""
        in_charts = False
        for position, text in enumerate(texts, 1):
            upper = text.upper()
            match = SECTION_RE.search(text)
            if match:
                current = match.group(1).upper()
                pages.setdefault(current, [])
                in_charts = False
            if not current:
                continue
            if "AD 2.24" in upper and "CHARTS RELATED" in upper:
                # The AD 2.24 page itself is a checklist of ICAO charts
                # (mostly "Not produced"); the plates follow it.
                in_charts = True
                continue
            if not in_charts:
                continue
            title = section_title(text)
            if title:
                pages[current].append(
                    {
                        "page": position,
                        "name": title,
                        "type": classify_af(title),
                        "runway": extract_runway(title),
                    }
                )
        return {icao: items for icao, items in pages.items() if items}

    @staticmethod
    def oakb_index(texts: List[str]) -> List[dict]:
        plates: List[dict] = []
        for position, text in enumerate(texts, 1):
            name, chart_type = oakb_plate_title(text, position)
            plates.append(
                {
                    "page": position,
                    "name": name,
                    "type": chart_type,
                    "runway": extract_runway(name),
                }
            )
        return plates

    async def _build_index(self, client: httpx.AsyncClient) -> Optional[dict]:
        aerodrome_url, oakb_url = await self._documents(client)
        if not aerodrome_url:
            return self._index
        r = await self._get(client, aerodrome_url, timeout=300)
        if r is None or r.status_code != 200 or not r.content.startswith(b"%PDF"):
            return self._index
        try:
            from pypdf import PdfReader
        except ImportError:
            return self._index

        def extract_texts() -> list[str]:
            reader = PdfReader(io.BytesIO(r.content))
            return [
                re.sub(r"\s+", " ", (page.extract_text() or "")).strip()
                for page in reader.pages
            ]

        try:
            # Leitura de PDF é CPU pura: fora do event loop para não prender o
            # servidor (mapa, tiles e telemetria) enquanto o bundle é indexado.
            texts = await asyncio.to_thread(extract_texts)
        except Exception:
            return self._index
        index: dict = {
            "url": aerodrome_url,
            "by_icao": self.bundle_index(texts),
            "oakb_url": None,
            "oakb": [],
        }
        if oakb_url:
            kabul = await self._get(client, oakb_url, timeout=180)
            if (
                kabul is not None
                and kabul.status_code == 200
                and kabul.content.startswith(b"%PDF")
            ):
                def extract_kabul_texts() -> list[str]:
                    reader = PdfReader(io.BytesIO(kabul.content))
                    return [(page.extract_text() or "") for page in reader.pages]

                try:
                    kabul_texts = await asyncio.to_thread(extract_kabul_texts)
                except Exception:
                    kabul_texts = []
                if kabul_texts:
                    index["oakb_url"] = oakb_url
                    index["oakb"] = self.oakb_index(kabul_texts)
        return index

    async def _chart_index(self, client: httpx.AsyncClient) -> Optional[dict]:
        now = time.monotonic()
        if self._index and (now - self._index_at) < self.cache_seconds:
            return self._index
        index = await self._build_index(client)
        if index:
            self._index = index
            self._index_at = now
        return self._index

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._chart_index(client)
        if not index:
            return []
        charts: List[Chart] = []
        bundle_url = index["url"]
        for item in index["by_icao"].get(icao, []):
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{item['page']}",
                    name=item["name"],
                    type=item["type"],
                    url=bundle_url,
                    source=self.name,
                    page=int(item["page"]),
                    runway=item["runway"],
                )
            )
        if icao == "OAKB" and index["oakb_url"]:
            for item in index["oakb"]:
                charts.append(
                    Chart(
                        id=f"{self.name}-{icao}-plates-{item['page']}",
                        name=item["name"],
                        type=item["type"],
                        url=index["oakb_url"],
                        source=self.name,
                        page=int(item["page"]),
                        runway=item["runway"],
                    )
                )
        return charts
