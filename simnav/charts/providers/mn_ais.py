"""Mongolia charts (AIS Mongolia eAIP).

The Civil Aviation Authority of Mongolia publishes a free eAIP at
``https://ais.mn/files/aip/eAIP/``. The current package lives under
``valid/html/`` and follows the IDS layout: ``index-en-MN.html`` is a frameset
whose navigation frame is ``eAIP/ZM-menu-en-MN.html``. AD 2 pages are
predictable (``eAIP/ZM-AD-2.<ICAO>-en-MN.html``) and list charts in the
AD 2.24 table: the first cell holds the chart title, the second a PDF link
with the chart page reference (for example ``AD 2-ZMUB-2-1``).
"""

import re
from collections import Counter
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://ais.mn/files/aip/eAIP/valid/html/index-en-MN.html"
SECTION_RE = re.compile(
    r'<div[^>]+id="[^"]*AD-2\.24"[^>]*>.*?</table>',
    re.DOTALL | re.IGNORECASE,
)
ROW_RE = re.compile(r"<tr\b.*?</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)


class MnAisProvider(EAIPProvider):
    name = "mn_ais"
    label = "AIP Mongolia (AIS Mongolia eAIP)"
    country_tag = "ZM"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("ZM")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        return str(response.url).rsplit("/", 1)[0] + "/"

    def ad_page_url(self, root: str, icao: str) -> str:
        return urljoin(root, f"eAIP/ZM-AD-2.{icao}-en-MN.html")

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        page_refs = {}
        section = SECTION_RE.search(page)
        if not section:
            return charts
        for row in ROW_RE.findall(section.group(0)):
            href_match = PDF_RE.search(row)
            if not href_match:
                continue
            cells = [clean(cell) for cell in TD_RE.findall(row)]
            title = next((cell for cell in cells if cell), "")
            if not title or re.match(
                r"^(Conversion table|Aeronautical\s*Data Tabulation|Coding table)",
                title,
                re.IGNORECASE,
            ):
                continue
            href = href_match.group(1)
            filename = href.rsplit("/", 1)[-1]
            chart_type = classify(title)
            if not chart_type:
                if re.search(r"\bSTAR\b", title, re.I):
                    chart_type = "STAR"
                elif re.search(r"\bSID\b", title, re.I):
                    chart_type = "SID"
                elif re.search(r"\bIAC\b", title, re.I):
                    chart_type = "IAC"
                else:
                    chart_type = "OTHER"
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            chart = Chart(
                id=filename,
                name=title,
                type=chart_type,
                url=url,
                source=self.name,
            )
            runway = extract_runway(title)
            if runway:
                chart.runway = runway
            page_refs[url] = cells[1] if len(cells) > 1 else ""
            charts.append(chart)
        counts = Counter(chart.name for chart in charts)
        for chart in charts:
            if counts[chart.name] > 1 and page_refs.get(chart.url):
                chart.name = f"{chart.name} ({page_refs[chart.url]})"
        return charts

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return self._parse(page, url, icao)
