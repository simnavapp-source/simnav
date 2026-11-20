"""Myanmar eAIP charts (Department of Civil Aviation / AIS Myanmar).

Myanmar publishes a public, keyless eAIP at
``https://www.ais.gov.mm/eAIP/history-en-GB.html``. The history page lists the
published packages; the most recent is ``2022-01-21-AIRAC``. Its menu
(``<edition>/html/eAIP/menu-en-GB.html``) links the AD 2 page of every
aerodrome, and each AD 2 page lists the charts as ``Figure`` blocks whose
official PDFs live under ``<edition>/graphics/eAIP/AD/<ICAO>/``.

Blocks marked ``AmdtDeletedAIRAC`` are deleted amendments and are skipped. The
publication has not been updated since 2022, so the provider is exposed as a
best-effort (stale) source for the official charts. No login is required.
SimNav serves the PDFs live through the proxy and never stores copies.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .vn_vatm import classify_vn, runway_of

DEFAULT_URL = "https://www.ais.gov.mm/eAIP/history-en-GB.html"
EDITION_RE = re.compile(
    r'href="([^"]*\d{4}-\d{2}-\d{2}[^"]*/html/index-en-GB\.html)"',
    re.IGNORECASE,
)
AD_LINK_RE = re.compile(
    r'href="([^"]*AD-2\.([A-Z]{4})-en-GB\.html)', re.IGNORECASE
)
TITLE_RE = re.compile(
    r'<span class="Figure-title">(.*?)</span>', re.IGNORECASE | re.DOTALL
)
BOX_RE = re.compile(
    r'<div class="graphic-box([^"]*)"[^>]*>\s*'
    r'<a[^>]+href="([^"]+?\.pdf[^"]*)"',
    re.IGNORECASE | re.DOTALL,
)
TAG_RE = re.compile(r"<[^>]+>")


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", value or "")).strip()


def figure_charts(html: str) -> List[tuple]:
    """Return ``(title, url)`` for every non-deleted chart figure."""
    found: List[tuple] = []
    seen = set()
    matches = list(TITLE_RE.finditer(html or ""))
    for index, match in enumerate(matches):
        title = _text(match.group(1))
        if not title:
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(html)
        segment = html[start:end]
        link = None
        for box in BOX_RE.finditer(segment):
            if "amdtdeleted" in (box.group(1) or "").lower():
                continue
            link = box.group(2)
            break
        if not link:
            continue
        key = (title.upper(), link)
        if key in seen:
            continue
        seen.add(key)
        found.append((title, link))
    return found


class MmDcaProvider(ChartProvider):
    name = "mm_dca"
    label = "eAIP Mianmar (AIS Myanmar)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._base: Optional[str] = None
        self._base_fetched = 0.0
        self._menu: Dict[str, str] = {}
        self._menu_fetched = 0.0
        self._charts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("VY")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    async def _edition_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._base and (now - self._base_fetched) < self.cache_seconds:
            return self._base
        html = await self._get(client, self.index_url)
        if not html:
            return self._base
        match = EDITION_RE.search(html)
        if not match:
            return self._base
        self._base = urljoin(self.index_url, match.group(1))
        self._base_fetched = now
        return self._base

    async def _menu_map(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._menu and (now - self._menu_fetched) < self.cache_seconds:
            return self._menu
        base = await self._edition_base(client)
        if not base:
            return self._menu
        menu_url = urljoin(base, "eAIP/menu-en-GB.html")
        html = await self._get(client, menu_url)
        if not html:
            return self._menu
        mapping: Dict[str, str] = {}
        for href, icao in AD_LINK_RE.findall(html):
            mapping[icao.upper()] = urljoin(menu_url, href.split("#", 1)[0])
        if mapping:
            self._menu = mapping
            self._menu_fetched = now
        return mapping

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        now = time.monotonic()
        cached = self._charts.get(icao)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        menu = await self._menu_map(client)
        ad_url = menu.get(icao)
        if not ad_url:
            ad_url = urljoin(
                await self._edition_base(client) or self.index_url,
                f"eAIP/AD-2.{icao}-en-GB.html",
            )
        html = await self._get(client, ad_url)
        if not html:
            return []
        charts: List[Chart] = []
        seen = set()
        for title, raw_url in figure_charts(html):
            url = urljoin(ad_url, raw_url)
            chart_type = classify_vn(title)
            key = (chart_type, title.upper(), url)
            if key in seen:
                continue
            seen.add(key)
            filename = url.rsplit("/", 1)[-1].split("?")[0]
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{filename}",
                    name=title,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_of(title),
                )
            )
        self._charts[icao] = (now, charts)
        return charts
