"""Flight Data Recorder (FDR) do SimNav: grava a telemetria e gera KML/relatório.

O gravador é opt-in: só coleta amostras entre ``start()`` e ``stop()``. Cada voo
fica em uma pasta em ``recordings/`` com o JSONL bruto, um ``meta.json`` e os
artefatos gerados no encerramento (KML para Google Earth, CSV e relatório HTML).
"""

from __future__ import annotations

import csv
import html
import io
import json
import math
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .flight.geo import haversine_nm
from .telemetry.common import finite_number, valid_position

M_PER_FT = 0.3048
# Depois do toque, espera a aeronave assentar antes de fechar o voo sozinho.
# O piloto ainda pode arremeter: se sair do solo nesse intervalo, a gravação
# continua. Tempo suficiente para o relatório registrar o pouso completo.
LANDING_STOP_S = 20.0
# Uma gravação interrompida por atualização/reinício só é retomada se o último
# ponto ainda for recente e estiver no ar. Fora disso, é fechada como
# interrompida para não misturar voos diferentes.
RESUME_WINDOW_S = 1800.0
# Versão dos artefatos gerados. Relatórios antigos são regenerados sob demanda
# para ganhar origem/destino, aeronave e horários sem perder a gravação.
ARTIFACTS_VERSION = 5

# Contrato gravado no JSONL. A chave curta mantém o arquivo pequeno em voos
# longos; o relatório e o CSV usam os mesmos nomes de coluna.
FIELDS = (
    ("alt", "altitude_msl_ft", "Altitude MSL", "ft"),
    ("agl", "altitude_agl_ft", "Altitude AGL", "ft"),
    ("ias", "indicated_airspeed_kt", "IAS", "kt"),
    ("tas", "true_airspeed_kt", "TAS", "kt"),
    ("gs", "groundspeed_kt", "GS", "kt"),
    ("vs", "vertical_speed_fpm", "Razão vertical", "fpm"),
    ("hdg", "heading_mag_deg", "Proa magnética", "°"),
    ("trk", "track_deg", "Track", "°"),
    ("pitch", "pitch_deg", "Arfagem", "°"),
    ("roll", "roll_deg", "Inclinação", "°"),
    ("fuel", "fuel_total_kg", "Combustível", "kg"),
    ("ff", "fuel_flow_kg_h", "Consumo", "kg/h"),
    ("oat", "outside_temp_c", "Temperatura externa", "°C"),
    ("wind_dir", "wind_direction_deg", "Direção do vento", "°"),
    ("wind_spd", "wind_speed_kt", "Velocidade do vento", "kt"),
    ("qnh", "qnh_hpa", "QNH", "hPa"),
    ("mach", "mach", "Mach", ""),
    ("g", "g_force", "Fator de carga", "g"),
    ("rpm", "engine_rpm", "RPM", "rpm"),
    ("n1", "engine_n1_pct", "N1", "%"),
)

META_LIMITS = {
    "dep": 8,
    "arr": 8,
    "flight_number": 24,
    "aircraft_type": 24,
    "aircraft_reg": 24,
    "operator": 48,
    "plan_id": 64,
    "airac": 24,
    "source": 24,
    "aircraft_name": 64,
}
META_KEYS = tuple(META_LIMITS)

CSV_COLUMNS = (
    ("t", "time_utc"),
    ("lat", "latitude"),
    ("lon", "longitude"),
    ("alt", "altitude_msl_ft"),
    ("agl", "altitude_agl_ft"),
    ("ias", "ias_kt"),
    ("tas", "tas_kt"),
    ("gs", "gs_kt"),
    ("vs", "vertical_speed_fpm"),
    ("hdg", "heading_mag_deg"),
    ("trk", "track_deg"),
    ("pitch", "pitch_deg"),
    ("roll", "roll_deg"),
    ("fuel", "fuel_kg"),
    ("ff", "fuel_flow_kg_h"),
    ("oat", "oat_c"),
    ("wind_dir", "wind_dir_deg"),
    ("wind_spd", "wind_speed_kt"),
    ("qnh", "qnh_hpa"),
    ("mach", "mach"),
    ("g", "g_force"),
    ("rpm", "rpm"),
    ("n1", "n1_pct"),
    ("onground", "on_ground"),
    ("touchdown", "touchdown"),
)


def _utc_iso(ts):
    if not ts:
        return ""
    return datetime.fromtimestamp(float(ts), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utc_short(ts):
    if not ts:
        return "--"
    return datetime.fromtimestamp(float(ts), timezone.utc).strftime("%d/%m/%Y %H:%M:%SZ")


def _clean_metadata(raw):
    """Aceita somente campos conhecidos, curtos e sem caracteres de controle."""
    result = {}
    raw = raw if isinstance(raw, dict) else {}
    for key in META_KEYS:
        value = raw.get(key)
        if value is None:
            continue
        text = re.sub(r"[\x00-\x1f\x7f]", " ", str(value)).strip()
        if not text:
            continue
        text = " ".join(text.split())
        limit = META_LIMITS[key]
        text = text[:limit]
        if key in ("dep", "arr"):
            text = re.sub(r"[^A-Z0-9]", "", text.upper())[:4]
            if not text:
                continue
        result[key] = text
    return result


def _flight_meta(meta):
    """Metadados do voo, aceitando o formato novo (aninhado) e o antigo (plano).

    O gravador guarda a identificação em ``meta["metadata"]``, mas versões
    antigas e os testes ainda passam os campos no nível principal. O relatório
    e o KML precisam dos dois formatos para não mostrar "—" na aeronave.
    """
    meta = meta or {}
    merged = dict(meta.get("metadata") or {})
    for key in META_KEYS:
        value = meta.get(key)
        if value not in (None, ""):
            merged[key] = value
    return merged


def airport_details(icao, navdb=None, airports=None):
    """Nome, elevação e pistas do aeroporto, na base do simulador ou pública."""
    code = re.sub(r"[^A-Z0-9]", "", str(icao or "").upper())[:4]
    if not code:
        return None
    for item in (getattr(navdb, "airports", None) or []):
        if str(getattr(item, "icao", "") or "").upper() != code:
            continue
        return {
            "icao": code,
            "name": getattr(item, "name", "") or "",
            "lat": finite_number(getattr(item, "lat", None)),
            "lon": finite_number(getattr(item, "lon", None)),
            "elevation_ft": finite_number(getattr(item, "elevation_ft", None)),
            "runways": list(getattr(item, "runways", None) or []),
        }
    for item in (getattr(airports, "airports", None) or []):
        if not isinstance(item, dict):
            continue
        ident = item.get("icao") or item.get("ident")
        if str(ident or "").upper() != code:
            continue
        return {
            "icao": code,
            "name": item.get("name") or "",
            "lat": finite_number(item.get("lat")),
            "lon": finite_number(item.get("lon")),
            "elevation_ft": finite_number(item.get("elevation_ft") or item.get("elevation")),
            "runways": list(item.get("runways") or []),
        }
    return None


def _runway_for_touchdown(touchdown, airport):
    """Pista mais provável pelo rumo do toque, sem inventar quando não bate."""
    if not airport:
        return None
    heading = finite_number(touchdown.get("heading_deg"))
    lat = finite_number(touchdown.get("lat"))
    lon = finite_number(touchdown.get("lon"))
    best = None
    for runway in airport.get("runways") or []:
        if isinstance(runway, dict):
            ident = runway.get("ident")
            r_lat = finite_number(runway.get("lat"))
            r_lon = finite_number(runway.get("lon"))
            r_hdg = finite_number(runway.get("heading_true"))
        else:
            ident = getattr(runway, "ident", None)
            r_lat = finite_number(getattr(runway, "lat", None))
            r_lon = finite_number(getattr(runway, "lon", None))
            r_hdg = finite_number(getattr(runway, "heading_true", None))
        if not ident or r_lat is None or r_lon is None:
            continue
        diff = 0.0
        if heading is not None and r_hdg is not None:
            diff = abs(((heading - r_hdg + 180.0) % 360.0) - 180.0)
            if diff > 45.0:
                continue
        distance = haversine_nm(lat, lon, r_lat, r_lon) if lat is not None and lon is not None else None
        score = diff + (distance or 0.0) * 20.0
        if best is None or score < best["score"]:
            best = {
                "score": score,
                "ident": str(ident),
                "heading_deg": r_hdg,
                "distance_nm": round(distance, 2) if distance is not None else None,
            }
    if not best:
        return None
    best.pop("score", None)
    return best


def _fmt_num(value, digits=0, suffix=""):
    number = finite_number(value)
    if number is None:
        return "--"
    text = f"{number:,.{digits}f}"
    text = text.replace(",", "\u00a0")
    return text + suffix


def _fmt_duration(seconds):
    seconds = max(0, int(seconds or 0))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}h {minutes:02d}min"
    return f"{minutes}min {secs:02d}s"


