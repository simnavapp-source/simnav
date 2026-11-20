"""Hungary charts (HungaroControl eAIP).

HungaroControl publishes the Hungarian AIP as an ICAO-standard eAIP package.
The public index at ``https://ais-en.hungarocontrol.hu/aip/`` lists the
editions as ``./<YYYY-MM-DD>/`` directories; each date directory holds a
frameset whose content root is ``<YYYY-MM-DD>-AIRAC/html/``.

The AD 2 pages do not pair a description with each plate: instead every plate
is listed as a bare link to a PDF whose file name encodes the chart type and
the runway, e.g. ``LH_AD_2_LHBP_SID_13L_en.pdf`` or
``LH_AD_2_LHBP_ILS_OR_LOC_31R_en.pdf``. The chart type is therefore derived
from the file name token via :data:`TYPE_MAP` (instrument approach variants all
map to IAC) and the runway from the ``<TYPE>_<rwy>`` suffix.

Only a browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider

INDEX_URL = "https://ais-en.hungarocontrol.hu/aip/"
EDITION_RE = re.compile(r'href="(\./(\d{4})-(\d{2})-(\d{2})/)"')
CONTENT_RE = re.compile(r'src="([^"]*?-AIRAC/html)/')
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)

TYPE_TOKENS = [
    "ILS_OR_LOC",
    "VOR",
    "RNP",
    "NDB",
    "LOC",
    "LPV",
    "SID",
    "STAR",
    "ADC",
    "PDC",
    "VAC",
    "TAXI",
    "AOCA",
    "PATC",
    "TMA",
    "ATCSMAC",
    "BIRD",
    "HLDG",
]

TYPE_MAP = {
    "ADC": "ADC",
    "PDC": "PDC",
    "SID": "SID",
    "STAR": "STAR",
    "VAC": "VAC",
    "TAXI": "AGMC",
    "AOCA": "AOC",
    "ILS_OR_LOC": "IAC",
    "VOR": "IAC",
    "RNP": "IAC",
    "NDB": "IAC",
    "LOC": "IAC",
    "LPV": "IAC",
    "PATC": "OTHER",
    "TMA": "OTHER",
    "ATCSMAC": "OTHER",
    "BIRD": "OTHER",
    "HLDG": "OTHER",
}


def classify_name(filename: str):
    """Return ``(chart_type, runway)`` from a HungaroControl plate file name."""
    base = filename.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    token = ""
    runway = ""
    for t in TYPE_TOKENS:
        marker = "_" + t + "_"
        idx = base.find(marker)
        if idx < 0 and base.endswith("_" + t):
            token = t
            runway = ""
            break
        if idx >= 0:
            token = t
            rest = base[idx + len(marker):]
            rest = re.sub(r"_?en$", "", rest)
            runway = rest.strip("_")
            break
    chart_type = TYPE_MAP.get(token, "")
    if not chart_type:
        return "", ""
    return chart_type, runway


class HuHcProvider(EAIPProvider):
    name = "hu_hc"
    label = "AIP Hungary (HungaroControl)"
    country_tag = "LH"
    AD_SECTION = "AD-2"
    ad_glue = "."
    lang_suffix = "en-HU"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LH")

    def ad_page_url(self, root: str, icao: str) -> str:
        tag = self.country_tag or icao[:2]
        return (
            f"{root}eAIP/{tag}-{self.AD_SECTION}{self.ad_glue}{icao}-{self.lang_suffix}.html"
        )

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        editions = EDITION_RE.findall(response.text)
        best = ""
        best_date = None
        for href, year, month, day in editions:
            try:
                eff = datetime(int(year), int(month), int(day)).date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, href
        if not best:
            return None
        date_dir = urljoin(self.index_url, best)
        # The date directory is a frameset pointing at the real content root.
        page = await client.get(date_dir, headers=DEFAULT_HEADERS, timeout=45)
        if page.status_code == 200:
            m = CONTENT_RE.search(page.text)
            if m:
                return urljoin(date_dir, m.group(1)) + "/"
        return date_dir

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
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            if "/old/" in href:
                continue
            filename = href.rsplit("/", 1)[-1]
            chart_type, runway = classify_name(filename)
            if not chart_type:
                continue
            abs_url = urljoin(url, href)
            if abs_url in seen:
                continue
            seen.add(abs_url)
            name = self._pretty(filename)
            chart = Chart(
                id=filename,
                name=name,
                type=chart_type,
                url=abs_url,
                source=self.name,
            )
            if runway:
                chart.runway = runway
            else:
                rwy = extract_runway(f"{name} {filename}")
                if rwy:
                    chart.runway = rwy
            charts.append(chart)
        return charts

    @staticmethod
    def _pretty(filename: str) -> str:
        base = filename.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        base = re.sub(r"^LH_AD_2_[A-Z]{4}_", "", base)
        base = re.sub(r"_en$", "", base)
        return base.replace("_", " ").strip() or filename
