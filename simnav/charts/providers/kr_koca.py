"""South Korea eAIP charts (KOCA/MOLIT AIM).

Korea Office of Civil Aviation (KOCA) publishes a public eAIP package at
https://aim.koca.go.kr/eaipPub/Package/history-en-GB.html which links AIRAC
amendment editions. The currently effective package (IDS/eAIS style) exposes
a menu (eAIP/KR-menu-en-GB.html) and aerodrome AD 2 pages
(eAIP/KR-AD-2.<ICAO>-en-GB.html) with direct links to official chart PDFs
under .../pdf/AD/<ICAO>/ (and package PDFs). Public, no login.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urldefrag, unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://aim.koca.go.kr/eaipPub/Package/history-en-GB.html"
INDEX_RE = re.compile(r'href=["\']([^"\']*index-en-GB\.html[^"\']*)["\']', re.IGNORECASE)
EFFECTIVE_RE = re.compile(
    r"Currently\s+Effective.*?(?=Next\s+Issues|Next\s+Amendment|Expired\s+Issues|Expired\s+Amendments|</body>)",
    re.IGNORECASE | re.DOTALL,
)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)

def _classify(filename: str) -> str:
    low = f" {unquote(filename or '').lower().replace('-', ' ').replace('_', ' ')} "
    if "parking" in low or "docking" in low or "apdc" in low:
        return "APDC"
    if ("ad chart" in low or "aerodrome chart" in low) and "obstacle" not in low and "ground" not in low:
        return "ADC"
    if "ground movement" in low or "aerodrome ground" in low:
        return "ADC"
    if "sid" in low or " dep" in low or "departure" in low:
        return "SID"
    if "star" in low or " arr" in low or "arrival" in low:
        return "STAR"
    if any(k in low for k in ("approach", "iac", " ils", " vor", " rnp", " rnav", " gnss", "instrument", "lnav")) and "departure" not in low and "sid" not in low:
        return "IAC"
    if "visual" in low or " vac" in low:
        return "VAC"
    return "OTHER"

def _runway(filename: str) -> str:
    m = re.search(r"\bRWY\s*(\d{2}[LRC]?)(?:\s*/\s*\d{2}[LRC]?)*\b", filename or "", re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r"\b(\d{2}[LRC]?)(?:\s*/\s*\d{2}[LRC]?)+\b", filename or "")
    if m:
        return m.group(1).upper()
    return ""


class KrKocaProvider(ChartProvider):
    name = "kr_koca"
    label = "eAIP Korea (KOCA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("history_url") or self.config.get("index_url") or self.config.get("default_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._edition: Optional[str] = None
        self._edition_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("RK")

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
        text = r.text
        eff = EFFECTIVE_RE.search(text)
        search_text = eff.group(0) if eff else text
        m = INDEX_RE.search(search_text) or INDEX_RE.search(text)
        if not m:
            return self._edition
        href, _ = urldefrag(m.group(1))
        index_url = urljoin(base, href)
        if "/" in index_url:
            self._edition = index_url.rsplit("/", 1)[0] + "/"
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
        menu_url = urljoin(edition, "eAIP/KR-menu-en-GB.html")
        menu = await self._page_cached(client, menu_url)
        if not menu:
            # fallback: try toc-frameset to discover menu
            toc = await self._page_cached(client, urljoin(edition, "toc-frameset-en-GB.html"))
            if toc:
                mm = re.search(r'src=["\']([^"\']*menu[^"\']*\.html)["\']', toc, re.IGNORECASE)
                if mm:
                    menu_url = urljoin(edition, mm.group(1))
                    menu = await self._page_cached(client, menu_url)
        if not menu:
            return None
        pat = re.compile(r'href=["\']([^"\']*' + re.escape(icao) + r'[^"\']*\.html[^"\']*)["\']', re.IGNORECASE)
        for m in pat.finditer(menu):
            href, _ = urldefrag(m.group(1))
            low = href.lower()
            if "ad-2" in low or "ad 2" in href.lower() or f"ad-2.{icao.lower()}" in low:
                return urljoin(menu_url, href)
        # looser
        m = pat.search(menu)
        if m:
            href, _ = urldefrag(m.group(1))
            if "ad" in href.lower():
                return urljoin(menu_url, href)
        return None

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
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
            # normalize http/https duplicates? keep as-is
            if url in seen:
                continue
            seen.add(url)
            filename = href.rsplit("/", 1)[-1]
            try:
                fname = unquote(filename)
            except Exception:
                fname = filename
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{fname}",
                    name=fname.rsplit(".", 1)[0] if "." in fname else fname,
                    type=_classify(fname),
                    url=url,
                    source=self.name,
                    runway=_runway(fname),
                )
            )
        return charts
