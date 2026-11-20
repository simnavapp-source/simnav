"""Kuwait charts (DGCA Kuwait AIP).

The Kuwait Directorate General of Civil Aviation publishes its AIP as a flat
list of PDFs on the public page ``https://www.dgca.gov.kw/aip``. Every file is
served from an Azure blob storage host (``dgcawebappstg.blob.core.windows.net``)
and carries a descriptive name such as
``AD 2.OKKK-57 INSTRUMENT APPROACH CHART - ICAO ILS RWY 34 CAT I_II.pdf``.

The chart type is derived from the file name keywords and the runway from the
``RWY xx`` token. Only OKKK (Kuwait International) has aerodrome charts.
Only a browser ``User-Agent`` is required.
"""

import re
from typing import List
from urllib.parse import unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway
from .eaip import classify, pretty_name

INDEX_URL = "https://www.dgca.gov.kw/aip"
PDF_RE = re.compile(r'href="([^"]*blob[^"]*\.pdf)"', re.IGNORECASE)
# Only the aerodrome-chart rows carry a description; the plain "AD OKKK-<n>"
# and "AD 1.x"/"ENR"/"GEN" rows are text pages, not charts.
CHART_RE = re.compile(r"AD\s*2\.?\s*OKKK-\s*[\d.]+\s+(.+?)\.pdf$", re.IGNORECASE)


class KwDgcaProvider(ChartProvider):
    name = "kw_dgca"
    label = "AIP Kuwait (DGCA)"
    derive_runway = True

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("OK")

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return []
        return self._parse(response.text, icao)

    def _parse(self, page: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            filename = unquote(href.rsplit("/", 1)[-1])
            match = CHART_RE.search(filename)
            if not match:
                continue
            description = match.group(1).strip()
            chart_type = classify(f"{description} {filename}")
            if not chart_type:
                continue
            if href in seen:
                continue
            seen.add(href)
            name = pretty_name(description, filename, icao)
            chart = Chart(
                id=filename,
                name=name,
                type=chart_type,
                url=href,
                source=self.name,
            )
            rwy = extract_runway(name)
            if rwy:
                chart.runway = rwy
            charts.append(chart)
        return charts
