"""Armenia charts (ARMATS eAIP).

ARMATS publishes the Armenian AIP as an ICAO-standard eAIP HTML package. The
public page ``https://armats.am/category/eaip/`` lists issues as
``.../html-uploads/<NN>-<YY>-<DDMMMYYYY>/`` (e.g. ``02-26-09JUL2026``), each
with ``html/eAIP/UD-menu-en-GB.html``.

AD 2 pages use a dot glue (``UD-AD-2.<ICAO>-en-GB.html``). Each chart is a
``Figure`` whose title carries both the deleted and inserted amendment text;
only the inserted (``<ins>``) title and the last PDF link (inserted box) are
current. Route-data figures are skipped.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://armats.am/category/eaip/"
BASE = "https://armats.am/wp-content/uploads/html-uploads/"
EDITION_RE = re.compile(
    r"(https://armats\.am/wp-content/uploads/html-uploads/"
    r"\d{2}-\d{2}-(?P<date>\d{2}[A-Z]{3}\d{4})/)"
)
TITLE_RE = re.compile(
    r'<span class="Figure-title">(.*?)</span>\s*<div class="graphic-box',
    re.DOTALL | re.IGNORECASE,
)
INS_RE = re.compile(r"<ins[^>]*>(.*?)</ins>", re.DOTALL | re.IGNORECASE)
DEL_RE = re.compile(r"<del[^>]*>(.*?)</del>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)


class AmArmatsProvider(EAIPProvider):
    name = "am_armats"
    label = "AIP Armenia (ARMATS eAIP)"
    country_tag = "UD"
    AD_SECTION = "AD-2"
    ad_glue = "."
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("UD")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        best = ""
        best_date = None
        for match in EDITION_RE.finditer(response.text):
            try:
                eff = datetime.strptime(match.group("date"), "%d%b%Y").date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, match.group(1)
        if not best:
            return None
        return urljoin(BASE, best.rsplit("/", 2)[-2] + "/html/")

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

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        titles = list(TITLE_RE.finditer(page))
        for index, match in enumerate(titles):
            end = titles[index + 1].start() if index + 1 < len(titles) else len(page)
            hrefs = PDF_RE.findall(page[match.end() : end])
            if not hrefs:
                continue
            block = match.group(1)
            chosen = INS_RE.search(block) or DEL_RE.search(block)
            description = clean(chosen.group(1) if chosen else block)
            low = description.lower()
            if "waypoint" in low or "data/list" in low or "route data" in low:
                continue
            chart_type = classify(description)
            if not chart_type:
                if "chart" not in low:
                    continue
                chart_type = "OTHER"
            href = hrefs[-1]
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            chart = Chart(
                id=href.rsplit("/", 1)[-1],
                name=description,
                type=chart_type,
                url=url,
                source=self.name,
            )
            rwy = extract_runway(description)
            if rwy:
                chart.runway = rwy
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
