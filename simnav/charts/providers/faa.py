"""FAA d-TPP chart provider (United States) — keyless.

The FAA publishes the full Digital Terminal Procedures Publication as a single
XML metafile per AIRAC cycle::

    https://aeronav.faa.gov/d-tpp/<cycle>/xml_data/d-TPP_Metafile.xml

Each ``<airport_name>`` holds ``<record>`` entries with a ``chart_code``
(``IAP``, ``DP``, ``STAR``, ``APD`` ...), the human ``chart_name`` and the PDF
file name that is served from ``https://aeronav.faa.gov/d-tpp/<cycle>/<pdf>``.

The metafile is ~16 MB, so the directory listing is used to find the current
cycle and the parsed index is cached on disk between requests.
"""

import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import httpx

from ..base import Chart, ChartProvider

CYCLE_RE = re.compile(r"/d-tpp/(\d{4})/")
FROM_EDATE_RE = re.compile(r'from_edate="[0-9]{4}Z\s+(\d{2})/(\d{2})/(\d{2})"')

# FAA chart_code -> SimNav chart type.
FAA_TYPE_MAP = {
    "IAP": "IAC",
    "IAC": "IAC",
    "DP": "SID",
    "ODP": "SID",
    "ODPS": "SID",
    "STR": "STAR",
    "STAR": "STAR",
    "APD": "ADC",
    "MIN": "MIN",
    "DVA": "OTHER",
    "HOT": "OTHER",
    "LAH": "OTHER",
    "TAXI": "OTHER",
    "DAU": "OTHER",
}


def _effective_ok(head: str) -> bool:
    """True when the cycle's from_edate is not in the future."""
    match = FROM_EDATE_RE.search(head or "")
    if not match:
        return True
    month, day, year = (int(part) for part in match.groups())
    try:
        start = datetime(2000 + year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return True
    return start <= datetime.now(timezone.utc)


def parse_metafile(source) -> Dict[str, List[dict]]:
    """Index a d-TPP metafile by ICAO ident.

    ``source`` may be a path or a text string. Only the fields needed for the
    chart list are kept to keep the in-memory index small.
    """
    if isinstance(source, str) and source.lstrip().startswith("<"):
        import io

        stream = io.StringIO(source)
    else:
        stream = str(source)
    index: Dict[str, List[dict]] = {}
    current = None
    for event, elem in ET.iterparse(stream, events=("start", "end")):
        tag = elem.tag
        if event == "start":
            if tag == "airport_name":
                current = (elem.get("icao_ident") or elem.get("apt_ident") or "").upper()
        elif event == "end":
            if tag == "record" and current:
                code = (elem.findtext("chart_code") or "").strip().upper()
                name = (elem.findtext("chart_name") or "").strip()
                pdf = (elem.findtext("pdf_name") or "").strip()
                if pdf and code:
                    index.setdefault(current, []).append(
                        {
                            "code": code,
                            "name": name or code,
                            "pdf": pdf,
                            "type": FAA_TYPE_MAP.get(code, "OTHER"),
                        }
                    )
                elem.clear()
            elif tag == "airport_name":
                current = None
    return index


DEFAULT_PREFIXES = [
    "K", "PA", "PH", "PG", "PT", "PK", "PM", "PW", "TJ", "TI", "NS",
]
# Pacific territories added with the Oceania mapping. The approved config.json
# predates them and still carries the older list, so always keep these enabled
# even when a configured restrict_to is present.
OCEANIA_PREFIXES = ("PG", "PT", "PK", "PM", "PW", "NS")


class FAAProvider(ChartProvider):
    name = "faa"
    label = "FAA d-TPP (EUA)"

    def __init__(self, config=None):
        super().__init__(config)
        self.base = self.config.get("base", "https://aeronav.faa.gov").rstrip("/")
        configured = self.config.get("restrict_to")
        if configured is None:
            self.prefixes = list(DEFAULT_PREFIXES)
        else:
            self.prefixes = [p.upper() for p in configured]
            # Empty means "open to every ICAO" (see supports); otherwise keep
            # the configured list plus the Pacific prefixes.
            if self.prefixes:
                self.prefixes = sorted(set(self.prefixes) | set(OCEANIA_PREFIXES))
        self.cache_dir = Path(self.config.get("cache_dir", "cache/faa"))
        self.refresh_days = float(self.config.get("refresh_days", 20))
        self.force_cycle = (self.config.get("cycle") or "").strip() or None
        self._index: Optional[Dict[str, List[dict]]] = None
        self._cycle: Optional[str] = None
        self._loaded_at = 0.0

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if not self.prefixes:
            return True
        return any(icao.startswith(prefix) for prefix in self.prefixes)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        import asyncio

        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        await asyncio.to_thread(self._ensure_index)
        if not self._index or not self._cycle:
            return []
        charts = []
        for record in self._index.get(icao, []):
            charts.append(
                Chart(
                    id=record["pdf"],
                    name=f"{record['name']}",
                    type=record["type"],
                    url=f"{self.base}/d-tpp/{self._cycle}/{record['pdf']}",
                    source="faa",
                )
            )
        return charts

    def _ensure_index(self):
        fresh = self._index is not None and (time.time() - self._loaded_at) < self.refresh_days * 86400
        if fresh:
            return
        try:
            self._load()
        except Exception:
            if self._index is None:
                self._index = {}

    def _load(self):
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cycles = self._list_cycles()
        if self.force_cycle:
            cycles = [self.force_cycle]
        for cycle in cycles[:4]:
            path = self.cache_dir / f"d-TPP_Metafile_{cycle}.xml"
            if not path.exists() or self._stale(path):
                self._download(cycle, path)
            if not path.exists():
                continue
            head = path.read_text(encoding="utf-8", errors="ignore")[:400]
            if _effective_ok(head):
                self._index = parse_metafile(path)
                self._cycle = cycle
                self._loaded_at = time.time()
                return
        if cycles:
            path = self.cache_dir / f"d-TPP_Metafile_{cycles[0]}.xml"
            if path.exists():
                self._index = parse_metafile(path)
                self._cycle = cycles[0]
                self._loaded_at = time.time()
                return
        self._index = self._index or {}
        self._loaded_at = time.time()

    def _list_cycles(self) -> List[str]:
        try:
            response = httpx.get(f"{self.base}/d-tpp/", timeout=30, follow_redirects=True)
            if response.status_code == 200:
                cycles = sorted(set(CYCLE_RE.findall(response.text)), reverse=True)
                if cycles:
                    return cycles
        except httpx.HTTPError:
            pass
        cached = sorted(
            (p.stem.rsplit("_", 1)[-1] for p in self.cache_dir.glob("d-TPP_Metafile_*.xml")),
            reverse=True,
        )
        return cached

    def _stale(self, path: Path) -> bool:
        age_days = (time.time() - path.stat().st_mtime) / 86400.0
        return age_days >= self.refresh_days

    def _download(self, cycle: str, path: Path):
        url = f"{self.base}/d-tpp/{cycle}/xml_data/d-TPP_Metafile.xml"
        try:
            with httpx.stream("GET", url, timeout=120, follow_redirects=True) as response:
                if response.status_code != 200:
                    return
                tmp = path.with_suffix(path.suffix + ".tmp")
                with open(tmp, "wb") as handle:
                    for chunk in response.iter_bytes():
                        handle.write(chunk)
                os.replace(tmp, path)
        except httpx.HTTPError:
            return
