"""SIA (France / DSNA) eAIP chart provider (keyless).

France publishes its AIP as an **eAIP HTML package**. The current edition is
advertised on the SIA site map page (``/plandesite``) as links of the form::

    https://www.sia.aviation-civile.gouv.fr/documents/htmlshow?f=dvd/eAIP_01_OCT_2026/FRANCE/home.html

The ``eAIP_<DD>_<MMM>_<YYYY>`` folder name carries the AIRAC effective date; the
package itself lives under
``…/media/dvd/<eAIP folder>/<PACKAGE>/AIRAC-<YYYY-MM-DD>/html/eAIP/``.

SIA publishes multiple packages for metropolitan France and overseas territories
(e.g. ``FRANCE``/LF, ``PAC-P``/NT French Polynesia, ``PAC-N``/NW New Caledonia,
``CAR-SAM-NAM``/TF, ``RUN``/FM). SimNav maps ICAO prefixes to the appropriate
package via configuration.

Each aerodrome has an AD 2 page (``FR-AD-2.<ICAO>-fr-FR.html``) which links its
charts as individual PDFs under ``Cartes/<ICAO>/``::

    <div class="Figure"><a href="Cartes/LFPG/AD_2_LFPG_IAC_RWY08L_FNA_ILS_CAT123_LOC.pdf">…</a></div>

The file name encodes the ICAO, the chart type (``ADC``, ``AOC``, ``APDC``,
``GMC``, ``AMG``, ``PATC``, ``SID``, ``STAR``, ``IAC``) and the runway, so the
SimNav runway drill-down works without guessing. The AD page also lists
archived amendments; SimNav keeps the current package links only. The PDFs are
published openly, so SimNav serves them live through its local proxy (no copies
stored), in line with SIA's terms.
"""

import html
import re
import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

SITEMAP_URL = "https://www.sia.aviation-civile.gouv.fr/plandesite"
MEDIA_ROOT = "https://www.sia.aviation-civile.gouv.fr/media"
HOME_RE = re.compile(
    r"dvd/(eAIP_(\d{2})_([A-Z]{3})_(\d{4}))/([^/]+)/home\.html"
)
# Each package's home page publishes its own effective date in the JS init call,
# which can differ from the global edition shown on /plandesite (e.g. CAR-SAM-NAM
# stays on AIRAC 2026-10-01 while metropolitan France moves to 2026-11-26).
PACKAGE_INIT_RE = re.compile(
    r"init\s*\(\s*['\"][^'\"]*['\"]\s*,\s*['\"](\d{4})['\"]\s*,\s*"
    r"['\"](\d{2})['\"]\s*,\s*['\"](\d{2})['\"]",
    re.IGNORECASE,
)
# Default ICAO prefix -> SIA eAIP package folder.
DEFAULT_PACKAGES = {
    "LF": "FRANCE",
    "NT": "PAC-P",
    "NW": "PAC-N",
    "SO": "CAR-SAM-NAM",  # French Guiana / Antilles-Guyane
    "TF": "CAR-SAM-NAM",  # Guadeloupe/Martinica/St Barth/St Martin (GP/MQ/BL/MF)
    "FM": "RUN",  # Réunion (FMEE/FMEP) and Mayotte (FMCZ)
}
PDF_RE = re.compile(
    r"""href=["']([^"']*Cartes/[^"']+?\.pdf)["']""", re.IGNORECASE
)
# Runway token: "RWY08L", "RWY26R", "RWY09", or a run of ends joined by "-" or
# "_" such as "RWY08L-08R-26L-26R" (LFPG) or "RWY17L_17R" (LFLL). Charts
# covering several ends resolve to "" so the UI groups them at category level.
RUNWAY_RE = re.compile(r"RWY([0-9]{2}[LRC]?(?:[-_][0-9]{2}[LRC]?)*)", re.IGNORECASE)
# "DATA" files are textual coding tables (SID/STAR/approach code), not charts.
DATA_MARKER = "_DATA_"

MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

# File-name token → SimNav chart type. Tokens not listed become OTHER.
TYPE_MAP = {
    "ADC": "ADC",
    "AOC": "AOC",
    "APDC": "APDC",
    "GMC": "AGMC",
    "AMG": "AGMC",
    "PATC": "PDC",
    "SID": "SID",
    "STAR": "STAR",
    "IAC": "IAC",
    "VAC": "VAC",
}


def parse_home(sitemap_html: str) -> Optional[str]:
    """Return ``folder|iso`` for the current eAIP edition, or None."""
    match = HOME_RE.search(sitemap_html or "")
    if not match:
        return None
    folder, day, mon, year = match.group(1), match.group(2), match.group(3), match.group(4)
    try:
        iso = f"{int(year):04d}-{MONTHS[mon.upper()]:02d}-{int(day):02d}"
    except (KeyError, ValueError):
        return None
    return f"{folder}|{iso}"


def parse_package_init(home_html: str) -> Optional[str]:
    """Return ``YYYY-MM-DD`` from a package's ``init(...)`` call, if present."""
    match = PACKAGE_INIT_RE.search(home_html or "")
    if not match:
        return None
    try:
        return f"{int(match.group(1)):04d}-{int(match.group(2)):02d}-{int(match.group(3)):02d}"
    except ValueError:
        return None


