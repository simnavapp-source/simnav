"""SACAA (South Africa) AIP chart provider.

The South African CAA (``caa.co.za``) publishes its AIP on a WordPress site.
Unlike the per-aerodrome eAIP portals used elsewhere, SACAA exposes a *flat
list of amendments* rather than a tidy aerodrome index:

* ``/aip/``               — ``AIP Charts/Attachments to S<amd>/`` table, chart
  PDFs whose file name already carries the ICAO, e.g.
  ``FALE ILS Y RWY 06`` or ``S110-25 FAKM RNP-01 RWY 02``.
* ``/industry-information/aip-amendments/`` — the current amendment package:
  the ``Aerodromes (date).PDF`` volume, the per-aerodrome section bundles
  ``FA_AD_2_<ICAO>_EN.pdf`` and a handful of individual charts.

There is no "all charts for airport X" page, so the coverage is inherently
**partial**: only aerodromes touched by a recent amendment appear. Charts are
therefore keyed by the ICAO found in the file name and the type is derived from
the descriptive tokens (ILS/RNP → IAC, DEP/SID → SID, ARR/STAR → STAR, the
``RAD`` surveillance-minimum charts → MIN). Amendment codes (``S110-25``) and a
leading ``Charts`` are stripped from the label.
"""

import html
import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

BASE = "https://www.caa.co.za"
DEFAULT_PAGES = [
    f"{BASE}/aip/",
    f"{BASE}/industry-information/aip-amendments/",
]

ANCHOR_RE = re.compile(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
# The ICAO is embedded in the file name; allow an underscore on either side
# (``FAOR_ARR-08``) so the look-around does not require a word boundary.
ICAO_RE = re.compile(r"(?<![A-Z])(FA[A-Z]{2})(?![A-Z])")
AMD_RE = re.compile(r"^S\d{3}-\d{2}\s+")
AD_SECTION_RE = re.compile(r"^FA_AD_2_([A-Z]{4})_EN$", re.IGNORECASE)
# Only the explicit "RWY xx" token is a runway; a bare "ILS-01" is a chart
# sequence number and must not be mistaken for runway 01.
RWY_RE = re.compile(r"\bRWY\s*-?\s*(\d{2}[LRC]?)\b", re.IGNORECASE)


def clean(text: str) -> str:
    text = TAG_RE.sub("", text or "")
    text = html.unescape(text)
    return " ".join(text.split())


def icao_of(text: str) -> str:
    """Extract the FA.. ICAO from a chart label/file name, or ""."""
    match = ICAO_RE.search(text.upper().replace("_", " "))
    return match.group(1) if match else ""


def classify_description(desc: str) -> str:
    """Map a chart description to a SimNav chart type."""
    upper = f" {desc.upper()} "
    if re.search(r"\b(ATC SURVEILLANCE|MINIMUM ALT|RAD)\b", upper):
        return "MIN"
    if re.search(r"\b(ARR|STAR)\b", upper):
        return "STAR"
    if re.search(r"\b(DEP|SID)\b", upper):
        return "SID"
    if re.search(r"\b(ILS|RNP|VOR|NDB|RNAV|LOC)\b", upper):
        return "IAC"
    if re.search(r"\b(ADC|AERODROME)\b", upper):
        return "ADC"
    if re.search(r"\b(VAC|VISUAL)\b", upper):
        return "VAC"
    return "OTHER"


def runway_of(desc: str) -> str:
    """Return the runway designator from an explicit ``RWY xx`` token, or ""."""
    match = RWY_RE.search(desc or "")
    if not match:
        return ""
    token = match.group(1).upper()
    if 1 <= int(token[:2]) <= 36:
        return token
    return ""


def pretty_name(icao: str, desc: str) -> str:
    """Clean the file-name label into a human chart title."""
    name = AMD_RE.sub("", desc)
    name = re.sub(r"^Charts\s+", "", name, flags=re.IGNORECASE)
    name = name.replace("_", " ")
    if name.upper().startswith(icao.upper()):
        name = name[len(icao):]
    name = re.sub(r"\s+", " ", name).strip(" -_.")
    return name or desc


def parse_page(page: str) -> Dict[str, List[dict]]:
    """Merge a SACAA page into ``{ICAO: [chart, ...]}``."""
    entries: Dict[str, List[dict]] = {}
    for href, _inner in ANCHOR_RE.findall(page or ""):
        path = href.lower().split("?", 1)[0]
        if not path.endswith(".pdf"):
            continue
        if "shared-documents" in path or "terms" in path:
            continue
        filename = unquote(href.rsplit("/", 1)[-1]).rsplit(".", 1)[0]
        icao = icao_of(filename)
        if not icao:
            continue
        if AD_SECTION_RE.match(filename.strip()):
            chart_type, name, runway = "OTHER", f"AIP AD 2 {icao} (section)", ""
        else:
            chart_type = classify_description(filename)
            name = pretty_name(icao, filename)
            runway = runway_of(name)
        entries.setdefault(icao, []).append(
            {
                "id": f"{icao}-{len(entries.get(icao, [])):02d}",
                "name": name,
                "type": chart_type,
                "runway": runway,
                "url": html.unescape(href).replace(" ", "%20"),
            }
        )
    return entries


class FaCaaProvider(ChartProvider):
    name = "fa_caa"
    label = "AIP África do Sul (SACAA)"
    # Labels also carry chart sequence numbers ("ILS-01") that look like a
    # runway, so the runway is parsed here from the explicit "RWY xx" token
    # instead of letting the service guess from the whole title.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.supports_prefix = self.config.get("restrict_to") or ["FA"]
        pages = self.config.get("index_pages")
        if isinstance(pages, list) and pages:
            self.pages = [str(page) for page in pages]
        else:
            self.pages = list(DEFAULT_PAGES)
        self.ttl = float(self.config.get("cache_seconds", 6 * 3600))
        self._index: Dict[str, List[dict]] = {}
        self._fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = icao.upper()
        return any(icao.startswith(prefix) for prefix in self.supports_prefix)

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[dict]]:
        now = time.monotonic()
        if self._index and (now - self._fetched) < self.ttl:
            return self._index
        merged: Dict[str, List[dict]] = {}
        seen = set()
        populated = False
        for url in self.pages:
            try:
                response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
            except httpx.HTTPError:
                continue
            if response.status_code != 200:
                continue
            populated = True
            for icao, items in parse_page(response.text).items():
                for item in items:
                    if item["url"] in seen:
                        continue
                    seen.add(item["url"])
                    merged.setdefault(icao, []).append(item)
        if populated:
            self._index = merged
            self._fetched = now
        return self._index

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        charts: List[Chart] = []
        for item in index.get(icao, []):
            charts.append(
                Chart(
                    id=item["id"],
                    name=item["name"],
                    type=item["type"],
                    url=item["url"],
                    source="fa_caa",
                    runway=item.get("runway", ""),
                )
            )
        return charts
