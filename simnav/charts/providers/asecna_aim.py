"""ASECNA eAIP chart provider (aim.asecna.aero).

ASECNA (Agence pour la Sécurité de la Navigation Aérienne en Afrique et à
Madagascar) publishes a current eAIP at ``aim.asecna.aero`` (public, no login).
The FR menu (``/html/eAIP/FR-menu-fr-FR.html``) links each covered aerodrome to
an ATLAS page::

    /html/eAIP/FR-_NNAD-2.ATLAS.<ICAO>-fr-FR.html

Each ATLAS page lists AD 2 chart PDFs (ADC, APDC, AOC, SID/STAR with
procedure/variant and optional ``-DATA`` tables, IAC by procedure/runway,
VAC/VLC, CVFR, ILC/ARC/RMAC, …) under ``/html/eAIP/cartes/``. The provider
discovers the ATLAS map from the menu, fetches the per-aerodrome ATLAS page and
serves the official PDFs live through the local proxy (no copies stored).

Coverage (ICAO prefixes present in the eAIP): DB (Bénin), DF (Burkina Faso),
DI (Côte d'Ivoire), DR (Niger), DX (Togo), FC (Congo), FE (Centrafrique),
FG (Guinée équatoriale), FK (Cameroun), FM (Comores/Madagascar),
FO (Gabon), FT (Tchad), GA (Mali), GG (Guinée-Bissau), GO (Sénégal),
GQ (Mauritanie).
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin, urldefrag

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

MENU_URL = "https://aim.asecna.aero/html/eAIP/FR-menu-fr-FR.html"
# ATLAS link in the menu: FR-_NNAD-2.ATLAS.<ICAO>-fr-FR.html (optional #fragment)
ATLAS_RE = re.compile(
    r"""href=["']([^"']*FR-_[0-9]{2}AD-2\.ATLAS\.([A-Z]{4})[^"']*)["']""",
    re.IGNORECASE,
)
# Quote-aware: href values may contain apostrophes (e.g. cote d'ivoire paths)
# inside double-quoted attributes, so capture up to the matching quote only.
PDF_RE = re.compile(r"""href="([^"]+\.pdf)"|href='([^']+\.pdf)'""", re.IGNORECASE)


def _pdf_hrefs(page: str):
    for m in PDF_RE.finditer(page or ""):
        yield m.group(1) or m.group(2)
# Runway/procedure end embedded in filenames like -IAC-RNP06, -STAR-RNAV24-DATA
RWY_RE = re.compile(r"(\d{2}[LRC]?)")

# Filename token (between ICAO and the rest, e.g. "ADC", "IAC-RNP06") -> type.
TYPE_MAP = {
    "ADC": "ADC",
    "APDC": "APDC",
    "PATC": "APDC",
    "AOC": "AOC",
    "SID": "SID",
    "STAR": "STAR",
    "IAC": "IAC",
    "VAC": "VAC",
    "VLC": "VAC",
    "ATCSMAC": "MIN",
    "RMAC": "MIN",
    "ARC": "OTHER",
    "CVFR": "OTHER",
    "ILC": "OTHER",
}

PREFIXES = [
    "DB", "DF", "DI", "DR", "DX", "FC", "FE", "FG",
    "FK", "FM", "FO", "FT", "GA", "GG", "GO", "GQ",
]


def _chart_token(filename: str, icao: str) -> str:
    """Token string after the ICAO in a name like NNAD2-ICAO-<TOKEN>.pdf."""
    stem = filename.rsplit("/", 1)[-1]
    if stem.lower().endswith(".pdf"):
        stem = stem[:-4]
    # strip leading NNAD2- / NNAD2_ prefix and the ICAO
    stem = re.sub(r"^[0-9]{2}AD2[-_]", "", stem, flags=re.IGNORECASE)
    stem = re.sub(rf"^{re.escape(icao)}[-_]", "", stem, flags=re.IGNORECASE)
    return stem


def classify_asecna(token: str) -> str:
    head = (token or "").split("-", 1)[0].upper()
    return TYPE_MAP.get(head, "OTHER")


def runway_from_token(token: str) -> str:
    """Extract a single runway end from a token (e.g. IAC-RNP06, STAR-VORDME21)."""
    if not token:
        return ""
    # look at the last hyphen-separated part(s) that look like a runway/proc end
    parts = [p for p in token.upper().replace("_", "-").split("-") if p and p != "DATA"]
    ends = set()
    for part in parts[1:]:  # skip the type head (IAC/SID/...)
        # grab trailing runway number from things like RNP06, ILSY21, VORDME03, RWY21
        m = re.search(r"(\d{2}[LRC]?)$", part)
        if m:
            val = m.group(1)
            try:
                if 1 <= int(val[:2]) <= 36:
                    ends.add(val)
            except ValueError:
                pass
    if len(ends) == 1:
        return ends.pop()
    return ""


def pretty_name(token: str, icao: str) -> str:
    text = (token or "").replace("_", " ").replace("-", " ").strip()
    text = " ".join(text.split())
    return text or icao


class AsecnaAimProvider(ChartProvider):
    name = "asecna_aim"
    label = "eAIP ASECNA (aim.asecna.aero)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.menu_url = str(self.config.get("menu_url") or self.config.get("index_url") or MENU_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.prefixes = [p.upper() for p in self.config.get("restrict_to", PREFIXES)]
        self._atlas: Optional[Dict[str, str]] = None
        self._atlas_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(p) for p in self.prefixes)

    async def _atlas_cached(self, client: httpx.AsyncClient) -> Dict[str, str]:
        now = time.monotonic()
        if self._atlas is not None and (now - self._atlas_fetched) < self.cache_seconds:
            return self._atlas
        try:
            atlas = await self._build_atlas(client)
        except httpx.HTTPError:
            return self._atlas or {}
        if atlas:
            self._atlas = atlas
            self._atlas_fetched = now
        return self._atlas or {}

    async def _build_atlas(self, client: httpx.AsyncClient) -> Dict[str, str]:
        response = await client.get(self.menu_url, headers=DEFAULT_HEADERS, timeout=60)
        if response.status_code != 200:
            return {}
        base = str(response.url)
        mapping: Dict[str, str] = {}
        for href, icao in ATLAS_RE.findall(response.text):
            full = urljoin(base, href)
            full, _frag = urldefrag(full)
            code = icao.upper()
            if code not in mapping:
                mapping[code] = full
        return mapping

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

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        atlas = await self._atlas_cached(client)
        atlas_url = atlas.get(icao)
        if not atlas_url:
            return []
        page = await self._page_cached(client, atlas_url)
        if not page:
            return []
        charts: List[Chart] = []
        seen = set()
        for href in _pdf_hrefs(page):
            filename = href.rsplit("/", 1)[-1]
            # Skip textual coding/data tables (same rationale as fr_sia)
            upper = filename.upper()
            if "-DATA" in upper or "_DATA" in upper:
                continue
            url = urljoin(atlas_url, href)
            if url in seen:
                continue
            seen.add(url)
            token = _chart_token(filename, icao)
            ctype = classify_asecna(token)
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{filename}",
                    name=pretty_name(token, icao),
                    type=ctype,
                    url=url,
                    source=self.name,
                    runway=runway_from_token(token),
                )
            )
        return charts
