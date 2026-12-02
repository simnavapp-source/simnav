import re
from pathlib import Path

from .models import Airport, AirwaySegment, Fix, Navaid, Runway

NAVAID_TYPES = {
    "2": "NDB",
    "3": "VOR",
    "4": "ILS",
    "5": "LOC",
    "6": "GS",
    "7": "OM",
    "8": "MM",
    "9": "IM",
    "12": "DME",
    "13": "DME",
}

RWY_END_RE = re.compile(r"^(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?W?$")
COORD_RE = re.compile(r"^-?\d+\.\d+$")
REGION_RE = re.compile(r"^[A-Z]{2}\d?$")


def _iter_data_lines(path, terminator="99"):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            first = line[0]
            # Apenas as linhas de cabeçalho exatas são descartadas. Identificadores
            # de fixos como ILPAV/IAH também começam com "I" e são dados válidos.
            if line in ("I", "A") or first in ("#", ";"):
                continue
            if line == terminator:
                break
            yield line


def _to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_nav_file(path):
    navaids = []
    for line in _iter_data_lines(path):
        parts = line.split()
        code = parts[0]
        if code not in NAVAID_TYPES or len(parts) < 8:
            continue
        try:
            lat = float(parts[1])
            lon = float(parts[2])
        except ValueError:
            continue
        elevation = _to_float(parts[3])
        freq_raw = _to_float(parts[4])
        range_nm = _to_float(parts[5]) if len(parts) > 5 else 0.0
        ident = parts[7]

        if code == "2":
            frequency = freq_raw
            freq_display = f"{freq_raw:.0f} kHz"
            tail = parts[8:]
            if len(tail) >= 3 and REGION_RE.match(tail[1] or ""):
                region, _icao = tail[0], tail[1]
                name = " ".join(tail[2:])
            else:
                region, name = "", " ".join(tail)
            airport = ""
            runway = ""
        elif code == "3":
            frequency = freq_raw / 100.0
            freq_display = f"{frequency:.2f} MHz"
            tail = parts[8:]
            if len(tail) >= 2 and REGION_RE.match(tail[0] or ""):
                region, name = tail[0], " ".join(tail[1:])
            else:
                region, name = "", " ".join(tail)
            airport = ""
            runway = ""
        else:
            frequency = freq_raw / 100.0
            freq_display = f"{frequency:.2f} MHz"
            airport = parts[8] if len(parts) > 8 else ""
            runway = parts[9] if len(parts) > 9 else ""
            region = ""
            name = " ".join(parts[10:]) if len(parts) > 10 else ""

        navaids.append(
            Navaid(
                ident=ident,
                name=name.strip(),
                type=NAVAID_TYPES[code],
                lat=lat,
                lon=lon,
                elevation_ft=elevation,
                frequency=frequency,
                frequency_display=freq_display,
                range_nm=range_nm,
                region=region,
                airport=airport.strip(),
                runway=runway.strip(),
            )
        )
    return navaids


def parse_fix_file(path):
    fixes = []
    for line in _iter_data_lines(path):
        parts = line.split()
        if len(parts) < 5:
            continue
        try:
            lat = float(parts[0])
            lon = float(parts[1])
        except ValueError:
            continue
        ident = parts[2]
        area = parts[3]
        region = parts[4]
        name = " ".join(parts[6:]) if len(parts) >= 7 else ident
        fixes.append(
            Fix(
                ident=ident,
                lat=lat,
                lon=lon,
                region=region,
                airport="" if area == "ENRT" else area,
                name=name.strip(),
                type_code=parts[5] if len(parts) > 5 else "",
            )
        )
    return fixes


def parse_awy_file(path):
    """earth_awy.dat (XP1100): fix1 region1 ? fix2 region2 ? ? ? minFL maxFL airway."""
    segments = []
    for line in _iter_data_lines(path):
        parts = line.split()
        if len(parts) < 8:
            continue
        airway = parts[-1]
        if not airway or airway.isdigit():
            continue
        try:
            min_fl = int(parts[-3])
            max_fl = int(parts[-2])
        except ValueError:
            try:
                min_fl = int(float(parts[-3]))
                max_fl = int(float(parts[-2]))
            except ValueError:
                continue
        # Coluna 7 do XP AWY1101: N = sem restrição, F = sentido fix1 -> fix2.
        dir_raw = parts[6].upper() if len(parts)>6 else "N"
        direction = dir_raw if dir_raw in ("N","F","B") else "N"
        segments.append(
            AirwaySegment(
                airway=airway,
                fix1=parts[0],
                region1=parts[1],
                fix2=parts[3],
                region2=parts[4],
                min_fl=min_fl,
                max_fl=max_fl,
                direction=direction,
            )
        )
    return segments


