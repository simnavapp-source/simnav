"""OpenNav chart index provider (Russian aerodromes).

The Russian AIP is published by CAICA as a captcha-gated web portal and as
large AIRAC ZIP bundles.  OpenNav keeps a public, per-ICAO index of the AD 2
PDFs from that AIP, with one direct PDF per chart.  This provider reads that
index and copies the PDFs into the local static tree, so the UI opens local
relative URLs and needs neither credentials nor a proxy allow-list entry.

Only the ICAO prefixes catalogued for Russia are queried, so the provider never
competes with the national connectors of other countries.
"""

import html
import re
import time
from pathlib import Path
from typing import List
from urllib.parse import urljoin

import httpx

from ..base import Chart, ChartProvider

LINK_RE = re.compile(
    r'<a[^>]*href="([^"]+\.pdf)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE
)
TAG_RE = re.compile(r"<[^>]+>")
SHARED_END_RE = re.compile(r"\b\d{2}[LRC]?/[LRC]\b")

DEFAULT_PREFIXES = ["UU", "UL", "US", "UN", "UH", "UI", "UR", "UW", "UO", "UE"]
DEFAULT_BASE = "https://opennav.com"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "static" / "charts" / "opennav"
SOURCE = "opennav"


def _clean(text: str) -> str:
    return " ".join(html.unescape(TAG_RE.sub("", text or "")).split())


def chart_type(name: str) -> str:
    upper = (name or "").upper()
    if "DEPARTURE" in upper or "SID" in upper:
        return "SID"
    if "ARRIVAL" in upper or "STAR" in upper:
        return "STAR"
    if "TERRAIN CHART" in upper or "OBSTACLE" in upper:
        return "AOC"
    if (
        "APPROACH" in upper
        or "ILS" in upper
        or "NDB" in upper
        or "VORDME" in upper
        or "VOR/DME" in upper
    ):
        return "IAC"
    if "GROUND MOVEMENT" in upper:
        return "AGMC"
    if "PARKING" in upper:
        return "PDC"
    if "AERODROME CHART" in upper:
        return "ADC"
    return "OTHER"


def _single_runway(name: str) -> str:
    """Return a single runway end, or '' for charts covering several ends."""
    upper = (name or "").upper()
    if SHARED_END_RE.search(upper):
        return ""
    tokens = re.findall(r"\b(\d{2})([LRC]?)\b", upper)
    if len(tokens) != 1:
        return ""
    num, side = tokens[0]
    if not 1 <= int(num) <= 36:
        return ""
    return num + side


class OpenNavProvider(ChartProvider):
    name = SOURCE
    label = "OpenNav (AIP Rússia / CAICA)"

    def __init__(self, config=None):
        super().__init__(config)
        self.base = str(self.config.get("base", DEFAULT_BASE)).rstrip("/")
        self.restrict_to = [
            str(p).upper()
            for p in self.config.get("restrict_to", DEFAULT_PREFIXES)
        ]
        raw_cache = self.config.get("cache_dir")
        self.cache_dir = Path(raw_cache) if raw_cache else DEFAULT_CACHE_DIR
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._index_cache = {}

    def available(self) -> bool:
        return self.enabled and bool(self.base)

    def supports(self, icao: str) -> bool:
        icao = (icao or "").strip().upper()
        if not self.restrict_to:
            return True
        return any(icao.startswith(prefix) for prefix in self.restrict_to)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if not self.supports(icao):
            return []
        page = await self._index(client, icao)
        if not page:
            return []
        charts: List[Chart] = []
        for chart in self.parse(page, icao, self.base):
            local = await self._cache_pdf(client, chart, icao)
            if not local:
                continue
            chart.url = local
            charts.append(chart)
        return charts

    async def _index(self, client: httpx.AsyncClient, icao: str) -> str:
        cached = self._index_cache.get(icao)
        if cached and time.time() - cached[0] < self.cache_seconds:
            return cached[1]
        try:
            response = await client.get(f"{self.base}/airport/{icao}")
        except httpx.HTTPError:
            return cached[1] if cached else ""
        if response.status_code != 200:
            return cached[1] if cached else ""
        page = response.text or ""
        if page:
            self._index_cache[icao] = (time.time(), page)
        return page

    async def _cache_pdf(self, client: httpx.AsyncClient, chart: Chart, icao: str) -> str:
        folder = self.cache_dir / icao
        filename = re.sub(r"[^A-Za-z0-9_-]+", "-", chart.id).strip("-") + ".pdf"
        target = folder / filename
        if target.is_file() and target.stat().st_size > 0:
            return f"/charts/{SOURCE}/{icao}/{filename}"
        try:
            response = await client.get(chart.url)
            if response.status_code != 200:
                return ""
            body = response.content
            if not body.lower().lstrip().startswith(b"%pdf"):
                return ""
            folder.mkdir(parents=True, exist_ok=True)
            temp = target.with_suffix(".pdf.part")
            temp.write_bytes(body)
            temp.replace(target)
        except (OSError, httpx.HTTPError):
            return ""
        return f"/charts/{SOURCE}/{icao}/{filename}"

    @staticmethod
    def parse(page: str, icao: str, base: str = DEFAULT_BASE) -> List[Chart]:
        """Parse an OpenNav airport page into one chart per linked AD 2 PDF."""
        charts: List[Chart] = []
        seen = set()
        root = (base or DEFAULT_BASE).rstrip("/") + "/"
        for link in LINK_RE.finditer(page or ""):
            href = html.unescape(link.group(1)).strip()
            name = _clean(link.group(2))
            if not name or not href.lower().endswith(".pdf"):
                continue
            url = urljoin(root, href)
            key = (name.upper(), url)
            if key in seen:
                continue
            seen.add(key)
            ident = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(url).stem).strip("-")
            if not ident:
                ident = f"chart-{len(charts) + 1}"
            charts.append(
                Chart(
                    id=f"opennav-{icao}-{ident}",
                    name=name,
                    type=chart_type(name),
                    url=url,
                    source=SOURCE,
                    runway=_single_runway(name),
                )
            )
        return charts


# Conveniência para testes e chamadores que seguem o padrão `parse()` dos
# outros providers (a implementação vive como staticmethod na classe).
parse = OpenNavProvider.parse
