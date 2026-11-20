"""Finland charts (AIS Finland / ANS Finland eAIP).

The Finnish AIP is published as an eAIP HTML package. The public history page is::

    https://www.ais.fi/eaip/

listing the effective and historical editions; the current one is a folder such
as ``01 OCT 2026_2026_10_01/``. Its aerodrome page has a space-bearing file name
(``eAIP/EF-AD 2 <ICAO> - <NAME> 1-fi-FI.html``) — the ICAO→name mapping is read
from the eAIP menu (``eAIP/menu.html``). The plates are individual PDFs named
``EF_AD_2_<ICAO>_<RWY>_<TYPE>.pdf`` so both the runway and the chart type come
from the file name (``ILS``/``RNP``/``VOR`` → IAC, ``SIDR`` → SID, ``STAR`` →
STAR, ``AOC`` → obstacle, ``PATC`` → terrain …).

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import quote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

HISTORY_URL = "https://www.ais.fi/eaip/"

EDITION_RE = re.compile(r'href="([^"]+_20\d\d_\d\d_\d\d)\\index\.html"', re.IGNORECASE)
MENU_AD_RE = re.compile(
    r"href='(EF-AD 2 ([A-Z]{4}) - [^']+? 1-fi-FI\.html)", re.IGNORECASE
)
TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
NAME_RE = re.compile(r"EF_AD_2_[A-Z]{4}_(.+?)\.pdf$", re.IGNORECASE)

# File-name suffix → SimNav chart type.
SUFFIX_MAP = {
    "ILSY": "IAC",
    "ILSZ": "IAC",
    "ILS": "IAC",
    "RNP": "IAC",
    "VOR": "IAC",
    "NDB": "IAC",
    "DB": "IAC",
    "FAS": "IAC",
    "SIDR": "SID",
    "SIDRP": "SID",
    "OMNIDEP": "SID",
    "STAR": "STAR",
    "AOC": "AOC",
    "PATC": "OTHER",
    "LIST": "OTHER",
    "WPT": "OTHER",
    "RTE": "OTHER",
    "ARC": "OTHER",
    "MARK": "OTHER",
    "COPTER": "OTHER",
    "ADC": "ADC",
    "VAC": "VAC",
    "AGMC": "AGMC",
    "GMC": "AGMC",
    "APDC": "APDC",
    "PDC": "PDC",
    "ATCSMAC": "MIN",
}


def _suffix_of(filename: str) -> str:
    """Return the chart-type token of a Finnish plate file name.

    Handles both ``EF_AD_2_EFHK_04L_ILS.pdf`` and ``EF_AD_2_EFHK_ADC.pdf``
    (no runway token), plus trailing serials like ``..._STAR2``/``..._AGMC_A388``
    where the type token is either last or immediately after the ICAO.
    """
    m = NAME_RE.search(filename)
    if not m:
        return ""
    stem = m.group(1).upper()
    tokens = [t for t in re.split(r"[_]", stem) if t]
    # strip a trailing serial digit from the last token (STAR2 → STAR)
    tokens = [re.sub(r"\d+$", "", t) or t for t in tokens]
    for token in reversed(tokens):
        if token in SUFFIX_MAP:
            return token
    for token in tokens:
        if token in SUFFIX_MAP:
            return token
    return ""


def clean(text: str) -> str:
    import html as _html

    text = TAG_RE.sub(" ", text or "")
    text = _html.unescape(text)
    return " ".join(text.split())


def classify_name(filename: str) -> str:
    suffix = _suffix_of(filename)
    if not suffix:
        return ""
    return SUFFIX_MAP.get(suffix, "OTHER")


def runway_from_name(filename: str) -> str:
    """Return the runway end encoded in a plate name, if it is a single one.

    ``EF_AD_2_EFHK_04L_ILS.pdf`` → ``04L``; ``..._04L22R_AOC.pdf`` bundles two
    ends → ``""`` (grouped at the category level in the UI).
    """
    m = NAME_RE.search(filename)
    if not m:
        return ""
    tokens = [t for t in re.split(r"_", m.group(1).upper()) if t]
    suffix = _suffix_of(filename)
    for idx, token in enumerate(tokens):
        if re.sub(r"\d+$", "", token) == suffix:
            preceding = tokens[idx - 1] if idx else ""
            break
    else:
        preceding = ""
    ends = re.findall(r"\d{2}[LRC]?", preceding)
    return ends[0] if len(ends) == 1 else ""


def parse_ad_page(page: str, ad_url: str, source: str) -> List[Chart]:
    charts: List[Chart] = []
    seen = set()
    for block in TR_RE.findall(page):
        hrefs = PDF_RE.findall(block)
        if not hrefs:
            continue
        href = hrefs[0]
        filename = href.rsplit("/", 1)[-1]
        chart_type = classify_name(filename)
        if not chart_type:
            continue
        cells = [clean(c) for c in TD_RE.findall(block)]
        cells = [c for c in cells if c]
        description = cells[0] if cells else ""
        name = f"{description} ({filename})" if description else filename
        url = urljoin(ad_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=filename,
                name=description or filename,
                type=chart_type,
                url=url,
                source=source,
                runway=runway_from_name(filename),
            )
        )
    return charts


class EfAisProvider(ChartProvider):
    name = "ef_ais"
    label = "AIP Finland (AIS Finland)"
    country_tag = "EF"
    derive_runway = False

    page_ttl = 21600.0
    root_ttl = 21600.0
    menu_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or HISTORY_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._menu: Dict[str, str] = {}
        self._menu_fetched = 0.0
        self._pages = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("EF")

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        try:
            response = await client.get(
                self.history_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._root
        if response.status_code != 200:
            return self._root
        best = ""
        best_date = ""
        for folder in EDITION_RE.findall(response.text):
            m = re.search(r"_(\d{4})_(\d{2})_(\d{2})$", folder)
            if not m:
                continue
            date = "".join(m.groups())
            if date > best_date:
                best_date, best = date, folder
        if best:
            self._root = urljoin(self.history_url, best + "/")
            self._root_fetched = now
        return self._root

    async def _menu_cached(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.menu_ttl:
            return self._menu
        root = await self._root_cached(client)
        if not root:
            return self._menu
        try:
            response = await client.get(
                urljoin(root, "eAIP/menu.html"), headers=DEFAULT_HEADERS, timeout=90
            )
        except httpx.HTTPError:
            return self._menu
        if response.status_code == 200:
            found = {}
            for path, icao in MENU_AD_RE.findall(response.text):
                found.setdefault(icao.upper(), path)
            if found:
                self._menu = found
                self._menu_fetched = now
        return self._menu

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
        root = await self._root_cached(client)
        if not root:
            return []
        menu = await self._menu_cached(client)
        path = menu.get(icao)
        if not path:
            return []
        url = urljoin(root + "eAIP/", quote(path))
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_ad_page(page, url, self.name)
