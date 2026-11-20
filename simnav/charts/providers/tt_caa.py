"""Trinidad and Tobago charts (TTCAA).

The Trinidad and Tobago Civil Aviation Authority publishes aerodrome charts
for Piarco (TTPP) and Crown Point (TTCP) as direct PDF links on its public
"Trinidad & Tobago Charts" page. AIP Supplements are published separately.
No login required for the chart PDFs.
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://caa.gov.tt/notices-to-operators-notification-original/trinidad-tobago-charts/"
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
ICAO_RE = re.compile(r'\b(TTPP|TTCP)\b', re.IGNORECASE)
ADREF_RE = re.compile(r'AD[- ]2\.10[- ](\d)', re.IGNORECASE)


def _classify(name: str, icao: str) -> str:
    low = f" {unquote(name or '').lower().replace('-', ' ').replace('_', ' ')} "
    # FIR/enroute - not per-aerodrome AD chart
    if 'fir' in low or 'enroute' in low or 'sector' in low or 'conventional routes' in low or 'ttzp' in low:
        return 'OTHER'
    if 'aerodrome chart' in low or re.search(r'\badc\b', low):
        return 'ADC'
    if 'parking' in low or 'docking' in low or 'apdc' in low:
        return 'APDC'
    if 'obstacle' in low:
        return 'OTHER'
    if 'instrument approach' in low or ' iac ' in low or ' ils' in low or ' vor ' in low or ' ndb ' in low or ' rnav ' in low or ' rnp ' in low or ' loc' in low or ' gps ' in low:
        return 'IAC'
    if 'sid' in low or 'departure' in low:
        return 'SID'
    if 'star' in low or 'arrival' in low:
        return 'STAR'
    if 'visual' in low or ' vac ' in low:
        return 'VAC'
    # TTCAA uses AD-2.10-1-* (aerodrome) / AD-2.10-2-* (instrument?) inconsistently by airport; keep best-effort
    if 'area chart' in low:
        return 'OTHER'
    return 'OTHER'


def _runway(name: str) -> str:
    m = re.search(r'\bRWY\s*(\d{2}[LRC]?)\b', name or '', re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r'\b(\d{2}[LRC]?)\b', re.sub(r'AD[- ]2\.10[- ]\d+[- ]\d+', '', name or ''))
    # avoid false positives from years/section numbers
    if m and m.group(1)[:2] in {f"{i:02d}" for i in range(1,37)} and ('RWY' in (name or '').upper() or 'CAT' in (name or '').upper() or 'ILS' in (name or '').upper()):
        return m.group(1).upper()
    return ''


class TtCaaProvider(ChartProvider):
    name = 'tt_caa'
    label = 'Trinidad and Tobago charts (TTCAA)'
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.charts_url = str(self.config.get('charts_url') or self.config.get('index_url') or self.config.get('default_url') or DEFAULT_URL)
        self.cache_seconds = float(self.config.get('cache_seconds', 21600))
        self._cache = None  # (ts, html)
        self._pages = {}

    def supports(self, icao: str) -> bool:
        code = (icao or '').upper()
        return code in ('TTPP', 'TTCP') or code.startswith('TT')

    async def _html(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._cache and (now - self._cache[0]) < self.cache_seconds:
            return self._cache[1]
        try:
            r = await client.get(self.charts_url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._cache[1] if self._cache else None
        if r.status_code != 200:
            return self._cache[1] if self._cache else None
        self._cache = (now, r.text)
        return r.text

    def _parse(self, html: str, base_url: str, icao: str) -> List[Chart]:
        icao = icao.upper()
        charts: List[Chart] = []
        seen = set()
        # Walk links in order and track ICAO context from explicit mentions.
        # The page groups charts with TTPP/TTCP appearing in filenames/text around links.
        # We'll use a window: for links without ICAO, look in surrounding snippet.
        text = html or ''
        for m in PDF_RE.finditer(text):
            href = m.group(1)
            url = urljoin(base_url, href)
            if url in seen:
                continue
            filename = href.split('?', 1)[0].rsplit('/', 1)[-1]
            fname = unquote(filename)
            # determine ICAO
            im = ICAO_RE.search(fname)
            chart_icao = im.group(1).upper() if im else None
            if not chart_icao:
                # look around in HTML
                start = max(0, m.start() - 400)
                end = min(len(text), m.end() + 200)
                ctx = re.sub(r'<[^>]+>', ' ', text[start:end])
                im2 = ICAO_RE.search(ctx)
                if im2:
                    chart_icao = im2.group(1).upper()
            if not chart_icao:
                # skip FIR/enroute/ambiguous
                if any(k in fname.lower() for k in ('ttzp', 'fir', 'enroute', 'sector', 'conventional', 'routes')):
                    continue
                # if only querying and can't tell, skip to be safe
                continue
            if chart_icao != icao:
                continue
            ctype = _classify(fname, chart_icao)
            charts.append(Chart(
                id=f"{self.name}-{icao}-{fname}",
                name=fname.rsplit('.', 1)[0] if '.' in fname else fname,
                type=ctype,
                url=url,
                source=self.name,
                runway=_runway(fname),
            ))
            seen.add(url)
        return charts

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or '').upper()
        if not self.supports(icao):
            return []
        # only serve specific airports we know have charts
        if icao not in ('TTPP', 'TTCP'):
            return []
        html = await self._html(client)
        if not html:
            return []
        return self._parse(html, str(self.charts_url), icao)
