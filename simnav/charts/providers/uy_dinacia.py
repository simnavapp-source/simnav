"""DINACIA Uruguay AIP AD 2 chart provider.

Uruguay publishes one public AD 2 PDF per aerodrome in its AIS index::

    https://www.dinacia.gub.uy/ais/aip-uruguay
    https://www.dinacia.gub.uy/ais/aip-uruguay?field_indice_aip_target_id=777

There are no public per-chart PDF URLs: the AD 2.24 page ("CHARTS RELATED TO
AN AERODROME") lists the chart names and their ``AD 2.<n>-<page>`` numbers, and
the chart sheets follow in the same document (for SUMU, ``AD 2.9-29`` is PDF
page 29).  This provider caches the official AD 2 PDF locally, parses that
index, and exposes one entry per chart.  Pages are served by the local
``/api/charts/uy_dinacia`` endpoint, which extracts the exact sheet(s) with
``pypdf``; no proxy allow-list entry or credentials are needed.

The AIP page carries a copyright warning against reproduction without express
authorization, so the catalog marks the source as ``partial`` and records the
restriction.  Charts are cached only for local offline viewing.
"""

import asyncio
import html
import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import Chart, ChartProvider, extract_runway

SOURCE = "uy_dinacia"
DEFAULT_INDEX_URL = "https://www.dinacia.gub.uy/ais/aip-uruguay"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "static" / "charts" / SOURCE
DEFAULT_PREFIXES = ["SU"]

OPTION_RE = re.compile(
    r"<option[^>]*value=\"(\d+)\"[^>]*>(.*?)</option>", re.DOTALL | re.IGNORECASE
)
ICAO_RE = re.compile(r"\b(SU[A-Z]{2})\b")
PDF_HREF_RE = re.compile(r"href=\"([^\"]+\.pdf[^\"]*)\"", re.IGNORECASE)
INDEX_MARK_RE = re.compile(
    r"CHARTS\s+RELATED\s+TO\s+AN\s+AERODROME|CARTAS\s+RELATIVAS", re.IGNORECASE
)
CHART_LINE_RE = re.compile(
    r"^(.*?)\.{3,}\s*AD\s*2\.\s*\d+\s*[.\-]\s*(\d+(?:\.\d+)?)\s*$",
    re.IGNORECASE,
)
TAG_RE = re.compile(r"<[^>]+>")


def _clean(value: str) -> str:
    text = html.unescape(TAG_RE.sub(" ", value or ""))
    # pypdf maps the AIP's Wingdings bullets into the Unicode private area.
    text = re.sub(r"[\uf000-\uf8ff\ufffd]+", " ", text)
    return " ".join(text.replace("\xa0", " ").split())


