"""Sweden charts (LFV eAIP, public AIP Sweden).

The Swedish AIP is published as an eAIP HTML package by LFV. The public entry
point is::

    https://aro.lfv.se/content/eaip/default_offline.html

which lists the effective and archived issues; the effective issue is the first
folder (e.g. ``AIP AMDT 1-2026_2026_08_07/``). Its navigation is a Knockout
datasource (``v2/js/datasource.js``) holding the AD→page mapping
(``ES-AD 2 <ICAO> <NAME> 1-en-GB.html``). Each aerodrome page references its
plates as individual PDFs under
``documents/Root/SWEDEN/Charts/AD/<ICAO>/<n>. <FOLDER>/<description>.pdf``.

The chart type is derived from the containing folder (``8. IAC`` →
instrument approach, ``6. SID and STAR`` → departure/arrival …) with the file
name as a fallback (``AD Chart`` → ADC, ``SID`` → SID, ``STAR`` → STAR …).

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

import json
import re
import time
from typing import Dict, List, Optional
from urllib.parse import quote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

OFFLINE_URL = "https://aro.lfv.se/content/eaip/default_offline.html"

ISSUE_RE = re.compile(
    r'href="([^"]+_20\d\d_\d\d_\d\d)\\index-v2\.html"', re.IGNORECASE
)
EFFECTIVE_RE = re.compile(
    r"Currently Effective Issue(.*?)(?:Next Issues|Expired Issues)",
    re.DOTALL | re.IGNORECASE,
)
TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
AD_HREF_RE = re.compile(r"^(ES-AD 2 [A-Z]{4})\b", re.IGNORECASE)

# Folder label → SimNav chart type (folder names carry the primary hint).
FOLDER_MAP = {
    "AD CHART": "ADC",
    "AERODROME CHART": "ADC",
    "GROUND MOVEMENT": "AGMC",
    "PD CHART": "PDC",
    "PARKING": "PDC",
    "AOC": "AOC",
    "OBSTACLE": "AOC",
    "SID": "SID",
    "STAR": "STAR",
    "SID AND STAR": "",  # decided per file name
    "IAC": "IAC",
    "INSTRUMENT APPROACH": "IAC",
    "SMAC": "MIN",
    "SURVEILLANCE MINIMUM ALTITUDE": "MIN",
    "VAC": "VAC",
    "VISUAL": "VAC",
    "AREA CHART": "OTHER",
}

# File-name keyword → SimNav chart type (fallback / override).
NAME_MAP = [
    ("AD CHART", "ADC"),
    ("GROUND MOVEMENT", "AGMC"),
    ("PD CHART", "PDC"),
    ("AOC", "AOC"),
    ("PATC", "OTHER"),
    ("RNAV SID", "SID"),
    ("SID", "SID"),
    ("RNAV STAR", "STAR"),
    ("STAR", "STAR"),
    ("ILS", "IAC"),
    ("LOC", "IAC"),
    ("RNP", "IAC"),
    ("VOR", "IAC"),
    ("NDB", "IAC"),
    ("LPV", "IAC"),
    ("IAC", "IAC"),
    ("SRA", "IAC"),
    ("SMAC", "MIN"),
    ("AREA CHART", "OTHER"),
    ("HOLDING", "OTHER"),
    ("VAC", "VAC"),
]


def clean(text: str) -> str:
    import html as _html

    text = TAG_RE.sub(" ", text or "")
    text = _html.unescape(text)
    return " ".join(text.split())


def classify(href: str, description: str) -> str:
    """Return the charter type from the PDF path and its description."""
    filename = (href or "").rsplit("/", 1)[-1]
    haystack = f"{filename} {description or ''}".upper()
    # Name/description keywords win, since some folders (e.g. "2. AD Chart")
    # also hold PD and ground-movement plates.
    for token, chart_type in NAME_MAP:
        if token in haystack:
            return chart_type
    # Folder segment: ".../AD/ESSA/6. SID and STAR/..." → "SID AND STAR"
    parts = re.split(r"[/\\]", href or "")
    for part in parts:
        m = re.match(r"\d+\.\s*(.+)$", part.strip())
        if m:
            folder = m.group(1).upper()
            if folder in FOLDER_MAP and FOLDER_MAP[folder]:
                return FOLDER_MAP[folder]
    return "OTHER"


def runway_from(description: str, filename: str) -> str:
    """Return a single runway end encoded in the description or file name."""
    ends = set()
    for source in (description or "", filename or ""):
        for m in re.finditer(r"RWY\s*(.+)$", source.upper()):
            for token in re.findall(r"\d{2}[LRC]?", m.group(1)):
                if 1 <= int(token[:2]) <= 36:
                    ends.add(token)
    return ends.pop() if len(ends) == 1 else ""


def parse_ad_page(page: str, ad_url: str, source: str) -> List[Chart]:
    charts: List[Chart] = []
    seen = set()
    for block in TR_RE.findall(page):
        hrefs = PDF_RE.findall(block)
        if not hrefs:
            continue
        href = hrefs[0]
        filename = href.rsplit("/", 1)[-1]
        cells = [clean(c) for c in TD_RE.findall(block)]
        cells = [c for c in cells if c]
        description = cells[0] if cells else ""
        chart_type = classify(href, description)
        if not chart_type:
            continue
        name = description or filename
        url = urljoin(ad_url, href)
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
                runway=runway_from(description, filename),
            )
        )
    return charts


def parse_menu(script: str) -> Dict[str, str]:
    """Return an ICAO→AD page href mapping from the datasource.js contents."""
    text = script.strip()
    prefix = "const DATASOURCE = "
    if prefix in text:
        text = text[text.index(prefix) + len(prefix):]
    text = text.rstrip().rstrip(";").strip()
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    found: Dict[str, str] = {}

    def walk(nodes):
        for node in nodes:
            title = node.get("title") or ""
            href = node.get("href") or ""
            m = AD_HREF_RE.match(title.strip())
            if not m:
                m = AD_HREF_RE.match(href.strip())
            if m and href:
                icao = title.split()[2] if len(title.split()) > 2 else ""
                if re.fullmatch(r"[A-Z]{4}", icao.upper()):
                    found.setdefault(icao.upper(), href.split("#")[0])
            walk(node.get("children") or [])

    for tab in data.get("tabs", []):
        contents = tab.get("contents") or {}
        for lang in contents.values():
            walk(lang.get("menu") or [])
    return found


class EsLfvProvider(ChartProvider):
    name = "es_lfv"
    label = "AIP Sweden (LFV)"
    country_tag = "ES"
    derive_runway = False

    page_ttl = 21600.0
    root_ttl = 21600.0
    menu_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.offline_url = str(self.config.get("offline_url") or OFFLINE_URL)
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
        return icao.startswith("ES")

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        try:
            response = await client.get(
                self.offline_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._root
        if response.status_code != 200:
            return self._root
        section = EFFECTIVE_RE.search(response.text)
        folders = ISSUE_RE.findall(section.group(1) if section else response.text)
        best = ""
        best_date = ""
        for folder in folders:
            m = re.search(r"_(\d{4})_(\d{2})_(\d{2})$", folder)
            if not m:
                continue
            date = "".join(m.groups())
            if not best or date > best_date:
                best_date, best = date, folder
        if not best:
            for folder in ISSUE_RE.findall(response.text):
                m = re.search(r"_(\d{4})_(\d{2})_(\d{2})$", folder)
                if m:
                    best = folder
                    break
        if best:
            self._root = urljoin(self.offline_url, best + "/")
            self._root_fetched = now
        return self._root

    async def _menu_cached(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.menu_ttl:
            return self._menu
        root = await self._root_cached(client)
        if not root:
            return self._menu
        url = urljoin(root, "v2/js/datasource.js")
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=120)
        except httpx.HTTPError:
            return self._menu
        if response.status_code == 200:
            found = parse_menu(response.text)
            if found:
                self._menu = found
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
