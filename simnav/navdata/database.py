import csv
import hashlib
import pickle
import re
import time
from pathlib import Path

from ..flight.geo import haversine_nm
from . import bgl, cifp, parser
from .models import Airport, Fix, Navaid

APT_CACHE_VERSION = 5
APT_CACHE_KEEP = 2
# Cache do parse de earth_nav/fix/awy.dat. Sem ele, cada abertura relia e
# reprocessava centenas de milhares de linhas (segundos no primeiro plano).
DAT_CACHE_VERSION = 2


class NavDatabase:
    def __init__(self, cache_dir="cache"):
        self.navaids = []
        self.fixes = []
        self.airports = []
        self.airway_segments = []
        self.airways_resolved = 0
        self.airways_skipped = 0
        self.navaids_by_ident = {}
        self.fixes_by_ident = {}
        self.airports_by_icao = {}
        self.cycle = ""
        self.source_kind = "none"
        self.sources = []
        self.loaded = False
        self.load_seconds = 0.0
        self.cache_dir = Path(cache_dir)
        self.errors = []
        self.custom_data_path = None
        self._procedures_cache = {}
        self._search_cache = {}

    def _index(self):
        self.navaids_by_ident = {}
        for navaid in self.navaids:
            self.navaids_by_ident.setdefault(navaid.ident.upper(), []).append(navaid)
        self.fixes_by_ident = {}
        for fix in self.fixes:
            self.fixes_by_ident.setdefault(fix.ident.upper(), []).append(fix)
        self._index_airports()

    def _index_airports(self):
        self.airports_by_icao = {}
        for airport in self.airports:
            self.airports_by_icao.setdefault(airport.icao.upper(), airport)

    def _cache_file(self, path):
        path = Path(path)
        try:
            stamp = int(path.stat().st_mtime)
        except OSError:
            return None
        key = hashlib.md5(str(path.resolve()).encode("utf-8")).hexdigest()[:10]
        # v5 inclui os contadores de solo e normaliza a capacidade em 1300.
        return self.cache_dir / f"apt_v{APT_CACHE_VERSION}_{key}_{stamp}.pkl"

    def _prune_apt_cache(self, key):
        """Mantém as gerações recentes deste apt.dat e descarta versões antigas."""
        try:
            files = list(self.cache_dir.glob("apt_*.pkl"))
        except OSError:
            return
        pattern = re.compile(rf"^apt_(?:v(\d+)_)?{re.escape(key)}_")
        current = []
        for path in files:
            match = pattern.match(path.name)
            if not match:
                continue
            version = match.group(1)
            if version is None or int(version) != APT_CACHE_VERSION:
                try:
                    path.unlink()
                except OSError:
                    pass
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            if stat.st_size <= 0:
                try:
                    path.unlink()
                except OSError:
                    pass
                continue
            current.append((stat.st_mtime, path))
        current.sort(key=lambda item: item[0], reverse=True)
        for _, old in current[APT_CACHE_KEEP:]:
            try:
                old.unlink()
            except OSError:
                pass

    def _dat_cache_path(self, paths):
        """Caminho e assinatura do cache de earth_nav/fix/awy.dat."""
        present = [Path(p) for p in paths if Path(p).exists()]
        if not present:
            return None, None
        signature = []
        for path in present:
            try:
                stat = path.stat()
            except OSError:
                return None, None
            signature.append([path.name, stat.st_mtime_ns, stat.st_size])
        key = hashlib.md5(
            str(present[0].parent.resolve()).encode("utf-8")
        ).hexdigest()[:10]
        return self.cache_dir / f"dat_v{DAT_CACHE_VERSION}_{key}.pkl", signature

    def _read_dat_cache(self, paths):
        cache, signature = self._dat_cache_path(paths)
        if cache is None or not cache.is_file():
            return None
        try:
            blob = pickle.loads(cache.read_bytes())
        except (OSError, pickle.PickleError, EOFError, AttributeError):
            return None
        if (
            not isinstance(blob, dict)
            or blob.get("version") != DAT_CACHE_VERSION
            or blob.get("signature") != signature
        ):
            return None
        return blob

    def _write_dat_cache(self, paths, cycles):
        cache, signature = self._dat_cache_path(paths)
        if cache is None:
            return
        blob = {
            "version": DAT_CACHE_VERSION,
            "signature": signature,
            "navaids": self.navaids,
            "fixes": self.fixes,
            "airways": self.airway_segments,
            "navaids_by_ident": self.navaids_by_ident,
            "fixes_by_ident": self.fixes_by_ident,
            "airways_resolved": self.airways_resolved,
            "airways_skipped": self.airways_skipped,
            "cycle": cycles.get("awy") or cycles.get("fix") or cycles.get("nav") or "",
        }
        tmp = cache.with_suffix(cache.suffix + ".tmp")
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(pickle.dumps(blob, protocol=pickle.HIGHEST_PROTOCOL))
            tmp.replace(cache)
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass

    def _read_apt(self, path):
        cache = self._cache_file(path)
        if cache and cache.exists():
            try:
                with open(cache, "rb") as handle:
                    airports = pickle.load(handle)
            except (OSError, pickle.PickleError, EOFError, AttributeError):
                airports = None
            if airports is not None:
                try:
                    self._prune_apt_cache(cache.stem.split("_")[2])
                except IndexError:
                    pass
                return airports
        airports = parser.parse_apt_file(path)
        if cache:
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                with open(cache, "wb") as handle:
                    pickle.dump(airports, handle)
                self._prune_apt_cache(cache.stem.split("_")[2])
            except (OSError, IndexError):
                pass
        return airports

    def load(self, custom_data_path=None, apt_dat_path=None, source_kind="simulator",
             bgl_path=None):
        started = time.time()
        self.navaids = []
        self.fixes = []
        self.airports = []
        self.airway_segments = []
        self.airways_resolved = 0
        self.airways_skipped = 0
        self.cycle = ""
        self.source_kind = "none"
        self.sources = []
        self.errors = []
        self.custom_data_path = str(custom_data_path) if custom_data_path else None
        # MSFS/Navigraph entrega navdata em BGL. Convertemos para os mesmos
        # arquivos .dat usados pelo X-Plane e seguimos pelo mesmo parser.
        custom_dir = Path(custom_data_path) if custom_data_path else None
        has_dat = bool(custom_dir and any((custom_dir / name).is_file()
                                          for name in ("earth_nav.dat", "earth_fix.dat")))
        if not has_dat and bgl_path:
            paths = [bgl_path] if isinstance(bgl_path, (str, Path)) else list(bgl_path)
            converted = bgl.convert_bgls(paths, self.cache_dir / "msfs")
            if converted:
                custom_data_path = str(converted)
                apt_dat_path = str(converted / "apt.dat")
                self.custom_data_path = str(converted)
        self._procedures_cache = {}
        self._search_cache = {}
        # Invalida o índice espacial e o cache de consultas após um reload AIRAC.
        self._nav_generation = getattr(self, "_nav_generation", 0) + 1
        self._geo_grid = None

        cached = None
        if custom_data_path:
            custom = Path(custom_data_path)
            nav_file = custom / "earth_nav.dat"
            fix_file = custom / "earth_fix.dat"
            awy_file = custom / "earth_awy.dat"
            paths = (nav_file, fix_file, awy_file)
            cached = self._read_dat_cache(paths)
            if cached is not None:
                self.navaids = cached.get("navaids") or []
                self.fixes = cached.get("fixes") or []
                self.airway_segments = cached.get("airways") or []
                self.navaids_by_ident = cached.get("navaids_by_ident") or {}
                self.fixes_by_ident = cached.get("fixes_by_ident") or {}
                self.airways_resolved = int(cached.get("airways_resolved") or 0)
                self.airways_skipped = int(cached.get("airways_skipped") or 0)
                self.cycle = cached.get("cycle") or ""
                for path in paths:
                    if path.exists():
                        self.sources.append(str(path))
            else:
                cycles = {}
                if nav_file.exists():
                    try:
                        self.navaids = parser.parse_nav_file(nav_file)
                        self.sources.append(str(nav_file))
                        cycles["nav"] = self._detect_cycle(nav_file)
                    except OSError as exc:
                        self.errors.append(f"earth_nav.dat: {exc}")
                if fix_file.exists():
                    try:
                        self.fixes = parser.parse_fix_file(fix_file)
                        self.sources.append(str(fix_file))
                        cycles["fix"] = self._detect_cycle(fix_file)
                    except OSError as exc:
                        self.errors.append(f"earth_fix.dat: {exc}")
                if awy_file.exists():
                    try:
                        self.airway_segments = parser.parse_awy_file(awy_file)
                        self.sources.append(str(awy_file))
                        cycles["awy"] = self._detect_cycle(awy_file)
                    except OSError as exc:
                        self.errors.append(f"earth_awy.dat: {exc}")
                self.cycle = cycles.get("awy") or cycles.get("fix") or \
                    cycles.get("nav") or self.cycle

        if apt_dat_path and Path(apt_dat_path).exists():
            try:
                self.airports = self._read_apt(apt_dat_path)
                self.sources.append(str(apt_dat_path))
            except OSError as exc:
                self.errors.append(f"apt.dat: {exc}")

        if cached is None:
            self._resolve_airways()
            self._index()
            if custom_data_path:
                self._write_dat_cache(paths, cycles)
        else:
            # O cache já traz aerovias resolvidas e os índices de navaids/fixes.
            # Só o índice de aeroportos depende do apt.dat, lido acima.
            self._index_airports()
            if (self.navaids and not self.navaids_by_ident) or (
                self.fixes and not self.fixes_by_ident
            ):
                self._index()
        self.loaded = True
        self.source_kind = source_kind if self.sources else "none"
        self.load_seconds = round(time.time() - started, 2)
        return self.stats()

    def load_imported(self, base_dir):
        """Carrega a base que o usuário importou para este dispositivo."""
        base = Path(base_dir)
        apt = base / "apt.dat"
        return self.load(
            custom_data_path=str(base),
            apt_dat_path=str(apt) if apt.is_file() else None,
            source_kind="imported",
        )

    def _resolve_airways(self):
        if not self.airway_segments:
            self.airways_resolved = 0
            self.airways_skipped = 0
            return
        by_region = {}
        by_ident = {}
        for fix in self.fixes:
            by_region.setdefault((fix.ident.upper(), fix.region.upper()), (fix.lat, fix.lon))
            by_ident.setdefault(fix.ident.upper(), (fix.lat, fix.lon))
        for navaid in self.navaids:
            by_region.setdefault(
                (navaid.ident.upper(), navaid.region.upper()), (navaid.lat, navaid.lon)
            )
            by_ident.setdefault(navaid.ident.upper(), (navaid.lat, navaid.lon))
        resolved = 0
        skipped = 0
        kept = []
        for seg in self.airway_segments:
            p1 = by_region.get((seg.fix1.upper(), seg.region1.upper())) or by_ident.get(
                seg.fix1.upper()
            )
            p2 = by_region.get((seg.fix2.upper(), seg.region2.upper())) or by_ident.get(
                seg.fix2.upper()
            )
            if p1 and p2:
                seg.lat1, seg.lon1 = p1
                seg.lat2, seg.lon2 = p2
                kept.append(seg)
                resolved += 1
            else:
                skipped += 1
        self.airway_segments = kept
        self.airways_resolved = resolved
        self.airways_skipped = skipped

    def _detect_cycle(self, path):
        """Return only the 4-digit AIRAC cycle from the navdata header."""
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                for _ in range(3):
                    line = handle.readline()
                    if "cycle" not in line.lower():
                        continue
                    match = re.search(r"data cycle\s+(\d{4})", line, re.IGNORECASE)
                    if match:
                        return match.group(1)
        except OSError:
            return ""
        return ""

    def stats(self):
        return {
            "loaded": self.loaded,
            "source": self.source_kind,
            "cycle": self.cycle,
            "navaids": len(self.navaids),
            "fixes": len(self.fixes),
            "airports": len(self.airports),
            "airways": len(self.airway_segments),
            "airways_resolved": self.airways_resolved,
            "airways_skipped": self.airways_skipped,
            "sources": self.sources,
            "load_seconds": self.load_seconds,
            "errors": self.errors,
        }

    def find_airport(self, icao):
        return self.airports_by_icao.get((icao or "").upper())

    # -------------------------------------------------------------- CIFP
    def _ourairports_runway_rows(self, icao, airports_db=None):
        """Metadados reais de pistas (length_ft, le/he) sem inventar valores."""
        rows = []
        if airports_db is not None:
            rows = list((getattr(airports_db, "runways", {}) or {}).get(icao, []) or [])
        if not rows:
            path = self.cache_dir / "ourairports" / "runways.csv"
            if path.is_file():
                try:
                    with open(path, "r", encoding="utf-8", newline="") as handle:
                        for row in csv.DictReader(handle):
                            if (row.get("airport_ident") or "").strip().upper() != icao:
                                continue
                            if (row.get("closed") or "0") == "1":
                                continue
                            rows.append({
                                "length_ft": _to_float(row.get("length_ft")),
                                "le_ident": row.get("le_ident") or "",
                                "he_ident": row.get("he_ident") or "",
                            })
                except (OSError, csv.Error):
                    rows = []
        return rows

    def _resolve_procedure_fix(self, ident, region="", airport=None):
        ident = (ident or "").strip().upper()
        candidates = []
        for fix in self.fixes_by_ident.get(ident, []):
            candidates.append((fix.lat, fix.lon, (fix.region or "").upper(), (fix.airport or "").upper()))
        for navaid in self.navaids_by_ident.get(ident, []):
            candidates.append(
                (navaid.lat, navaid.lon, (navaid.region or "").upper(), (navaid.airport or "").upper())
            )
        if not candidates:
            return None
        region = (region or "").upper()
        if region:
            regional = [item for item in candidates if region in (item[2], item[3])]
            if regional:
                candidates = regional
        if airport is not None and len(candidates) > 1:
            near = (airport.lat, airport.lon)
            candidates.sort(key=lambda item: (item[0] - near[0]) ** 2 + (item[1] - near[1]) ** 2)
        return candidates[0][0], candidates[0][1]

    @staticmethod
    def _pair_runways(coords, opposite, le_ends):
        """Agrupa cabecadas em pistas (le, he, coord_le, coord_he)."""
        pairs = []
        used = set()
        for ident in sorted(coords):
            if ident in used:
                continue
            hint = opposite.get(ident)
            other = hint if hint and hint in coords and hint not in used else None
            if other is None:
                nominal = cifp.nominal_heading(ident)
                candidates = []
                for candidate, candidate_coord in coords.items():
                    if candidate == ident or candidate in used:
                        continue
                    bearing = cifp.geographic_bearing(*coords[ident], *candidate_coord)
                    score = cifp.angle_difference(bearing, nominal) if nominal is not None else 0.0
                    candidates.append((score, candidate))
                if not candidates:
                    pairs.append((ident, "", coords[ident], None))
                    used.add(ident)
                    continue
                suffix = ident[-1] if ident[-1] in "LRC" else ""
                wanted = {"L": "R", "R": "L"}.get(suffix)
                if wanted:
                    preferred = [item for item in candidates if item[1].endswith(wanted)]
                    if preferred:
                        candidates = preferred
                candidates.sort()
                other = candidates[0][1]
            if ident in le_ends:
                le, he = ident, other
            elif other in le_ends:
                le, he = other, ident
            else:
                le, he = sorted((ident, other), key=_runway_sort_key)
            pairs.append((le, he, coords.get(le), coords.get(he)))
            used.update((ident, other))
        return pairs

    def load_procedures(self, icao, airports_db=None):
        """Procedimentos CIFP de um aeroporto, com fixes resolvidos.

        O resultado e serializavel e identico ao contrato da rota
        ``GET /api/procedures``. Valores nao disponiveis ficam como ``None``.
        """
        icao = (icao or "").strip().upper()
        empty = {
            "icao": icao,
            "found": False,
            "source": None,
            "runways": [],
            "sids": [],
            "stars": [],
            "approaches": [],
        }
        if not re.fullmatch(r"[A-Z0-9]{3,4}", icao):
            return empty
        if icao in self._procedures_cache:
            return self._procedures_cache[icao]

        path = Path(self.custom_data_path) / "CIFP" / f"{icao}.dat" if self.custom_data_path else None
        if path is None or not path.is_file():
            self._procedures_cache[icao] = empty
            return empty
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self._procedures_cache[icao] = empty
            return empty

        cifp_runways, procedures = cifp.parse_cifp_text(text)
        cifp_runway_idents = set(cifp_runways)
        airport = self.find_airport(icao)
        runway_coords = {}
        if airport is not None:
            for runway in airport.runways:
                ident = cifp.normalize_runway(runway.ident)
                if ident:
                    runway_coords[ident] = (runway.lat, runway.lon)
        for ident, fix in cifp_runways.items():
            runway_coords.setdefault(ident, (fix.lat, fix.lon))

        length_by_end = {}
        opposite = {}
        le_ends = set()
        for row in self._ourairports_runway_rows(icao, airports_db):
            le = cifp.normalize_runway(row.get("le_ident"))
            he = cifp.normalize_runway(row.get("he_ident"))
            length_ft = _to_float(row.get("length_ft"))
            length_m = int(round(length_ft * 0.3048)) if length_ft else None
            if le:
                length_by_end[le] = length_m
                le_ends.add(le)
                if he:
                    opposite[le] = he
            if he:
                length_by_end[he] = length_m
                if le:
                    opposite[he] = le

        runways_out = []
        for le, he, le_coord, he_coord in self._pair_runways(runway_coords, opposite, le_ends):
            # Somente pistas que possuem registro RWY no CIFP; o apt.dat pode
            # conter pistas adicionais sem procedimento publicado.
            if not ({le, he} & cifp_runway_idents):
                continue
            heading = None
            if le_coord and he_coord:
                bearing = cifp.geographic_bearing(le_coord[0], le_coord[1], he_coord[0], he_coord[1])
                nominal = cifp.nominal_heading(le)
                if nominal is None or cifp.angle_difference(bearing, nominal) <= 30:
                    heading = int(round(bearing)) % 360
            runways_out.append({
                "ident": le,
                "lat": le_coord[0] if le_coord else None,
                "lon": le_coord[1] if le_coord else None,
                "length_m": length_by_end.get(le, length_by_end.get(he)),
                "heading": heading,
            })

        def fix_coord(ident, region):
            runway = cifp.normalize_runway(ident)
            coord = runway_coords.get(runway) if runway else None
            if coord is None:
                coord = self._resolve_procedure_fix(ident, region, airport)
            return coord

        buckets = {"SID": [], "STAR": [], "APPCH": []}
        for procedure in procedures:
            fixes_out = []
            for fix in procedure.fixes:
                coord = fix_coord(fix.ident, fix.region)
                fixes_out.append({
                    "ident": fix.ident,
                    "lat": coord[0] if coord else None,
                    "lon": coord[1] if coord else None,
                })
            legs_out = []
            for leg in procedure.legs:
                data = leg.to_dict()
                coord = fix_coord(leg.ident, leg.region) if leg.ident else None
                data["lat"] = coord[0] if coord else None
                data["lon"] = coord[1] if coord else None
                center = fix_coord(leg.center_fix, leg.region) if leg.center_fix else None
                data["center_lat"] = center[0] if center else None
                data["center_lon"] = center[1] if center else None
                legs_out.append(data)
            if procedure.kind == "APPCH":
                item = {
                    "ident": procedure.ident,
                    "approach_type": procedure.approach_type,
                    "runway": procedure.runway,
                    "transition": procedure.transition,
                    "fixes": fixes_out,
                    "legs": legs_out,
                }
            else:
                item = {
                    "ident": procedure.ident,
                    "transition": procedure.transition,
                    "runway": procedure.runway,
                    "fixes": fixes_out,
                    "legs": legs_out,
                }
            buckets[procedure.kind].append(item)

        result = {
            "icao": icao,
            "found": True,
            "source": str(path),
            "runways": runways_out,
            "sids": buckets["SID"],
            "stars": buckets["STAR"],
            "approaches": buckets["APPCH"],
        }
        self._procedures_cache[icao] = result
        return result

    @staticmethod
    def _nearest(points, near):
        """Desempata IDs repetidos por distância real, não por graus quadrados.

        Usar (dlat² + dlon²) em alta latitude escolhe um ponto muito mais
        distante: 1° de longitude vale bem menos que 1° de latitude. Isso já
        jogou a rota UASP→UWLL no NDB RG de Urgench (41N) em vez do VOR RG de
        Ufa (54N), criando um desvio de ~800 NM no meio da estepe.
        """
        lat, lon = near
        return min(points, key=lambda p: haversine_nm(lat, lon, p.lat, p.lon))

    def resolve(self, ident, near=None):
        ident = (ident or "").strip()
        if not ident:
            return None
        upper = ident.upper()
        if upper in self.airports_by_icao:
            airport = self.airports_by_icao[upper]
            return {
                "ident": airport.icao,
                "name": airport.name,
                "type": "AIRPORT",
                "lat": airport.lat,
                "lon": airport.lon,
                "elevation_ft": airport.elevation_ft,
                "airport": airport.icao,
            }
        if upper in self.navaids_by_ident:
            navaids = self.navaids_by_ident[upper]
            navaid = navaids[0]
            if near is not None and len(navaids) > 1:
                navaid = self._nearest(navaids, near)
            return {
                "ident": navaid.ident,
                "name": navaid.name,
                "type": navaid.type,
                "lat": navaid.lat,
                "lon": navaid.lon,
                "elevation_ft": navaid.elevation_ft,
                "airport": navaid.airport,
                "frequency_display": navaid.frequency_display,
            }
        if upper in self.fixes_by_ident:
            fixes = self.fixes_by_ident[upper]
            fix = fixes[0]
            if near is not None and len(fixes) > 1:
                fix = self._nearest(fixes, near)
            return {
                "ident": fix.ident,
                "name": fix.name,
                "type": "FIX",
                "lat": fix.lat,
                "lon": fix.lon,
                "airport": fix.airport,
            }
        return None

    def search(self, term, limit=25):
        term = (term or "").strip().upper()
        if not term:
            return []
        cache_key = (term, int(limit or 25))
        cached = self._search_cache.get(cache_key)
        if cached is not None:
            return cached
        results = []
        seen = set()

        def add(entry, score):
            lat = entry.get("lat")
            lon = entry.get("lon")
            latk = round(float(lat), 4) if isinstance(lat, (int, float)) else None
            lonk = round(float(lon), 4) if isinstance(lon, (int, float)) else None
            key = (entry.get("ident"), entry.get("type"), latk, lonk)
            if key in seen:
                return
            seen.add(key)
            results.append((score, entry))

        for icao, airport in self.airports_by_icao.items():
            name_u = (airport.name or "").upper()
            if icao == term:
                add(_airport_entry(airport), 0)
            elif icao.startswith(term):
                add(_airport_entry(airport), 10)
            elif term in name_u:
                add(_airport_entry(airport), 40)

        for ident, items in self.fixes_by_ident.items():
            if ident == term:
                add(_fix_entry(items[0]), 5)
            elif ident.startswith(term):
                add(_fix_entry(items[0]), 20)

        for ident, items in self.navaids_by_ident.items():
            name_u = (items[0].name or "").upper()
            if ident == term:
                add(_navaid_entry(items[0]), 6)
            elif ident.startswith(term):
                add(_navaid_entry(items[0]), 22)
            elif term in name_u:
                add(_navaid_entry(items[0]), 45)

        # Aerovias: retorna nomes únicos de airway que batem com o termo.
        awy_seen = {}
        for seg in self.airway_segments:
            awy = str(getattr(seg, "airway", "") or "").upper()
            if not awy:
                continue
            score = None
            if awy == term:
                score = 4
            elif awy.startswith(term):
                score = 18
            elif term in awy:
                score = 50
            if score is None:
                continue
            prev = awy_seen.get(awy)
            if prev is None or score < prev["score"]:
                awy_seen[awy] = {"score": score, "count": prev["count"] if prev else 0}
            awy_seen[awy]["count"] = awy_seen[awy].get("count", 0) + 1
        for awy, meta in awy_seen.items():
            add({
                "ident": awy,
                "name": f"Aerovia {awy} ({meta['count']} segmentos)",
                "type": "AIRWAY",
                "lat": None,
                "lon": None,
            }, meta["score"])

        results.sort(key=lambda item: (item[0], str(item[1].get("ident") or "")))
        answer = [entry for _, entry in results[:limit]]
        # O campo de busca dispara a cada tecla/backspace: guardar as últimas
        # consultas deixa a repetição instantânea sem crescer sem limite.
        if len(self._search_cache) >= 128:
            self._search_cache.pop(next(iter(self._search_cache)))
        self._search_cache[cache_key] = answer
        return answer


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _runway_sort_key(ident):
    match = re.match(r"^(\d{1,2})([A-Z]?)$", str(ident or ""))
    if not match:
        return (999, str(ident or ""))
    return (int(match.group(1)), match.group(2))


def _airport_entry(airport):
    return {
        "ident": airport.icao,
        "name": airport.name,
        "type": "AIRPORT",
        "lat": airport.lat,
        "lon": airport.lon,
        "elevation_ft": airport.elevation_ft,
    }


def _fix_entry(fix):
    return {
        "ident": fix.ident,
        "name": fix.name,
        "type": "FIX",
        "lat": fix.lat,
        "lon": fix.lon,
    }


def _navaid_entry(navaid):
    return {
        "ident": navaid.ident,
        "name": navaid.name,
        "type": navaid.type,
        "lat": navaid.lat,
        "lon": navaid.lon,
        "frequency_display": navaid.frequency_display,
    }