def _sample_from_state(state, now):
    sample = {"t": round(float(now), 1)}
    lat = finite_number((state or {}).get("latitude"))
    lon = finite_number((state or {}).get("longitude"))
    if not valid_position(lat, lon):
        return None
    sample["lat"] = round(lat, 6)
    sample["lon"] = round(lon, 6)
    for key, source_key, _label, _unit in FIELDS:
        value = finite_number((state or {}).get(source_key))
        if value is not None:
            sample[key] = round(value, 3)
    on_ground = (state or {}).get("on_ground")
    if on_ground is not None:
        sample["onground"] = 1 if on_ground else 0
    return sample


def _read_samples(path):
    samples = []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except (ValueError, TypeError):
                    continue
                if isinstance(item, dict) and "lat" in item and "lon" in item:
                    samples.append(item)
    except OSError:
        return []
    return samples


def downsample(samples, limit):
    """Reduz a lista mantendo o primeiro e o último ponto, sem distorcer o eixo."""
    samples = list(samples or [])
    limit = int(limit or 0)
    if limit <= 0 or len(samples) <= limit:
        return samples
    if limit == 1:
        return [samples[0]]
    indexes = set()
    last = len(samples) - 1
    for i in range(limit):
        indexes.add(round(i * last / (limit - 1)))
    return [samples[i] for i in sorted(indexes)]


def _first_number(*values):
    """Primeiro número finito da lista (0 é um valor válido)."""
    for value in values:
        number = finite_number(value)
        if number is not None:
            return number
    return None


def nearest_airport(lat, lon, navdb=None, airports=None, max_nm=12.0):
    """Aeroporto mais próximo do pouso, na base do simulador ou na OurAirports."""
    latitude, longitude = finite_number(lat), finite_number(lon)
    if latitude is None or longitude is None:
        return None
    candidates = []
    for item in (getattr(navdb, "airports", None) or []):
        candidates.append((
            getattr(item, "icao", None), getattr(item, "name", ""),
            getattr(item, "lat", None), getattr(item, "lon", None),
        ))
    for item in (getattr(airports, "airports", None) or []):
        if isinstance(item, dict):
            candidates.append((
                item.get("icao") or item.get("ident"), item.get("name"),
                item.get("lat"), item.get("lon"),
            ))
    best = None
    for icao, name, airport_lat, airport_lon in candidates:
        if not icao or finite_number(airport_lat) is None or finite_number(airport_lon) is None:
            continue
        distance = haversine_nm(
            latitude, longitude, float(airport_lat), float(airport_lon)
        )
        if distance > max_nm:
            continue
        if best is None or distance < best["distance_nm"]:
            best = {
                "icao": str(icao).upper(),
                "name": str(name or ""),
                "distance_nm": round(distance, 1),
            }
    return best


def find_touchdown(samples, meta=None, navdb=None, airports=None):
    """Extrai o toque no solo: horário, aeroporto, VS, vento e atitude.

    Usa a amostra marcada como `touchdown` (gravada pela transição do dataref
    on_ground, a cada 0,2 s) ou, em gravações antigas, a transição 0 → 1 das
    amostras normais. A última amostra em voo fornece a razão vertical do
    toque, antes do simulador zerar o VS ao pousar.
    """
    metadata = (meta or {}).get("metadata") or {}
    previous = None
    for index, sample in enumerate(samples):
        raw = sample.get("onground")
        ground = None if raw is None else int(bool(raw))
        triggered = bool(sample.get("touchdown")) or (previous == 0 and ground == 1)
        if ground is not None:
            previous = ground
        if not triggered:
            continue
        approach = samples[index - 1] if index > 0 else sample
        window = samples[max(0, index - 20): index + 1]
        g_values = [_first_number(s.get("g")) for s in window]
        g_values = [value for value in g_values if value is not None]
        lat = _first_number(sample.get("lat"), approach.get("lat"))
        lon = _first_number(sample.get("lon"), approach.get("lon"))
        nearest = nearest_airport(lat, lon, navdb, airports)
        declared = re.sub(
            r"[^A-Z0-9]", "", str(metadata.get("arr") or "").upper()
        )[:4]
        airport = declared or (nearest or {}).get("icao") or ""
        details = airport_details(airport, navdb, airports)
        name = (details or {}).get("name") or ("" if declared else (nearest or {}).get("name", ""))
        distance = None if declared else (nearest or {}).get("distance_nm")
        moment = _first_number(sample.get("t"))
        result = {
            "ts": moment,
            "at": _utc_iso(moment),
            "lat": lat,
            "lon": lon,
            "vs_fpm": _first_number(approach.get("vs"), sample.get("vs")),
            "ias_kt": _first_number(approach.get("ias"), sample.get("ias")),
            "gs_kt": _first_number(approach.get("gs"), sample.get("gs")),
            "alt_ft": _first_number(approach.get("alt"), sample.get("alt")),
            "heading_deg": _first_number(approach.get("hdg"), sample.get("hdg")),
            "pitch_deg": _first_number(approach.get("pitch"), sample.get("pitch")),
            "roll_deg": _first_number(approach.get("roll"), sample.get("roll")),
            "wind_dir_deg": _first_number(approach.get("wind_dir"), sample.get("wind_dir")),
            "wind_speed_kt": _first_number(approach.get("wind_spd"), sample.get("wind_spd")),
            "qnh_hpa": _first_number(approach.get("qnh"), sample.get("qnh")),
            "oat_c": _first_number(approach.get("oat"), sample.get("oat")),
            "max_g": max(g_values) if g_values else None,
            "airport": airport,
            "airport_name": name,
            "airport_distance_nm": distance,
            "nearest_airport": nearest,
        }
        runway = _runway_for_touchdown(result, details)
        if runway:
            result.update(runway)
        return result
    return None


