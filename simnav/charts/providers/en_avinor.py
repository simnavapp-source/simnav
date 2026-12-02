"""Norway charts (Avinor eAIP Norge).

The Norwegian AIP is published as an eAIP HTML package by Avinor. The public
entry point is the eAIP history page::

    https://aim-prod.avinor.no/no/AIP/View/Index/<id>/history-no-NO.html

which links the currently effective edition as
``<YYYY-MM-DD>-AIRAC/html/index-no-NO.html``. Each aerodrome page is
``eAIP/EN-AD-2.<ICAO>-<lang>.html`` and the plates are PDFs named by an internal
numeric identifier (``../../graphics/<id>.pdf``) — so the chart type and runway
must be derived from the table description (``Aerodrome Chart``,
``ILS Y or LOC Y RWY 01R``, ``Standard Departure Chart …`` …).

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

INDEX_URL = "https://aim-prod.avinor.no/no/AIP/View/Index/156/history-no-NO.html"

TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
EDITION_RE = re.compile(r'href="([^"]*?-AIRAC/html/index-no-NO\.html)"')
RUNWAY_RE = re.compile(r"\bRWY\s*(\d{2}[LRC]?)\b", re.IGNORECASE)


def clean(text: str) -> str:
    import html as _html

    text = TAG_RE.sub(" ", text or "")
    text = _html.unescape(text)
    return " ".join(text.split())


# Description-first classification (Norwegian PDFs carry no type token).
def classify_en(text: str) -> str:
    t = (text or "").lower()
    if not t:
        return ""
    if "ground movement" in t or "hot spot" in t:
        return "AGMC"
    if "parking" in t or "docking" in t or "stands" in t:
        return "PDC"
    if "obstacle" in t:
        return "AOC"
    if "terrain" in t or "precision approach terrain" in t:
        return "OTHER"
    if "de-ice" in t or "deice" in t or "intersection take-off" in t:
        return "OTHER"
    if "visual approach" in t:
        return "VAC"
    if (
        "ils" in t
        or "loc " in t
        or "loc y" in t
        or "loc x" in t
        or "rnp" in t
        or "vor" in t
        or "ndb" in t
        or "instrument approach" in t
        or "approach chart" in t
    ):
        return "IAC"
    if "arrival" in t or "star" in t:
        return "STAR"
    if "departure" in t or "sid" in t:
        return "SID"
    if "route" in t:  # route clearance charts / ATS routes
        return "OTHER"
    if "aerodrome chart" in t or "airport chart" in t or "heliport chart" in t:
        return "ADC"
    return ""


def runway_of(text: str) -> str:
    m = RUNWAY_RE.search(text or "")
    return m.group(1).upper() if m else ""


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
        chart_type = classify_en(description)
        if not chart_type:
            continue
        runway = runway_of(description)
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
                runway=runway,
            )
        )
    return charts


class EnAvinorProvider(ChartProvider):
    name = "en_avinor"
    label = "AIP Norway (Avinor)"
    country_tag = "EN"
    derive_runway = False

    page_ttl = 21600.0
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._pages = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("EN")

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        # config.json keeps the approved five profiles and may still point to
        # the retired Index/155 endpoint. Fall back to the current public index
        # instead of losing Norway when that stale URL is 403.
        candidates = [self.index_url]
        if self.index_url != INDEX_URL:
            candidates.append(INDEX_URL)
        for url in candidates:
            try:
                response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45)
            except httpx.HTTPError:
                continue
            if response.status_code != 200:
                continue
            edition = EDITION_RE.search(response.text)
            if edition:
                self._root = urljoin(
                    url, edition.group(1).replace("index-no-NO.html", "")
                )
                self._root_fetched = now
                return self._root
        return self._root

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
        url = urljoin(root, f"eAIP/EN-AD-2.{icao}-en-GB.html")
        page = await self._page_cached(client, url)
        if not page:
            page = await self._page_cached(
                client, urljoin(root, f"eAIP/EN-AD-2.{icao}-no-NO.html")
            )
        if not page:
            return []
        return parse_ad_page(page, url, self.name)
