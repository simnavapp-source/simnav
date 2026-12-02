"""Aerocivil Colombia eAIP chart provider.

Colombia publishes its AIP with the ``IDS AIRNAV`` eAIP generator at
``eaip-colombia.atnaerocivil.gov.co``. The portal root lists the current (and
previous) AIRAC package folders, each a frameset whose navigation menu
(``eAIP/menu.html``, ~4.5 MB) links one AD page per aerodrome::

    AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-en-US.html
    AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-es-CO.html

Each AD page is a table whose rows pair a chart description with a PDF link
under the static folder ``documents/Root_WePub/Colombia/CHARTS/AD/<ICAO>/``::

    <tr id="AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ_03 SKUC_SID_1_RWY_11">
      <td><span>Aerodrome Heliport Chart - ICAO</span></td>
      <td><a class="ulink" href="../documents/Root_WePub/Colombia/CHARTS/AD/SKUC/03 SKUC_SID_1_RWY_11.pdf">

The chart type is read from the ``_<TYPE>_`` file-name token (``_ADC``,
``_SID_1_RWY_11``, ``_IAC_2_RNP_RWY_11`` …); descriptive names such as
"Aircraft Parking Docking Chart" fall back to keyword classification.
"""

import re
import time
from datetime import date
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .eaip import PDF_RE, TD_RE, classify, clean

INDEX_URL = "https://eaip-colombia.atnaerocivil.gov.co/eaip/"
PKG_DATE_RE = re.compile(r"(\d{4})_(\d{2})_(\d{2})")
HREF_RE = re.compile(r"href=([\"'])(.*?)\1", re.IGNORECASE)
AD_HREF_RE = re.compile(r"AD 2 (S[A-Z]{3}) ")
CO_TYPE_RE = re.compile(
    r"_(GMC|APDC|PDC|ADC|SID|STAR|IAC|VAC|AOC|PATC|MIN|AGMC)(?![A-Z])", re.IGNORECASE
)
CO_TYPE_MAP = {"GMC": "AGMC", "APDC": "PDC", "PATC": "OTHER"}
# Some aerodromes use descriptive names instead of the ``_SID_`` filename token:
#   "SID - ICAO - TOBK4R OSUS4R ...", "IAC - ICAO - ...", "STAR - ICAO - ..."
CO_DESC_RE = re.compile(
    r"^\s*(GMC|APDC|PDC|ADC|SID|STAR|IAC|VAC|AOC|PATC|MIN|AGMC)\s*[-\u2013]\s*ICAO\b",
    re.IGNORECASE,
)
EFFECTIVE_MARK_RE = re.compile(
    r"Currently\s+Effective\s+Issue|Publicaci[oó]n\s+en\s+vigor", re.IGNORECASE
)
NEXT_MARK_RE = re.compile(r"Next\s+Issues|Proximas\s+Publicationes", re.IGNORECASE)


def _package_root(href: str, index_url: str) -> str:
    rel = href.replace("\\", "/").replace(" ", "%20")
    full = urljoin(index_url, rel)
    return full.rsplit("/", 1)[0] + "/"


def _root_from_index(
    index_html: str, index_url: str, today: Optional[date] = None
) -> Optional[str]:
    """Return the *effective* AIRAC package root, not a future edition.

    The Colombia portal lists the current issue, the next issue and archived
    issues on the same page.  Choosing the newest folder would select a
    partially populated future AIRAC (A74 links 404 while A73 works).  We
    prefer the link inside the "Currently Effective Issue" section and fall
    back to the latest package that has already taken effect.
    """
    candidates = []
    for _, href in HREF_RE.findall(index_html or ""):
        if "index.html" not in href.lower():
            continue
        match = PKG_DATE_RE.search(href)
        if not match:
            continue
        try:
            package_date = date(*(int(part) for part in match.groups()))
        except ValueError:
            continue
        candidates.append((package_date, href))
    if not candidates:
        return None

    start = EFFECTIVE_MARK_RE.search(index_html or "")
    if start:
        following = NEXT_MARK_RE.search(index_html, start.end())
        section = index_html[start.end():following.start() if following else len(index_html)]
        for package_date, href in candidates:
            if href in section:
                return _package_root(href, index_url)

    current = today or date.today()
    effective = [item for item in candidates if item[0] <= current]
    if not effective:
        effective = candidates
    return _package_root(max(effective, key=lambda item: item[0])[1], index_url)


