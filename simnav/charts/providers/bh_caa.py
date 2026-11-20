"""Bahrain eAIP charts (Ministry of Transportation and Telecommunications / AIM).

Bahrain AIM publishes a public eAIP package at
https://aim.mtt.gov.bh/eaip (editions such as 2026-11-26-AIRAC). The package
index points at a toc frameset whose navigation frame is
eAIP/OB-menu-en-BH.html. Aerodrome AD 2 pages (eAIP/OB-AD-2.<ICAO>-en-BH.html)
contain a "CHARTS RELATED TO AN AERODROME" table where each chart title is
followed by a direct PDF link under .../graphics/. Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aim.mtt.gov.bh/eaip"
INDEX_RE = re.compile(r'href=["\']([^"\']*index-en-BH\.html[^"\']*)["\']', re.IGNORECASE)
ROW_RE = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.IGNORECASE | re.DOTALL)
P_RE = re.compile(r'<p\b[^>]*>(.*?)</p>', re.IGNORECASE | re.DOTALL)
LINK_RE = re.compile(r'<a\b[^>]*href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
TAG_RE = re.compile(r'<[^>]+>')


def _text(value: str) -> str:
    return re.sub(r'\s+', ' ', TAG_RE.sub(' ', value or '')).strip()


def _classify(name: str) -> str:
    low = f" {_text(name).lower().replace('-', ' ').replace('_', ' ')} "
    if 'parking' in low or 'docking' in low or 'apdc' in low:
        return 'APDC'
    if ('aerodrome' in low and 'chart' in low and 'obstacle' not in low and 'terrain' not in low
            and 'ground movement' not in low):
        return 'ADC'
    if 'ground movement' in low or 'aerodrome ground' in low:
        return 'ADC'
    if ' sid ' in low or 'departure' in low:
        return 'SID'
    if ' star ' in low or 'arrival' in low:
        return 'STAR'
    if any(k in low for k in (' approach', ' iac ', ' ils', ' vor', ' rnp', ' rnav', ' gnss',
                              'instrument', 'lnav', ' loc ', ' ndb')) \
            and 'departure' not in low and 'sid' not in low and 'star' not in low:
        return 'IAC'
    if 'visual' in low or ' vfr ' in low or ' vac ' in low:
        return 'VAC'
    return 'OTHER'


def _runway(name: str) -> str:
    m = re.search(r'\bRWY\s*(\d{2}[LRC]?)(?:\s*[/-]\s*\d{2}[LRC]?)*\b', name or '', re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r'\b(\d{2}[LRC]?)\s*[/-]\s*\d{2}[LRC]?\b', name or '')
    if m:
        return m.group(1).upper()
    return ''


class BhCaaProvider(ChartProvider):
    name = 'bh_caa'
    label = 'eAIP Bahrain (MTT/AIM)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get('index_url') or self.config.get('default_url') or DEFAULT_URL)
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('OB')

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
        m = INDEX_RE.search(r.text)
        if not m:
            return self._edition
        index_url = urljoin(str(r.url), m.group(1))
        self._edition = index_url.rsplit('/', 1)[0] + '/'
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
        toc_url = urljoin(edition, 'toc-frameset-en-BH.html')
        toc = await self._page_cached(client, toc_url)
        menu_url = None
        if toc:
            m = re.search(r'src=["\']([^"\']*menu[^"\']*\.html)["\']', toc, re.IGNORECASE)
            if m:
                menu_url = urljoin(toc_url, m.group(1))
        if not menu_url:
            menu_url = urljoin(edition, 'eAIP/OB-menu-en-BH.html')
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pat = re.compile(r'href=["\']([^"\']*AD-2\.' + re.escape(icao) + r'-en-BH\.html[^"\']*)["\']',
                         re.IGNORECASE)
        m = pat.search(menu)
        if not m:
            return None
        return urljoin(menu_url, m.group(1).split('#', 1)[0])

    def _parse(self, html: str, base_url: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        for row in ROW_RE.findall(html or ''):
            link = LINK_RE.search(row)
            if not link:
                continue
            href = link.group(1)
            # keep only individual chart graphics; the combined AD 2 PDF is often unavailable
            if '/graphics/' not in href.lower() and '/chart' not in href.lower():
                continue
            url = urljoin(base_url, href)
            if url in seen:
                continue
            seen.add(url)
            title = ''
            for p in P_RE.findall(row):
                value = _text(p)
                if value:
                    title = value
            filename = href.split('?', 1)[0].rsplit('/', 1)[-1]
            fname = unquote(filename)
            name = title or fname.rsplit('.', 1)[0]
            charts.append(Chart(
                id=f'{self.name}-{icao}-{fname}',
                name=name,
                type=_classify(name),
                url=url,
                source=self.name,
                runway=_runway(name),
            ))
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
