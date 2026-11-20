"""Kazakhstan charts (ANS Kazakhstan eAIP).

The Kazakh AIP is published by "Kazaeronavigatsia" (ANS KZ) as an
ICAO-standard eAIP HTML package at ``https://www.ans.kz/AIP/eAIP/``. The public
page ``https://www.ans.kz/en/ais/eaip`` lists the editions
(``<YYYY-MM-DD>-AIRAC/``), each containing ``html/index-en-GB.html``.

Unlike most eAIP portals, the AD 2 pages put the chart description in one table
row and the PDF link in the *following* row, and the file names are generic
(``UAAA AD 2.24.1.pdf``). The chart type is therefore taken from the description
of the preceding row via :func:`eaip.classify` (which also yields the runway for
the drill-down).

Only a browser ``User-Agent`` is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean, pretty_name

INDEX_URL = "https://www.ans.kz/en/ais/eaip"
EDITION_RE = re.compile(r"https://www\.ans\.kz/AIP/eAIP/(\d{4}-\d{2}-\d{2})-AIRAC/")
TR_RE = re.compile(r"<tr.*?</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)


class KzAnsProvider(EAIPProvider):
    name = "kz_ans"
    label = "AIP Kazakhstan (ANS KZ)"
    country_tag = "UA"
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
        return icao.startswith("UA")

    def ad_page_url(self, root: str, icao: str) -> str:
        tag = self.country_tag or icao[:2]
        return (
            f"{root}eAIP/{tag}-{self.AD_SECTION}{self.ad_glue}{icao}-en-GB.html"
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
        for stamp in EDITION_RE.findall(response.text):
            try:
                eff = datetime.strptime(stamp, "%Y-%m-%d").date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, f"{stamp}-AIRAC"
        if not best:
            return None
        return f"https://www.ans.kz/AIP/eAIP/{best}/html/"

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
        return self._parse(page, url, icao)

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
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
            desc = " ".join(x for x in cells if x)
            if not href:
                if desc and not re.match(r"^AD 2\.?\d", desc) and icao not in desc:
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
            name = prev_desc or pretty_name("", filename, icao)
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
