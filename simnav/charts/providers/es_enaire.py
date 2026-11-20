"""ENAIRE España AIP chart provider (keyless).

ENAIRE publishes the whole AIP as static HTML/PDF under
``aip.enaire.es/AIP``. A single page (``AIP-en.html``, ~1 MB) indexes every
aerodrome chart as a table row::

    <tr class="undefined">
      <td class="id" onclick="openEnlace('contenido_AIP/AD/AD2/LECO/LE_AD_2_LECO_ADC_1_en.pdf');">AD 2 LECO ADC 1</td>
      ...
      <a href="contenido_AIP/AD/AD2/LECO/LE_AD_2_LECO_ADC_1_en.pdf">PDF</a>
    </tr>

Chart PDFs live at ``contenido_AIP/AD/AD2/<ICAO>/LE_AD_2_<ICAO>_<TYPE>_<n>_en.pdf``
where ``<TYPE>`` is ``ADC``, ``PDC``, ``AOC``, ``SID``, ``STAR``, ``IAC``,
``VAC``, ``GMC`` … The single index is fetched once and cached in memory.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import Chart, ChartProvider

INDEX_URL = "https://aip.enaire.es/AIP/AIP-en.html"
PDF_RE = re.compile(
    r"contenido_AIP/AD/AD2/([A-Z]{4})/LE_AD_2_[A-Z0-9]+_"
    r"(ADC|PDC|AOC|PATC|SID|DEP|CDEP|STAR|ARR|CARR|TRAN|CDA|IAC|VAC|VPT|GMC|ATCSMAC)"
    r"_\d+_en\.pdf",
    re.IGNORECASE,
)
ID_RE = re.compile(r'class="id"[^>]*>\s*([^<]*)<', re.IGNORECASE)
PREFIX_RE = re.compile(r"^AD 2 [A-Z]{4}\s+", re.IGNORECASE)

# ENAIRE file token -> SimNav chart type.
TYPE_MAP = {
    "ADC": "ADC",
    "PDC": "PDC",
    "AOC": "AOC",
    "PATC": "OTHER",
    "GMC": "AGMC",
    "SID": "SID",
    "DEP": "SID",
    "CDEP": "SID",
    "STAR": "STAR",
    "ARR": "STAR",
    "CARR": "STAR",
    "TRAN": "STAR",
    "CDA": "IAC",
    "IAC": "IAC",
    "VAC": "VAC",
    "VPT": "VAC",
    "ATCSMAC": "OTHER",
}


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def parse_index(page: str, base: str) -> Dict[str, List[dict]]:
    """Index the ENAIRE AIP page into ICAO → chart dicts."""
    index: Dict[str, List[dict]] = {}
    seen = set()
    pos = 0
    while True:
        start = page.find("<tr", pos)
        if start < 0:
            break
        end = page.find("</tr>", start)
        if end < 0:
            break
        block = page[start:end]
        pos = end + 5
        match = PDF_RE.search(block)
        if not match:
            continue
        icao = match.group(1).upper()
        token = match.group(2).upper()
        href = block[match.start():match.end()]
        url = urljoin(base, href)
        if url in seen:
            continue
        seen.add(url)
        id_match = ID_RE.search(block)
        name = _clean(id_match.group(1)) if id_match else ""
        name = PREFIX_RE.sub("", name) or f"{token} {href}"
        index.setdefault(icao, []).append(
            {
                "id": href.rsplit("/", 1)[-1],
                "name": name,
                "type": TYPE_MAP.get(token, "OTHER"),
                "url": url,
            }
        )
    return index


class EsEnaireProvider(ChartProvider):
    name = "es_enaire"
    label = "AIP España (ENAIRE)"

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = self.config.get("index_url", INDEX_URL)
        self.prefixes = [
            p.upper() for p in self.config.get("restrict_to", ["LE", "GC"])
        ]
        self.index_ttl = float(self.config.get("cache_seconds", 21600))
        self._index: Optional[Dict[str, List[dict]]] = None
        self._loaded_at = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(prefix) for prefix in self.prefixes)

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[dict]]:
        now = time.monotonic()
        if self._index is not None and (now - self._loaded_at) < self.index_ttl:
            return self._index
        try:
            response = await client.get(self.index_url, timeout=60)
        except httpx.HTTPError:
            return self._index or {}
        if response.status_code == 200:
            self._index = parse_index(response.text, str(response.url))
            self._loaded_at = now
        return self._index or {}

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        return [
            Chart(
                id=item["id"],
                name=item["name"],
                type=item["type"],
                url=item["url"],
                source=self.name,
            )
            for item in index.get(icao, [])
        ]
