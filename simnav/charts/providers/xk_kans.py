"""Kosovo charts (KANS eAIP).

The Kosovo AIP is published by the Air Navigation Services Agency (KANS) as an
ICAO-standard eAIP HTML package at ``https://www.kans-ks.org/eAIP/``. The public
history page ``default.html`` lists the issues as
``AIRAC AMDT 10-2026_2026_10_01\\index.html`` (backslash separator), each with
``eAIP/BK-menu-en-GB.html``.

The AD 2 page name uses spaces (``BK-AD 2 BKPR-en-GB.html``) instead of the
usual dot glue, and every chart is a row whose title lives in a
``<span class="T2_default">`` immediately followed by the PDF link. Only a
browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://www.kans-ks.org/eAIP/default.html"
BASE = "https://www.kans-ks.org/eAIP/"
EDITION_RE = re.compile(
    r'href="([^"]*?(?P<date>\d{4}_\d{2}_\d{2})\\index\.html)"', re.IGNORECASE
)
TITLE_RE = re.compile(
    r'<span[^>]*class="[^"]*T2_default[^"]*"[^>]*>(.*?)</span>|href="([^"]+\.pdf)"',
    re.DOTALL | re.IGNORECASE,
)


class XkKansProvider(EAIPProvider):
    name = "xk_kans"
    label = "AIP Kosovo (KANS eAIP)"
    country_tag = "BK"
    AD_SECTION = "AD 2"
    ad_glue = " "
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("BK")

    def ad_page_url(self, root: str, icao: str) -> str:
        return urljoin(
            root, f"eAIP/{self.country_tag}-{self.AD_SECTION} {icao}-en-GB.html"
        )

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
                best_date, best = eff, match.group(1)
        if not best:
            return None
        href = best.replace("\\", "/")
        return urljoin(BASE, href.rsplit("/", 1)[0] + "/")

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
        title = ""
        for match in TITLE_RE.finditer(page):
            if match.group(1) is not None:
                title = clean(match.group(1))
                continue
            href = match.group(2)
            filename = href.rsplit("/", 1)[-1]
            stem = filename.rsplit(".", 1)[0]
            if stem.upper().startswith("CODES"):
                title = ""
                continue
            label = " ".join(w for w in title.replace("_", " ").split()) or stem.replace(
                "_", " "
            )
            text = f"{title} {stem}".replace("_", " ")
            text = re.sub(r"\bRWY\s*(\d)", r"RWY \1", text, flags=re.IGNORECASE)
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
            title = ""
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
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return self._parse(page, url, icao)
