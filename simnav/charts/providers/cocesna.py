"""COCESNA AIP charts (Central American eAIP packages).

COCESNA publishes ICAO-standard eAIP HTML packages per member state under
https://www.cocesna.org/aipca/. Only states with publicly accessible chart PDFs
and no login/registration wall are supported (Belize/MZ, El Salvador/MS,
Honduras/MH; verified by direct HTTP access). Other COCESNA members may use
different distribution channels or lack a public eAIP index.

The site uses Incapsula; access is verified on a best-effort basis. Packages
follow the Eurocontrol eAIP layout (AD 2 pages with graphics/PDF links).
"""

import re
import time
from datetime import date
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import (
    EAIPProvider,
    PDF_RE,
    TD_RE,
    _best_description,
    clean,
    classify as classify_generic,
    pretty_name,
)

# ICAO prefix -> (history/inicio url, file_prefix, lang)
# file_prefix/lang form: eAIP/{file_prefix}-AD-2.{ICAO}-{lang}.html
STATE_CFG: Dict[str, Tuple[str, str, str]] = {
    "MZ": ("https://www.cocesna.org/aipca/AIPMZ/history.html", "EN", "en-EN"),
    "MS": ("https://www.cocesna.org/aipca/AIPMS/history.html", "ES", "es-ES"),
    "MH": ("https://www.cocesna.org/aipca/AIPMH/inicio.html", "ES", "es-ES"),
    # Guatemala, Nicaragua and Costa Rica still have state-specific folders, but
    # those indexes lag behind. The regional history page publishes the current
    # combined package (e.g. AIP_2661, effective 26 NOV 2026) with AD 2 pages
    # for MG/MN/MR as well, so use it for all three.
    "MG": ("https://www.cocesna.org/aipca/history.html", "ES", "es-ES"),
    "MN": ("https://www.cocesna.org/aipca/history.html", "ES", "es-ES"),
    "MR": ("https://www.cocesna.org/aipca/history.html", "ES", "es-ES"),
}

INDEX_RE = re.compile(r'href=["\']([^"\']+index-[a-zA-Z-]+\.html)["\']', re.IGNORECASE)
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")

# COCESNA packages mix English generic names with Spanish names such as
# "PLANO DE AERODROMO", "MINIMOS DESCENSOS" and "APC". The shared eAIP
# classifier only knows the ``-<TOKEN>-<n>`` convention, so keep a regional
# classifier here instead of changing other states' behaviour.
CO_TYPE_RE = re.compile(
    r"(?<![A-Z])(ATSMAC|APDC|ADC|AOC|AGMC|GMC|APC|IAC|SID|STAR|VAC|MIN|VDC|ARC|SVD)(?![A-Z])",
    re.IGNORECASE,
)
CO_TYPE_MAP = {
    "ATSMAC": "MIN",
    "APDC": "PDC",
    "APC": "PDC",
    "GMC": "AGMC",
    "VDC": "OTHER",
    "ARC": "OTHER",
    "SVD": "OTHER",
}


def classify_cocesna(text: str, filename: str = "") -> str:
    """Classify one COCESNA chart row (Spanish or English)."""
    blob = " ".join([text or "", filename or ""]).lower()
    if not blob.strip():
        return ""
    if "camr" in blob or "concentracion de aves" in blob or "bird concentration" in blob:
        return "OTHER"
    # The filename token is authoritative when present: COCESNA rows often have
    # a short procedure name in the description but the full chart type in the
    # PDF name (e.g. "ILS Z RWY 07" / "MR_AD-2.MROC IAC ILS Z RWY 07 A.pdf").
    token = CO_TYPE_RE.search(filename or "")
    if token:
        key = token.group(1).upper()
        return CO_TYPE_MAP.get(key, key)
    if "plano de aerodromo" in blob or "aerodrome chart" in blob or "heliport chart" in blob:
        return "ADC"
    if "movimientos en tierra" in blob or "ground movement" in blob or "gmc" in blob:
        return "AGMC"
    if (
        "estacionamiento" in blob
        or "atraque" in blob
        or "parking" in blob
        or "docking" in blob
        or "apc" in blob
    ):
        return "PDC"
    if "obstaculo" in blob or "obstacle" in blob or "aoc" in blob:
        return "AOC"
    if "atsmac" in blob or "minimos descensos" in blob or "altitud minima" in blob:
        return "MIN"
    if "visual departure" in blob or "salida visual" in blob:
        return "OTHER"
    if "visual approach" in blob or "aproximacion visual" in blob or "vac" in blob:
        return "VAC"
    if "instrument approach" in blob or "approach chart" in blob or "aproximacion por instrumentos" in blob:
        return "IAC"
    if "salida" in blob or "departure" in blob or "sid" in blob:
        return "SID"
    if "llegada" in blob or "arrival" in blob or "star" in blob:
        return "STAR"
    if "area" in blob or "tma" in blob or "ctr" in blob or "terrain" in blob:
        return "OTHER"
    if re.search(r"\b(ils|loc|vor|dme|rnav|rnp|ils/dme)\b", blob):
        return "IAC"
    # COCESNA also labels sheets CBF, VFR REP, VISUAL CORRIDOR, RVC and ATP.
    # They are official chart plates but do not fit the ICAO buckets; keep them
    # as OTHER instead of dropping a public chart.
    if re.search(
        r"(?<![A-Z])(CBF|VFR|RVC|ATP)(?![A-Z])|visual corridor",
        (filename or "").upper(),
    ):
        return "OTHER"
    return classify_generic(blob) or (
        "OTHER" if re.search(r"AD[-_]?2", filename or "", re.IGNORECASE) else ""
    )