def classify_fr(filename: str) -> str:
    """Map a French chart file name to a SimNav chart type."""
    stem = filename.rsplit("/", 1)[-1]
    stem = stem[:-4] if stem.lower().endswith(".pdf") else stem
    token = re.sub(r"^AD_2_[A-Z0-9]{4}_", "", stem, flags=re.IGNORECASE)
    head = token.split("_", 1)[0].upper()
    return TYPE_MAP.get(head, "OTHER")


def runway_from_name(filename: str) -> str:
    """Return the runway end from ``…_RWY08L_…`` or "" when not a single one."""
    ends = set()
    for run in RUNWAY_RE.findall(filename or ""):
        for end in re.split(r"[-_]", run):
            if end:
                ends.add(end.upper())
    if len(ends) == 1:
        return ends.pop()
    return ""


def pretty_name(filename: str, icao: str) -> str:
    """Human title built from the file stem (drops the ``AD_2_<ICAO>_`` prefix)."""
    stem = filename.rsplit("/", 1)[-1]
    stem = stem[:-4] if stem.lower().endswith(".pdf") else stem
    stem = re.sub(rf"^AD_2_{re.escape(icao)}_", "", stem, flags=re.IGNORECASE)
    return " ".join(stem.replace("_", " ").split()) or filename


def parse_ad_page(page: str, icao: str) -> List[Chart]:
    """Parse a French AD 2 page into its chart list (with absolute URLs)."""
    charts: List[Chart] = []
    seen = set()
    for href in PDF_RE.findall(page or ""):
        filename = href.rsplit("/", 1)[-1]
        if DATA_MARKER in filename or "_DATA." in filename:
            continue
        if filename in seen:
            continue
        seen.add(filename)
        charts.append(
            Chart(
                id=filename,
                name=pretty_name(filename, icao),
                type=classify_fr(filename),
                url=href,
                source="fr_sia",
                runway=runway_from_name(filename),
            )
        )
    return charts


class FrSiaProvider(ChartProvider):
    name = "fr_sia"
    label = "eAIP França (SIA)"
    # File names encode the runway ("RWY08L"), so let the service trust it.
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.sitemap_url = self.config.get("sitemap_url", SITEMAP_URL)
        self.media_root = self.config.get("media_root", MEDIA_ROOT)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        packages = self.config.get("packages") or {}
        # Merge the validated defaults with the configured map so overseas
        # packages (SO/TF/FM) keep working even when config.json carries an
        # older packages list. Configured entries win on conflicts.
        merged = dict(DEFAULT_PACKAGES)
        merged.update({str(k).upper(): str(v) for k, v in packages.items()})
        self.packages = merged
        restrict = self.config.get("restrict_to")
        configured = [p.upper() for p in (restrict or self.packages.keys())]
        # config.json keeps the approved five flight profiles and may contain an
        # older restrict_to list. Keep every published package discoverable so
        # overseas territories (SO/TF/FM) continue to work at runtime.
        self.prefixes = sorted(set(configured) | {p.upper() for p in DEFAULT_PACKAGES})
        self._edition: Optional[tuple] = None  # (folder, iso)
        self._edition_fetched = 0.0
        self._roots: dict = {}
        self._pages: dict = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(p) for p in self.prefixes)

    def _package_for(self, icao: str) -> Optional[str]:
        icao = (icao or "").upper()
        for prefix, package in self.packages.items():
            if icao.startswith(prefix):
                return package
        return None

    async def _edition_cached(self, client: httpx.AsyncClient) -> Optional[tuple]:
        now = time.monotonic()
        if self._edition and (now - self._edition_fetched) < self.cache_seconds:
            return self._edition
        try:
            response = await client.get(
                self.sitemap_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._edition
        if response.status_code != 200:
            return self._edition
        found = parse_home(response.text)
        if found:
            folder, iso = found.split("|", 1)
            self._edition = (folder, iso)
            self._edition_fetched = now
        return self._edition

    async def _root_cached(self, client: httpx.AsyncClient, package: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._roots.get(package)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        edition = await self._edition_cached(client)
        if not edition:
            return cached[1] if cached else None
        folder, iso = edition
        # The package can lag behind the global edition. Read its own home page
        # and prefer the effective date advertised there.
        package_home = f"{self.media_root}/dvd/{folder}/{package}/home.html"
        try:
            home = await client.get(
                package_home, headers=DEFAULT_HEADERS, timeout=45
            )
            if home.status_code == 200:
                iso = parse_package_init(home.text) or iso
        except httpx.HTTPError:
            pass
        root = f"{self.media_root}/dvd/{folder}/{package}/AIRAC-{iso}/html/eAIP/"
        self._roots[package] = (now, root)
        return root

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
        package = self._package_for(icao)
        if not package:
            return []
        root = await self._root_cached(client, package)
        if not root:
            return []
        ad_url = urljoin(root, f"FR-AD-2.{icao}-fr-FR.html")
        page = await self._page_cached(client, ad_url)
        if not page:
            return []
        charts = parse_ad_page(page, icao)
        for chart in charts:
            chart.url = urljoin(ad_url, chart.url)
        return charts
