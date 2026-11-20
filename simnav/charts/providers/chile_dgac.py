"""DGAC Chile (IFIS) AIP chart provider.

The Chilean AIP Vol. II (MAP) is published publicly by the ``IFIS`` portal
(``aipchile.dgac.gob.cl``). The aeronautical charts are served as individual
PDFs under the static folder ``/dasa/aip_chile_con_contenido/aipmap/<ICAO>/``
and the "Procedures" table of contents lists every published chart with its
file name, e.g.::

    <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/SCEL%20STAR1.pdf">
        STAR 1</a>

The table of contents spans several pages (airports, ENR charts, VAC bundle)::

    /aip/vol2/seccion/proc            (airports, part A)
    /aip/vol2/seccion/proc/pagina/01  (airports, part B)
    /aip/vol2/seccion/proc/pagina/02  (ENR "Cartas Aeronauticas")
    /aip/vol2/seccion/proc/pagina/03  (VFR visual approach bundle)

Only the two airport pages are fetched by default: the ENR page is not an
aerodrome index and the "VAC PDF" bundle of ``pagina/03`` is not served on the
public host (its PDF URLs return 404). The parser still understands the bundle
layout, so enabling ``pagina/03`` in ``index_pages`` is enough if it becomes
available. Charts are keyed by the ``aipmap`` sub-folder (its name is the ICAO
code, or — for the VAC bundle — the file name carries it).

The published labels are just sequence numbers ("STAR 1", "IAC 10") so they do
not encode a runway; ``derive_runway`` is disabled to avoid mistaking the chart
number for a runway.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

BASE = "https://aipchile.dgac.gob.cl"
DEFAULT_INDEX_PAGES = [
    f"{BASE}/aip/vol2/seccion/proc",
    f"{BASE}/aip/vol2/seccion/proc/pagina/01",
]

ANCHOR_RE = re.compile(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
ICAO_RE = re.compile(r"^S[CH][A-Z]{2}$")
ICAO_TOKEN_RE = re.compile(r"\b(S[CH][A-Z]{2})\b")
# Chart type token inside a file name or label. The look-around keeps "MRVAC"
# (a radar/area chart) from matching "VAC" while still matching "IAC10".
TYPE_TOKEN_RE = re.compile(r"(?<![A-Z])(STAR|SID|IAC|APDC|ADC|PDC|VAC)(?![A-Z])")


def clean(text: str) -> str:
    text = TAG_RE.sub("", text or "")
    text = html.unescape(text)
    return " ".join(text.split())


def _absolute(href: str) -> str:
    href = html.unescape(href or "").strip()
    # Some anchors carry unencoded spaces in the file name; the server 404s on
    # them, so percent-encode before requesting.
    href = href.replace(" ", "%20")
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("http://"):
        return "https://" + href[len("http://"):]
    if href.startswith("https://"):
        return href
    if href.startswith("/"):
        return BASE + href
    return urljoin(BASE + "/", href)


def classify_chart(label: str, filename: str) -> Optional[str]:
    """Return the SimNav chart type for a chart label/file name, or None."""
    blob = f"{label} {filename}".upper()
    if "INFO RWY" in blob:
        return "ADC"
    for text in (filename, label):
        match = TYPE_TOKEN_RE.search(text.upper())
        if match:
            return match.group(1)
    return None


def chart_name(icao: str, filename: str, label: str) -> str:
    """Human chart title built from the file name, falling back to the label."""
    base = filename.rsplit(".", 1)[0].replace("_", " ")
    if icao and base.upper().startswith(icao):
        base = base[len(icao):]
    base = " ".join(base.replace("-", " ").split())
    return base or label


def parse_index(pages: List[str]) -> Dict[str, List[dict]]:
    """Merge one or more IFIS procedure pages into ``{ICAO: [chart, ...]}``."""
    entries: Dict[str, List[dict]] = {}
    seen = set()
    for page in pages:
        for href, inner in ANCHOR_RE.findall(page):
            if "/aipmap/" not in href or not href.lower().split("?", 1)[0].endswith(".pdf"):
                continue
            rel = href.split("/aipmap/", 1)[1].split("?", 1)[0]
            parts = [unquote(part) for part in rel.split("/") if part]
            if len(parts) < 2:
                continue
            folder, filename = parts[0], parts[-1]
            label = clean(inner)
            if filename.lower().startswith("left blank"):
                continue
            icao = folder.upper() if ICAO_RE.match(folder.upper()) else ""
            if not icao:
                token = ICAO_TOKEN_RE.search(filename.upper())
                if token:
                    icao = token.group(1)
            if not icao:
                continue
            chart_type = classify_chart(label, filename)
            if not chart_type:
                continue
            url = _absolute(href)
            if url in seen:
                continue
            seen.add(url)
            entries.setdefault(icao, []).append(
                {
                    "id": rel,
                    "name": chart_name(icao, filename, label),
                    "type": chart_type,
                    "url": url,
                }
            )
    return entries


class ChileDgacProvider(ChartProvider):
    name = "chile_dgac"
    label = "AIP Chile (DGAC)"
    # Published labels are sequence numbers, not runway designators.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.base = (self.config.get("base") or BASE).rstrip("/")
        pages = self.config.get("index_pages")
        if isinstance(pages, list) and pages:
            self.index_pages = [str(page) for page in pages]
        else:
            self.index_pages = list(DEFAULT_INDEX_PAGES)
        self.ttl = float(self.config.get("cache_seconds", 6 * 3600))
        self._index: Dict[str, List[dict]] = {}
        self._fetched = 0.0

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith(("SC", "SH"))

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[dict]]:
        now = time.monotonic()
        if self._index and (now - self._fetched) < self.ttl:
            return self._index
        pages: List[str] = []
        for url in self.index_pages:
            try:
                response = await client.get(
                    url, headers=DEFAULT_HEADERS, timeout=60
                )
            except httpx.HTTPError:
                continue
            if response.status_code == 200:
                pages.append(response.text)
        if pages:
            self._index = parse_index(pages)
            self._fetched = now
        return self._index

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        charts: List[Chart] = []
        for item in index.get(icao, []):
            charts.append(
                Chart(
                    id=item["id"],
                    name=item["name"],
                    type=item["type"],
                    url=item["url"],
                    source="chile_dgac",
                )
            )
        return charts
