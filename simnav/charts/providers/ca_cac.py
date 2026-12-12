"""Canadian Airport Charts (NAV CANADA).

NAV CANADA publishes the current Canadian Airport Charts bundle free of charge
on its Operational Guides page. The PDF contains aerodrome, taxi, advisory and
parking plates for CY aerodromes, but there is no per-airport index endpoint.

This provider reads the public bundle on demand, maps each chart page to its
ICAO code and exposes one entry per page. The local chart proxy extracts the
requested page from the same official PDF, so no copy is stored. Canada Air
Pilot/CAP and IFR approach plates remain paid products and are not included.
"""

import asyncio
import io
import re
import time
from typing import Dict, List, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

INDEX_URL = "https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx"
BUNDLE_RE = re.compile(r'href=["\']([^"\']*cac\d{8}\.pdf)["\']', re.IGNORECASE)
# Some plates repeat the sheet id back-to-back in the extracted text
# ("CYYZ-GM-1ACYYZ-GM-1A"), so no trailing word boundary is used.
SHEET_RE = re.compile(
    r"\b(CY[A-Z]{2})-(AD|GM|APD)-(\d+(?:[A-Z](?![A-Z]{2,3}-))?)", re.IGNORECASE
)
SKIP_MARKERS = (
    "AERODROME CHART LEGEND",
    "LÉGENDE DES CARTES",
    "LEGENDE DES CARTES",
    "TABLE OF CONTENTS",
)
TYPE_MAP = {"AD": "ADC", "GM": "AGMC", "APD": "PDC"}


def parse_bundle(content: bytes) -> Dict[str, List[Tuple[int, str, str]]]:
    """Map each CY aerodrome to its chart pages in the CAC PDF."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return {}
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception:
        return {}
    found: Dict[str, List[Tuple[int, str, str]]] = {}
    for number, page in enumerate(reader.pages, 1):
        text = " ".join((page.extract_text() or "").split())
        upper = text.upper()
        if any(marker in upper for marker in SKIP_MARKERS):
            continue
        match = SHEET_RE.search(text)
        if not match:
            continue
        icao, category, sheet = (part.upper() for part in match.groups())
        rest = text[match.end() : match.end() + 160].strip()
        rest = re.sub(rf"^{icao}-{category}-{sheet}\s*", "", rest, flags=re.IGNORECASE)
        name = f"{icao}-{category}-{sheet} {rest[:90]}".strip()
        found.setdefault(icao, []).append((number, TYPE_MAP.get(category, "OTHER"), name))
    return found


class CaCacProvider(ChartProvider):
    name = "ca_cac"
    label = "Canadian Airport Charts (NAV CANADA)"
    country_tag = "CY"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["CY"])]
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self.bundle_ttl = float(self.config.get("bundle_seconds") or 3600)
        self._bundle_url = ""
        self._bundle_fetched = 0.0
        self._pages: Dict[str, List[Tuple[int, str, str]]] = {}
        self._pages_fetched = 0.0
        # Depois de uma falha de rede não adianta repetir o download do bundle
        # gigante a cada abertura de carta. O cooldown evita novas esperas.
        self._failed_until = 0.0
        # Duas abas/airports podem pedir o mesmo bundle ao mesmo tempo. Sem o
        # lock, cada uma baixava e indexava o PDF gigante de novo.
        self._bundle_lock = asyncio.Lock()
        self._pages_lock = asyncio.Lock()

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("CY")

    async def _bundle_url_cached(self, client: httpx.AsyncClient) -> str:
        now = time.monotonic()
        if now < self._failed_until:
            return self._bundle_url
        if self._bundle_url and (now - self._bundle_fetched) < self.ttl:
            return self._bundle_url
        async with self._bundle_lock:
            now = time.monotonic()
            if now < self._failed_until:
                return self._bundle_url
            if self._bundle_url and (now - self._bundle_fetched) < self.ttl:
                return self._bundle_url
            try:
                response = await client.get(self.index_url, headers=DEFAULT_HEADERS, timeout=20)
            except httpx.HTTPError:
                self._failed_until = now + 300
                return self._bundle_url
            if response.status_code != 200:
                self._failed_until = now + 300
                return self._bundle_url
            # The current issue button comes first; the next issue link, when
            # present, appears later in the same section.
            href = BUNDLE_RE.search(response.text)
            if not href:
                return self._bundle_url
            self._bundle_url = urljoin(str(response.url), href.group(1))
            self._bundle_fetched = now
            return self._bundle_url

    async def _pages_cached(
        self, client: httpx.AsyncClient, url: str
    ) -> Dict[str, List[Tuple[int, str, str]]]:
        now = time.monotonic()
        if now < self._failed_until:
            return self._pages
        if self._pages and (now - self._pages_fetched) < self.bundle_ttl:
            return self._pages
        async with self._pages_lock:
            now = time.monotonic()
            if now < self._failed_until:
                return self._pages
            if self._pages and (now - self._pages_fetched) < self.bundle_ttl:
                return self._pages
            try:
                response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45)
            except httpx.HTTPError:
                self._failed_until = now + 600
                return self._pages
            if response.status_code != 200:
                self._failed_until = now + 600
                return self._pages
            # O bundle tem centenas de páginas: extrair o texto é CPU pura e não
            # pode rodar no event loop, senão o mapa (tiles) congela junto.
            pages = await asyncio.to_thread(parse_bundle, response.content)
            if pages:
                self._pages = pages
                self._pages_fetched = now
            return self._pages

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        url = await self._bundle_url_cached(client)
        if not url:
            return []
        pages = await self._pages_cached(client, url)
        charts: List[Chart] = []
        for number, chart_type, name in pages.get(icao, []):
            charts.append(
                Chart(
                    id=f"{icao}-cac-p{number}",
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    page=number,
                    pages=1,
                )
            )
        return charts