def build_summary(samples, meta, navdb=None, airports=None):
    meta = meta or {}
    points = [s for s in samples if valid_position(s.get("lat"), s.get("lon"))]
    started = float(meta.get("started_ts") or 0.0)
    finished = float(meta.get("finished_ts") or 0.0)
    duration = (finished - started) if finished and started else 0.0
    if points:
        duration = max(duration, float(points[-1].get("t") or 0) - float(points[0].get("t") or 0))

    distance = 0.0
    for first, second in zip(points, points[1:]):
        distance += haversine_nm(
            float(first["lat"]), float(first["lon"]),
            float(second["lat"]), float(second["lon"]),
        )

    def values(key):
        return [float(s[key]) for s in points if finite_number(s.get(key)) is not None]

    def stat(key, mode="max"):
        numbers = values(key)
        if not numbers:
            return None
        return max(numbers) if mode == "max" else min(numbers)

    fuel = values("fuel")
    gs = values("gs")
    first_point = points[0] if points else {}
    last_point = points[-1] if points else {}
    on_ground = [s.get("onground") for s in points if s.get("onground") is not None]
    takeoff_ts = None
    previous_ground = None
    for sample in points:
        ground = sample.get("onground")
        if ground is None:
            continue
        if previous_ground == 1 and ground == 0:
            takeoff_ts = _first_number(sample.get("t"))
            break
        previous_ground = int(bool(ground))
    flight_info = _flight_meta(meta)
    dep_airport = airport_details(flight_info.get("dep"), navdb, airports) or {}
    arr_airport = airport_details(flight_info.get("arr"), navdb, airports) or {}
    return {
        "duration_s": round(duration, 1),
        "distance_nm": round(distance, 1),
        "sample_count": len(samples),
        "position_count": len(points),
        "max_alt_ft": stat("alt", "max"),
        "min_alt_ft": stat("alt", "min"),
        "max_agl_ft": stat("agl", "max"),
        "max_gs_kt": stat("gs", "max"),
        "avg_gs_kt": round(sum(gs) / len(gs), 1) if gs else None,
        "max_vs_fpm": stat("vs", "max"),
        "min_vs_fpm": stat("vs", "min"),
        "fuel_start_kg": fuel[0] if fuel else None,
        "fuel_end_kg": fuel[-1] if fuel else None,
        "fuel_used_kg": round(fuel[0] - fuel[-1], 1) if len(fuel) >= 2 else None,
        "on_ground_samples": sum(1 for value in on_ground if value),
        "start_lat": first_point.get("lat"),
        "start_lon": first_point.get("lon"),
        "end_lat": last_point.get("lat"),
        "end_lon": last_point.get("lon"),
        "started_ts": started or None,
        "finished_ts": finished or None,
        "first_ts": _first_number(first_point.get("t")),
        "last_ts": _first_number(last_point.get("t")),
        "takeoff_ts": takeoff_ts,
        "dep_airport_name": dep_airport.get("name") or "",
        "arr_airport_name": arr_airport.get("name") or "",
        "dep_elevation_ft": finite_number(dep_airport.get("elevation_ft")),
        "arr_elevation_ft": finite_number(arr_airport.get("elevation_ft")),
        "touchdown": find_touchdown(samples, meta, navdb, airports),
    }


def build_kml(meta, samples):
    meta = meta or {}
    info = _flight_meta(meta)
    summary = meta.get("summary") or build_summary(samples, meta)
    name = f"{info.get('dep') or '????'} → {info.get('arr') or '????'}"
    rows = [s for s in samples if valid_position(s.get("lat"), s.get("lon"))]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2" '
        'xmlns:gx="http://www.google.com/kml/ext/2.2">',
        "<Document>",
        f"  <name>SimNav · {html.escape(name)}</name>",
        f"  <description>{html.escape(info.get('flight_number') or '')} "
        f"{html.escape(info.get('aircraft_type') or '')} "
        f"{html.escape(info.get('aircraft_reg') or '')} · "
        f"{html.escape(_utc_short(meta.get('started_ts')))}</description>",
        '  <Style id="simnavTrack">',
        "    <LineStyle><color>ff0ce035</color><width>3</width></LineStyle>",
        "  </Style>",
        '  <Style id="simnavStart"><IconStyle><color>ff4cd964</color>'
        '<scale>0.9</scale></IconStyle></Style>',
        '  <Style id="simnavEnd"><IconStyle><color>ffff3b30</color>'
        '<scale>0.9</scale></IconStyle></Style>',
    ]
    if rows:
        lines.append("  <Placemark>")
        lines.append(f"    <name>Trajetória · {html.escape(name)}</name>")
        lines.append("    <styleUrl>#simnavTrack</styleUrl>")
        lines.append("    <gx:Track>")
        lines.append("      <altitudeMode>absolute</altitudeMode>")
        for sample in rows:
            lines.append(f"      <when>{_utc_iso(sample.get('t'))}</when>")
        for sample in rows:
            altitude = finite_number(sample.get("alt"))
            altitude_m = (altitude * M_PER_FT) if altitude is not None else 0.0
            lines.append(
                "      <gx:coord>{:.6f} {:.6f} {:.1f}</gx:coord>".format(
                    float(sample["lon"]), float(sample["lat"]), altitude_m
                )
            )
        lines.append("    </gx:Track>")
        lines.append("  </Placemark>")

    def endpoint(sample, label, style):
        if not sample:
            return
        altitude = finite_number(sample.get("alt"))
        altitude_m = (altitude * M_PER_FT) if altitude is not None else 0.0
        lines.append("  <Placemark>")
        lines.append(f"    <name>{html.escape(label)}</name>")
        lines.append(f"    <styleUrl>#{style}</styleUrl>")
        lines.append("    <Point><altitudeMode>absolute</altitudeMode>")
        lines.append(
            "      <coordinates>{:.6f},{:.6f},{:.1f}</coordinates>".format(
                float(sample["lon"]), float(sample["lat"]), altitude_m
            )
        )
        lines.append("    </Point>")
        lines.append("  </Placemark>")

    if rows:
        endpoint(rows[0], "Origem", "simnavStart")
        endpoint(rows[-1], "Destino", "simnavEnd")

    touchdown = (summary or {}).get("touchdown")
    if touchdown and valid_position(touchdown.get("lat"), touchdown.get("lon")):
        airport = touchdown.get("airport") or "—"
        runway = touchdown.get("ident") or ""
        description = (
            f"Toque no solo {touchdown.get('at') or '—'} · {airport}"
            f"{' · pista ' + runway if runway else ''} · "
            f"VS {_fmt_num(touchdown.get('vs_fpm'), 0, ' fpm')} · "
            f"Vento {_fmt_num(touchdown.get('wind_dir_deg'), 0, '°')}/"
            f"{_fmt_num(touchdown.get('wind_speed_kt'), 0, ' kt')} · "
            f"QNH {_fmt_num(touchdown.get('qnh_hpa'), 0, ' hPa')}"
        )
        lines.append("  <Placemark>")
        lines.append(f"    <name>Pouso · {html.escape(airport)}</name>")
        lines.append(f"    <description>{html.escape(description)}</description>")
        lines.append("    <styleUrl>#simnavEnd</styleUrl>")
        lines.append("    <Point><altitudeMode>absolute</altitudeMode>")
        lines.append(
            "      <coordinates>{:.6f},{:.6f},{:.1f}</coordinates>".format(
                float(touchdown["lon"]), float(touchdown["lat"]),
                (finite_number(touchdown.get("alt_ft")) or 0.0) * M_PER_FT,
            )
        )
        lines.append("    </Point>")
        lines.append("  </Placemark>")

    lines.append("</Document>")
    lines.append("</kml>")
    return "\n".join(lines) + "\n"


