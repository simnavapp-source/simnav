"""Airservices Australia ERSA chart provider (keyless).

Airservices publishes the **En Route Supplement Australia (ERSA)** as one big
index page (``aip/aip.asp?pg=40&vdate=<date>&ver=<n>``) listing every aerodrome
with links to its ERSA documents::

    <tr>
      <td>SYDNEY/KINGSFORD SMITH</td>
      <td>[<a href="/aip/current/ersa/FAC_YSSY_03SEP2026.pdf">FAC</a>]</td>
      <td>[<a href="/aip/current/ersa/RDS_YSSY_03SEP2026.pdf">RDS</a>]</td>
    </tr>

Each airport has a **FAC** sheet ("Facilities" - the aerodrome/AD chart) and,
for larger airports, an **RDS** sheet ("Runway Distances / declared distances").

The full **Departure and Approach Procedures (DAP)** chart set (SID/STAR/IAC) is
*paid commercial data* (USD 2,960 on data.airservicesaustralia.com), so only the
freely published ERSA documents are exposed here. The latter are served live via
the local proxy; SimNav stores no copies, in line with Airservices' terms.

The index is keyed by ``vdate`` (e.g. ``03SEP2026``); the connector discovers
the current cycle from the AIP landing page (``aip/aip.asp?pg=10``) and prefers
the newest cycle whose effective date is not in the future.
"""

import re
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

LANDING_URL = "https://www.airservicesaustralia.com/aip/aip.asp?pg=10"
ERSA_PAGE_URL = "https://www.airservicesaustralia.com/aip/aip.asp"
HOST = "https://www.airservicesaustralia.com"
ERSA_LINK_RE = re.compile(
    r"aip\.asp\?pg=40(?:&amp;|&)vdate=(\d{2}[A-Z]{3}\d{4})(?:&amp;|&)ver=(\d+)"
)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
FAC_RE = re.compile(
    r'href="([^"]*?/aip/(?:current|pending)/ersa/FAC_([A-Z0-9]{4})_[^"]*?\.pdf)"',
    re.IGNORECASE,
)
RDS_RE = re.compile(r'href="([^"]*?/aip/(?:current|pending)/ersa/RDS_[A-Z0-9]{4}_[^"]*?\.pdf)"', re.IGNORECASE)
NAME_RE = re.compile(r"<td[^>]*>\s*([^<>]+?)\s*</td>", re.IGNORECASE)
MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}


def parse_cycles(landing_html: str) -> List[str]:
    """Return the ERSA ``vdate`` cycles advertised on the AIP landing page."""
    seen: List[str] = []
    for date, _ver in ERSA_LINK_RE.findall(landing_html):
        if date not in seen:
            seen.append(date)
    return seen


def select_cycle(cycles: List[str], today: str) -> Optional[str]:
    """Newest cycle not in the future (ISO ``today`` = YYYY-MM-DD), else earliest."""
    dated = []
    for date in cycles:
        try:
            dt = datetime.strptime(date, "%d%b%Y").strftime("%Y-%m-%d")
        except ValueError:
            continue
        dated.append((dt, date))
    if not dated:
        return cycles[-1] if cycles else None
    dated.sort()
    past = [raw for dt, raw in dated if dt <= today]
    return past[-1] if past else dated[0][1]


def parse_ersa_index(index_html: str) -> Dict[str, dict]:
    """Map ICAO → {"name", "fac", "rds"} with absolute URLs."""
    index: Dict[str, dict] = {}
    for block in ROW_RE.findall(index_html):
        match = FAC_RE.search(block)
        if not match:
            continue
        path, icao = match.group(1), match.group(2).upper()
        name_match = NAME_RE.search(block)
        name = " ".join(name_match.group(1).split()) if name_match else icao
        entry = index.setdefault(icao, {"name": name, "fac": "", "rds": ""})
        entry["fac"] = urljoin(HOST, path)
        if name and name != icao:
            entry["name"] = name
        rds = RDS_RE.search(block)
        if rds:
            entry["rds"] = urljoin(HOST, rds.group(1))
    return index


class AuAirservicesProvider(ChartProvider):
    name = "au_airservices"
    label = "AIP Austrália (Airservices - ERSA)"
    cycle_ttl = 3600.0
    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.landing_url = self.config.get("landing_url", LANDING_URL)
        self.ersa_url = self.config.get("ersa_url", ERSA_PAGE_URL)
        self.prefixes = [p.upper() for p in self.config.get("restrict_to", ["Y"])]
        self._cycle: Optional[str] = None
        self._cycle_fetched = 0.0
        self._index: Optional[Dict[str, dict]] = None
        self._index_fetched = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        return any(icao.startswith(prefix) for prefix in self.prefixes)

    async def _cycle_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._cycle and (now - self._cycle_fetched) < self.cycle_ttl:
            return self._cycle
        try:
            response = await client.get(
                self.landing_url, headers=DEFAULT_HEADERS, timeout=45
            )
        except httpx.HTTPError:
            return self._cycle
        if response.status_code == 200:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            cycle = select_cycle(parse_cycles(response.text), today)
            if cycle:
                self._cycle = cycle
                self._cycle_fetched = now
        return self._cycle

    async def _index_cached(
        self, client: httpx.AsyncClient, cycle: str
    ) -> Dict[str, dict]:
        now = time.monotonic()
        if self._index is not None and (now - self._index_fetched) < self.index_ttl:
            return self._index
        url = f"{self.ersa_url}?pg=40&vdate={cycle}&ver=1"
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return self._index or {}
        if response.status_code == 200:
            self._index = parse_ersa_index(response.text)
            self._index_fetched = now
        return self._index or {}

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        cycle = await self._cycle_cached(client)
        if not cycle:
            return []
        index = await self._index_cached(client, cycle)
        entry = index.get(icao)
        if not entry:
            return []
        charts: List[Chart] = []
        if entry.get("fac"):
            charts.append(
                Chart(
                    id=f"FAC_{icao}",
                    name=f"ERSA FAC - {entry['name']}",
                    type="ADC",
                    url=entry["fac"],
                    source=self.name,
                    runway="",
                )
            )
        if entry.get("rds"):
            charts.append(
                Chart(
                    id=f"RDS_{icao}",
                    name=f"ERSA RDS - {entry['name']}",
                    type="OTHER",
                    url=entry["rds"],
                    source=self.name,
                    runway="",
                )
            )
        return charts