def parse_ad_page(page: str, ad_url: str, icao: str = "") -> List[Chart]:
    """Parse a COCESNA AD 2 page, including Spanish chart names."""
    charts: List[Chart] = []
    seen = set()
    pos = 0
    while True:
        start = page.find("<tr", pos)
        if start < 0:
            break
        end = page.find("</tr>", start)
        if end < 0:
            break
        block = page[start:end]
        pos = end + 5
        href = ""
        for candidate in PDF_RE.findall(block):
            if "/old/" not in candidate and "ES+EN-AD-2" not in candidate:
                href = candidate
                break
        if not href:
            continue
        filename = href.rsplit("/", 1)[-1]
        cells = [clean(cell) for cell in TD_RE.findall(block)]
        description = _best_description(cells)
        chart_type = classify_cocesna(" ".join(cells), filename)
        if not chart_type:
            continue
        url = urljoin(ad_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=filename,
                name=pretty_name(description, filename, icao),
                type=chart_type,
                url=url,
                source="cocesna",
            )
        )
    return charts


class CocesnaProvider(EAIPProvider):
    name = "cocesna"
    label = "AIP COCESNA (Centroamérica)"
    country_tag = ""  # per-state
    AD_SECTION = "AD-2"
    ad_glue = "."
    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        prefixes = [p.upper() for p in (self.config.get("restrict_to") or list(STATE_CFG.keys()))]
        self.restrict_to = prefixes
        self._roots: Dict[str, Tuple[float, Optional[str]]] = {}

    def _prefix(self, icao: str) -> Optional[str]:
        icao = (icao or "").upper()
        for p in self.restrict_to:
            if icao.startswith(p) and p in STATE_CFG:
                return p
        return None

    def supports(self, icao: str) -> bool:
        return self._prefix(icao) is not None

    async def _discover_root_for(self, client: httpx.AsyncClient, prefix: str) -> Optional[str]:
        index_url, _fp, _lang = STATE_CFG[prefix]
        candidates = [index_url]
        # Some states expose inicio.html instead of/alongside history.html.
        if index_url.endswith("history.html"):
            candidates.append(index_url.rsplit("/", 1)[0] + "/inicio.html")
        elif index_url.endswith("inicio.html"):
            candidates.append(index_url.rsplit("/", 1)[0] + "/history.html")
        today = date.today().strftime("%Y%m%d")
        for url in candidates:
            try:
                response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45)
            except httpx.HTTPError:
                response = None
            if response is None or response.status_code != 200:
                try:
                    async with httpx.AsyncClient(
                        verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
                    ) as c2:
                        response = await c2.get(url, timeout=45)
                except httpx.HTTPError:
                    continue
            if response.status_code != 200:
                continue
            best = ""
            best_date = ""
            for href in INDEX_RE.findall(response.text):
                m = DATE_RE.search(href)
                if not m:
                    continue
                stamp = "".join(m.groups())
                if stamp > today:
                    continue
                if not best or stamp > best_date:
                    best_date = stamp
                    best = urljoin(str(response.url), href)
            if best:
                return best.rsplit("index-", 1)[0]
        return None

    async def _root_for(self, client: httpx.AsyncClient, prefix: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._roots.get(prefix)
        if cached and (now - cached[0]) < self.index_ttl:
            return cached[1]
        try:
            root = await self._discover_root_for(client, prefix)
        except httpx.HTTPError:
            return cached[1] if cached else None
        self._roots[prefix] = (now, root)
        return root

    def ad_page_url(self, root: str, icao: str) -> str:
        prefix = self._prefix(icao) or icao[:2]
        _hist, file_prefix, lang = STATE_CFG.get(prefix, ("", prefix, "en-EN"))
        return urljoin(root, f"eAIP/{file_prefix}-{self.AD_SECTION}{self.ad_glue}{icao}-{lang}.html")

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        prefix = self._prefix(icao)
        if not prefix:
            return []
        root = await self._root_for(client, prefix)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_ad_page(page, url, icao)
