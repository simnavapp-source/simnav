"""Leitura de navdata BGL do MSFS/Navigraph.

O BGL é convertido para os mesmos arquivos textual usados pelo X-Plane
(``earth_nav.dat``, ``earth_fix.dat``, ``earth_awy.dat`` e ``apt.dat``). Assim o
restante do SimNav continua usando exatamente os mesmos parseadores: a fonte
pode ser `.dat` (X-Plane/FMS Data) ou BGL (MSFS), sem dois caminhos de dados.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
from pathlib import Path

VERSION = "bgl8"
FT_PER_M = 3.280839895
NM_PER_M = 1.0 / 1852.0

SECTION_AIRPORT = 0x03
SECTION_VORILS = 0x13
SECTION_NDB = 0x17
SECTION_WAYPOINT = 0x22
SECTION_AIRPORT_SUMMARY = 0x2C

REC_AIRPORT = 0x56
REC_VORILS = 0x13
REC_NDB = 0x17
REC_WAYPOINT = 0x22
REC_AIRPORT_SUMMARY = 0x32
REC_DELETE_NAVIGATION = 0xDA
REC_DELETE_AIRPORT_NAVIGATION = 0xDB

CHILD_NAME = 0x19
CHILD_LOCALIZER = 0x14
CHILD_RUNWAY = 0xCE

DESIGNATORS = {0: "", 1: "L", 2: "R", 3: "C", 4: "W", 5: "A", 6: "B"}
WAYPOINT_TYPES = {1: "NAMED", 2: "UNNAMED", 3: "VOR", 4: "NDB", 5: "NAMED",
                  6: "IAF", 7: "FAF", 8: "NAMED"}


def _u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def _f32(data, offset):
    return struct.unpack_from("<f", data, offset)[0]


def _coords(lon_raw, lat_raw):
    lon = lon_raw * (360.0 / (3 * 0x10000000)) - 180.0
    lat = 90.0 - lat_raw * (180.0 / (2 * 0x10000000))
    return lat, lon


def _ident(value, shifted=True):
    """Decodifica o identificador compacto de 5 caracteres do BGL."""
    value = int(value) >> 5 if shifted else int(value) & 0x7FFFFFFF
    chars = []
    while value > 37:
        rest = value % 38
        chars.append(rest)
        value = (value - rest) // 38
        if value < 38:
            chars.append(value)
            value = 0
    out = []
    for code in reversed(chars):
        if code == 0:
            out.append(" ")
        elif 2 <= code < 12:
            out.append(str(code - 2))
        elif 12 <= code < 38:
            out.append(chr(ord("A") + code - 12))
        else:
            out.append(" ")
    return "".join(out).strip()


def _region(value):
    return _ident(value & 0x7FF, shifted=False).strip()


def _string(raw):
    text = bytes(raw).split(b"\0", 1)[0].decode("utf-8", errors="replace")
    # Alguns BGL preenchem o nome com lixo de controle; isso quebraria o
    # último campo das linhas .dat e faria o parser descartar a aerovia.
    text = re.sub(r"[^A-Za-z0-9 ./_-]+", " ", text).strip()
    # Navigraph usa chaves de localização quando não há nome público.
    if text.startswith("TT:") or not text:
        return ""
    return " ".join(text.split())


def _fmt(value, digits=6):
    if digits <= 0:
        return str(int(round(float(value))))
    return f"{value:.{digits}f}".rstrip("0").rstrip(".") or "0"


def _safe_dir(path):
    """``is_dir`` tolerante a reparse points não confiáveis (WinError 448)."""
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def _cycle_from_paths(paths):
    for base in paths:
        base = Path(base)
        if not _safe_dir(base):
            continue
        try:
            infos = sorted(base.rglob("cycle_info.txt"))
        except OSError:
            infos = []
        for info in infos:
            try:
                text = info.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            match = re.search(r"AIRAC\s+cycle\s*:\s*(\d{4})", text, re.IGNORECASE)
            if match:
                return match.group(1)
        try:
            infos = sorted(base.rglob("cycle.json"))
        except OSError:
            infos = []
        for info in infos:
            try:
                data = json.loads(info.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                continue
            cycle = str(data.get("cycle") or "").strip()
            if len(cycle) == 4 and cycle.isdigit():
                return cycle
    return ""


def _bgl_files(paths):
    seen = set()
    out = []
    for raw in paths or []:
        base = Path(raw)
        if not _safe_dir(base):
            continue
        try:
            files = sorted(base.rglob("*"))
        except OSError:
            continue
        for file in files:
            try:
                if not file.is_file() or file.suffix.lower() != ".bgl":
                    continue
            except OSError:
                continue
            try:
                resolved = file.resolve()
            except OSError:
                continue
            if resolved not in seen:
                seen.add(resolved)
                out.append(file)
    return sorted(out, key=lambda p: str(p).lower())


def _header(data):
    """Retorna as seções uteis de um BGL, ou None se não for BGL conhecido."""
    if len(data) < 0x38:
        return None
    magic1, header_size, _, _, magic2, count = struct.unpack_from("<6I", data, 0)
    if magic1 != 0x19920201 or magic2 != 0x08051803 or header_size < 0x38:
        return None
    sections = []
    offset = header_size
    for _ in range(min(count, 512)):
        if offset + 20 > len(data):
            break
        section_type, size_flag, subsections, data_offset, total = struct.unpack_from(
            "<5I", data, offset)
        offset += 20
        if section_type not in (SECTION_AIRPORT, SECTION_VORILS, SECTION_NDB,
                                SECTION_WAYPOINT, SECTION_AIRPORT_SUMMARY):
            continue
        sub_size = ((size_flag & 0x10000) | 0x40000) >> 0x0E
        if sub_size not in (16, 20) or data_offset + total > len(data):
            continue
        sections.append((section_type, subsections, data_offset, total, sub_size))
    return sections


def _records(data, sections):
    """Itera (section_type, record_type, bytes) dentro das seções de navdata."""
    for section_type, subsections, data_offset, total, sub_size in sections:
        position = data_offset
        end = min(data_offset + total, len(data))
        for _ in range(min(subsections, 200000)):
            if position + sub_size > end:
                break
            if sub_size == 16:
                _, _, record_offset, record_size = struct.unpack_from("<4I", data, position)
            else:
                _, _, _, record_offset, record_size = struct.unpack_from("<5I", data, position)
            position += sub_size
            if record_size < 6 or record_offset + record_size > len(data):
                continue
            sub_end = min(record_offset + record_size, len(data))
            cursor = record_offset
            while cursor + 6 <= sub_end:
                rec_type, rec_size = struct.unpack_from("<HI", data, cursor)
                if rec_size < 6 or cursor + rec_size > sub_end:
                    break
                yield section_type, rec_type, data[cursor:cursor + rec_size]
                cursor += rec_size


def _runway_ident(number, designator):
    number = int(number) % 37
    return f"{number:02d}{DESIGNATORS.get(int(designator), '')}"


def _endpoints(lat, lon, heading, length_m):
    """Do extremos aproximados da pista a partir do centro e da proa do BGL."""
    half = max(0.0, float(length_m)) / 2.0
    rad = math.radians(float(heading))
    dlat = (half * math.cos(rad)) / 111320.0
    cos_lat = max(0.05, math.cos(math.radians(lat)))
    dlon = (half * math.sin(rad)) / (111320.0 * cos_lat)
    return (lat - dlat, lon - dlon), (lat + dlat, lon + dlon)


def _parse_airport(record):
    if len(record) < 0x44:
        return None
    lon_raw, lat_raw = struct.unpack_from("<II", record, 0x0C)
    lat, lon = _coords(lon_raw, lat_raw)
    alt_m = _u32(record, 0x14) / 1000.0
    icao = _ident(_u32(record, 0x28))
    if not icao:
        return None
    name = ""
    runways = []
    position = 0x44
    while position + 6 <= len(record):
        child_type, child_size = struct.unpack_from("<HI", record, position)
        if child_size < 6 or position + child_size > len(record):
            break
        if child_type == CHILD_NAME and not name:
            name = _string(record[position + 6:position + child_size])
        elif child_type == CHILD_RUNWAY and position + 0x34 <= len(record):
            first = _runway_ident(record[position + 8], record[position + 9])
            second = _runway_ident(record[position + 10], record[position + 11])
            lon_r, lat_r = struct.unpack_from("<II", record, position + 0x14)
            rlat, rlon = _coords(lon_r, lat_r)
            length, _, heading = struct.unpack_from("<fff", record, position + 0x20)
            (la1, lo1), (la2, lo2) = _endpoints(rlat, rlon, heading, length)
            runways.append((first, la1, lo1, second, la2, lo2))
        position += child_size
    return icao, name or icao, lat, lon, alt_m, runways


def _parse_airport_summary(record):
    if len(record) < 0x28:
        return None
    lon_raw, lat_raw = struct.unpack_from("<II", record, 0x08)
    lat, lon = _coords(lon_raw, lat_raw)
    alt_m = _u32(record, 0x10) / 1000.0
    icao = _ident(_u32(record, 0x14))
    if not icao:
        return None
    return icao, icao, lat, lon, alt_m, []


def _parse_vorils(record):
    if len(record) < 0x28:
        return None, None
    kind = record[6]
    lon_raw, lat_raw = struct.unpack_from("<II", record, 8)
    lat, lon = _coords(lon_raw, lat_raw)
    alt_m = _u32(record, 0x10) / 1000.0
    freq_mhz = _u32(record, 0x14) / 1000000.0
    range_nm = _f32(record, 0x18) * NM_PER_M
    magvar = _f32(record, 0x1C)
    ident = _ident(_u32(record, 0x20))
    extra = _u32(record, 0x24)
    name = ""
    runway = ""
    course = magvar
    position = 0x28
    while position + 6 <= len(record):
        child_type, child_size = struct.unpack_from("<HI", record, position)
        if child_size < 6 or position + child_size > len(record):
            break
        if child_type == CHILD_NAME:
            name = _string(record[position + 6:position + child_size])
        elif child_type == CHILD_LOCALIZER and position + 0x0C <= len(record):
            runway = _runway_ident(record[position + 6], record[position + 7])
            course = _f32(record, position + 8)
        position += child_size
    if not ident:
        return None, None
    elevation = alt_m * FT_PER_M
    if kind == 4:  # ILS
        # O código ICAO do aeroporto está 6 bits abaixo do campo de região.
        airport = _ident(extra >> 6) if extra >> 6 else ""
        nav = (
            f"4 {_fmt(lat)} {_fmt(lon)} {_fmt(elevation, 1)} "
            f"{_fmt(freq_mhz * 100, 0)} {_fmt(range_nm, 1)} {_fmt(course, 3)} "
            f"{ident} {airport} {runway} {name or ident}"
        )
        return nav, None
    if kind in (1, 2, 3, 5):  # VOR terminal/low/high/VOT
        freq_raw = freq_mhz * 100.0
        region = _region(extra)
        nav = (
            f"3 {_fmt(lat)} {_fmt(lon)} {_fmt(elevation, 1)} "
            f"{_fmt(freq_raw, 0)} {_fmt(range_nm, 1)} {_fmt(magvar, 1)} "
            f"{ident} {region} {name or ident}"
        )
        return nav, None
    return None, None


def _parse_ndb(record):
    if len(record) < 0x28:
        return None
    lon_raw, lat_raw = struct.unpack_from("<II", record, 0x0C)
    lat, lon = _coords(lon_raw, lat_raw)
    alt_m = _u32(record, 0x14) / 1000.0
    freq_khz = _u32(record, 8) / 1000.0
    range_nm = _f32(record, 0x18) * NM_PER_M
    ident = _ident(_u32(record, 0x20))
    extra = _u32(record, 0x24)
    if not ident:
        return None
    region = _region(extra)
    name = ""
    position = 0x28
    while position + 6 <= len(record):
        child_type, child_size = struct.unpack_from("<HI", record, position)
        if child_size < 6 or position + child_size > len(record):
            break
        if child_type == CHILD_NAME:
            name = _string(record[position + 6:position + child_size])
        position += child_size
    return (
        f"2 {_fmt(lat)} {_fmt(lon)} {_fmt(alt_m * FT_PER_M, 1)} "
        f"{_fmt(freq_khz, 0)} {_fmt(range_nm, 1)} 0 {ident} {region} {name or ident}"
    )


def _parse_waypoint(record, ident_cache, airways):
    if len(record) < 0x1C:
        return None
    kind = record[6]
    route_count = record[7]
    lon_raw, lat_raw = struct.unpack_from("<II", record, 8)
    lat, lon = _coords(lon_raw, lat_raw)
    ident = _ident(_u32(record, 0x14))
    extra = _u32(record, 0x18)
    region = _region(extra)
    if not ident:
        return None
    ident_cache[ident] = (lat, lon, region)
    fix = (
        f"{_fmt(lat)} {_fmt(lon)} {ident} ENRT "
        f"{region or 'ZZ'} 5 {WAYPOINT_TYPES.get(kind, 'NAMED')} {ident}"
    )

    position = 0x1C
    for _ in range(min(route_count, 16)):
        if position + 0x1D > len(record):
            break
        route_type = record[position]
        name = re.sub(r"[^A-Z0-9]", "",
                      _string(record[position + 1:position + 9]).upper()) or "V"
        if route_type == 2:
            name = "J" + name.lstrip("J")
        else:
            name = "V" + name.lstrip("V")
        next_pos, prev_pos = position + 9, position + 0x15
        for other_pos in (next_pos, prev_pos):
            if other_pos + 12 > len(record):
                continue
            raw_ident = _u32(record, other_pos)
            other_ident = _ident(raw_ident & 0xFFFFFFE0, shifted=False)
            other_region = _region(_u32(record, other_pos + 4))
            if not other_ident:
                continue
            min_ft = max(0.0, _f32(record, other_pos + 8) * FT_PER_M)
            min_fl = int(round(min_ft / 100.0))
            first, second = (ident, other_ident) if other_pos == next_pos else (other_ident, ident)
            first_region = region if first == ident else other_region
            second_region = other_region if second == other_ident else region
            airways.add((name, first, first_region or "ZZ",
                         second, second_region or "ZZ", min_fl))
        position += 0x1D
    return fix


def convert_bgls(paths, cache_dir, cycle=""):
    """Converte BGLs em arquivos .dat dentro de cache_dir; retorna o diretório."""
    files = _bgl_files(paths)
    if not files:
        return None
    cycle = cycle or _cycle_from_paths(paths)
    signature = [(str(p.resolve()), p.stat().st_mtime_ns, p.stat().st_size) for p in files]
    digest = hashlib.md5((VERSION + repr(signature)).encode("utf-8")).hexdigest()[:12]
    out = Path(cache_dir) / f"msfs_bgl_{digest}"
    marker = out / ".converted"
    if marker.is_file():
        return out

    nav_lines, fix_lines, awy_lines, apt_lines = [], [], [], []
    airports = {}
    airways = set()
    ident_cache = {}
    header = ["I", f"1100 Version - data cycle {cycle or '0000'}"]
    for file in files:
        try:
            data = file.read_bytes()
        except OSError:
            continue
        sections = _header(data)
        if not sections:
            continue
        try:
            for section_type, rec_type, record in _records(data, sections):
                if rec_type in (REC_DELETE_NAVIGATION, REC_DELETE_AIRPORT_NAVIGATION):
                    continue
                if section_type == SECTION_VORILS and rec_type == REC_VORILS:
                    nav, _ = _parse_vorils(record)
                    if nav:
                        nav_lines.append(nav)
                elif section_type == SECTION_NDB and rec_type == REC_NDB:
                    nav = _parse_ndb(record)
                    if nav:
                        nav_lines.append(nav)
                elif section_type == SECTION_WAYPOINT and rec_type == REC_WAYPOINT:
                    fix = _parse_waypoint(record, ident_cache, airways)
                    if fix:
                        fix_lines.append(fix)
                elif section_type == SECTION_AIRPORT and rec_type == REC_AIRPORT:
                    parsed = _parse_airport(record)
                    if parsed:
                        airports[parsed[0]] = parsed
                elif section_type == SECTION_AIRPORT_SUMMARY and rec_type == REC_AIRPORT_SUMMARY:
                    parsed = _parse_airport_summary(record)
                    if parsed and parsed[0] not in airports:
                        airports[parsed[0]] = parsed
        except (struct.error, ValueError, IndexError):
            continue

    for name, first, first_region, second, second_region, min_fl in sorted(airways):
        awy_lines.append(
            f"{first} {first_region} 11 {second} {second_region} 11 "
            f"N 0 {min_fl} 999 {name}"
        )

    for icao, name, lat, lon, alt_m, runways in sorted(airports.values(), key=lambda a: a[0]):
        elev = alt_m * FT_PER_M
        apt_lines.append(f"1 {_fmt(elev, 1)} 0 0 {icao} {name or icao}")
        if not runways:
            # Aeroportos sem pista no BGL ainda precisam de um ponto para o
            # parser calcular a posição; usamos a própria coordenada do campo.
            apt_lines.append(
                f"100 0 0 0 0 0 0 0 0 01 {_fmt(lat)} {_fmt(lon)} "
                f"19 {_fmt(lat)} {_fmt(lon)}"
            )
        for first, la1, lo1, second, la2, lo2 in runways:
            apt_lines.append(
                f"100 1 0 0 0 0 0 0 0 {first} {_fmt(la1)} {_fmt(lo1)} "
                f"{second} {_fmt(la2)} {_fmt(lo2)}"
            )

    if not (nav_lines or fix_lines or awy_lines or apt_lines):
        return None
    out.mkdir(parents=True, exist_ok=True)
    contents = {
        "earth_nav.dat": nav_lines,
        "earth_fix.dat": fix_lines,
        "earth_awy.dat": awy_lines,
        "apt.dat": apt_lines,
    }
    for filename, lines in contents.items():
        body = header + lines + ["99", ""]
        (out / filename).write_text("\n".join(body), encoding="utf-8")
    marker.write_text(f"{VERSION} {cycle} {len(files)}\n", encoding="utf-8")
    return out
