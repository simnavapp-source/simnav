"""Worldwide airport index backed by OurAirports (public domain).

OurAirports publishes CSV dumps that are small enough to keep fully in memory.
We download ``airports.csv`` (and ``runways.csv``) once, cache them on disk, and
serve fast lookups/searches by ICAO, IATA, GPS code, name or city.
"""

import csv
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional

import httpx

AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
RUNWAYS_URL = "https://davidmegginson.github.io/ourairports-data/runways.csv"
FREQUENCIES_URL = "https://davidmegginson.github.io/ourairports-data/airport-frequencies.csv"

FREQ_RANK = [
    "ATIS", "UNICOM", "GND", "TWR", "ATC", "APP", "ARR", "DEP", "CTR",
    "DEL", "A/G", "RDO", "FSS", "TAXI", "CTAF", "ATF", "RCO",
]

FREQ_COLUMNS = ("type", "description", "frequency_mhz")

USER_AGENT = "SimNav/0.1 (+https://github.com/)"

TYPE_RANK = {
    "large_airport": 0,
    "medium_airport": 1,
    "small_airport": 2,
    "seaplane_base": 3,
    "heliport": 4,
    "closed": 6,
}

RUNWAY_COLUMNS = (
    "length_ft", "width_ft", "surface", "lighted",
    "closed", "le_ident", "he_ident",
)


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in text if not unicodedata.combining(ch)).lower()


