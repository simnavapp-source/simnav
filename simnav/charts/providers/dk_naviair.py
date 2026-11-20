"""Denmark charts (Naviair AIM).

The Naviair AIM portal exposes a JSON tree API used by its Angular front-end::

    GET https://aim.naviair.dk/umbraco/api/naviairapi/getnodesforparent?parentId=<id>

Each node carries ``id``, ``title``, ``isDir`` and (for documents) ``href``
pointing at the PDF on the same host.  The provider walks from the root to the
"AD 2 AERODROMES" branch, finds the aerodrome folder whose title contains the
requested ICAO and returns its chart PDFs.
"""

import re
from typing import Dict, List, Optional

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway
from .eaip import classify, clean

API_URL = "https://aim.naviair.dk/umbraco/api/naviairapi/getnodesforparent"
MEDIA_HOST = "https://aim.naviair.dk"
DEFAULT_ROOTS = ("AIP Danmark", "AIP Færøerne", "AIP Grønland")

_ABBREV = (
    ("RNAV SID", "SID"),
    ("RNAV STAR", "STAR"),
    ("SID", "SID"),
    ("STAR", "STAR"),
    ("VISUAL APPROACH", "VAC"),
    ("VAC", "VAC"),
    ("VDC", "OTHER"),
    ("ILS", "IAC"),
    ("LOC", "IAC"),
    ("RNP", "IAC"),
    ("RNAV", "IAC"),
    ("VOR", "IAC"),
    ("NDB", "IAC"),
    ("IAC", "IAC"),
    ("AOC", "AOC"),
    ("APDC", "PDC"),
    ("PATC", "PDC"),
    ("GMC", "AGMC"),
    ("ADC", "ADC"),
    ("PARKING", "PDC"),
    ("GROUND MOVEMENT", "AGMC"),
)


class DkNaviairProvider(ChartProvider):
    name = "dk_naviair"
    label = "AIP Denmark (Naviair AIM)"
    country_tag = "EK"

    def __init__(self, config=None):
        super().__init__(config)
        self.api_url = str(self.config.get("api_url") or API_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self.aip_roots = list(self.config.get("aip_roots") or DEFAULT_ROOTS)
        self._tree_cache: Dict[int, List[dict]] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith(("EK", "BG"))

    async def _children(self, client: httpx.AsyncClient, parent_id: int) -> List[dict]:
        if parent_id in self._tree_cache:
            return self._tree_cache[parent_id]
        params = {"parentId": parent_id} if parent_id else None
        response = await client.get(
            self.api_url,
            params=params,
            headers=DEFAULT_HEADERS,
            timeout=45,
        )
        response.raise_for_status()
        nodes = response.json()
        self._tree_cache[parent_id] = nodes
        return nodes

    async def _find_ad_folder(
        self, client: httpx.AsyncClient, icao: str
    ) -> Optional[int]:
        roots = await self._children(client, 0)
        for root_title in self.aip_roots:
            aip = next(
                (n for n in roots if root_title in (n.get("title") or "")), None
            )
            if not aip:
                continue
            part3 = None
            for node in await self._children(client, aip["id"]):
                title = (node.get("title") or "").upper()
                if "PART 3" in title and "AD" in title:
                    part3 = node
                    break
            if not part3:
                continue
            ad2 = None
            for node in await self._children(client, part3["id"]):
                title = (node.get("title") or "").upper()
                if title.startswith("AD 2"):
                    ad2 = node
                    break
            if not ad2:
                continue
            for node in await self._children(client, ad2["id"]):
                if not node.get("isDir"):
                    continue
                if icao in (node.get("title") or "").upper():
                    return node["id"]
        return None

    @staticmethod
    def _classify(title: str) -> str:
        upper = title.upper()
        for token, value in _ABBREV:
            if token in upper:
                return value
        found = classify(title)
        if found:
            return found
        return "OTHER"

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        folder = await self._find_ad_folder(client, icao)
        if folder is None:
            return []
        charts: List[Chart] = []
        for node in await self._children(client, folder):
            href = node.get("href")
            if not href or not href.lower().endswith(".pdf"):
                continue
            title = clean(node.get("title") or node.get("name") or "")
            if re.search(r"\bText\b", title, re.IGNORECASE):
                continue
            name = re.sub(r"^\d+\.?\s*", "", title).strip()
            if not name:
                name = title
            name = re.sub(r"\b(\d{2})\s+([LRC])\b", r"\1\2", name)
            url = href if href.startswith("http") else MEDIA_HOST + href
            chart = Chart(
                id=node.get("name") or href.rsplit("/", 1)[-1],
                name=name,
                type=self._classify(title),
                url=url,
                source=self.name,
            )
            runway = extract_runway(name)
            if runway:
                chart.runway = runway
            charts.append(chart)
        return charts
