"""Bosnia and Herzegovina charts (BHANSA eAIP).

The Bosnian AIP is published by BHANSA as an ICAO-standard eAIP HTML package.
The landing page ``https://eaip.bhansa.gov.ba/`` is a small JS page whose
``updates.json`` lists every issue with its effective date
(``26 NOV 2026`` etc.). Each issue lives at ``<YYYY-MM-DD>-AIRAC/html/`` and
its frameset references ``eAIP/LQ-menu-en-GB.html``.

AD 2 pages use a dot glue (``LQ-AD-2.<ICAO>-en-GB.html``) and per-line chart
descriptions, so the shared :class:`EAIPProvider` parser is reused unchanged.
Only a browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

UPDATES_URL = "https://eaip.bhansa.gov.ba/updates.json"
BASE = "https://eaip.bhansa.gov.ba/"
MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}
EFF_RE = re.compile(r'"effectiveDate"\s*:\s*"([0-9]{1,2})\s+([A-Z]{3})\s+([0-9]{4})"')
TR_RE = re.compile(r"<tr.*?</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)
CODE_RE = re.compile(r"^[A-Z]{4}\s+AD\s+2\.?\d", re.IGNORECASE)


class BaBhansaProvider(EAIPProvider):
    name = "ba_bhansa"
    label = "AIP Bosnia and Herzegovina (BHANSA)"
    country_tag = "LQ"
    AD_SECTION = "AD-2"
    ad_glue = "."
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.updates_url = str(self.config.get("updates_url") or UPDATES_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LQ")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.updates_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        best = ""
        best_date = None
        for day, mon, year in EFF_RE.findall(response.text):
            month = MONTHS.get(mon.upper())
            if not month:
                continue
            try:
                eff = datetime(int(year), month, int(day)).date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, eff.strftime("%Y-%m-%d")
        if not best:
            return None
        return urljoin(BASE, f"{best}-AIRAC/html/")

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
        """Pair each PDF row with the description row directly above it.

        The BHANSA generator puts the section code (``LQSA AD 2.24.08-1``) and
        the chart description in one row, and the PDF link in the next row, so
        the shared single-row parser mis-pairs them.
        """
        charts: List[Chart] = []
        seen = set()
        prev_desc = ""
        for m in TR_RE.finditer(page):
            block = m.group(0)
            href = ""
            for cand in PDF_RE.findall(block):
                if "/old/" not in cand:
                    href = cand
                    break
            cells = [clean(x) for x in TD_RE.findall(block)]
            desc = " ".join(x for x in cells if x and not CODE_RE.match(x))
            if not href:
                if desc:
                    prev_desc = desc
                continue
            filename = href.rsplit("/", 1)[-1]
            chart_type = classify(f"{prev_desc} {filename}")
            if not chart_type:
                continue
            abs_url = urljoin(ad_url, href)
            if abs_url in seen:
                continue
            seen.add(abs_url)
            name = prev_desc or filename
            chart = Chart(
                id=filename,
                name=name,
                type=chart_type,
                url=abs_url,
                source=self.name,
            )
            rwy = extract_runway(name)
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
