"""St Helena AIP charts (ATNS on behalf of St Helena Airport).

ATNS publishes the St Helena AIP (FHSH) for the St Helena Government. The
public airport page lists the official chart PDFs individually (aerodrome,
parking/docking, obstacle and instrument approach charts) under
``products/aim/Aeronautical Information Management/St Helena Airport/Table/``.
No login is required for the files.

SimNav serves the PDFs live through the proxy and never stores copies.
"""

import re
import time
from typing import List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://atns.com/products/aim/St%20Helena%20Airport"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RUNWAY_RE = re.compile(r"\bRWY\s*[-_]?\s*(\d{2}[LRC]?)\b", re.IGNORECASE)


def runway_of(name: str) -> str:
    tokens = {
        m.group(1).upper()
        for m in RUNWAY_RE.finditer(name or "")
        if 1 <= int(m.group(1)[:2]) <= 36
    }
    return tokens.pop() if len(tokens) == 1 else ""


def classify_sh(filename: str) -> Optional[str]:
    low = unquote(filename or "").lower().replace("_", " ").replace("-", " ")
    if "intentionally left blank" in low or "tabulation" in low:
        return None
    if "aerodrome chart" in low:
        return "ADC"
    if "parking" in low or "docking" in low:
        return "APDC"
    if "obstacle" in low:
        return "AOC"
    if any(k in low for k in ("rnp", "vor", "loc", "dme", "ils", "ndb", "gnss", "approach")):
        return "IAC"
    return "OTHER"


def pretty_name(filename: str) -> str:
    base = unquote(filename or "").rsplit("/", 1)[-1]
    stem = base[:-4] if base.lower().endswith(".pdf") else base
    stem = re.sub(r"^\d+\.\s*", "", stem)
    stem = stem.replace("_", " ")
    stem = re.sub(r"\s+", " ", stem).strip(" -_")
    return stem or base


class ShAtnsProvider(ChartProvider):
    name = "sh_atns"
    label = "AIP Santa Helena (ATNS)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._cache: Optional[tuple] = None

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("FH")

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
            label = unquote(href)
            if "St Helena Airport/Table/" not in label:
                continue
            url = urljoin(self.index_url, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.split("?", 1)[0].rsplit("/", 1)[-1]
            chart_type = classify_sh(filename)
            if not chart_type:
                continue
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
