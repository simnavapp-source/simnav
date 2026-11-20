"""Oman eAIP charts (CAA Oman AIM).

The Civil Aviation Authority of Oman publishes a public eAIP package at
https://aim.caa.gov.om/eAIP_Oman/ (IDS/eAIS style). The package frameset points
at the currently effective edition (final/<date>/html). The eAIP menu
(eAIP/menu-en-GB.html) links aerodrome AD 2 pages, and those pages expose
official chart PDFs under .../html/Document/<ICAO>/... . Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urldefrag, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aim.caa.gov.om/eAIP_Oman/"
EDITION_RE = re.compile(r'["\'](final/[^"\']+/html/)', re.IGNORECASE)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


def _classify(filename: str) -> str:
    low = f" {unquote(filename or '').lower().replace('-', ' ').replace('_', ' ')} "
    if 'parking' in low or 'docking' in low or 'apdc' in low:
        return 'APDC'
    if ('aerodrome chart' in low or 'ad chart' in low) and 'obstacle' not in low and 'ground' not in low:
        return 'ADC'
    if 'ground movement' in low or 'aerodrome ground' in low:
        return 'ADC'
    if ' sid ' in low or 'departure' in low or low.strip().startswith('sid'):
        return 'SID'
    if ' star ' in low or 'arrival' in low or low.strip().startswith('star'):
        return 'STAR'
    if any(k in low for k in (' approach', ' iac ', ' ils', ' vor', ' rnp', ' rnav', ' gnss', 'instrument', 'lnav', ' loc ')) \
            and 'departure' not in low and 'sid' not in low and 'star' not in low:
        return 'IAC'
    if 'visual' in low or ' vfr ' in low or ' vac ' in low:
        return 'VAC'
    return 'OTHER'


def _runway(filename: str) -> str:
    m = re.search(r'\bRWY\s*(\d{2}[LRC]?)(?:\s*[/-]\s*\d{2}[LRC]?)*\b', filename or '', re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r'\b(\d{2}[LRC]?)\s*[/-]\s*\d{2}[LRC]?\b', filename or '')
    if m:
        return m.group(1).upper()
    return ''


class OmCaaProvider(ChartProvider):
    name = 'om_caa'
    label = 'eAIP Oman (CAA)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get('index_url') or self.config.get('default_url') or DEFAULT_URL)
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('OO')

    async def _edition_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._edition and (now - self._edition_fetched) < self.cache_seconds:
            return self._edition
        try:
            r = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._edition
        if r.status_code != 200:
            return self._edition
        m = EDITION_RE.search(r.text)
        if not m:
            return self._edition
        self._edition = urljoin(str(r.url), m.group(1))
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
        menu_url = urljoin(edition, 'eAIP/menu-en-GB.html')
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pat = re.compile(r'href=["\']([^"\']*AD-2\.' + re.escape(icao) + r'-en-GB\.html[^"\']*)["\']', re.IGNORECASE)
        m = pat.search(menu)
        if not m:
            return None
        href, _ = urldefrag(m.group(1))
        return urljoin(menu_url, href)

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
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad2, href)
            if url in seen:
                continue
            seen.add(url)
            filename = href.rsplit('/', 1)[-1]
            try:
                fname = unquote(filename)
            except Exception:
                fname = filename
            charts.append(
                Chart(
                    id=f'{self.name}-{icao}-{fname}',
                    name=fname.rsplit('.', 1)[0] if '.' in fname else fname,
                    type=_classify(fname),
                    url=url,
                    source=self.name,
                    runway=_runway(fname),
                )
            )
        return charts
