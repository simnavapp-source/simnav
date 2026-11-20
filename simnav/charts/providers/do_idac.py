"""Dominican Republic eAIP charts (IDAC).

The Dominican Instituto Dominicano de Aviación Civil publishes the AIP on the
public site ``https://aip.sna.gob.do`` without login. The aerodromes index
(``/Aip/Aerodromes``) links one map page per aerodrome (``/Map/<Code>``) and
each map page lists that aerodrome's official charts as individual PDFs:
aerodrome/heliport, parking/docking, ground movement, obstacle, terrain,
area/radar charts plus SID, STAR, IAC and visual procedures.
``AD 2.x`` text pages and the enroute charts are not aerodrome charts and are
skipped, as are the "We're sorry, this page will be developed" placeholders.

No login is required. SimNav serves the PDFs live through the proxy and never
stores copies.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aip.sna.gob.do/Aip/Aerodromes"
MAP_LINK_RE = re.compile(
    r'<a[^>]+href="([^"]*/Map/[A-Za-z]+)"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
ICAO_RE = re.compile(r"\b(MD[A-Z]{2})\b")
PDF_ANCHOR_RE = re.compile(
    r'<a[^>]+href="([^"]+?\.pdf[^"]*)"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
TAG_RE = re.compile(r"<[^>]+>")
RUNWAY_RE = re.compile(
    r"\b(?:RWY|PISTA)\s*[-_]?\s*(\d{2})([LRC]?)(?![0-9])", re.IGNORECASE
)


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", html.unescape(value or ""))).strip()


def classify_do(label: str, url: str) -> Optional[str]:
    """Chart type for an AD map entry, or ``None`` for non-chart documents."""
    low = (label or "").lower()
    filename = unquote(url or "").lower()
    if not low or "sorry" in low or "develop" in low:
        return None
    # AD 2.1 ... AD 2.24 are textual AIP pages; charts use "AD 2-xx".
    if re.search(r"\bad\s*2\.\d", low):
        return None
    if "aves" in low or "bird" in low:
        return None
    if (
        "instrument approach" in low
        or "_instrument_approach" in filename
        or re.search(r"\biac\b", filename)
    ):
        return "IAC"
    if (
        "standard instrument departure" in low
        or "_standard_instrument_departure" in filename
        or "_sid_" in filename
    ):
        return "SID"
    if (
        "standard instrument arrival" in low
        or "_standard_instrument_arrival" in filename
        or "_star_" in filename
    ):
        return "STAR"
    if "visual approach" in low or "_visual_approach" in filename:
        return "VAC"
    if (
        "standard visual departure" in low
        or "visual departure" in low
        or "_visual_departure" in filename
        or "salida visual" in low
    ):
        return "VAC"
    if "parking" in low or "estacionamiento" in low or "docking" in low:
        return "APDC"
    if "ground movement" in low or "movimiento en tierra" in low:
        return "AGMC"
    if "obstacle" in low or "obstáculos" in low:
        return "AOC"
    if "plano de aeródromo" in low or "aerodrome/heliport" in filename:
        if "movimiento" in low:
            return "AGMC"
        return "ADC"
    if "topográfica" in low or "terrain" in filename:
        return "OTHER"
    if "area chart" in low or "carta de área" in low:
        return "OTHER"
    if "radar" in low:
        return "OTHER"
    return None


def runway_of(label: str) -> str:
    tokens = {
        m.group(1) + m.group(2).upper()
        for m in RUNWAY_RE.finditer(label or "")
        if 1 <= int(m.group(1)) <= 36
    }
    return tokens.pop() if len(tokens) == 1 else ""


class DoIdacProvider(ChartProvider):
    name = "do_idac"
    label = "AIP República Dominicana (IDAC)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._airports: Dict[str, str] = {}
        self._airports_fetched = 0.0
        self._charts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("MD")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
            if r.status_code == 200:
                return r.text
        except httpx.HTTPError:
            pass
        # The IDAC host ships an incomplete certificate chain; retry without
        # verification, as the chart proxy also does.
        try:
            async with httpx.AsyncClient(
                verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
            ) as fallback:
                r = await fallback.get(url, timeout=60)
                if r.status_code == 200:
                    return r.text
        except httpx.HTTPError:
            return None
        return None

    async def _airport_map(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._airports and (now - self._airports_fetched) < self.cache_seconds:
            return self._airports
        page = await self._get(client, self.index_url)
        if not page:
            return self._airports
        mapping: Dict[str, str] = {}
        for href, raw_label in MAP_LINK_RE.findall(page):
            label = _text(raw_label)
            match = ICAO_RE.search(label)
            if not match:
                continue
            mapping[match.group(1).upper()] = urljoin(self.index_url, href)
        if mapping:
            self._airports = mapping
            self._airports_fetched = now
        return mapping

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        now = time.monotonic()
        cached = self._charts.get(icao)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        airports = await self._airport_map(client)
        map_url = airports.get(icao)
        if not map_url:
            return []
        page = await self._get(client, map_url)
        if not page:
            return []
        charts: List[Chart] = []
        seen = set()
        for href, raw_label in PDF_ANCHOR_RE.findall(page):
            url = urljoin(map_url, href)
            if any(k in url.lower() for k in ("/enr_", "/aic_", "/form_", "/solicitud")):
                continue
            label = _text(raw_label)
            chart_type = classify_do(label, url)
            if not chart_type:
                continue
            name = re.sub(r"^[A-Z]{4}\s+", "", label).strip() or label
            key = (chart_type, name.upper(), url)
            if key in seen:
                continue
            seen.add(key)
            filename = unquote(url.rsplit("/", 1)[-1])
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{filename}",
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_of(label),
                )
            )
        self._charts[icao] = (now, charts)
        return charts
