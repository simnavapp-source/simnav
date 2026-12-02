"""Kyrgyzstan eAIP charts (Kyrgyzaeronavigatsia / ANSP).

The Kyrgyz ANSP publishes the national AIP as a public eAIP package. Its root
page lists the editions as ``/eaip/<YYYY-MM-DD>-AIRAC/html`` links, so the
provider selects the newest edition already in force. Each package exposes an
AD 2 page per aerodrome (``eAIP/UC-AD-2.<ICAO>-en-GB.html``) with one PDF per
chart under ``graphics/eAIP/``. No login is required.
"""

import re
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway

DEFAULT_URL = "https://ais.ansp.kg/"
EDITION_RE = re.compile(r"(/eaip/(\d{4}-\d{2}-\d{2})-AIRAC)/html", re.IGNORECASE)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


def _classify(filename: str) -> tuple:
    low = f"_{unquote(filename or '').lower()}_"
    if '_agm' in low or '_apc' in low:
        return 'AGMC', 'Aerodrome Ground Movement and Aircraft Parking Chart'
    if '_aoc_a' in low:
        return 'AOC', 'Aerodrome Obstacle Chart - ICAO Type A'
    if '_aoc_b' in low:
        return 'AOC', 'Aerodrome Obstacle Chart - ICAO Type B'
    if '_aoc' in low:
        return 'AOC', 'Aerodrome Obstacle Chart - ICAO'
    if '_adc' in low:
        return 'ADC', 'Aerodrome Chart - ICAO'
    if '_patc' in low:
        return 'OTHER', 'Precision Approach Terrain Chart - ICAO'
    if '_arc_' in low or low.endswith('_arc_'):
        return 'OTHER', 'Area Chart - ICAO'
    if '_sid' in low:
        return 'SID', 'Standard Departure Chart - Instrument'
    if '_star' in low:
        return 'STAR', 'Standard Arrival Chart - Instrument'
    if '_vac' in low:
        return 'VAC', 'Visual Approach Chart - ICAO'
    for token, label in (
        ('_ils', 'ILS'),
        ('_vor', 'VOR'),
        ('_ndb', 'NDB'),
        ('_rnp', 'RNAV'),
        ('_gnss', 'GNSS'),
        ('_loc', 'LOC'),
        ('_iac', 'IAC'),
    ):
        if token in low:
            return 'IAC', f'Instrument Approach Chart - {label}'
    base = unquote(filename or '')
    name = base.rsplit('.', 1)[0].replace('_', ' ')
    return 'OTHER', name


class KgAnspProvider(ChartProvider):
    name = 'kg_ansp'
    label = 'eAIP Quirguistão (ANSP)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get('index_url') or DEFAULT_URL)
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._root: Optional[str] = None
        self._root_fetched = 0.0
        self._pages = {}

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('UC')

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.cache_seconds:
            return self._root
        try:
            response = await client.get(
                self.index_url, headers=DEFAULT_HEADERS, timeout=60
            )
        except httpx.HTTPError:
            return self._root
        if response.status_code != 200:
            return self._root
        today = datetime.utcnow().date()
        best = None
        best_date = None
        for path, stamp in EDITION_RE.findall(response.text):
            try:
                effective = datetime.strptime(stamp, '%Y-%m-%d').date()
            except ValueError:
                continue
            if effective > today:
                continue
            if best_date is None or effective > best_date:
                best_date, best = effective, path
        if not best:
            return self._root
        self._root = urljoin(str(response.url), best + '/html/')
        self._root_fetched = now
        return self._root

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        self._pages[url] = (now, response.text)
        return response.text

    def _parse(self, page: str, ad_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            if '/old/' in href.lower():
                continue
            url = urljoin(ad_url, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.split('?', 1)[0].rsplit('/', 1)[-1]
            fname = unquote(filename)
            chart_type, title = _classify(fname)
            runway = extract_runway(fname.replace('_', ' ').replace('-', ' '))
            name = title + (f' (RWY {runway})' if runway else '')
            charts.append(
                Chart(
                    id=f'{self.name}-{icao}-{fname}',
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway,
                )
            )
        return charts

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or '').upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        ad_url = urljoin(root, f'eAIP/UC-AD-2.{icao}-en-GB.html')
        page = await self._page_cached(client, ad_url)
        if not page:
            return []
        return self._parse(page, ad_url, icao)