def parse_menu(menu_html: str) -> Dict[str, str]:
    """Map ICAO code → AD page file name, preferring the English variant."""
    mapping: Dict[str, str] = {}
    for _, href in HREF_RE.findall(menu_html):
        match = AD_HREF_RE.search(href)
        if not match:
            continue
        icao = match.group(1)
        base = href.split("#", 1)[0]
        if not base.lower().endswith(".html"):
            continue
        current = mapping.get(icao)
        if current is None or ("-en-US" in base and "-en-US" not in current):
            mapping[icao] = base
    return mapping


def _fallback_name(filename: str, icao: str) -> str:
    base = filename.rsplit(".", 1)[0]
    base = re.sub(r"^\d+\s+", "", base)
    if icao and base.upper().startswith(icao):
        base = base[len(icao):]
    base = base.replace("_", " ").replace("-", " ")
    return " ".join(base.split())


def classify_chart(description: str, filename: str) -> Optional[str]:
    match = CO_TYPE_RE.search(filename)
    if match:
        token = match.group(1).upper()
        return CO_TYPE_MAP.get(token, token)
    match = CO_DESC_RE.match(description or "")
    if match:
        token = match.group(1).upper()
        return CO_TYPE_MAP.get(token, token)
    return classify(f"{description} {filename}") or None


def parse_ad_page(page: str, ad_url: str, icao: str) -> List[Chart]:
    """Parse an IDS AIRNAV AD page into charts."""
    charts: List[Chart] = []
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
        href = ""
        for candidate in PDF_RE.findall(block):
            if "/old/" not in candidate:
                href = candidate
                break
        if not href:
            continue
        filename = href.rsplit("/", 1)[-1]
        cells = TD_RE.findall(block)
        description = clean(cells[0]) if cells else ""
        chart_type = classify_chart(description, filename)
        if not chart_type:
            continue
        url = urljoin(ad_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=filename,
                name=description or _fallback_name(filename, icao),
                type=chart_type,
                url=url,
                source="co_aerocivil",
            )
        )
    return charts


class CoAerocivilProvider(ChartProvider):
    name = "co_aerocivil"
    label = "AIP Colombia (Aerocivil)"
    root_ttl = 3600.0
    menu_ttl = 6 * 3600.0
    page_ttl = 3600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = self.config.get("index_url", INDEX_URL)
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._menu: Dict[str, str] = {}
        self._menu_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith("SK")

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        try:
            response = await client.get(
                self.index_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._root
        if response.status_code == 200:
            root = _root_from_index(response.text, self.index_url)
            if root:
                self._root = root
                self._root_fetched = now
        return self._root

    async def _menu_cached(self, client: httpx.AsyncClient, root: str) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.menu_ttl:
            return self._menu
        try:
            response = await client.get(
                urljoin(root, "eAIP/menu.html"), headers=DEFAULT_HEADERS, timeout=90
            )
        except httpx.HTTPError:
            return self._menu
        if response.status_code == 200:
            self._menu = parse_menu(response.text)
            self._menu_fetched = now
        return self._menu

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.page_ttl:
            return cached[1]
        response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        if response.status_code != 200:
            return None
        self._pages[url] = (now, response.text)
        return response.text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        menu = await self._menu_cached(client, root)
        ad_name = menu.get(icao)
        if not ad_name:
            return []
        page = await self._page_cached(client, urljoin(root, "eAIP/" + ad_name))
        if not page:
            return []
        return parse_ad_page(page, urljoin(root, "eAIP/" + ad_name), icao)
