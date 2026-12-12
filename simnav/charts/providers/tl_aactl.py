"""Timor-Leste AIP charts (Civil Aviation Authority of Timor-Leste / AACTL).

AACTL publishes its AIP openly at ``https://aactl.gov.tl/aip/aip-list`` without
login. The page is a Next.js app backed by
``/api/documents?status=ALL&limit=200``; the current Aerodrome part is a single
official PDF (``TL AIP Part 3 AERODROME Edition 14``, effective 26 NOV 2026).

The PDF bundles the AD 2 text and all aerodrome charts without a per-chart
index. The provider reads its text once, maps each airport section to the
``WPxx`` ident and exposes the individual chart pages (AD 2.24) with their
titles, so the proxy extracts the requested page on demand. SimNav stores no
copies and serves the official PDF live.
"""

import asyncio
import io
import re
import time
from typing import Dict, List, Optional, Tuple

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .vn_vatm import runway_of

DEFAULT_URL = "https://aactl.gov.tl/aip/aip-list"
API_URL = "https://aactl.gov.tl/api/documents?status=ALL&limit=200"
BASE_URL = "https://aactl.gov.tl"
ICAO_RE = re.compile(r"\b(WP[A-Z]{2})\b")
SECTION_RE = re.compile(r"\b(WP[A-Z]{2})\s*[-–]\s*[A-Z]")
CHART_RE = re.compile(r"(\d+\.\d+)\s+(.+?\bChart)\b", re.IGNORECASE)
# Table-of-contents lines: "5.12 Dili Type A Chart ....... 3-60".
TOC_SECTION_RE = re.compile(
    r"^(\d{1,2})\s+(WP[A-Z]{2})\s*[-–]\s*(.+?)[\s.…]*3-\d+\s*$", re.IGNORECASE
)
TOC_CHART_RE = re.compile(
    r"^(\d{1,2}\.\d{1,2})\s+(.+?)[\s.…]*3-(\d+)\s*$", re.IGNORECASE
)


def classify_tl(title: str) -> str:
    low = (title or "").lower()
    if "type a" in low:
        return "AOC"
    if "aerodrome chart" in low:
        return "ADC"
    if "parking" in low or "docking" in low or "apron" in low:
        return "APDC"
    if "obstacle" in low:
        return "AOC"
    if "sid" in low or "departure" in low:
        return "SID"
    if "star" in low or "arrival" in low:
        return "STAR"
    if "visual" in low:
        return "VAC"
    if "approach" in low or "iac" in low:
        return "IAC"
    if any(word in low for word in ("vor", "rnav", "rnp", "ils", "ndb", "gnss")):
        return "IAC"
    return "OTHER"


