"""AISWEB / DECEA chart provider (Brazil).

AISWEB renders the public airport page with a "Cartas" section that lists every
published chart as a direct PDF download link, e.g.::

    <hr id="cartas">
    <h4 class="heading-primary">Cartas (62)</h4>
    <h4>ADC</h4>
    <ul class="list ...">
      <li>...<a href="https://aisweb.decea.gov.br/download/?arquivo=UUID&amp;apikey=K">SBGR ADC</a></li>
    </ul>

We parse that public HTML, so no API key is required. Chart type is the
``<h4>`` label and the chart name is the anchor text.
"""

import html
import re
from typing import List

import httpx

from ..base import Chart, ChartProvider

SECTION_RE = re.compile(r'id="cartas"', re.IGNORECASE)
GROUP_RE = re.compile(r"<h4>([^<]+)</h4>\s*<ul[^>]*>(.*?)</ul>", re.DOTALL | re.IGNORECASE)
LINK_RE = re.compile(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
ARQUIVO_RE = re.compile(r"[?&]arquivo=([^&]+)", re.IGNORECASE)

DEFAULT_TYPES = [
    "ADC", "VAC", "SID", "STAR", "IAC", "AOC", "AGMC",
    "PDC", "APDC", "MIN",
]


def _clean(text: str) -> str:
    text = TAG_RE.sub("", text)
    text = html.unescape(text)
    return " ".join(text.split())


class AISWebProvider(ChartProvider):
    name = "aisweb"
    label = "AISWEB / DECEA (Brasil)"

    def __init__(self, config=None):
        super().__init__(config)
        self.base = self.config.get("base", "https://aisweb.decea.mil.br").rstrip("/")
        self.restrict_to = [p.upper() for p in self.config.get("restrict_to", ["S"])]

    def available(self) -> bool:
        return self.enabled

    def supports(self, icao: str) -> bool:
        icao = icao.upper()
        if not self.restrict_to:
            return True
        return any(icao.startswith(prefix) for prefix in self.restrict_to)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        url = f"{self.base}/?i=aerodromos&codigo={icao}"
        response = await client.get(url)
        if response.status_code != 200:
            return []
        return self.parse(response.text, icao)

    @staticmethod
    def parse(page: str, icao: str) -> List[Chart]:
        match = SECTION_RE.search(page)
        if not match:
            return []
        section = page[match.start():]
        charts: List[Chart] = []
        seen = set()
        for group in GROUP_RE.finditer(section):
            chart_type = _clean(group.group(1)).upper()
            body = group.group(2)
            if chart_type not in DEFAULT_TYPES:
                continue
            for link in LINK_RE.finditer(body):
                href = html.unescape(link.group(1)).strip()
                name = _clean(link.group(2))
                if not href.lower().startswith("http") or "download" not in href.lower():
                    continue
                if not name:
                    continue
                arquivo = ARQUIVO_RE.search(href)
                cid = arquivo.group(1) if arquivo else f"{icao}-{len(charts)}"
                key = (chart_type, name)
                if key in seen:
                    continue
                seen.add(key)
                charts.append(
                    Chart(
                        id=cid,
                        name=name,
                        type=chart_type,
                        url=href,
                        source="aisweb",
                    )
                )
        return charts
