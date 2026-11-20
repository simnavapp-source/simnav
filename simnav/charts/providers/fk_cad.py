"""Falkland Islands AIP charts (Civil Aviation Department).

The Falkland Islands Civil Aviation Department publishes the AIP on the
public gov.fk site. Alongside the monolithic GEN/ENR/AD volumes it lists the
individual official charts for Stanley Airport (SFAL): aerodrome chart,
aerodrome obstacle information and the NDB/DME approach charts for RWY 09/27.

Mount Pleasant (EGYP) is a military aerodrome whose charts are published by
the UK AIDU, not on this public page, so the entry is marked ``partial``.
SimNav serves the official PDFs live through the proxy and never stores them.
"""

import re
import time
from typing import List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://www.gov.fk/civilaviation/aip/information/"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RUNWAY_RE = re.compile(r"\bR(\d{2})(?:[LRC])?\b")


def runway_of(name: str) -> str:
    """Falklands charts are named ``... R09``/``... R27``."""
    tokens = {
        m.group(1).upper()
        for m in RUNWAY_RE.finditer(name or "")
        if 1 <= int(m.group(1)) <= 36
    }
    return tokens.pop() if len(tokens) == 1 else ""


def classify_fk(filename: str) -> Optional[str]:
    name = unquote(filename or "").rsplit("/", 1)[-1]
    low = name.lower()
    if not low.endswith(".pdf"):
        return None
    if low.startswith(("fi_aip_gen", "fi_aip_enr", "fi_aip_ad", "2026-fi_aip")):
        return None
    if "compliance" in low or "sig_differences" in low:
        return None
    if "aerodrome-chart" in low:
        return "ADC"
    if "obstacle" in low:
        return "AOC"
    if "chart-sfal" in low:
        return "IAC"
    if "aerodrome-plan" in low:
        return "OTHER"
    return None


def pretty_name(filename: str) -> str:
    base = unquote(filename or "").rsplit("/", 1)[-1]
    stem = base[:-4] if base.lower().endswith(".pdf") else base
    stem = re.sub(r"[-_]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" -_")
    return stem or base


class FkCadProvider(ChartProvider):
    name = "fk_cad"
    label = "AIP Ilhas Malvinas/Falkland (CAD)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._cache: Optional[tuple] = None

    def supports(self, icao: str) -> bool:
        return (icao or "").upper() == "SFAL"

    async def _html(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._cache and (now - self._cache[0]) < self.cache_seconds:
            return self._cache[1]
        try:
            r = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._cache[1] if self._cache else None
        if r.status_code != 200:
            return self._cache[1] if self._cache else None
        self._cache = (now, r.text)
        return r.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        html = await self._html(client)
        if not html:
            return []
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(html):
            filename = href.split("?", 1)[0].rsplit("/", 1)[-1]
            chart_type = classify_fk(filename)
            if not chart_type:
                continue
            url = urljoin(self.index_url, href)
            if url in seen:
                continue
            seen.add(url)
            name = pretty_name(filename)
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{unquote(filename)}",
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_of(name) if chart_type == "IAC" else "",
                )
            )
        return charts
