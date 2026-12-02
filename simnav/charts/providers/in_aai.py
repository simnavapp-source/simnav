"""AAI (India) eAIP chart provider.

The Airports Authority of India publishes the national AIP as an eAIP HTML
package hosted at ``aim-india.aai.aero/eaip/``. The package root is a frameset
whose menu (``eAIP/Menu-en-GB.html``) links one page per aerodrome::

    <a href='IN-AD 2.1VABB-en-GB.html' id='AD 2.1VABB' ...>VABB/Mumbai</a>

The AD page itself carries the aerodrome data, and embeds the **chart lists** as
iframes::

    <IFRAME src='AD 2.1VABB_BChart.html' ...>
    <IFRAME src='AD 2.1VABB_TChart.html' ...>

Each of those lists one PDF per chart, whose file name encodes the type and the
runway(s), e.g. ``VABB-ILS-RWY-09.pdf``, ``VABB-RNP-Y-RWY-14.pdf``,
``VABB-PDC-APRON-A.pdf``. The PDFs live next to the list (relative links) and are
published openly, so the SimNav serves them through its local proxy.

The country has no AIRAC cycle in the path (a versioned folder such as
``eaip-v2-09-2026``). The newest published edition is discovered from the AAI
home page, which lists every package with its effective date.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

HOME_URL = "https://aim-india.aai.aero/"
DEFAULT_BASE = "https://aim-india.aai.aero/eaip/"
TAG_RE = re.compile(r"<[^>]+>")
# Any published package root, e.g. .../eaip/eaip-v2-09-2026/index-en-GB.html
ROOT_RE = re.compile(
    r"/eaip/eaip-v[\d-]+-(?:\d{4})/index-en-GB\.html", re.IGNORECASE
)
DATE_RE = re.compile(
    r"Effective\s+Date:\s*(\d{1,2})\s+([A-Z]{3})\s+(\d{4})", re.IGNORECASE
)
MENU_AD_RE = re.compile(
    r"href='(IN-AD 2\.1([A-Z0-9]{4})-en-GB\.html)'", re.IGNORECASE
)
IFRAME_RE = re.compile(
    r"<iframe[^>]+src='([^']+?\.html)'", re.IGNORECASE
)
PDF_RE = re.compile(r"href='([^']+?\.pdf)'", re.IGNORECASE)
RUNWAY_RE = re.compile(r"RWY-(\d{2}[LRC]?)(?:-(\d{2}[LRC]?))?", re.IGNORECASE)
COVER_DATE_RE = re.compile(
    r"Currently\s+Effective\s+Issue.*?(\d{1,2})\s+([A-Z]{3})\s+(\d{4})",
    re.IGNORECASE | re.DOTALL,
)

MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}


def _clean(text: str) -> str:
    text = TAG_RE.sub("", text or "")
    return " ".join(html.unescape(text).split())


ICAO_PREFIX_RE = re.compile(r"^[A-Z]{4}-")


def classify_in(name: str) -> str:
    """Map an AAI chart file name to a SimNav chart type."""
    t = (name or "").upper()
    t = t[:-4] if t.endswith(".PDF") else t
    t = ICAO_PREFIX_RE.sub("", t)
    if t.startswith("ADC"):
        return "ADC"
    if t.startswith(("GMC", "HOT SPOT")) or "-GMC-" in t:
        return "AGMC"
    if t.startswith(("PDC", "PB")):
        return "PDC"
    if t.startswith("AOCT"):
        return "AOC"
    if any(t.startswith(p) for p in ("ILS", "VOR", "RNP", "LDA", "LOC", "NDB")):
        return "IAC"
    if t.startswith(("SID", "DP")):
        return "SID"
    if t.startswith(("STAR", "ARR")):
        return "STAR"
    if t.startswith("VAC"):
        return "VAC"
    return "OTHER"


def runway_from_name(name: str) -> str:
    """Return the runway end from an AAI chart name, or "" when not a single one.

    ``VABB-ILS-RWY-09.pdf`` → "09"; files covering several ends
    (``RWY-09-27-14-32``) return "" so the UI groups them at the category level.
    """
    ends = []
    for match in RUNWAY_RE.finditer(name or ""):
        for group in match.groups():
            if group:
                ends.append(group.upper())
    unique = {e for e in ends if e.isdigit() or e[:-1].isdigit()}
    if len(unique) == 1:
        return unique.pop()
    return ""


def pretty_name(filename: str, icao: str) -> str:
    base = filename.rsplit(".", 1)[0]
    if icao and base.upper().startswith(icao.upper()):
        base = base[len(icao):]
    base = base.strip("-_ ").replace("-", " ").replace("_", " ")
    return " ".join(base.split()) or filename


def parse_chart_page(page: str, page_url: str, source: str, icao: str) -> List[Chart]:
    """Parse an AAI ``_BChart``/``_TChart`` list into charts."""
    charts: List[Chart] = []
    seen = set()
    for href in PDF_RE.findall(page):
        filename = href.rsplit("/", 1)[-1]
        if not filename.lower().endswith(".pdf"):
            continue
        url = urljoin(page_url, href)
        if url in seen:
            continue
        seen.add(url)
        chart_type = classify_in(filename)
        runway = runway_from_name(filename)
        charts.append(
            Chart(
                id=filename,
                name=pretty_name(filename, icao),
                type=chart_type,
                url=url,
                source=source,
                runway=runway,
            )
        )
    return charts


def parse_menu(menu_html: str) -> Dict[str, str]:
    """Map ICAO → AD page file name from the eAIP menu."""
    out: Dict[str, str] = {}
    for href, icao in MENU_AD_RE.findall(menu_html):
        out.setdefault(icao.upper(), href)
    return out


def select_root(home_html: str, today: str) -> Optional[str]:
    """Pick the newest published package not effective in the future."""
    candidates = []
    for match in ROOT_RE.finditer(home_html):
        path = match.group(0)
        # Look ahead for the effective date in the same anchor.
        tail = home_html[match.end(): match.end() + 200]
        date_match = DATE_RE.search(tail)
        if date_match:
            day, mon, year = date_match.groups()
            try:
                iso = f"{int(year):04d}-{MONTHS[mon.upper()]:02d}-{int(day):02d}"
            except (KeyError, ValueError):
                continue
        else:
            iso = "0000-00-00"
        candidates.append((iso, path))
    if not candidates:
        return None
    candidates.sort()
    past = [p for iso, p in candidates if iso <= today and iso != "0000-00-00"]
    chosen = past[-1] if past else candidates[-1][1]
    return chosen


class InAaiProvider(ChartProvider):
    name = "in_aai"
    label = "eAIP Índia (AAI)"
    # File names use "RWY-09" tokens, so let the service group by the parsed runway.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.home_url = self.config.get("home_url", HOME_URL)
        self.base_url = str(self.config.get("base_url") or DEFAULT_BASE)
        self.root_ttl = float(self.config.get("cache_seconds", 6 * 3600))
        self.page_ttl = 6 * 3600.0
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._menu: Optional[Dict[str, str]] = None
        self._menu_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("V")

    @staticmethod
    def _months(count: int = 12):
        now = time.gmtime()
        year, month = now.tm_year, now.tm_mon
        for _ in range(count):
            yield year, month
            month -= 1
            if month == 0:
                month = 12
                year -= 1

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        today = time.strftime("%Y-%m-%d", time.gmtime())

        # Legacy landing page (kept for older mirrors that still list packages).
        try:
            response = await client.get(
                self.home_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            response = None
        if response is not None and response.status_code == 200:
            found = select_root(response.text, today)
            if found:
                self._root = urljoin(self.home_url, found)
                self._root_fetched = now
                return self._root

        # The current site is a SPA, but the eAIP package folders remain public.
        # Folder months match the effective month (eaip-v2-11-2026 = 26 NOV 2026).
        best_url = None
        best_date = ""
        for year, month in self._months():
            index_url = urljoin(
                self.base_url, f"eaip-v2-{month:02d}-{year}/index-en-GB.html"
            )
            try:
                index = await client.get(
                    index_url, headers=DEFAULT_HEADERS, timeout=45
                )
            except httpx.HTTPError:
                continue
            if index.status_code != 200 or "eAIS Package" not in index.text:
                continue
            effective = ""
            try:
                cover = await client.get(
                    urljoin(index_url, "Cover-body-en-GB.html"),
                    headers=DEFAULT_HEADERS,
                    timeout=45,
                )
            except httpx.HTTPError:
                cover = None
            if cover is not None and cover.status_code == 200:
                match = COVER_DATE_RE.search(cover.text)
                if match:
                    day, mon, year_text = match.groups()
                    try:
                        effective = (
                            f"{int(year_text):04d}-"
                            f"{MONTHS[mon.upper()]:02d}-{int(day):02d}"
                        )
                    except (KeyError, ValueError):
                        effective = ""
            if effective and effective > today:
                continue
            if best_url is None or (effective and effective > best_date):
                best_url = index_url
                best_date = effective
        if best_url:
            self._root = best_url
            self._root_fetched = now
        return self._root

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.page_ttl:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        self._pages[url] = (now, response.text)
        return response.text

    async def _menu_cached(
        self, client: httpx.AsyncClient, root: str
    ) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu is not None and (now - self._menu_fetched) < self.page_ttl:
            return self._menu
        menu_url = urljoin(root, "eAIP/Menu-en-GB.html")
        page = await self._page_cached(client, menu_url)
        if page:
            self._menu = parse_menu(page)
            self._menu_fetched = now
        return self._menu or {}

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        menu = await self._menu_cached(client, root)
        ad_name = menu.get(icao)
        if not ad_name:
            return []
        ad_url = urljoin(root, "eAIP/" + ad_name)
        ad_page = await self._page_cached(client, ad_url)
        if not ad_page:
            return []
        charts: List[Chart] = []
        seen = set()
        for iframe_src in IFRAME_RE.findall(ad_page):
            if "Chart" not in iframe_src:
                continue
            list_url = urljoin(ad_url, iframe_src)
            list_page = await self._page_cached(client, list_url)
            if not list_page:
                continue
            for chart in parse_chart_page(list_page, list_url, self.name, icao):
                if chart.url in seen:
                    continue
                seen.add(chart.url)
                charts.append(chart)
        return charts
