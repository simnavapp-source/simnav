"""Belgium & Luxembourg charts (skeyes / Belgocontrol eAIP).

The AIP for Belgium and Luxembourg is published as an eAIP HTML package
mirrored by skeyes at ``ops.skeyes.be``. The package root is::

    https://ops.skeyes.be/html/belgocontrol_static/eaip/eAIP_Main/html/

Each aerodrome page is ``eAIP/EB-AD-2.<ICAO>-en-GB.html`` (Luxembourg keeps the
``EL`` ICAO prefix but is served from the same ``EB-menu``). Chart rows pair a
chart code cell (``AD 2.EBBR-ADC.01``) and a description cell in one ``<tr>``;
the link to the plate lives in the following ``<tr>`` as
``../../graphics/eAIP/<ICAO>_<TOKEN><nn>_v<ver>.pdf``.

The publisher only requires a browser ``User-Agent`` (the standard
``DEFAULT_HEADERS`` already carry one), so both discovery and the
``/api/charts/proxy`` download work without a session cookie.
"""

import re
import time
from typing import List, Optional

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

BASE = "https://ops.skeyes.be/html/belgocontrol_static/eaip/eAIP_Main/html/"

TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
# File-name token located between the ICAO ident and the serial number, e.g.
# EBBR_APDC01_v93.pdf → APDC ; EBBR_GMC02a_v35.pdf → GMC ; EBBR_ATCSMAC01 → ATCSMAC
TOKEN_RE = re.compile(r"_([A-Z]{2,8}?)\d+[a-z]?_v\d", re.IGNORECASE)
MENU_ICAO_RE = re.compile(r"EB-AD-2\.([A-Z]{4})-en-GB\.html#AD-2", re.IGNORECASE)

# skeyes file-name token → SimNav chart type.
TYPE_MAP = {
    "ADC": "ADC",
    "GMC": "AGMC",
    "APDC": "APDC",
    "AOC": "AOC",
    "PATC": "OTHER",
    "ATCSMAC": "OTHER",
    "SID": "SID",
    "STAR": "STAR",
    "IAC": "IAC",
    "VAC": "VAC",
}


def clean(text: str) -> str:
    import html as _html

    text = TAG_RE.sub("", text or "")
    text = _html.unescape(text)
    return " ".join(text.split())


def classify_token(token: str) -> str:
    token = (token or "").upper()
    if token == "ATCSMAC":
        return "MIN"
    return TYPE_MAP.get(token, "OTHER")


def parse_ad_page(page: str, ad_url: str, source: str, icao: str = "") -> List[Chart]:
    """Parse a skeyes eAIP AD 2 page into charts.

    Description and chart code sit in the row *before* the one carrying the PDF
    link, so the last seen descriptor is attached to the next link found.
    """
    charts: List[Chart] = []
    seen = set()
    last_description = ""
    for block in TR_RE.findall(page):
        hrefs = [h for h in PDF_RE.findall(block) if "/old/" not in h]
        if hrefs:
            href = hrefs[0]
            filename = href.rsplit("/", 1)[-1]
            token = TOKEN_RE.search(filename)
            chart_type = classify_token(token.group(1)) if token else "OTHER"
            name = last_description or filename.rsplit(".", 1)[0]
            url = _urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            charts.append(
                Chart(
                    id=filename,
                    name=name,
                    type=chart_type,
                    url=url,
                    source=source,
                )
            )
            last_description = ""
            continue
        cells = [clean(c) for c in TD_RE.findall(block)]
        cells = [c for c in cells if c and not _is_code_cell(c)]
        if cells:
            last_description = cells[0]
    return charts


def _is_code_cell(text: str) -> bool:
    return bool(re.match(r"^AD\s*2\.[A-Z]{4}-", text, re.IGNORECASE))


def _urljoin(base: str, href: str) -> str:
    from urllib.parse import urljoin

    return urljoin(base, href)


class EbSkeyesProvider(ChartProvider):
    name = "eb_skeyes"
    label = "AIP Belgium & Luxembourg (skeyes)"
    country_tag = "EB"
    derive_runway = True

    page_ttl = 21600.0
    menu_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.root = str(self.config.get("html_root") or BASE)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self._icaos: List[str] = []
        self._icaos_fetched = 0.0
        self._pages = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if len(icao) < 2:
            return False
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao[:1] == "E"

    def ad_page_url(self, icao: str) -> str:
        from urllib.parse import urljoin

        return urljoin(self.root, f"eAIP/EB-AD-2.{icao.upper()}-en-GB.html")

    async def _icaos_cached(self, client: httpx.AsyncClient) -> List[str]:
        now = time.monotonic()
        if self._icaos and (now - self._icaos_fetched) < self.menu_ttl:
            return self._icaos
        from urllib.parse import urljoin

        try:
            response = await client.get(
                urljoin(self.root, "eAIP/EB-menu-en-GB.html"),
                headers=DEFAULT_HEADERS,
                timeout=45,
            )
        except httpx.HTTPError:
            return self._icaos
        if response.status_code == 200:
            found = {m.upper() for m in MENU_ICAO_RE.findall(response.text)}
            if found:
                self._icaos = sorted(found)
                self._icaos_fetched = now
        return self._icaos

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.page_ttl:
            return cached[1]
        response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45)
        if response.status_code != 200:
            return None
        self._pages[url] = (now, response.text)
        return response.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        url = self.ad_page_url(icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_ad_page(page, url, self.name, icao)
