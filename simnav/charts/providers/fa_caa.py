"""SACAA (South Africa) AIP chart provider.

The South African CAA (``caa.co.za``) publishes its AIP on a WordPress site.
The authoritative, complete per-chart list is the public **Aeronautical Charts**
page:

* ``/industry-information/aeronautical-information-aeronautical-charts/`` — a
  single table with one row per chart::

      <td>O.R Tambo INTL- FAOR</td>
      <td>Standard Departure Chart — Instrument (SID)</td>
      <td>RNAV (GNSS) RWY 21R GEROX 1C</td>
      <td>DEP_23</td><td>26 November 2026</td>
      <td><a href="…/aeronautical-charts/…pdf">Download</a></td>

  The row context supplies the ICAO even when the file name is generic
  (``ARR-01A.pdf``), so this is the primary index.

Two older flat pages are still merged as fallbacks:

* ``/aip/`` — ``AIP Charts/Attachments to S<amd>/`` table, chart PDFs whose
  file name already carries the ICAO (e.g. ``FALE ILS Y RWY 06``).
* ``/industry-information/aip-amendments/`` — the current amendment package:
  the ``Aerodromes (date).PDF`` volume and per-aerodrome section bundles
  ``FA_AD_2_<ICAO>_EN.pdf``.

Charts are keyed by the ICAO found in the row/file name and the type is derived
from the descriptive tokens (ILS/RNP → IAC, DEP/SID → SID, ARR/STAR → STAR,
hot-spot/ground movement → AGMC, the ``RAD`` surveillance-minimum charts → MIN).
Amendment codes (``S110-25``) and a leading ``Charts`` are stripped from labels.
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
    f"{BASE}/industry-information/aeronautical-information-aeronautical-charts/",
    f"{BASE}/aip/",
    f"{BASE}/industry-information/aip-amendments/",
]

ANCHOR_RE = re.compile(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.DOTALL | re.IGNORECASE)
PDF_HREF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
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
    """Map a chart description to a SimNav chart type.

    Returns ``""`` for textual/table pages (data tabulations) that must not be
    exposed as charts.
    """
    upper = f" {desc.upper().replace('_', ' ')} "
    if re.search(r"\b(TABULATION|AERONAUTICAL DATA)\b", upper):
        return ""
    if re.search(
        r"\b(ATC SURVEILLANCE|MINIMUM ALT|SURVEILLANCE MINIMUM|RAD)\b", upper
    ):
        return "MIN"
    if re.search(
        r"\b(PRECISION APPROACH TERRAIN|RADAR TERRAIN|TERRAIN|"
        r"RESTRICTED VISIBILITY)\b",
        upper,
    ):
        return "OTHER"
    if re.search(r"\b(OBSTACLE|OBST)\b", upper):
        return "AOC"
    if re.search(r"\b(HOT ?SPOT|GROUND MOVEMENT|AERODROME GROUND)\b", upper):
        return "AGMC"
    if re.search(r"\b(PARKING|DOCKING|PRKG)\b", upper):
        return "APDC"
    if re.search(r"\b(ARR|STAR|STANDARD ARRIVAL)\b", upper):
        return "STAR"
    if re.search(r"\b(DEP|SID|STANDARD DEPARTURE)\b", upper):
        return "SID"
    if re.search(r"\b(INSTRUMENT APPROACH|APPROACH)\b", upper):
        return "IAC"
    if re.search(r"\b(ILS|RNP|VOR|NDB|RNAV|LOC|GNSS)\b", upper):
        return "IAC"
    if re.search(r"\b(AERODROME|HELIPORT|ADC)\b", upper):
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
    """Merge a SACAA page into ``{ICAO: [chart, ...]}``.

    The Aeronautical Charts page is a row-oriented table whose first cell names
    the aerodrome (and carries the ICAO). Rows are parsed first because some
    file names are generic (``ARR-01A.pdf``) and only the row context identifies
    the aerodrome. The older flat amendment tables are then parsed from the
    anchor labels/file names, skipping URLs already consumed by the rich table.
    """
    entries: Dict[str, List[dict]] = {}
    seen_urls = set()

    def _add(icao: str, chart_type: str, name: str, runway: str, url: str) -> None:
        if not icao or not chart_type or url in seen_urls:
            return
        seen_urls.add(url)
        entries.setdefault(icao, []).append(
            {
                "id": f"{icao}-{len(entries.get(icao, [])):02d}",
                "name": name,
                "type": chart_type,
                "runway": runway,
                "url": url,
            }
        )

    # 1) Rich per-chart index: airport | type | title | code | date | download.
    for row in ROW_RE.findall(page or ""):
        cells = [clean(cell) for cell in CELL_RE.findall(row)]
        if len(cells) < 5:
            continue
        icao = icao_of(cells[0])
        if not icao:
            continue
        match = PDF_HREF_RE.search(row)
        if not match:
            continue
        desc = cells[1]
        title = cells[2] if len(cells) > 2 else ""
        code = cells[3] if len(cells) > 3 else ""
        chart_type = classify_description(f"{desc} {title} {code}")
        if not chart_type:
            continue
        label = title
        if not label or label.upper() == desc.upper() or len(label) <= 4:
            label = desc or code
        name = pretty_name(icao, label)
        _add(
            icao,
            chart_type,
            name,
            runway_of(f"{title} {desc}"),
            html.unescape(match.group(1)).replace(" ", "%20"),
        )

    # 2) Legacy flat tables: the ICAO is embedded in the file name.
    for href, _inner in ANCHOR_RE.findall(page or ""):
        path = href.lower().split("?", 1)[0]
        if not path.endswith(".pdf"):
            continue
        if "shared-documents" in path or "terms" in path:
            continue
        url = html.unescape(href).replace(" ", "%20")
        if url in seen_urls:
            continue
        filename = unquote(href.rsplit("/", 1)[-1]).rsplit(".", 1)[0]
        icao = icao_of(filename)
        if not icao:
            continue
        if AD_SECTION_RE.match(filename.strip()):
            _add(icao, "OTHER", f"AIP AD 2 {icao} (section)", "", url)
            continue
        chart_type = classify_description(filename)
        if not chart_type:
            continue
        name = pretty_name(icao, filename)
        _add(icao, chart_type, name, runway_of(name), url)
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
        pages = list(DEFAULT_PAGES)
        configured = self.config.get("index_pages")
        if isinstance(configured, list):
            for page in configured:
                if page not in pages:
                    pages.append(str(page))
        # Always keep the full Aeronautical Charts index discoverable, even when
        # config.json carries an older index_pages list.
        self.pages = pages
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
