"""Worldwide airport index backed by OurAirports (public domain).

OurAirports publishes CSV dumps that are small enough to keep fully in memory.
We download ``airports.csv`` (and ``runways.csv``) once, cache them on disk, and
serve fast lookups/searches by ICAO, IATA, GPS code, name or city.
"""

import csv
import pickle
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
    "le_heading_degT", "he_heading_degT",
    "le_latitude_deg", "le_longitude_deg", "he_latitude_deg", "he_longitude_deg",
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
        # Vários códigos podem apontar para o mesmo aeródromo (ident legado do
        # simulador, ICAO atual, GPS e código local). Os mapas ficam separados
        # para que o código atual tenha prioridade sem esconder o alias.
        self.by_ident: Dict[str, dict] = {}
        self.by_icao: Dict[str, dict] = {}
        self.by_gps: Dict[str, dict] = {}
        self.by_local: Dict[str, dict] = {}
        self.by_iata: Dict[str, dict] = {}
        self.runways: Dict[str, List[dict]] = {}
        # Pistas marcadas como fechadas no OurAirports. Ficam separadas das
        # ativas para a ficha do aeroporto poder exibi-las com o selo FECHADA
        # sem que entrem em sugestão de pista, traslado ou pista mínima.
        self.closed_runways: Dict[str, List[dict]] = {}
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
            signature = self._source_signature(
                (airports_path, runways_path, freq_path)
            )
            # Reaproveita o parse anterior: ler três CSVs custa segundos no
            # primeiro plano de cada abertura; o pickle leva poucas dezenas de
            # milissegundos. A assinatura (mtime + tamanho) invalida o cache
            # quando o OurAirports é atualizado.
            if not force and self._load_parsed_cache(signature):
                self.loaded_at = time.time()
                self.error = None
                return self.stats()
            self._parse_airports(airports_path)
            self._parse_runways(runways_path)
            self._parse_frequencies(freq_path)
            self._save_parsed_cache(signature)
            self.loaded_at = time.time()
            self.error = None
        except Exception as exc:  # pragma: no cover - network dependent
            self.error = str(exc)
        return self.stats()

    # ------------------------------------------------------- cache do parse
    PARSED_CACHE_VERSION = 1

    def _parsed_cache_path(self) -> Path:
        return self.cache_dir / f"parsed-v{self.PARSED_CACHE_VERSION}.pkl"

    @staticmethod
    def _source_signature(paths) -> list:
        signature = []
        for path in paths:
            stat = path.stat()
            signature.append([path.name, stat.st_mtime_ns, stat.st_size])
        return signature

    def _load_parsed_cache(self, signature: list) -> bool:
        path = self._parsed_cache_path()
        try:
            blob = pickle.loads(path.read_bytes())
        except (OSError, ValueError, pickle.PickleError, EOFError):
            return False
        if (
            not isinstance(blob, dict)
            or blob.get("version") != self.PARSED_CACHE_VERSION
            or blob.get("signature") != signature
        ):
            return False
        self.airports = blob.get("airports") or []
        self.by_ident = blob.get("by_ident") or {}
        self.by_icao = blob.get("by_icao") or {}
        self.by_gps = blob.get("by_gps") or {}
        self.by_local = blob.get("by_local") or {}
        self.by_iata = blob.get("by_iata") or {}
        self.runways = blob.get("runways") or {}
        self.closed_runways = blob.get("closed_runways") or {}
        self.frequencies = blob.get("frequencies") or {}
        self._search_cache = {}
        return bool(self.airports)

    def _save_parsed_cache(self, signature: list) -> None:
        blob = {
            "version": self.PARSED_CACHE_VERSION,
            "signature": signature,
            "airports": self.airports,
            "by_ident": self.by_ident,
            "by_icao": self.by_icao,
            "by_gps": self.by_gps,
            "by_local": self.by_local,
            "by_iata": self.by_iata,
            "runways": self.runways,
            "closed_runways": self.closed_runways,
            "frequencies": self.frequencies,
        }
        path = self._parsed_cache_path()
        tmp = path.with_suffix(path.suffix + ".tmp")
        try:
            tmp.write_bytes(pickle.dumps(blob, protocol=pickle.HIGHEST_PROTOCOL))
            tmp.replace(path)
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass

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
        self.by_icao = {}
        self.by_gps = {}
        self.by_local = {}
        self.by_iata = {}
        self._search_cache = {}
        with open(path, "r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                ident = (row.get("ident") or "").strip()
                if not ident:
                    continue
                icao = (row.get("icao_code") or "").strip()
                gps = (row.get("gps_code") or "").strip()
                local = (row.get("local_code") or "").strip()
                iata = (row.get("iata_code") or "").strip()
                if not icao:
                    icao = gps if len(gps) == 4 else (ident if len(ident) == 4 else "")
                entry = {
                    "id": (row.get("id") or "").strip(),
                    "ident": ident,
                    "icao": icao.upper(),
                    "gps_code": gps.upper(),
                    "local_code": local.upper(),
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
                region = (entry.get("iso_region") or "").strip()
                region_short = region.split("-", 1)[1] if "-" in region else region
                entry["_region"] = _norm(region)
                entry["_region_short"] = _norm(region_short)
                entry["_country"] = _norm(entry.get("iso_country") or "")
                entry["_hay"] = " ".join([entry["_name"], entry["_city"], _norm(ident), _norm(icao),
                                          _norm(iata), _norm(gps), _norm(local), entry["_region"],
                                          entry["_region_short"], entry["_country"]])
                self.airports.append(entry)
                self.by_ident[ident.upper()] = entry
                if icao:
                    self.by_icao[icao.upper()] = entry
                if gps:
                    self.by_gps[gps.upper()] = entry
                if local:
                    self.by_local[local.upper()] = entry
                if iata:
                    self.by_iata[iata.upper()] = entry

    def _parse_runways(self, path: Path):
        self.runways = {}
        self.closed_runways = {}
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                ident = (row.get("airport_ident") or "").strip().upper()
                if not ident:
                    continue
                entry = {col: (row.get(col) or "").strip() for col in RUNWAY_COLUMNS}
                entry["length_ft"] = _to_float(row.get("length_ft"))
                entry["width_ft"] = _to_float(row.get("width_ft"))
                for k in ("le_heading_degT","he_heading_degT","le_latitude_deg","le_longitude_deg","he_latitude_deg","he_longitude_deg"):
                    v = _to_float(row.get(k))
                    if v is not None:
                        entry[k] = v
                if (row.get("closed") or "0") == "1":
                    self.closed_runways.setdefault(ident, []).append(entry)
                    continue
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
            "closed_runways": sum(len(v) for v in self.closed_runways.values()),
            "frequencies": sum(len(v) for v in self.frequencies.values()),
            "loaded": self.loaded_at is not None,
            "error": self.error,
        }

    @staticmethod
    def _public(entry: dict) -> dict:
        return {key: value for key, value in entry.items() if not key.startswith("_")}

    def _score(self, entry: dict, query: str, tokens=None) -> Optional[int]:
        ident = entry["ident"].lower()
        icao = (entry.get("icao") or "").lower()
        iata = (entry.get("iata") or "").lower()
        gps = (entry.get("gps_code") or "").lower()
        local = (entry.get("local_code") or "").lower()
        name = entry.get("_name", "")
        city = entry.get("_city", "")
        region = entry.get("_region", "")
        region_short = entry.get("_region_short", "")
        country = entry.get("_country", "")
        hay = entry.get("_hay", "")

        # O código ICAO atual tem prioridade sobre o ident legado do simulador.
        # Assim SWNV encontra a fazenda (ICAO atual) e SBNV encontra o aeródromo
        # de Goiânia; o alias antigo continua visível na lista.
        if icao and query == icao:
            base = 0
        elif query == ident or (iata and query == iata) or (gps and query == gps) or (local and query == local):
            base = 1
        elif (icao and icao.startswith(query)) or ident.startswith(query) or \
                (iata and iata.startswith(query)) or (gps and gps.startswith(query)) or \
                (local and local.startswith(query)):
            base = 2
        else:
            tokens = tokens or [t for t in query.replace(",", " ").split() if t]
            if not tokens:
                return None
            # Todos os tokens devem aparecer em algum campo relevante
            if not all(t in hay for t in tokens):
                return None
            # Penaliza match só por país/região genérica quando há outros tokens
            if any(t == country and len(tokens) == 1 for t in tokens):
                return None
            if query in name or query in city:
                base = 2
            elif name.startswith(query) or city.startswith(query):
                base = 2
            elif any(t in name for t in tokens):
                base = 4
            elif any(t in city for t in tokens):
                base = 5
            elif any(t in ident or t in icao or (iata and t in iata) or (gps and t in gps)
                     or (local and t in local) for t in tokens):
                base = 3
            else:
                base = 6

        # Bônus: cidade exata aumenta relevância (ex.: "Rio Verde" vs "Rio Verde de Mato Grosso")
        bonus = 0
        if tokens is None:
            tokens = [t for t in query.replace(",", " ").split() if t]
        if len(tokens) >= 2 and city:
            joined = " ".join(tokens)
            if city == joined:
                bonus -= 3
            elif city.startswith(joined):
                bonus -= 2
        # Bônus quando token de região/estado bate (ex.: GO, BR-GO)
        for t in tokens:
            if t and (t == region_short or t == region or t == country):
                bonus -= 2
        return max(0, base * 10 + TYPE_RANK.get(entry.get("type"), 5) + bonus)

    def search(self, query: str, limit: int = 25) -> List[dict]:
        raw = (query or "").strip()
        query = _norm(raw)
        query = " ".join(query.replace(",", " ").split())
        if len(query) < 2 or not self.airports:
            return []
        limit = max(1, min(int(limit or 25), 100))
        cache_key = f"{query}|{limit}"
        if cache_key in self._search_cache:
            return self._search_cache[cache_key]
        tokens = [t for t in query.split() if t]
        scored = []
        for entry in self.airports:
            score = self._score(entry, query, tokens=tokens)
            if score is not None:
                scored.append((score, TYPE_RANK.get(entry.get("type"), 5), entry.get("_name", ""), entry))
        scored.sort(key=lambda item: (item[0], item[1], item[2]))
        results = [self._public(entry) for _, _, _, entry in scored[:limit]]
        self._search_cache[cache_key] = results
        return results

    def _all_matches(self, code: str) -> List[dict]:
        code = (code or "").strip().upper()
        out: List[dict] = []
        for mapping in (self.by_icao, self.by_ident, self.by_gps, self.by_local, self.by_iata):
            entry = mapping.get(code)
            if entry is not None and entry not in out:
                out.append(entry)
        return out

    def get(self, ident: str) -> Optional[dict]:
        ident = (ident or "").strip().upper()
        # Código ICAO atual vence o ident legado; os demais aliases são fallback.
        entry = (self.by_icao.get(ident) or self.by_ident.get(ident) or
                 self.by_gps.get(ident) or self.by_local.get(ident) or
                 self.by_iata.get(ident))
        if not entry:
            return None
        detail = self._public(entry)
        detail["runways"] = self.runways.get(entry["ident"].upper(), [])
        detail["closed_runways"] = self.closed_runways.get(entry["ident"].upper(), [])
        detail["frequencies"] = self.frequencies.get(entry["ident"].upper(), [])
        matches = self._all_matches(ident)
        # A lista sempre inclui o próprio aeródromo. Quando há mais de um, o
        # piloto escolhe entre o código atual e o alias do simulador; nenhum
        # dos dois é descartado silenciosamente.
        detail["matches"] = [self._public(item) for item in matches]
        return detail