def _extract_runways(parts):
    runways = []
    tokens = parts[1:]
    index = 0
    while index < len(tokens) - 2:
        ident = tokens[index]
        lat_token = tokens[index + 1]
        lon_token = tokens[index + 2]
        if (
            RWY_END_RE.match(ident)
            and COORD_RE.match(lat_token)
            and COORD_RE.match(lon_token)
        ):
            try:
                lat = float(lat_token)
                lon = float(lon_token)
            except ValueError:
                index += 1
                continue
            if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                runways.append(Runway(ident=ident, lat=lat, lon=lon))
                index += 3
                continue
        index += 1
    return runways


# Linhas de solo do apt.dat que hoje são descartadas pelo parser. Só contamos
# o que o formato realmente traz; nunca inferimos tipo de combustível ou VASI.
TAXIWAY_NODE_CODES = {"1200"}
TAXIWAY_EDGE_CODES = {"1201", "1202", "1206"}
LIGHT_ELEMENT_CODES = {"111", "112", "113", "114", "115", "116"}
# O campo de "porte" do 1300 também aceita listas de tipos de aeronave
# (ex.: "jets|turboprops|props"). Normalizamos para a maior capacidade citada.
PARKING_SIZE_ALIASES = (
    ("heavy", "heavy"),
    ("jets", "jets"), ("jet", "jets"),
    ("turboprops", "turboprops"), ("turboprop", "turboprops"),
    ("props", "props"), ("prop", "props"),
    ("helos", "helos"), ("helo", "helos"),
    ("small", "small"), ("medium", "medium"), ("large", "large"),
)


def _parking_size_bucket(raw):
    tokens = set(re.split(r"[|,\s]+", (raw or "").strip().lower()))
    for token, bucket in PARKING_SIZE_ALIASES:
        if token in tokens:
            return bucket
    return ""


def _empty_ground():
    return {
        "parking_positions": 0,
        "parking_types": {},
        "parking_sizes": {},
        "taxiway_nodes": 0,
        "taxiway_segments": 0,
        "lighting_elements": 0,
    }


def parse_apt_file(path, progress=None):
    airports = []
    current = None
    total = 0
    header_codes = {"1", "16", "17"}
    type_map = {"1": "airport", "16": "seaplane", "17": "heliport"}

    def finalize(airport):
        if airport is None:
            return False
        points = airport.runways or airport.helipads
        if not points:
            return False
        lats = [p.lat for p in points]
        lons = [p.lon for p in points]
        airport.lat = sum(lats) / len(lats)
        airport.lon = sum(lons) / len(lons)
        return True

    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if not line:
                continue
            parts = line.split()
            if not parts:
                continue
            code = parts[0]
            if code in header_codes:
                if current is not None and finalize(current):
                    airports.append(current)
                current = None
                if len(parts) < 5:
                    continue
                icao = parts[4].strip()
                if not icao:
                    continue
                current = Airport(
                    icao=icao,
                    name=" ".join(parts[5:]).strip(),
                    lat=0.0,
                    lon=0.0,
                    elevation_ft=_to_float(parts[1]),
                    type=type_map.get(code, "airport"),
                    ground=_empty_ground(),
                )
                total += 1
                if progress and total % 2000 == 0:
                    progress(total)
            elif current is not None and code == "102":
                tokens = parts[1:]
                if (
                    len(tokens) >= 3
                    and COORD_RE.match(tokens[1])
                    and COORD_RE.match(tokens[2])
                ):
                    try:
                        lat = float(tokens[1])
                        lon = float(tokens[2])
                    except ValueError:
                        continue
                    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                        current.helipads.append(Runway(ident=tokens[0], lat=lat, lon=lon))
            elif current is not None and code in ("100", "101"):
                current.runways.extend(_extract_runways(parts))
            elif current is not None and code in TAXIWAY_NODE_CODES:
                current.ground["taxiway_nodes"] += 1
            elif current is not None and code in TAXIWAY_EDGE_CODES:
                current.ground["taxiway_segments"] += 1
            elif current is not None and code in LIGHT_ELEMENT_CODES:
                current.ground["lighting_elements"] += 1
            elif current is not None and code == "1300":
                # 1300 lat lon heading tipo porte nome...
                if len(parts) >= 6:
                    current.ground["parking_positions"] += 1
                    ptype = parts[4].strip().lower()
                    size = parts[5].strip().lower()
                    if ptype:
                        buckets = current.ground["parking_types"]
                        buckets[ptype] = buckets.get(ptype, 0) + 1
                    bucket = _parking_size_bucket(size)
                    if bucket:
                        buckets = current.ground["parking_sizes"]
                        buckets[bucket] = buckets.get(bucket, 0) + 1

    if current is not None and finalize(current):
        airports.append(current)
    return airports
