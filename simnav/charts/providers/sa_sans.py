"""Saudi Arabia eAIP charts (SANS AIM / GACA).

The Saudi Air Navigation Services (SANS) publish the national AIP as a public
IDS/eAIS package. The landing page lists every amendment in the form
``AIRAC AIP AMDT 12_26_2026_11_26/index.html`` (the trailing date is the
effective date), so the provider selects the newest issue already in force.

Each issue is an eAIP package whose menu (``eAIP/menu.html``) links one AD 2
page per aerodrome. Those pages carry the official chart PDFs under
``documents/Root_WePub/...``. No login is required.
"""

import re
import time
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import unquote, urldefrag, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway

DEFAULT_HISTORY = (
    "https://aimss.sans.com.sa/assets/FileManagerFiles/History-en-SA.html"
)
INDEX_RE = re.compile(r'href=["\']([^"\']*index\.html[^"\']*)["\']', re.IGNORECASE)
DATE_RE = re.compile(r"_(\d{4})_(\d{2})_(\d{2})/?index\.html$", re.IGNORECASE)
PDF_RE = re.compile(r'<a\b[^>]+href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


def _classify(text: str) -> str:
    low = f" {unquote(text or '').lower().replace('-', ' ').replace('_', ' ')} "
    if 'obstacle' in low:
        return 'AOC'
    if 'terrain' in low:
        return 'OTHER'
    if 'minimum altitude' in low or 'atsmac' in low:
        return 'MIN'
    if ('ground movement' in low or 'taxi route' in low or 'taxiway' in low
            or 'lighting' in low or 'area of responsibility' in low):
        return 'AGMC'
    if 'parking' in low or 'docking' in low:
        return 'PDC'
    if 'visual approach' in low:
        return 'VAC'
    if 'instrument approach' in low or 'approach chart' in low:
        return 'IAC'
    if 'arrival' in low and 'route' not in low:
        return 'STAR'
    if 'departure' in low and 'route' not in low:
        return 'SID'
    if 'aerodrome chart' in low or 'aerodrome/helicopter chart' in low:
        return 'ADC'
    return 'OTHER'


class SaSansProvider(ChartProvider):
    name = 'sa_sans'
    label = 'eAIP Arábia Saudita (SANS)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(
            self.config.get('history_url') or self.config.get('index_url')
            or DEFAULT_HISTORY
        )
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('OE')

    async def _edition_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._edition and (now - self._edition_fetched) < self.cache_seconds:
            return self._edition
        try:
            r = await client.get(self.history_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._edition
        if r.status_code != 200:
            return self._edition
        today = datetime.utcnow().date()
        best = None
        best_date = None
        for href in INDEX_RE.findall(r.text):
            match = DATE_RE.search(href)
            if not match:
                continue
            try:
                effective = datetime(
                    int(match.group(1)), int(match.group(2)), int(match.group(3))
                ).date()
            except ValueError:
                continue
            if effective > today:
                continue
            if best_date is None or effective > best_date:
                best_date, best = effective, href
        if not best:
            return self._edition
        self._edition = urljoin(str(r.url), best).rsplit('/', 1)[0] + '/'
        self._edition_fetched = now
        return self._edition

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        self._pages[url] = (now, r.text)
        return r.text

    async def _ad2_url(self, client: httpx.AsyncClient, edition: str, icao: str) -> Optional[str]:
        menu_url = urljoin(edition, 'eAIP/menu.html')
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pat = re.compile(
            r'href=["\']([^"\']*AD\s*2[^"\']*' + re.escape(icao)
            + r'[^"\']*\.html[^"\']*)["\']',
            re.IGNORECASE,
        )
        m = pat.search(menu)
        if not m:
            return None
        href, _ = urldefrag(m.group(1))
        return urljoin(menu_url, href)

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad_url, href)
            if '/documents/' not in url.lower():
                continue
            if url in seen:
                continue
            seen.add(url)
            filename = href.split('?', 1)[0].rsplit('/', 1)[-1]
            fname = unquote(filename)
            name = fname.rsplit('.', 1)[0] if '.' in fname else fname
            charts.append(
                Chart(
                    id=f'{self.name}-{icao}-{fname}',
                    name=name,
                    type=_classify(name),
                    url=url,
                    source=self.name,
                    runway=extract_runway(name),
                )
            )
        return charts

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or '').upper()
        if not self.supports(icao):
            return []
        edition = await self._edition_base(client)
        if not edition:
            return []
        ad2 = await self._ad2_url(client, edition, icao)
        if not ad2:
            return []
        page = await self._page_cached(client, ad2)
        if not page:
            return []
        return self._parse(page, ad2, icao)
