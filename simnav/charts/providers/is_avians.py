"""Iceland charts (Avians / Isavia eAIP).

The Icelandic AIP is published as an ICAO-standard eAIP HTML package at
``https://eaip.avians.is/`` (formerly ``eaip.isavia.is``). The landing page lists
the effective packages as ``A_09-2026_2026_10_01/`` where the trailing date is
the AIRAC effective date.

Each aerodrome is split over several AD 2 pages whose names embed the ICAO code
and the aerodrome name (``BI-AD BIKF KEFLAVÍK - KEFLAVIK 5-en-GB.html``). The
``eAIP/menu.html`` table of contents is the only place that maps an ICAO code to
those page names, so it is fetched once and cached. Charts use the same
``<span class="T2_default">`` + PDF-link pairing as the Kosovo package; data
tables (coding tables / waypoint coordinates) are filtered out.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://eaip.avians.is/"
EDITION_RE = re.compile(
    r'href="[^"]*?/(?P<folder>A_\d{2}-\d{4}_(?P<date>\d{4}_\d{2}_\d{2}))/?"',
    re.IGNORECASE,
)
TITLE_RE = re.compile(
    r"<span[^>]*class=['\"][^'\"]*T2_default[^'\"]*['\"][^>]*>(.*?)</span>"
    r"|href=['\"]([^'\"]+\.pdf)['\"]",
    re.DOTALL | re.IGNORECASE,
)
DATA_TITLE_RE = re.compile(
    r"coding\s+table|waypoint\s+coordinates|data\s+list|route\s+data", re.IGNORECASE
)


class IsAviansProvider(EAIPProvider):
    name = "is_avians"
    label = "AIP Iceland (Avians eAIP)"
    country_tag = "BI"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("BI")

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
                eff = datetime.strptime(match.group("date"), "%Y_%m_%d").date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, match.group("folder")
        if not best:
            return None
        return urljoin(self.index_url, best + "/")

    def _ad_pages(self, menu: str, root: str, icao: str) -> List[str]:
        pattern = re.compile(
            r"href='(BI-AD\s+" + re.escape(icao) + r"\b[^'#]*?-en-GB\.html)",
            re.IGNORECASE,
        )
        pages: List[str] = []
        seen = set()
        for href in pattern.findall(menu):
            url = urljoin(root, "eAIP/" + quote(href, safe="/"))
            if url in seen:
                continue
            seen.add(url)
            pages.append(url)
        return pages

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        title = ""
        for match in TITLE_RE.finditer(page):
            if match.group(1) is not None:
                title = clean(match.group(1))
                continue
            href = match.group(2)
            filename = href.rsplit("/", 1)[-1]
            stem = filename.rsplit(".", 1)[0]
            label = " ".join(w for w in title.replace("_", " ").split()) or stem.replace(
                "_", " "
            )
            text = f"{title} {stem}".replace("_", " ")
            text = re.sub(r"\bRWY\s*(\d)", r"RWY \1", text, flags=re.IGNORECASE)
            title = ""
            if DATA_TITLE_RE.search(text):
                continue
            chart_type = classify(text)
            if not chart_type:
                upper = stem.upper()
                if upper.startswith("IAC") or re.search(r"\bIAC\b", text, re.I):
                    chart_type = "IAC"
                elif re.search(r"\bSTAR\b", text, re.I):
                    chart_type = "STAR"
                elif re.search(r"\bSID\b", text, re.I):
                    chart_type = "SID"
                else:
                    chart_type = "OTHER"
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            chart = Chart(
                id=filename,
                name=label,
                type=chart_type,
                url=url,
                source=self.name,
            )
            rwy = extract_runway(text)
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
        menu = await self._page_cached(client, urljoin(root, "eAIP/menu.html"))
        if not menu:
            return []
        charts: List[Chart] = []
        seen = set()
        for page_url in self._ad_pages(menu, root, icao):
            page = await self._page_cached(client, page_url)
            if not page or "T2_default" not in page:
                continue
            for chart in self._parse(page, page_url, icao):
                if chart.url in seen:
                    continue
                seen.add(chart.url)
                charts.append(chart)
        return charts