def _chart_svg(samples, key, color, label, unit):
    points = []
    for sample in samples:
        value = finite_number(sample.get(key))
        moment = finite_number(sample.get("t"))
        if value is None or moment is None:
            continue
        points.append((moment, value))
    if len(points) < 2:
        return ""
    width, height, pad = 760, 150, 28
    t0, t1 = points[0][0], points[-1][0]
    values = [value for _, value in points]
    vmin, vmax = min(values), max(values)
    if t1 <= t0:
        t1 = t0 + 1
    if vmax <= vmin:
        vmax = vmin + 1

    def x_of(moment):
        return pad + (moment - t0) / (t1 - t0) * (width - pad * 2)

    def y_of(value):
        return height - pad - (value - vmin) / (vmax - vmin) * (height - pad * 2)

    polyline = " ".join(f"{x_of(m):.1f},{y_of(v):.1f}" for m, v in points)
    return (
        f'<figure class="chart"><figcaption>{html.escape(label)} '
        f'<span>{html.escape(unit)}</span></figcaption>'
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html.escape(label)}">'
        f'<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" '
        'stroke="#c9d4e3" stroke-width="1"/>'
        f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{height-pad}" '
        'stroke="#c9d4e3" stroke-width="1"/>'
        f'<polyline fill="none" stroke="{color}" stroke-width="2.2" '
        f'points="{polyline}"/>'
        f'<text x="{pad}" y="{pad-8}" font-size="11" fill="#526176">'
        f'{html.escape(_fmt_num(vmax, 0))} {html.escape(unit)}</text>'
        f'<text x="{pad}" y="{height-6}" font-size="11" fill="#526176">'
        f'{html.escape(_fmt_num(vmin, 0))} {html.escape(unit)}</text>'
        "</svg></figure>"
    )


