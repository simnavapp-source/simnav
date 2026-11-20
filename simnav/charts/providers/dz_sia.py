"""Algeria AIP charts (SIA-ENNA).

Etablissement National de la Navigation Aérienne (ENNA) publishes Algeria's AIP
as public PDFs on the SIA portal:
    https://sia-enna.dz/aeronautical-information-publication.html

The page indexes AD 2 material for each aerodrome (DA*) as individual chart
PDFs under ``/PDF/AIP/AD/AD2/<ICAO>/<TYPE>[n].pdf`` (e.g. AD, APDC, AOC, SID,
STAR, IAC, VAC) plus the AD 2 text data file ``<ICAO>.pdf``. The index is
fetched and cached, then filtered per aerodrome. Official, public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

INDEX_URL = "https://sia-enna.dz/aeronautical-information-publication.html"
AD2_RE = re.compile(
    r'href=["\']([^"\']*PDF/AIP/AD/AD2/(?P<icao>[A-Z]{4})/(?P<file>[^"\']+\.pdf))["\']',
    re.IGNORECASE,
)

# Map filename stem (without trailing digits/extension) to a SimNav chart type
# and a human label. Checked in order.
TYPE_MAP = [
    (re.compile(r"^AD$", re.IGNORECASE), "ADC", "Carte d'aérodrome (ADC)"),
    (re.compile(r"^APDC", re.IGNORECASE), "APDC", "Stationnement/amarrage (APDC)"),
    (re.compile(r"^AOC", re.IGNORECASE), "AOC", "Carte d'obstacles (AOC)"),
    (re.compile(r"^SID", re.IGNORECASE), "SID", "SID"),
    (re.compile(r"^STAR", re.IGNORECASE), "STAR", "STAR"),
    (re.compile(r"^IAC", re.IGNORECASE), "IAC", "IAC"),
    (re.compile(r"^VAC", re.IGNORECASE), "VAC", "Carte d'approche à vue (VAC)"),
    (re.compile(r"^ATCSMAC", re.IGNORECASE), "MIN", "ATC surveillance minimum altitude (ATCSMAC)"),
    (re.compile(r"^PATC", re.IGNORECASE), "APDC", "Carte de circulation (PATC)"),
]


def _classify(icao: str, filename: str):
    stem = re.sub(r"\.pdf$", "", filename, flags=re.IGNORECASE)
    # AD 2 text data is published as <ICAO>.pdf
    if stem.upper() == icao.upper():
        return "OTHER", "AD 2 Données d'aérodrome (texte)"
    for pattern, chart_type, label in TYPE_MAP:
        if pattern.match(stem):
            # append the numeric/variant suffix (e.g. "1", "1-DATA")
            suffix = stem[pattern.pattern.rstrip("$^").replace("\\", "").__len__() :] if False else ""
            # derive suffix by stripping the matched prefix
            m = re.match(pattern.pattern.rstrip("$") + r"(.*)$", stem, re.IGNORECASE)
            suffix = (m.group(1) or "").strip(" -_") if m else ""
            name = f"{label} {suffix}".strip() if suffix else label
            return chart_type, name
    # fall back: keep the stem readable
    return "OTHER", stem.replace("-", " ").strip() or filename


class DzSiaProvider(ChartProvider):
    name = "dz_sia"
    label = "AIP Algérie (SIA-ENNA)"

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._index: Optional[Dict[str, List[Chart]]] = None
        self._fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("DA")

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[Chart]]:
        now = time.monotonic()
        if self._index is not None and (now - self._fetched) < self.cache_seconds:
            return self._index
        try:
            index = await self._build_index(client)
        except httpx.HTTPError:
            return self._index or {}
        if index:
            self._index = index
            self._fetched = now
        return self._index or {}

    async def _build_index(self, client: httpx.AsyncClient) -> Dict[str, List[Chart]]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return {}
        page_url = str(response.url)
        result: Dict[str, List[Chart]] = {}
        seen = set()
        for match in AD2_RE.finditer(response.text):
            href = match.group(1)
            icao = match.group("icao").upper()
            filename = match.group("file")
            if not icao.startswith("DA"):
                continue
            url = urljoin(page_url, href)
            key = (icao, url)
            if key in seen:
                continue
            seen.add(key)
            chart_type, name = _classify(icao, filename)
            result.setdefault(icao, []).append(
                Chart(
                    id=f"{self.name}-{icao}-{filename}",
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                )
            )
        return result

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not icao.startswith("DA"):
            return []
        index = await self._index_cached(client)
        return list(index.get(icao, []))