class AirportDatabase:
    def __init__(self, cache_dir: str = "cache", config: Optional[dict] = None):
        config = config or {}
        self.cache_dir = Path(cache_dir) / "ourairports"
        self.enabled = bool(config.get("enabled", True))
        self.refresh_days = float(config.get("refresh_days", 30))
        self.airports_url = config.get("airports_url", AIRPORTS_URL)
        self.runways_url = config.get("runways_url", RUNWAYS_URL)
        self.frequencies_url = config.get("frequencies_url", FREQUENCIES_URL)
        self.airports: List[dict] = []
        self.by_ident: Dict[str, dict] = {}
        self.runways: Dict[str, List[dict]] = {}
        self.frequencies: Dict[str, List[dict]] = {}
        self.loaded_at: Optional[float] = None
        self.error: Optional[str] = None
        self._search_cache: Dict[str, List[dict]] = {}

    # ------------------------------------------------------------------ load
    def load(self, force: bool = False) -> dict:
        if not self.enabled:
            return self.stats()
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            airports_path = self.cache_dir / "airports.csv"
            runways_path = self.cache_dir / "runways.csv"
            freq_path = self.cache_dir / "airport-frequencies.csv"
            self._ensure_file(airports_path, self.airports_url, force)
            self._ensure_file(runways_path, self.runways_url, force)
            self._ensure_file(freq_path, self.frequencies_url, force)
            self._parse_airports(airports_path)
            self._parse_runways(runways_path)
            self._parse_frequencies(freq_path)
            self.loaded_at = time.time()
            self.error = None
        except Exception as exc:  # pragma: no cover - network dependent
            self.error = str(exc)
        return self.stats()

    def _ensure_file(self, path: Path, url: str, force: bool):
        fresh = False
        if path.exists() and not force:
            age_days = (time.time() - path.stat().st_mtime) / 86400.0
            fresh = age_days < self.refresh_days
        if fresh:
            return
        try:
            with httpx.stream("GET", url, headers={"User-Agent": USER_AGENT},
                              timeout=60, follow_redirects=True) as response:
                response.raise_for_status()
                tmp = path.with_suffix(path.suffix + ".tmp")
                with open(tmp, "wb") as handle:
                    for chunk in response.iter_bytes():
                        handle.write(chunk)
                tmp.replace(path)
        except Exception:
            if not path.exists():
                raise

    def _parse_airports(self, path: Path):
        self.airports = []
        self.by_ident = {}
        self._search_cache = {}
        with open(path, "r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                ident = (row.get("ident") or "").strip()
                if not ident:
                    continue
                icao = (row.get("icao_code") or "").strip()
                gps = (row.get("gps_code") or "").strip()
                iata = (row.get("iata_code") or "").strip()
                if not icao:
                    icao = gps if len(gps) == 4 else (ident if len(ident) == 4 else "")
                entry = {
                    "ident": ident,
                    "icao": icao.upper(),
                    "iata": iata.upper(),
                    "name": (row.get("name") or "").strip(),
                    "type": (row.get("type") or "").strip(),
                    "city": (row.get("municipality") or "").strip(),
                    "iso_country": (row.get("iso_country") or "").strip(),
                    "iso_region": (row.get("iso_region") or "").strip(),
                    "lat": _to_float(row.get("latitude_deg")),
                    "lon": _to_float(row.get("longitude_deg")),
                    "elevation_ft": _to_float(row.get("elevation_ft")),
                    "scheduled_service": (row.get("scheduled_service") or "").strip(),
                    "home_link": (row.get("home_link") or "").strip(),
                    "wikipedia_link": (row.get("wikipedia_link") or "").strip(),
                }
                entry["_name"] = _norm(entry["name"])
                entry["_city"] = _norm(entry["city"])
                self.airports.append(entry)
                self.by_ident[ident.upper()] = entry
                if icao:
                    self.by_ident.setdefault(icao.upper(), entry)
                if iata:
                    self.by_ident.setdefault(iata.upper(), entry)

    def _parse_runways(self, path: Path):
        self.runways = {}
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if (row.get("closed") or "0") == "1":
                    continue
                ident = (row.get("airport_ident") or "").strip().upper()
                if not ident:
                    continue
                entry = {col: (row.get(col) or "").strip() for col in RUNWAY_COLUMNS}
                entry["length_ft"] = _to_float(row.get("length_ft"))
                entry["width_ft"] = _to_float(row.get("width_ft"))
                self.runways.setdefault(ident, []).append(entry)

    def _parse_frequencies(self, path: Path):
        self.frequencies = {}
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                ident = (row.get("airport_ident") or "").strip().upper()
                mhz = (row.get("frequency_mhz") or "").strip()
                if not ident or not mhz:
                    continue
                freq = {
                    "type": (row.get("type") or "").strip() or "OTHER",
                    "description": (row.get("description") or "").strip(),
                    "mhz": float(mhz),
                }
                self.frequencies.setdefault(ident, []).append(freq)
        for items in self.frequencies.values():
            items.sort(key=lambda f: (
                FREQ_RANK.index(f["type"].upper()) if f["type"].upper() in FREQ_RANK else len(FREQ_RANK),
                -f["mhz"],
            ))

    # ------------------------------------------------------------- lookups
    def stats(self) -> dict:
        return {
            "enabled": self.enabled,
            "airports": len(self.airports),
            "runways": sum(len(v) for v in self.runways.values()),
            "frequencies": sum(len(v) for v in self.frequencies.values()),
            "loaded": self.loaded_at is not None,
            "error": self.error,
        }

    @staticmethod
    def _public(entry: dict) -> dict:
        return {key: value for key, value in entry.items() if not key.startswith("_")}

    def _score(self, entry: dict, query: str) -> Optional[int]:
        ident = entry["ident"].lower()
        iata = entry["iata"].lower()
        name = entry["_name"]
        city = entry["_city"]
        if query == ident or (iata and query == iata):
            base = 0
        elif ident.startswith(query) or (iata and iata.startswith(query)):
            base = 1
        elif name.startswith(query) or city.startswith(query):
            base = 2
        elif query in ident:
            base = 3
        elif query in name:
            base = 4
        elif query in city:
            base = 5
        else:
            return None
        return base * 10 + TYPE_RANK.get(entry["type"], 5)

    def search(self, query: str, limit: int = 25) -> List[dict]:
        query = _norm((query or "").strip())
        if len(query) < 2 or not self.airports:
            return []
        cache_key = f"{query}|{limit}"
        if cache_key in self._search_cache:
            return self._search_cache[cache_key]
        scored = []
        for entry in self.airports:
            score = self._score(entry, query)
            if score is not None:
                scored.append((score, entry["_name"], entry))
        scored.sort(key=lambda item: (item[0], item[1]))
        results = [self._public(entry) for _, _, entry in scored[:limit]]
        self._search_cache[cache_key] = results
        return results

    def get(self, ident: str) -> Optional[dict]:
        ident = (ident or "").strip().upper()
        entry = self.by_ident.get(ident)
        if not entry:
            return None
        detail = self._public(entry)
        detail["runways"] = self.runways.get(entry["ident"].upper(), [])
        detail["frequencies"] = self.frequencies.get(entry["ident"].upper(), [])
        return detail