def build_report_html(meta, samples):
    meta = meta or {}
    info = _flight_meta(meta)
    summary = meta.get("summary") or build_summary(samples, meta)
    dep = info.get("dep") or "????"
    arr = info.get("arr") or "????"
    title = f"{dep} → {arr}"
    rows = downsample(samples, 2000)
    table = []
    for sample in rows:
        table.append(
            "<tr>"
            f"<td>{html.escape(_utc_iso(sample.get('t'))[11:19])}</td>"
            f"<td>{_fmt_num(sample.get('alt'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('agl'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('ias'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('gs'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('vs'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('hdg'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('fuel'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('ff'), 0)}</td>"
            f"<td>{_fmt_num(sample.get('oat'), 1)}</td>"
            "</tr>"
        )
    charts = (
        _chart_svg(samples, "alt", "#0f7b6c", "Perfil de altitude", "ft")
        + _chart_svg(samples, "gs", "#2557a7", "Velocidade de solo", "kt")
        + _chart_svg(samples, "fuel", "#a15c00", "Combustível a bordo", "kg")
    )
    touchdown = summary.get("touchdown")
    status_label = {
        "recording": "Em andamento",
        "interrupted": "Interrompido",
        "finished": "Concluído",
    }.get(str(meta.get("status") or ""), "—")
    takeoff_label = (
        _utc_short(summary.get("takeoff_ts")) if summary.get("takeoff_ts")
        else "não registrada"
    )
    landing_label = (
        _utc_short(touchdown.get("ts")) if touchdown and touchdown.get("ts") else "—"
    )
    # Cabeçalho: identificação da aeronave/voo, separada por uma linha fina.
    header_rows = [
        ("Voo", info.get("flight_number")),
        ("Aeronave", info.get("aircraft_type") or info.get("aircraft_name")),
        ("Matrícula", info.get("aircraft_reg")),
        ("Operador", info.get("operator")),
        ("Fonte", info.get("source")),
        ("AIRAC", info.get("airac")),
    ]
    header_meta_html = "".join(
        f"<span><small>{html.escape(label)}</small>"
        f"<b>{html.escape(str(value or '—'))}</b></span>"
        for label, value in header_rows
    )

    # Aeroportos lado a lado: origem e destino com seus próprios horários/elevação.
    def airport_card(role, code, name, time_label, time_value, elevation):
        return (
            '<section class="airport-card">'
            f'<span class="airport-card__role">{html.escape(role)}</span>'
            f'<div class="airport-card__code">{html.escape(code)}</div>'
            f'<div class="airport-card__name">{html.escape(name or "—")}</div>'
            "<dl>"
            f"<div><dt>{html.escape(time_label)}</dt><dd>{html.escape(str(time_value))}</dd></div>"
            f"<div><dt>Elevação</dt><dd>{_fmt_num(elevation, 0, ' ft')}</dd></div>"
            "</dl></section>"
        )

    airports_html = (
        '<h2>Aeroportos</h2><div class="airport-grid">' +
        airport_card("Origem", dep, summary.get("dep_airport_name"),
                     "Decolagem (UTC)", takeoff_label, summary.get("dep_elevation_ft")) +
        airport_card("Destino", arr, summary.get("arr_airport_name"),
                     "Pouso (UTC)", landing_label, summary.get("arr_elevation_ft")) +
        "</div>"
    )

    info_rows = [
        ("Início do registro (UTC)", html.escape(_utc_short(summary.get("first_ts") or meta.get("started_ts")))),
        ("Fim do registro (UTC)", html.escape(_utc_short(meta.get("finished_ts")))),
        ("Duração", html.escape(_fmt_duration(summary.get("duration_s")))),
        ("Distância", html.escape(_fmt_num(summary.get("distance_nm"), 1, " NM"))),
        ("Amostras", html.escape(_fmt_num(summary.get("sample_count"), 0))),
        ("Status", html.escape(status_label)),
        ("Gerado em", html.escape(_utc_short(time.time()))),
    ]
    kpis = [
        ("Altitude máxima", _fmt_num(summary.get("max_alt_ft"), 0, " ft")),
        ("Altitude mínima", _fmt_num(summary.get("min_alt_ft"), 0, " ft")),
        ("GS máxima", _fmt_num(summary.get("max_gs_kt"), 0, " kt")),
        ("GS média", _fmt_num(summary.get("avg_gs_kt"), 0, " kt")),
        ("VS máxima", _fmt_num(summary.get("max_vs_fpm"), 0, " fpm")),
        ("VS mínima", _fmt_num(summary.get("min_vs_fpm"), 0, " fpm")),
        ("Combustível inicial", _fmt_num(summary.get("fuel_start_kg"), 0, " kg")),
        ("Combustível final", _fmt_num(summary.get("fuel_end_kg"), 0, " kg")),
        (
            "Combustível usado (trecho)"
            if str(meta.get("status") or "") == "interrupted"
            else "Combustível usado",
            _fmt_num(summary.get("fuel_used_kg"), 0, " kg"),
        ),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><span>{html.escape(label)}</span><b>{value}</b></div>'
        for label, value in kpis
    )
    info_html = "".join(
        f"<tr><th>{html.escape(label)}</th><td>{value}</td></tr>"
        for label, value in info_rows
    )
    touchdown = summary.get("touchdown")
    landing_html = ""
    if touchdown:
        airport = touchdown.get("airport") or "—"
        airport_name = touchdown.get("airport_name") or ""
        wind_dir = _fmt_num(touchdown.get("wind_dir_deg"), 0, "°")
        wind_speed = _fmt_num(touchdown.get("wind_speed_kt"), 0, " kt")
        lat = finite_number(touchdown.get("lat"))
        lon = finite_number(touchdown.get("lon"))
        position = (
            f"{lat:.5f}, {lon:.5f}" if lat is not None and lon is not None else "—"
        )
        landing_rows = [
            ("Toque no solo (UTC)", html.escape(
                _utc_short(touchdown.get("ts")) if touchdown.get("ts")
                else (touchdown.get("at") or "—"))),
            ("Aeroporto", html.escape(airport + (f" · {airport_name}" if airport_name else ""))),
            ("Pista provável", html.escape(touchdown.get("ident") or "—")),
            ("Razão vertical no toque", _fmt_num(touchdown.get("vs_fpm"), 0, " fpm")),
            ("Vento no toque", html.escape(f"{wind_dir} / {wind_speed}")),
            ("IAS / GS no toque", html.escape(
                _fmt_num(touchdown.get("ias_kt"), 0, " kt") + " / " +
                _fmt_num(touchdown.get("gs_kt"), 0, " kt"))),
            ("Proa / arfagem / banco", html.escape(
                _fmt_num(touchdown.get("heading_deg"), 0, "°") + " / " +
                _fmt_num(touchdown.get("pitch_deg"), 1, "°") + " / " +
                _fmt_num(touchdown.get("roll_deg"), 1, "°"))),
            ("Maior fator de carga", _fmt_num(touchdown.get("max_g"), 2, " g")),
            ("QNH no toque", _fmt_num(touchdown.get("qnh_hpa"), 0, " hPa")),
            ("Temperatura no toque", _fmt_num(touchdown.get("oat_c"), 1, " °C")),
            ("Posição do toque", html.escape(position)),
        ]
        landing_html = (
            '<h2>Pouso</h2><table class="info"><tbody>' +
            "".join(
                f"<tr><th>{html.escape(label)}</th><td>{value}</td></tr>"
                for label, value in landing_rows
            ) + "</tbody></table>"
        )
    else:
        reason = (
            "A gravação foi interrompida antes do pouso."
            if str(meta.get("status") or "") == "interrupted"
            else "O pouso ainda não foi registrado nesta gravação."
        )
        landing_html = (
            '<h2>Pouso</h2><p class="note">' + html.escape(reason) +
            " Os dados de toque aparecem aqui quando a aeronave é detectada no solo."
            "</p>"
        )
    table_html = (
        "<table><thead><tr><th>UTC</th><th>Alt MSL (ft)</th><th>AGL (ft)</th>"
        "<th>IAS (kt)</th><th>GS (kt)</th><th>VS (fpm)</th><th>Proa (°)</th>"
        "<th>Comb. (kg)</th><th>Consumo (kg/h)</th><th>OAT (°C)</th></tr></thead>"
        f"<tbody>{''.join(table)}</tbody></table>"
    )
    shown = len(rows)
    total = len(samples)
    note = (
        f"Tabela com {shown} de {total} amostras (reduzida para leitura). "
        "O CSV e o KML mantêm todos os pontos."
        if shown < total else
        f"Tabela com todas as {total} amostras."
    )
    if str(meta.get("status") or "") == "interrupted":
        note = (
            "Gravação interrompida: o combustível usado e o resumo cobrem "
            "somente o trecho gravado. " + note
        )
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relatório de voo · {html.escape(title)}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 32px; font: 14px/1.45 -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
         color: #1d2733; background: #f4f7fb; }}
  .sheet {{ max-width: 980px; margin: 0 auto; background: #fff; border: 1px solid #dbe3ee;
            border-radius: 14px; padding: 28px 32px; box-shadow: 0 16px 40px rgba(24, 40, 64, .08); }}
  header {{ display: flex; justify-content: space-between; gap: 20px; align-items: flex-start;
            border-bottom: 2px solid #0f7b6c; padding-bottom: 16px; }}
  .brand {{ font-size: 12px; font-weight: 800; letter-spacing: .16em; text-transform: uppercase;
            color: #0f7b6c; }}
  h1 {{ margin: 4px 0 2px; font-size: 30px; letter-spacing: -.03em; }}
  .sub {{ color: #5b6b7f; font-size: 13px; }}
  .badge {{ padding: 6px 10px; border-radius: 999px; background: #e7f5f1; color: #0b5e53;
            font-size: 11px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; }}
  .header-main {{ min-width: 0; }}
  .header-meta {{ display: flex; flex-wrap: wrap; margin-top: 12px; padding-top: 10px;
                  border-top: 1px solid #dbe3ee; }}
  .header-meta span {{ padding: 0 12px; border-left: 1px solid #e2e8f0; }}
  .header-meta span:first-child {{ padding-left: 0; border-left: 0; }}
  .header-meta small {{ display: block; font-size: 9px; font-weight: 800; letter-spacing: .1em;
                        text-transform: uppercase; color: #7b8a9d; }}
  .header-meta b {{ display: block; margin-top: 2px; font-size: 12px; color: #25344a; }}
  .airport-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }}
  .airport-card {{ border: 1px solid #dbe3ee; border-radius: 10px; padding: 12px 14px;
                   background: #f8fafc; }}
  .airport-card__role {{ display: block; font-size: 10px; font-weight: 800; letter-spacing: .12em;
                         text-transform: uppercase; color: #6a7a8f; }}
  .airport-card__code {{ margin-top: 2px; font-size: 22px; font-weight: 800; letter-spacing: -.02em;
                         color: #0f7b6c; }}
  .airport-card__name {{ color: #5b6b7f; font-size: 12px; }}
  .airport-card dl {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px 12px; margin: 10px 0 0; }}
  .airport-card dt {{ font-size: 9px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase;
                      color: #7b8a9d; }}
  .airport-card dd {{ margin: 0; font-weight: 700; font-variant-numeric: tabular-nums; }}
  h2 {{ margin: 26px 0 10px; font-size: 14px; letter-spacing: .12em; text-transform: uppercase;
        color: #526176; }}
  .info {{ width: 100%; border-collapse: collapse; }}
  .info th {{ text-align: left; font-weight: 600; color: #5b6b7f; padding: 5px 12px 5px 0; width: 150px; }}
  .info td {{ padding: 5px 0; font-variant-numeric: tabular-nums; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }}
  .kpi {{ border: 1px solid #dbe3ee; border-radius: 10px; padding: 10px 12px; background: #f8fafc; }}
  .kpi span {{ display: block; font-size: 10px; font-weight: 700; letter-spacing: .08em;
               text-transform: uppercase; color: #6a7a8f; }}
  .kpi b {{ display: block; margin-top: 3px; font-size: 18px; font-variant-numeric: tabular-nums; }}
  .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
  .chart {{ margin: 0; border: 1px solid #dbe3ee; border-radius: 10px; padding: 8px 10px 4px; }}
  .chart figcaption {{ font-size: 12px; font-weight: 700; color: #33445a; margin-bottom: 4px; }}
  .chart figcaption span {{ color: #7b8a9d; font-weight: 600; }}
  .chart svg {{ width: 100%; height: auto; display: block; }}
  .table-wrap {{ max-height: 520px; overflow: auto; border: 1px solid #dbe3ee; border-radius: 10px; }}
  table.data {{ width: 100%; border-collapse: collapse; font-size: 12px; font-variant-numeric: tabular-nums; }}
  table.data th {{ position: sticky; top: 0; background: #eef3f9; text-align: right; padding: 7px 9px;
                  white-space: nowrap; }}
  table.data th:first-child {{ text-align: left; }}
  table.data td {{ padding: 5px 9px; border-top: 1px solid #edf1f6; text-align: right; }}
  table.data td:first-child {{ text-align: left; color: #5b6b7f; }}
  table.data tbody tr:nth-child(even) {{ background: #fafcff; }}
  .note {{ font-size: 11px; color: #6a7a8f; margin-top: 8px; }}
  footer {{ margin-top: 24px; padding-top: 12px; border-top: 1px solid #e5ebf3; font-size: 11px;
            color: #7b8a9d; display: flex; justify-content: space-between; gap: 16px; }}
  @media (max-width: 700px) {{ .airport-grid {{ grid-template-columns: 1fr; }} }}
  @media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ border: 0; box-shadow: none; }}
                  .table-wrap {{ max-height: none; }} }}
</style>
</head>
<body>
<div class="sheet">
  <header>
    <div class="header-main">
      <div class="brand">SimNav · Flight Data Recorder (FDR)</div>
      <h1>{html.escape(title)}</h1>
      <div class="header-meta">{header_meta_html}</div>
    </div>
    <span class="badge">Relatório de voo · FDR</span>
  </header>
  {airports_html}
  <h2>Registro</h2>
  <table class="info"><tbody>{info_html}</tbody></table>
  <h2>Resumo</h2>
  <div class="kpis">{kpi_html}</div>
  {landing_html}
  <h2>Perfis</h2>
  <div class="charts">{charts}</div>
  <h2>Telemetria</h2>
  <div class="table-wrap">{table_html}</div>
  <p class="note">{html.escape(note)}</p>
  <footer>
    <span>SimNav · Flight Data Recorder (FDR)</span>
    <span>Gerado em {html.escape(_utc_short(time.time()))}</span>
  </footer>
</div>
</body>
</html>
"""


def build_csv(samples):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([name for _key, name in CSV_COLUMNS])
    for sample in samples:
        row = []
        for key, _name in CSV_COLUMNS:
            value = sample.get(key)
            if key == "t":
                row.append(_utc_iso(value))
            elif key == "lat" or key == "lon":
                row.append("" if value is None else f"{float(value):.6f}")
            elif key in ("onground", "touchdown"):
                row.append("" if value is None else ("1" if value else "0"))
            else:
                row.append("" if value is None else value)
        writer.writerow(row)
    return output.getvalue()


class FlightRecorder:
    """Serviço de gravação em segundo plano, independente da UI aberta."""

    def __init__(self, telemetry, config=None, navdb=None, airports=None):
        self.telemetry = telemetry
        self.navdb = navdb
        self.airports = airports
        recorder_cfg = ((config or {}).get("recorder") or {})
        self.root = Path(recorder_cfg.get("dir") or "recordings")
        try:
            hz = float(recorder_cfg.get("sample_hz") or 1.0)
        except (TypeError, ValueError):
            hz = 1.0
        self.sample_hz = min(10.0, max(0.2, hz))
        self._interval = 1.0 / self.sample_hz
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._active = None
        self._last_error = None
        self._resume = None
        try:
            self.landing_stop_s = max(5.0, float(
                recorder_cfg.get("landing_stop_s") or LANDING_STOP_S
            ))
        except (TypeError, ValueError):
            self.landing_stop_s = LANDING_STOP_S
        try:
            self.resume_window_s = max(60.0, float(
                recorder_cfg.get("resume_window_s") or RESUME_WINDOW_S
            ))
        except (TypeError, ValueError):
            self.resume_window_s = RESUME_WINDOW_S

    # ------------------------------------------------------------- lifecycle
    def start_service(self):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            if not getattr(self, "_recovered", False):
                try:
                    self.prepare_resume()
                except Exception as exc:
                    self._last_error = str(exc)
                self._recovered = True
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._loop, name="flight-recorder", daemon=True
            )
            self._thread.start()

    def recover_interrupted(self):
        """Fecha gravações que ficaram abertas quando o servidor foi encerrado."""
        for item in self.summaries(limit=1000):
            if item.get("status") != "recording":
                continue
            folder = self._flight_dir(item["id"])
            meta = self._read_meta(folder)
            if not meta:
                continue
            samples = _read_samples(folder / "flight.jsonl")
            moments = [
                finite_number(sample.get("t")) for sample in samples
            ]
            moments = [moment for moment in moments if moment is not None]
            finished = max(moments) if moments else (meta.get("started_ts") or time.time())
            self._finalize_meta(meta, folder, samples, "interrupted", finished)

    def prepare_resume(self):
        """Separa gravações interrompidas entre retomáveis e encerradas.

        Uma atualização pode reiniciar o servidor no meio do voo. Se o último
        ponto for recente e a aeronave estiver no ar, a mesma pasta é reaberta
        quando a telemetria voltar — o pouso e o relatório final não se perdem.
        Gravações antigas ou no solo são fechadas como interrompidas.
        """
        candidates = []
        for item in self.summaries(limit=1000):
            if item.get("status") != "recording":
                continue
            folder = self._flight_dir(item["id"])
            meta = self._read_meta(folder)
            if not meta:
                continue
            samples = _read_samples(folder / "flight.jsonl")
            moments = [
                moment for moment in (
                    finite_number(sample.get("t")) for sample in samples
                ) if moment is not None
            ]
            last_t = max(moments) if moments else None
            last = samples[-1] if samples else {}
            age = (time.time() - last_t) if last_t is not None else None
            airborne = (
                int(last.get("onground") or 0) == 0
                and (finite_number(last.get("agl")) or 0.0) > 50.0
            )
            if age is not None and age <= self.resume_window_s and airborne:
                candidates.append((last_t, folder, meta, samples))
                continue
            finished = last_t if last_t is not None else (meta.get("started_ts") or time.time())
            self._finalize_meta(meta, folder, samples, "interrupted", finished)
        if candidates:
            candidates.sort(key=lambda entry: entry[0], reverse=True)
            _, folder, meta, samples = candidates[0]
            for _, other_folder, other_meta, other_samples in candidates[1:]:
                last_t = finite_number(other_samples[-1].get("t")) if other_samples else None
                finished = last_t or other_meta.get("started_ts") or time.time()
                self._finalize_meta(other_meta, other_folder, other_samples, "interrupted", finished)
            self._resume = {
                "folder": folder,
                "meta": meta,
                "samples": samples,
                "last_ts": finite_number(samples[-1].get("t")) if samples else None,
            }

    def _try_resume(self):
        """Reabre a gravação interrompida quando a telemetria volta no ar."""
        with self._lock:
            candidate = self._resume
            if not candidate or self._active:
                return
        if self.telemetry is None:
            return
        state = self.telemetry.get_state() or {}
        now = time.time()
        last_ts = finite_number(candidate.get("last_ts"))
        expired = last_ts is not None and now - last_ts > self.resume_window_s
        on_ground = state.get("on_ground")
        if expired or on_ground is True:
            with self._lock:
                if self._resume is candidate:
                    self._resume = None
            finished = last_ts or now
            self._finalize_meta(
                candidate["meta"], candidate["folder"], candidate["samples"],
                "interrupted", finished,
            )
            return
        if not valid_position(state.get("latitude"), state.get("longitude")):
            return
        folder = candidate["folder"]
        samples = candidate["samples"]
        meta = candidate["meta"]
        last = samples[-1] if samples else {}
        with self._lock:
            if self._resume is not candidate or self._active:
                return
            handle = open(folder / "flight.jsonl", "a", encoding="utf-8")
            meta["status"] = "recording"
            meta["finished_ts"] = None
            meta["finished_at"] = ""
            meta["resumed_at"] = _utc_iso(now)
            meta["resume_count"] = int(meta.get("resume_count") or 0) + 1
            rec = {
                "id": meta.get("id") or folder.name,
                "dir": folder,
                "handle": handle,
                "meta": meta,
                "metadata": dict(meta.get("metadata") or {}),
                "started_ts": float(meta.get("started_ts") or now),
                "samples": len(samples),
                "bytes": (folder / "flight.jsonl").stat().st_size,
                "last_sample": 0.0,
                "last_onground": int(last.get("onground") or 0),
                "landing_at": None,
            }
            self._active = rec
            self._resume = None
            self._last_error = None
            self._write_meta(folder, meta)

    def shutdown(self):
        try:
            self.stop()
        except Exception:
            pass
        self._stop.set()
        thread = self._thread
        if thread and thread.is_alive():
            thread.join(timeout=2.0)
        self._thread = None

    def _loop(self):
        while not self._stop.is_set():
            with self._lock:
                rec = self._active
            if not rec:
                try:
                    self._try_resume()
                except Exception as exc:
                    self._last_error = str(exc)
                self._stop.wait(0.25)
                continue
            try:
                self._tick(rec)
            except Exception as exc:  # gravar nunca pode derrubar a telemetria
                self._last_error = str(exc)
            # O toque no solo é vigiado neste intervalo, mais curto que a
            # amostragem normal, para marcar o momento com melhor precisão.
            self._stop.wait(0.2)

    # ---------------------------------------------------------------- public
    def status(self, recent=3):
        now = time.time()
        with self._lock:
            rec = self._active
            if rec:
                return {
                    "recording": True,
                    "id": rec["id"],
                    "started_at": _utc_iso(rec["started_ts"]),
                    "started_ts": rec["started_ts"],
                    "duration_s": round(now - rec["started_ts"], 1),
                    "samples": rec["samples"],
                    "bytes": rec["bytes"],
                    "metadata": dict(rec["metadata"]),
                    "last_sample_at": rec["last_sample"],
                    "error": self._last_error,
                    "recent": self.summaries(limit=recent),
                }
        return {
            "recording": False,
            "id": None,
            "duration_s": 0,
            "samples": 0,
            "bytes": 0,
            "metadata": {},
            "error": self._last_error,
            "recent": self.summaries(limit=recent),
        }

    def start(self, metadata=None):
        metadata = _clean_metadata(metadata or {})
        with self._lock:
            resume = self._resume
            self._resume = None
        if resume:
            last_ts = finite_number(resume.get("last_ts")) or time.time()
            self._finalize_meta(
                resume["meta"], resume["folder"], resume["samples"],
                "interrupted", last_ts,
            )
        with self._lock:
            if self._active:
                return {"ok": True, "already_recording": True, "status": self.status()}
            started = time.time()
            flight_id = self._new_id(metadata, started)
            folder = self.root / flight_id
            folder.mkdir(parents=True, exist_ok=True)
            meta = {
                "id": flight_id,
                "status": "recording",
                "created_ts": started,
                "started_ts": started,
                "started_at": _utc_iso(started),
                "finished_ts": None,
                "finished_at": "",
                "metadata": metadata,
                "units": {key: unit for key, _source, _label, unit in FIELDS},
                "sample_count": 0,
                "summary": None,
            }
            self._write_meta(folder, meta)
            handle = open(folder / "flight.jsonl", "a", encoding="utf-8")
            self._active = {
                "id": flight_id,
                "dir": folder,
                "handle": handle,
                "meta": meta,
                "metadata": metadata,
                "started_ts": started,
                "samples": 0,
                "bytes": 0,
                "last_sample": 0.0,
                "last_onground": None,
                "landing_at": None,
            }
            self._last_error = None
        return {"ok": True, "status": self.status()}

    def stop(self):
        with self._lock:
            rec = self._active
            if not rec:
                return {"ok": True, "recording": False, "status": self.status()}
            self._active = None
        return {"ok": True, "recording": False, "flight": self._finish(rec)}

    # --------------------------------------------------------------- samples
    def _tick(self, rec):
        if self.telemetry is None:
            return
        state = self.telemetry.get_state()
        now = time.time()
        auto_stop = False
        raw = state.get("on_ground")
        if raw is not None:
            ground = 1 if raw else 0
            with self._lock:
                if self._active is not rec:
                    return
                previous = rec.get("last_onground")
                rec["last_onground"] = ground
            if previous == 0 and ground == 1:
                with self._lock:
                    if self._active is not rec:
                        return
                    rec["landing_at"] = now
                sample = _sample_from_state(state, now)
                if sample is not None:
                    sample["touchdown"] = True
                    self._write_sample(rec, sample)
            elif ground == 0:
                with self._lock:
                    if self._active is not rec:
                        return
                    rec["landing_at"] = None
            if ground == 1 and rec.get("landing_at"):
                # Pouso completo: fecha sozinho depois da acomodação. Se a
                # aeronave arremeter, o estado em voo limpa landing_at acima.
                auto_stop = (now - rec["landing_at"]) >= self.landing_stop_s
        if now - rec["last_sample"] >= self._interval:
            sample = _sample_from_state(state, now)
            rec["last_sample"] = now
            if sample is None:
                if auto_stop:
                    self.stop()
                return
            self._write_sample(rec, sample)
        if auto_stop:
            self.stop()

    def _write_sample(self, rec, sample):
        line = json.dumps(sample, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self._lock:
            if self._active is not rec:
                return
            rec["handle"].write(line)
            rec["handle"].flush()
            rec["samples"] += 1
            rec["bytes"] += len(line.encode("utf-8"))

    def _sample(self, rec):
        """Compatibilidade: grava uma amostra imediata (usada nos testes)."""
        if self.telemetry is None:
            return
        state = self.telemetry.get_state()
        now = time.time()
        sample = _sample_from_state(state, now)
        rec["last_sample"] = now
        if sample is not None:
            self._write_sample(rec, sample)

    def _finish(self, rec):
        try:
            rec["handle"].flush()
            rec["handle"].close()
        except OSError:
            pass
        finished = time.time()
        samples = _read_samples(rec["dir"] / "flight.jsonl")
        return self._finalize_meta(rec["meta"], rec["dir"], samples, "finished", finished)

    def _finalize_meta(self, meta, folder, samples, status, finished_ts):
        meta["status"] = status
        meta["finished_ts"] = finished_ts
        meta["finished_at"] = _utc_iso(finished_ts)
        meta["sample_count"] = len(samples)
        meta["summary"] = build_summary(
            samples, meta, getattr(self, "navdb", None), getattr(self, "airports", None)
        )
        try:
            if samples:
                (folder / "track.kml").write_text(
                    build_kml(meta, samples), encoding="utf-8"
                )
                (folder / "track.csv").write_text(
                    build_csv(samples), encoding="utf-8"
                )
            (folder / "report.html").write_text(
                build_report_html(meta, samples), encoding="utf-8"
            )
            meta["artifacts_version"] = ARTIFACTS_VERSION
        except OSError as exc:
            self._last_error = str(exc)
        self._write_meta(folder, meta)
        return meta

    # ----------------------------------------------------------------- files
    def _write_meta(self, folder, meta):
        try:
            temp = folder / "meta.json.tmp"
            temp.write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temp.replace(folder / "meta.json")
        except OSError as exc:
            self._last_error = str(exc)

    def _new_id(self, metadata, started):
        stamp = datetime.fromtimestamp(started, timezone.utc).strftime("%Y%m%d-%H%M%S")
        dep = metadata.get("dep") or "XXXX"
        arr = metadata.get("arr") or "XXXX"
        base = f"{stamp}-{dep}-{arr}"
        candidate = base
        suffix = 2
        while (self.root / candidate).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    def _flight_dir(self, flight_id):
        flight_id = str(flight_id or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", flight_id):
            raise KeyError(flight_id)
        root = self.root.resolve()
        folder = (self.root / flight_id).resolve()
        if folder.parent != root:
            raise KeyError(flight_id)
        return folder

    def _read_meta(self, folder):
        try:
            with open(folder / "meta.json", "r", encoding="utf-8") as handle:
                meta = json.load(handle)
        except (OSError, ValueError):
            return None
        return meta if isinstance(meta, dict) else None

    def _flight_summary(self, meta):
        meta = meta or {}
        summary = meta.get("summary") or {}
        result = {
            "id": meta.get("id"),
            "status": meta.get("status"),
            "dep": (meta.get("metadata") or {}).get("dep") or "",
            "arr": (meta.get("metadata") or {}).get("arr") or "",
            "flight_number": (meta.get("metadata") or {}).get("flight_number") or "",
            "aircraft_type": (meta.get("metadata") or {}).get("aircraft_type") or "",
            "aircraft_reg": (meta.get("metadata") or {}).get("aircraft_reg") or "",
            "started_ts": meta.get("started_ts"),
            "started_at": meta.get("started_at") or "",
            "finished_at": meta.get("finished_at") or "",
            "duration_s": summary.get("duration_s", 0),
            "distance_nm": summary.get("distance_nm", 0),
            "samples": meta.get("sample_count", 0),
        }
        with self._lock:
            rec = self._active
        if rec and rec["id"] == result["id"]:
            result["status"] = "recording"
            result["duration_s"] = round(time.time() - rec["started_ts"], 1)
            result["samples"] = rec["samples"]
        return result

    def summaries(self, limit=50):
        return [self._flight_summary(meta) for meta in self.list_flights(limit=limit)]

    def list_flights(self, limit=50):
        self.root.mkdir(parents=True, exist_ok=True)
        items = []
        try:
            folders = [p for p in self.root.iterdir() if p.is_dir()]
        except OSError:
            return []
        for folder in folders:
            meta = self._read_meta(folder)
            if not meta:
                continue
            if not meta.get("id"):
                meta["id"] = folder.name
            items.append(meta)
        items.sort(key=lambda item: item.get("started_ts") or 0, reverse=True)
        return items[: max(1, int(limit or 50))]

    def flight_detail(self, flight_id, max_samples=600):
        folder = self._flight_dir(flight_id)
        meta = self._read_meta(folder)
        if not meta:
            raise KeyError(flight_id)
        with self._lock:
            rec = self._active
            active = bool(rec and rec["id"] == meta.get("id"))
        samples = _read_samples(folder / "flight.jsonl")
        summary = meta.get("summary") or build_summary(
            samples, meta, getattr(self, "navdb", None), getattr(self, "airports", None)
        )
        if active and rec:
            meta = dict(meta)
            meta["status"] = "recording"
            meta["sample_count"] = rec["samples"]
            summary = dict(summary)
            summary["duration_s"] = round(time.time() - rec["started_ts"], 1)
        return {
            "meta": meta,
            "summary": summary,
            "samples": downsample(samples, max_samples),
            "total_samples": len(samples),
        }

    def get_meta(self, flight_id):
        folder = self._flight_dir(flight_id)
        meta = self._read_meta(folder)
        if not meta:
            raise KeyError(flight_id)
        return meta

    def ensure_artifacts(self, flight_id):
        """Regenera relatório/KML/CSV de gravações antigas, sob demanda."""
        folder = self._flight_dir(flight_id)
        meta = self._read_meta(folder)
        if not meta or meta.get("status") == "recording":
            return
        if int(meta.get("artifacts_version") or 0) >= ARTIFACTS_VERSION:
            return
        samples = _read_samples(folder / "flight.jsonl")
        meta["summary"] = build_summary(
            samples, meta, getattr(self, "navdb", None), getattr(self, "airports", None)
        )
        try:
            if samples:
                (folder / "track.kml").write_text(
                    build_kml(meta, samples), encoding="utf-8"
                )
                (folder / "track.csv").write_text(
                    build_csv(samples), encoding="utf-8"
                )
            (folder / "report.html").write_text(
                build_report_html(meta, samples), encoding="utf-8"
            )
            meta["artifacts_version"] = ARTIFACTS_VERSION
            self._write_meta(folder, meta)
        except OSError as exc:
            self._last_error = str(exc)

    def artifact(self, flight_id, name):
        folder = self._flight_dir(flight_id)
        path = folder / name
        if not path.is_file():
            raise KeyError(flight_id)
        return path.read_bytes()

    def delete(self, flight_id):
        folder = self._flight_dir(flight_id)
        with self._lock:
            rec = self._active
            if rec and rec["id"] == folder.name:
                raise ValueError("não é possível excluir uma gravação em andamento")
        meta = self._read_meta(folder)
        if not meta:
            raise KeyError(flight_id)
        for child in folder.iterdir():
            if child.is_file():
                try:
                    child.unlink()
                except OSError:
                    pass
        try:
            folder.rmdir()
        except OSError:
            pass
        return True
