"""NATS United Kingdom AIP chart provider (keyless).

NATS publishes the whole UK AIP as an eAIP HTML package hosted on
``aurora.nats.co.uk``. The current AIRAC publication is listed on the NATS
OpenCms AIP page, which links one mobile/HTML package per cycle::

    https://www.aurora.nats.co.uk/htmlAIP/Publications/<date>-AIRAC/html/index-en-GB.html

Every aerodrome has an AD 2 page (``eAIP/EG-AD-2.<ICAO>-en-GB.html``).
Unlike most eAIP generators the chart description and its PDF link live in
*separate* table rows, so this module scans the page in document order pairing
each ``<p>`` title with the next ``graphics/<n>.pdf`` anchor::

    <tr><td><p>AERODROME CHART - ICAO</p></td></tr>
    <tr><td><a href="../../graphics/487994.pdf">AD 2.EGLL-2-1</a>…</td></tr>

Because the graphics file names are opaque numeric IDs (no ``-ADC-`` token),
the chart type is derived from the descriptive title and the runway is only
attached when a single runway end is named ("RWY 27L"), never for pairs
("RWY 09L/R").
"""

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, clean

LISTING_URL = "https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/AIP/"
PUB_RE = re.compile(
    r"https://www\.aurora\.nats\.co\.uk/htmlAIP/Publications/"
    r"(\d{4}-\d{2}-\d{2})-AIRAC/html/index-en-GB\.html"
)
TOKEN_RE = re.compile(
    r'<p[^>]*>([^<]*)</p>'
    r'|<a[^>]+href="([^"]*graphics/(\d+)\.pdf)"[^>]*>([^<]*)</a>',
    re.DOTALL,
)
RUNWAY_PAIR_RE = re.compile(r"(?:RWY|RUNWAY)\s*\d{2}[LRC]?\s*/\s*\d{2}", re.IGNORECASE)
RUNWAY_RE = re.compile(r"(?:RWY|RUNWAY)\s*(\d{2})([LRC]?)", re.IGNORECASE)


def parse_publications(index_html: str) -> Dict[str, str]:
    """Map AIRAC date ("2026-10-01") → eAIP index URL."""
    return {match.group(1): match.group(0) for match in PUB_RE.finditer(index_html)}


def select_publication(publications: Dict[str, str], today: str) -> Optional[str]:
    """Return the newest publication not in the future, else the earliest one."""
    if not publications:
        return None
    dates = sorted(publications)
    past = [date for date in dates if date <= today]
    return publications[past[-1] if past else dates[0]]


def classify_uk(title: str) -> str:
    """Map a NATS chart description to a SimNav chart type (order matters)."""
    t = (title or "").lower()
    if "coding tables" in t:
        return "OTHER"
    if "parking" in t or "docking" in t or "stands" in t:
        return "PDC"
    if "ground movement" in t or "hotspot" in t or "taxiway" in t:
        return "AGMC"
    if "obstacle" in t:
        return "AOC"
    if "terrain" in t:
        return "OTHER"
    if "surveillance minimum altitude" in t:
        return "OTHER"
    if "visual approach" in t:
        return "VAC"
    if "standard departure" in t or "sid" in t:
        return "SID"
    if "standard arrival" in t or "star" in t or "arrival" in t:
        return "STAR"
    if "instrument approach" in t or "initial approach" in t or "approach chart" in t:
        return "IAC"
    if "aerodrome chart" in t or "airport chart" in t or "heliport chart" in t:
        return "ADC"
    return "OTHER"


def runway_from_title(title: str) -> str:
    """Single runway end named in a title, or "" for pairs/every-runway charts."""
    if not title or RUNWAY_PAIR_RE.search(title):
        return ""
    match = RUNWAY_RE.search(title)
    if not match or title[match.end():match.end() + 1] == "/":
        return ""
    return (match.group(1) + match.group(2)).upper()


def parse_uk_ad_page(page: str, base_url: str) -> List[Chart]:
    """Parse a NATS AD 2 page into charts."""
    charts: List[Chart] = []
    seen = set()
    title = ""
    for match in TOKEN_RE.finditer(page):
        if match.group(1) is not None:
            text = clean(match.group(1))
            if text:
                title = text
            continue
        href = match.group(2)
        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        name = title or clean(match.group(4))
        charts.append(
            Chart(
                id=match.group(3) + ".pdf",
                name=name,
                type=classify_uk(name),
                url=url,
                source="uk_nats",
                runway=runway_from_title(name),
            )
        )
    return charts


class UkNatsProvider(EAIPProvider):
    name = "uk_nats"
    label = "AIP Reino Unido (NATS)"
    country_tag = "EG"
    AD_SECTION = "AD-2"
    ad_glue = "."
    derive_runway = False
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.listing_url = self.config.get("listing_url", LISTING_URL)
        self.prefixes = [
            p.upper() for p in self.config.get("restrict_to", ["EG"])
        ]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(prefix) for prefix in self.prefixes)

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        try:
            response = await client.get(
                self.listing_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return select_publication(parse_publications(response.text), today)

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
        return parse_uk_ad_page(page, url)
