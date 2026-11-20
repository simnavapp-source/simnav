"""Base provider for ICAO-standard eAIP HTML portals.

Many states publish their AIP as an "eAIP" HTML package (the layout generated
by common eAIP tooling). Each aerodrome has its own AD 2 page whose table rows
pair a chart description with a PDF link, e.g.::

    <tr id="452409">
      <td>Instrument Approach Chart - ICAO - RWY 20R - ICH ILS/DME</td>
      <td>AD-2-WSSS-IAC-5<div>...
        <a href="../../pdf/SG-AD-2-WSSS-AD-2-WSSS-IAC-5.pdf">...</a>
      </div></td>
    </tr>

The chart type is encoded in the file name token (``-IAC-5``, ``-ADC-2`` …)
and the description carries the runway, so the SimNav runway drill-down works.

Subclasses only need to describe how to locate the current package root and how
to build the AD 2 page URL; parsing and caching live here.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

TAG_RE = re.compile(r"<[^>]+>")
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
TYPE_RE = re.compile(
    r"-(ADC|IAC|SID|STAR|VAC|AOC|AGMC|APDC|PATC|VDC|MIN)-\d", re.IGNORECASE
)

# File-name token → SimNav chart type (unmapped/terrain charts become OTHER).
TYPE_MAP = {
    "ADC": "ADC",
    "IAC": "IAC",
    "SID": "SID",
    "STAR": "STAR",
    "VAC": "VAC",
    "AOC": "AOC",
    "AGMC": "AGMC",
    "APDC": "APDC",
    "MIN": "MIN",
    "PATC": "OTHER",
    "VDC": "OTHER",
}


def clean(text: str) -> str:
    text = TAG_RE.sub("", text or "")
    text = html.unescape(text)
    return " ".join(text.split())


# Fallback classification from the chart description / file name, used when the
# file name does not carry the ``-<TOKEN>-<n>`` convention (some states publish
# descriptive names such as "Aerodrome-Chart-ICAO.pdf"). Order matters.
def classify(text: str) -> str:
    t = (text or "").lower()
    if not t:
        return ""
    if "visual departure" in t:
        return "OTHER"  # Visual departure chart (VDC)
    if "obstacle" in t:
        return "AOC"
    if "terrain" in t:
        return "OTHER"  # Precision approach terrain chart
    if "minimum altitude" in t or "atsmac" in t:
        return "MIN"
    if "hotspot" in t or "ground movement" in t:
        return "AGMC"
    if re.search(r"\bstands?\b", t) or "parking" in t or "docking" in t:
        return "PDC"
    if "visual approach" in t:
        return "VAC"
    if "instrument approach" in t or "approach chart" in t:
        return "IAC"
    if "arrival" in t:
        return "STAR"
    if "departure" in t:
        return "SID"
    if "area chart" in t or "arc" == t.strip() or re.search(r"\barc\b", t):
        # ARC can mean Area Chart in some AIPs; avoid false positives? keep specific
        if "area" in t or "arc" in re.findall(r"\barc\b", t) and "approach" not in t:
            return "OTHER" if "area" in t else "OTHER"
    if "joining" in t:
        return "OTHER"
    if "aerodrome chart" in t or "airport chart" in t or "heliport chart" in t:
        return "ADC"
    # token-style hints (e.g. filenames like "... ADC.pdf", "... IAC ILS...")
    for tok, ctype in [(" IAC ", "IAC"), (" SID ", "SID"), (" STAR ", "STAR"),
                        (" ADC", "ADC"), (" AOC", "AOC"), (" VAC", "VAC"),
                        (" AGMC", "AGMC"), (" APDC", "APDC"), (" PDC", "PDC"),
                        (" MIN", "MIN")]:
        if tok in f" {t} ":
            return ctype
    return ""


def pretty_name(description: str, filename: str, icao: str) -> str:
    """Human chart title, falling back to the file name when the cell is a code."""
    if description and not re.match(r"^AD-?2-", description, re.IGNORECASE):
        return description
    base = filename.rsplit(".", 1)[0]
    if icao and icao in base:
        base = base.split(icao, 1)[-1]
    base = base.strip("-_ ").replace("-", " ").replace("_", " ")
    return " ".join(base.split()) or description or filename


def _best_description(cells: List[str]) -> str:
    texts = [clean(c) for c in cells if clean(c)]
    if not texts:
        return ""
    # Skip leading short numeric/index cells (e.g. "1.", "10)", "A").
    for t in texts:
        if len(t) <= 4 and re.fullmatch(r"[\d\.\)\(\-A-Za-z]+", t):
            continue
        return t
    return texts[0]


def parse_ad_page(page: str, ad_url: str, source: str, icao: str = "") -> List[Chart]:
    """Parse an eAIP AD 2 page into charts (skipping archived ``/old/`` links)."""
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
        description = _best_description(cells) if cells else ""
        token = TYPE_RE.search(href)
        if token:
            chart_type = TYPE_MAP.get(token.group(1).upper(), "OTHER")
        else:
            chart_type = classify(f"{description} {' '.join(clean(c) for c in cells)} {filename}")
            if not chart_type:
                continue
        name = pretty_name(description, filename, icao)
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
            )
        )
    return charts


class EAIPProvider(ChartProvider):
    """Shared behaviour for eAIP HTML portals."""

    name = "eaip"
    label = "eAIP"
    country_tag = ""
    AD_SECTION = "AD-2"
    ad_glue = "-"
    page_ttl = 3600.0
    root_ttl = 3600.0

    def __init__(self, config=None):
        super().__init__(config)
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return True

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        """Return the HTML package root (…/html/index-en-GB.html) or None."""
        raise NotImplementedError

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.root_ttl:
            return self._root
        try:
            root = await self._discover_root(client)
        except httpx.HTTPError:
            return self._root
        if root:
            self._root = root
            self._root_fetched = now
        return self._root

    def ad_page_url(self, root: str, icao: str) -> str:
        tag = self.country_tag or icao[:2]
        return urljoin(
            root, f"eAIP/{tag}-{self.AD_SECTION}{self.ad_glue}{icao}-en-GB.html"
        )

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
        icao = icao.upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_ad_page(page, url, self.name, icao)
