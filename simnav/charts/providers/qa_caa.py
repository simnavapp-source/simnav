"""Qatar eAIP charts (QCAA - Qatar Civil Aviation Authority).

The Qatar Civil Aviation Authority publishes a public eAIP package. The
official AIM page (caa.gov.qa/en/aeronautical-information-management) links
the eAIP history at https://aim.gov.qa/AIP/QA-history-en-GB.html, which lists
the "Currently effective Issues" (e.g. AIRAC AIP AMDT 01/2026). Each issue is
an IDS/eAIS style package with a frameset, menu (eAIP/QA-menu-en-GB.html) and
AD 2 pages (eAIP/QA-AD-2-<ICAO>-en-GB.html) exposing direct official PDF
charts under .../pdf/. Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urldefrag, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aim.gov.qa/AIP/QA-history-en-GB.html"
EFFECTIVE_RE = re.compile(
    r"Currently\s+effective\s+Issues.*?(?=Next\s+Issues|Expired\s+Issues|</body>)",
    re.IGNORECASE | re.DOTALL,
)
INDEX_RE = re.compile(r'href=["\']([^"\']*index-en-GB\.html[^"\']*)["\']', re.IGNORECASE)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
RUNWAY_RE = re.compile(r'\bRWY[-_ ]?(\d{2}[LRC]?)\b', re.IGNORECASE)


def _classify(filename: str, icao: str = "") -> str:
    base = unquote(filename or "")
    code = ""
    if icao:
        m = re.search(r'AD-2[-.]' + re.escape(icao) + r'-([A-Z]{2,5})(?:[.-]|$)', base, re.IGNORECASE)
        if m:
            code = m.group(1).upper()
    mapping = {
        "ADC": "ADC", "APDC": "APDC", "AGMC": "AGMC", "AOC": "AOC",
        "SID": "SID", "STAR": "STAR", "IAC": "IAC", "VAC": "VAC",
        "PDC": "PDC", "MIN": "MIN", "PATC": "OTHER",
    }
    if code in mapping:
        return mapping[code]
    low = f" {base.lower().replace('-', ' ').replace('_', ' ')} "
    if 'parking' in low or 'docking' in low:
        return 'APDC'
    if 'ground movement' in low:
        return 'AGMC'
    if 'obstacle' in low:
        return 'AOC'
    if ('aerodrome chart' in low or 'aerodrome/helicopter' in low) and 'obstacle' not in low:
        return 'ADC'
    if ' sid ' in low or 'departure' in low:
        return 'SID'
    if ' star ' in low or 'arrival' in low:
        return 'STAR'
    if any(k in low for k in (' approach', ' iac ', ' ils', ' vor', ' rnp ', ' rnav ', ' gnss',
                              'instrument', ' loc ', ' ndb')):
        return 'IAC'
    if 'visual' in low or ' vfr ' in low:
        return 'VAC'
    return 'OTHER'


def _runway(filename: str) -> str:
    base = unquote(filename or "")
    tokens = {m.group(1).upper() for m in RUNWAY_RE.finditer(base)
              if 1 <= int(m.group(1)[:2]) <= 36}
    if len(tokens) == 1:
        return tokens.pop()
    return ""


class QaCaaProvider(ChartProvider):
    name = 'qa_caa'
    label = 'eAIP Qatar (QCAA)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(
            self.config.get('history_url') or self.config.get('index_url')
            or self.config.get('default_url') or DEFAULT_URL
        )
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or '').upper().startswith('OT')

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
        base = str(r.url)
        eff = EFFECTIVE_RE.search(r.text)
        search_text = eff.group(0) if eff else r.text
        m = INDEX_RE.search(search_text) or INDEX_RE.search(r.text)
        if not m:
            return self._edition
        href, _ = urldefrag(m.group(1))
        index_url = urljoin(base, href)
        if '/' in index_url:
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
        menu_url = urljoin(edition, 'eAIP/QA-menu-en-GB.html')
        menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pat = re.compile(
            r'href=["\']([^"\']*QA-AD-2[-.]' + re.escape(icao) + r'-en-GB\.html[^"\']*)["\']',
            re.IGNORECASE,
        )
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
        aggregate = re.compile(rf'/QA-AD-2[-.]{re.escape(icao)}\.pdf$', re.IGNORECASE)
        charts: List[Chart] = []
        seen = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad2, href)
            if '/pdf/old/' in url.lower():
                continue
            if aggregate.search(url.split('?', 1)[0]):
                continue
            if url in seen:
                continue
            seen.add(url)
            filename = href.split('?', 1)[0].rsplit('/', 1)[-1]
            fname = unquote(filename)
            name = fname.rsplit('.', 1)[0] if '.' in fname else fname
            name = name.replace('QA-AD-2-', '').replace(icao + '-', '', 1)
            name = re.sub(r'[-_]+', ' ', name).strip()
            charts.append(
                Chart(
                    id=f'{self.name}-{icao}-{fname}',
                    name=name,
                    type=_classify(fname, icao),
                    url=url,
                    source=self.name,
                    runway=_runway(fname),
                )
            )
        return charts
