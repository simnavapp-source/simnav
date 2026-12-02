"""Turkmenistan AIP charts (CAICA / CAA Turkmenistan).

The Turkmen CAA delegates the AIP to CAICA, which publishes a public AIP at
``http://www.caica.ru/aiptkm/validaip/``. The entry page is a frameset whose
navigation frame (``html/menueng.htm``) is a JavaScript menu. Every aerodrome
has an ``AD 2`` section with ``ItemLink`` entries pointing at one PDF per chart
under ``ad/ad2/<icao>/``. No login is required.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway

DEFAULT_MENU = "http://www.caica.ru/aiptkm/validaip/html/menueng.htm"
ITEM_RE = re.compile(
    r'ItemLink\(\s*["\']([^"\']+)["\']\s*,\s*["\']([^"\']*)["\']\s*\)',
    re.IGNORECASE,
)
LEADING_INDEX_RE = re.compile(r'^\(\s*\d+\s*\)\s*')


def _clean(value: str) -> str:
    return ' '.join(html.unescape(value or '').split())


def _classify(title: str) -> str:
    low = f" {_clean(title).lower().replace('-', ' ').replace('_', ' ')} "
    if 'obstacle' in low:
        return 'AOC'
    if 'terrain' in low:
        return 'OTHER'
    if 'minimum altitude' in low or 'surveillance' in low:
        return 'MIN'
    if 'ground movement' in low or 'parking' in low:
        return 'AGMC'
    if 'visual approach' in low:
        return 'VAC'
    if 'instrument approach' in low or 'approach chart' in low:
        return 'IAC'
    if 'standard arrival' in low or ' arrival ' in low:
        return 'STAR'
    if 'standard departure' in low or ' sid ' in low:
        return 'SID'
    if 'aerodrome chart' in low:
        return 'ADC'
    return 'OTHER'


class TmCaicaProvider(ChartProvider):
    name = 'tm_caica'
    label = 'AIP Turcomenistão (CAICA)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.menu_url = str(
            self.config.get('menu_url') or self.config.get('index_url') or DEFAULT_MENU
        )
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._menu: Optional[str] = None
        self._menu_fetched = 0.0

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('UT')

    async def _menu_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.cache_seconds:
            return self._menu
        try:
            response = await client.get(
                self.menu_url, headers=DEFAULT_HEADERS, timeout=60
            )
        except httpx.HTTPError:
            return self._menu
        if response.status_code != 200:
            return self._menu
        self._menu = response.text
        self._menu_fetched = now
        return self._menu

    def _parse(self, menu: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        marker = f'/ad/ad2/{icao.lower()}/'
        for href, raw_title in ITEM_RE.findall(menu):
            url = urljoin(self.menu_url, href)
            if marker not in url.lower():
                continue
            if url.lower().endswith('-txt.pdf'):
                continue
            if url in seen:
                continue
            seen.add(url)
            filename = url.split('?', 1)[0].rsplit('/', 1)[-1]
            title = LEADING_INDEX_RE.sub('', _clean(raw_title))
            if not title:
                title = unquote(filename).rsplit('.', 1)[0].replace('_', ' ')
            runway = extract_runway(title)
            charts.append(
                Chart(
                    id=f'{self.name}-{icao}-{filename}',
                    name=title,
                    type=_classify(title),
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
        menu = await self._menu_cached(client)
        if not menu:
            return []
        return self._parse(menu, icao)
