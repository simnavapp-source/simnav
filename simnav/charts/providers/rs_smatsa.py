"""Serbia and Montenegro charts (SMATSA eAIP).

SMATSA publishes a joint eAIP for Serbia and Montenegro. The public download
page ``/upload/aip/published/start_page.html`` links to the current package at
``.../<edition>/<AIRAC>/html/index_commands.html``. AD 2 pages use the
``LY-AD-2.<ICAO>-en-GB.html`` naming and list aeronautical charts under
AD 2.24: a ``AD-2-24TableC1`` cell holds the chart title and the following row
holds the PDF link (some cells use ``rowspan=2``).

Montenegro's two international aerodromes (Podgorica LYPG and Tivat LYTV) are
published in the same package; the catalog maps those ICAO codes to the ME
entry while the rest of the LY prefix belongs to Serbia.
"""

import re
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://www.smatsa.rs/upload/aip/published/start_page.html"
ROOT_RE = re.compile(
    r'href="(?:\./)?([^"]+/html/index_commands\.html)"', re.IGNORECASE
)
TABLE_RE = re.compile(
    r"Aeronautical charts related.*?</h4>\s*<table\b.*?</table>",
    re.DOTALL | re.IGNORECASE,
)
ROW_RE = re.compile(r"<tr\b.*?</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)


class RsSmatsaProvider(EAIPProvider):
    name = "rs_smatsa"
    label = "AIP Serbia / Montenegro (SMATSA eAIP)"
    country_tag = "LY"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LY")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        match = ROOT_RE.search(response.text)
        if not match:
            return None
        page = urljoin(self.index_url, match.group(1))
        return page.rsplit("/", 1)[0] + "/"

    def ad_page_url(self, root: str, icao: str) -> str:
        return urljoin(root, f"eAIP/LY-AD-2.{icao}-en-GB.html")

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        title = ""
        table_match = TABLE_RE.search(page)
        if not table_match:
            return charts
        for row in ROW_RE.findall(table_match.group(0)):
            href_match = PDF_RE.search(row)
            if not href_match:
                for cell in TD_RE.findall(row):
                    text = clean(cell)
                    if text:
                        title = text
                        break
                continue
            href = href_match.group(1)
            filename = href.rsplit("/", 1)[-1]
            stem = filename.rsplit(".", 1)[0]
            text = f"{title} {stem}".replace("_", " ")
            label = title or " ".join(text.split())
            chart_type = classify(text)
            runway = extract_runway(title)
            if not chart_type:
                if re.search(r"\bSTAR\b", text, re.I):
                    chart_type = "STAR"
                elif re.search(r"\bSID\b", text, re.I):
                    chart_type = "SID"
                elif re.search(r"\bIAC\b", text, re.I):
                    chart_type = "IAC"
                else:
                    chart_type = "OTHER"
            title = ""
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            chart = Chart(
                id=filename,
                name=label,
                type=chart_type,
                url=url,
                source=self.name,
            )
            if runway:
                chart.runway = runway
            charts.append(chart)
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