class TlAactlProvider(ChartProvider):
    name = "tl_aactl"
    label = "AIP Timor-Leste (AACTL)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.api_url = str(self.config.get("api_url") or API_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.bundle_seconds = float(self.config.get("bundle_seconds", 21600))
        self._doc: Optional[Tuple[str, str]] = None
        self._doc_at = 0.0
        self._index: Optional[Tuple[str, Dict[str, List[dict]]]] = None
        self._index_at = 0.0

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("WP")

    async def _get(self, client: httpx.AsyncClient, url: str, timeout: float = 60.0):
        try:
            return await client.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
        except httpx.HTTPError:
            return None

    async def _document(self, client: httpx.AsyncClient) -> Optional[Tuple[str, str]]:
        now = time.monotonic()
        if self._doc and (now - self._doc_at) < self.cache_seconds:
            return self._doc
        r = await self._get(client, self.api_url)
        if r is None or r.status_code != 200:
            return self._doc
        try:
            data = r.json().get("data") or []
        except ValueError:
            return self._doc
        candidates = [
            item
            for item in data
            if isinstance(item, dict)
            and str(item.get("category") or "").upper() == "MANUAL"
            and str(item.get("status") or "").upper() == "PUBLISHED"
            and "PART 3" in str(item.get("referenceNo") or "").upper()
            and str(item.get("fileType") or "").lower() == "application/pdf"
            and item.get("filePath")
        ]
        if not candidates:
            return self._doc
        candidates.sort(
            key=lambda item: (item.get("effectiveDate") or "", item.get("createdAt") or ""),
            reverse=True,
        )
        item = candidates[0]
        path = str(item["filePath"])
        url = path if path.startswith("http") else BASE_URL + path
        title = str(item.get("title") or "TL AIP Part 3")
        self._doc = (url, title)
        self._doc_at = now
        return self._doc

    @staticmethod
    def toc_index(texts: List[str]) -> Dict[str, List[dict]]:
        """Map ICAO to charts from the AD table of contents.

        The bundle's table of contents lists each chart as
        ``<number> <title> .... <page>`` under a ``<n> WPxx - NAME`` header,
        including plates whose own page lacks a reliable title line.
        """
        found: Dict[str, List[dict]] = {}
        current = ""
        for raw in texts:
            for line in (raw or "").splitlines():
                text = re.sub(r"\s+", " ", line).strip()
                if not text:
                    continue
                section = TOC_SECTION_RE.match(text)
                if section:
                    current = section.group(2).upper()
                    continue
                chart = TOC_CHART_RE.match(text)
                if not chart or not current:
                    continue
                title = re.sub(r"\s+", " ", chart.group(2)).strip()
                if "chart" not in title.lower():
                    continue
                item = {
                    "page": int(chart.group(3)),
                    "name": f"{chart.group(1)} {title}",
                    "type": classify_tl(title),
                    "runway": runway_of(title),
                }
                found.setdefault(current, []).append(item)
        return found

    @staticmethod
    def chart_index(texts: List[str]) -> Dict[str, List[dict]]:
        """Map ICAO to chart pages found in the AD part of the bundle."""
        found: Dict[str, List[dict]] = {}
        current = ""
        started = False
        for page, raw in enumerate(texts, 1):
            text = re.sub(r"\s+", " ", raw or "").strip()
            if not started:
                if "AD 2.1 AERODROME LOCATION INDICATOR" in text.upper():
                    started = True
                else:
                    continue
            match = SECTION_RE.search(text)
            if match and "ICAO CODE" in text.upper():
                current = match.group(1).upper()
            chart = CHART_RE.search(text)
            if not current or not chart:
                continue
            title = re.sub(r"\s+", " ", chart.group(2)).strip()
            item = {
                "page": page,
                "name": f"{chart.group(1)} {title}",
                "type": classify_tl(title),
                "runway": runway_of(title),
            }
            found.setdefault(current, []).append(item)
        return found

    @classmethod
    def index_texts(cls, texts: List[str]) -> Dict[str, List[dict]]:
        """Prefer the table of contents; fall back to per-page scanning."""
        return cls.toc_index(texts) or cls.chart_index(texts)

    async def _chart_index(
        self, client: httpx.AsyncClient
    ) -> Optional[Tuple[str, Dict[str, List[dict]]]]:
        now = time.monotonic()
        if self._index and (now - self._index_at) < self.bundle_seconds:
            return self._index
        doc = await self._document(client)
        if not doc:
            return self._index
        url, title = doc
        r = await self._get(client, url, timeout=300)
        if r is None or r.status_code != 200 or not r.content.startswith(b"%PDF"):
            return self._index
        try:
            from pypdf import PdfReader
        except ImportError:
            return self._index

        def extract_texts() -> list[str]:
            reader = PdfReader(io.BytesIO(r.content))
            return [(page.extract_text() or "") for page in reader.pages]

        try:
            texts = await asyncio.to_thread(extract_texts)
        except Exception:
            return self._index
        index = self.index_texts(texts)
        if index:
            self._index = (url, index)
            self._index_at = now
        return self._index

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._chart_index(client)
        if not index:
            return []
        url, by_icao = index
        charts: List[Chart] = []
        for item in by_icao.get(icao, []):
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{item['page']}",
                    name=item["name"],
                    type=item["type"],
                    url=url,
                    source=self.name,
                    page=int(item["page"]),
                    runway=item["runway"],
                )
            )
        return charts