def _fold(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    return " ".join(plain.upper().split())


def parse_aip_options(page: str) -> Dict[str, str]:
    """Map each Uruguayan ICAO ident to its AIS index taxonomy term id.

    The index offers Spanish and English variants for the same aerodrome.  The
    English term has the higher numeric id, so it wins and the chart index text
    is parsed with English keywords (a Spanish fallback also exists).
    """
    terms: Dict[str, int] = {}
    for match in OPTION_RE.finditer(page or ""):
        label = _clean(match.group(2)).upper()
        icao = ICAO_RE.search(label)
        if not icao:
            continue
        try:
            value = int(match.group(1))
        except ValueError:
            continue
        code = icao.group(1)
        if value > terms.get(code, -1):
            terms[code] = value
    return {code: str(value) for code, value in terms.items()}


def chart_url_from_index(page: str, base: str = DEFAULT_INDEX_URL) -> str:
    """First AD 2 PDF linked by a filtered AIP index page."""
    for match in PDF_HREF_RE.finditer(page or ""):
        href = html.unescape(match.group(1)).strip()
        if "ad2" in href.lower():
            return urljoin(base, href)
    return ""


def classify_uy(description: str) -> str:
    """Map an English/Spanish AD 2.24 description to a SimNav chart type."""
    text = _fold(description)
    if "AERODROME/HELIPORT CHART" in text or "PLANO DE AERODROMO" in text:
        return "ADC"
    if "GROUND MOVEMENT" in text or "MOVIMIENTOS EN TIERRA" in text:
        return "AGMC"
    if "PARKING/DOCKING" in text or "ESTACIONAMIENTO" in text or "ATRAQUE" in text:
        return "PDC"
    if "OBSTACLE CHART" in text or "OBSTACULOS" in text:
        return "AOC"
    if "VISUAL APPROACH" in text or "APROXIMACION VISUAL" in text:
        return "VAC"
    if "PRECISION APPROACH TERRAIN" in text or "TOPOGRAFICA" in text:
        return "OTHER"
    if "INSTRUMENT APPROACH" in text or "APROXIMACION POR INSTRUMENTOS" in text:
        return "IAC"
    if "STANDARD INSTRUMENT DEPARTURE" in text or "SALIDA NORMALIZADA" in text:
        return "SID"
    if "STANDARD INSTRUMENT ARRIVAL" in text or "LLEGADA NORMALIZADA" in text:
        return "STAR"
    return "OTHER"


def parse_chart_index(text: str) -> List[dict]:
    """Parse the AD 2.24 chart index and map each entry to its PDF page."""
    best: List[dict] = []
    for raw_line in (text or "").splitlines():
        line = _clean(raw_line)
        match = CHART_LINE_RE.match(line)
        if not match:
            continue
        description = match.group(1).strip(" \t-–—•?\ufffd")
        try:
            page = int(match.group(2).split(".", 1)[0])
        except ValueError:
            continue
        if page < 1 or page > 2000:
            continue
        best.append(
            {
                "id": f"ad2-{match.group(2)}",
                "name": f"{description} (pág. {page})",
                "type": classify_uy(description),
                "runway": extract_runway(description),
                "page": page,
            }
        )
    return best


def parse_pdf(path: Path) -> dict:
    """Read a cached AD 2 PDF and return indexed charts with page ranges."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    texts = [page.extract_text() or "" for page in reader.pages]
    entries: List[dict] = []
    for text in texts:
        if not INDEX_MARK_RE.search(text):
            continue
        found = parse_chart_index(text)
        if len(found) > len(entries):
            entries = found
    if not entries:
        return {"pages": len(texts), "charts": []}
    entries.sort(key=lambda item: item["page"])
    charts: List[dict] = []
    for position, entry in enumerate(entries):
        start = entry["page"]
        if position + 1 < len(entries):
            end = max(start, entries[position + 1]["page"] - 1)
        else:
            end = start + 1
        end = min(len(texts), end)
        if end < start:
            end = start
        charts.append({**entry, "page": start, "end": end})
    return {"pages": len(texts), "charts": charts}


class UyDinaciaProvider(ChartProvider):
    name = SOURCE
    label = "AIP Uruguai (DINACIA/AIS)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url", DEFAULT_INDEX_URL)).rstrip("/")
        self.restrict_to = [
            str(prefix).upper() for prefix in self.config.get("restrict_to", DEFAULT_PREFIXES)
        ]
        raw_cache = self.config.get("cache_dir")
        self.cache_dir = Path(raw_cache) if raw_cache else DEFAULT_CACHE_DIR
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.refresh_days = float(self.config.get("refresh_days", 7))
        self._index_page = ""
        self._index_fetched = 0.0
        self._pdf_urls: Dict[str, str] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").strip().upper()
        return not self.restrict_to or any(
            icao.startswith(prefix) for prefix in self.restrict_to
        )

    def pdf_path(self, icao: str, filename: str = "") -> Optional[Path]:
        icao = (icao or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{4}", icao):
            return None
        path = self.cache_dir / icao / f"{icao}.pdf"
        return path if path.is_file() and path.stat().st_size > 0 else None

    async def _index_cached(self, client: httpx.AsyncClient) -> str:
        now = time.monotonic()
        if self._index_page and now - self._index_fetched < self.cache_seconds:
            return self._index_page
        try:
            response = await client.get(self.index_url, timeout=60)
        except httpx.HTTPError:
            return self._index_page
        if response.status_code != 200:
            return self._index_page
        self._index_page = response.text or ""
        self._index_fetched = now
        return self._index_page

    async def _pdf_url(self, client: httpx.AsyncClient, icao: str) -> str:
        cached = self._pdf_urls.get(icao)
        if cached:
            return cached
        page = await self._index_cached(client)
        term = parse_aip_options(page).get(icao)
        if not term:
            return ""
        url = f"{self.index_url}?field_indice_aip_target_id={term}"
        try:
            response = await client.get(url, timeout=60)
        except httpx.HTTPError:
            return ""
        if response.status_code != 200:
            return ""
        found = chart_url_from_index(response.text, self.index_url)
        self._pdf_urls[icao] = found
        return found

    async def _ensure_pdf(
        self, client: httpx.AsyncClient, icao: str, url: str
    ) -> Optional[Path]:
        target = self.cache_dir / icao / f"{icao}.pdf"
        fresh = target.is_file() and target.stat().st_size > 0
        if fresh and (time.time() - target.stat().st_mtime) < self.refresh_days * 86400:
            return target
        try:
            response = await client.get(url, timeout=180)
        except httpx.HTTPError:
            return target if fresh else None
        if response.status_code != 200 or not response.content.startswith(b"%PDF"):
            return target if fresh else None
        await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
        temp = target.with_suffix(".pdf.part")
        await asyncio.to_thread(temp.write_bytes, response.content)
        temp.replace(target)
        return target

    def _charts_for(self, icao: str, path: Path) -> List[Chart]:
        stamp = f"{path.stat().st_size}:{int(path.stat().st_mtime)}"
        index_path = self.cache_dir / icao / "index.json"
        try:
            cached = json.loads(index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = {}
        if cached.get("stamp") == stamp and cached.get("charts"):
            charts = cached["charts"]
        else:
            parsed = parse_pdf(path)
            charts = parsed.get("charts", [])
            index_path.write_text(
                json.dumps({"stamp": stamp, "charts": charts}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        result: List[Chart] = []
        for entry in charts:
            start = int(entry.get("page", 1))
            end = int(entry.get("end", start))
            url = (
                f"/api/charts/{SOURCE}?icao={icao}"
                f"&page={start}&end={max(start, end)}"
            )
            result.append(
                Chart(
                    id=f"{SOURCE}-{icao}-{entry['id']}-p{start}",
                    name=_clean(entry["name"]),
                    type=entry.get("type") or "OTHER",
                    url=url,
                    source=SOURCE,
                    runway=entry.get("runway") or "",
                )
            )
        return result

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if not self.supports(icao):
            return []
        url = await self._pdf_url(client, icao)
        if not url:
            return []
        path = await self._ensure_pdf(client, icao, url)
        if path is None:
            return []
        return await asyncio.to_thread(self._charts_for, icao, path)


parse = parse_ad_page = parse_chart_index
