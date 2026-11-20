"""Geometria somente para o painel de diagnóstico.

Nada aqui participa do cálculo da posição da aeronave. As funções recebem a
posição A já publicada pela telemetria e comparam com referências externas
(apt.dat/AIRAC e uma amostra de geometria OSM) apenas para gerar vetores de
diagnóstico: distância, rumo e lado.
"""

import math

R_M = 6371008.8
CARDINAL_PT = [
    "N", "NNE", "NE", "ENE", "L", "LSE", "SE", "SSE",
    "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO",
]

# OSM (Overpass, 2026-11-19): way 1266605329, o polígono de pátio que contém
# a posição A em SBGO. Mantido como referência estática de diagnóstico; o app
# não lê esses pontos para posicionar nada.
OSM_SBGO_APRON_WAY = 1266605329
OSM_SBGO_APRON = [
    (-16.6333071, -49.2233031),
    (-16.6332544, -49.2233433),
    (-16.6332236, -49.2233755),
    (-16.6330450, -49.2236960),
    (-16.6327828, -49.2241560),
    (-16.6324372, -49.2247809),
    (-16.6323241, -49.2249848),
    (-16.6326351, -49.2250572),
    (-16.6327327, -49.2250130),
    (-16.6335140, -49.2236222),
    (-16.6335024, -49.2235096),
    (-16.6333071, -49.2233031),  # nó de fechamento do way OSM
]
# OSM way 1266605331: único polígono nomeado "Pátio 1" na área.
OSM_SBGO_PATIO1_WAY = 1266605331
OSM_SBGO_PATIO1_CENTER = (-16.6318512, -49.2264426)


def _coords(value):
    if not value:
        return None
    lat, lon = value[0], value[1]
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    return lat, lon


def bearing_deg(a, b):
    """Rumo verdadeiro de A até B, em graus (0=N, 90=L)."""
    a, b = _coords(a), _coords(b)
    if a is None or b is None:
        return None
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def direction_label(deg):
    if deg is None or not math.isfinite(deg):
        return "—"
    return CARDINAL_PT[int((deg + 11.25) % 360.0 // 22.5)]


def distance_m(a, b):
    """Haversine simples, suficiente para vectors de poucos quilômetros."""
    a, b = _coords(a), _coords(b)
    if a is None or b is None:
        return None
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2.0 * R_M * math.asin(min(1.0, math.sqrt(h)))


def vector(a, b, label):
    """Vetor de A até B, com o rumo inverso (onde o ícone está em relação a B)."""
    a, b = _coords(a), _coords(b)
    if a is None or b is None:
        return {"label": label, "available": False}
    dist = distance_m(a, b)
    brg = bearing_deg(a, b)
    back = None if brg is None else (brg + 180.0) % 360.0
    relation = "sobre" if dist is not None and dist < 1.0 else (
        "a {:.1f} m ao {}".format(dist, direction_label(back)) if dist is not None and back is not None
        else "—"
    )
    return {
        "label": label,
        "available": True,
        "lat": b[0],
        "lon": b[1],
        "distance_m": round(dist, 2),
        "bearing_deg": round(brg, 2) if brg is not None else None,
        "direction": direction_label(brg),
        "icon_bearing_deg": round(back, 2) if back is not None else None,
        "icon_direction": direction_label(back),
        "icon_relation": relation,
    }


def _xy(point, origin):
    """Metros Leste/Norte em torno de origin (plano tangente local)."""
    lat, lon = _coords(point)
    olat, olon = _coords(origin)
    phi = math.radians(olat)
    return (
        R_M * math.cos(phi) * math.radians(lon - olon),
        R_M * math.radians(lat - olat),
    )


def _latlon(x, y, origin):
    lat, lon = _coords(origin)
    return (
        lat + math.degrees(y / R_M),
        lon + math.degrees(x / (R_M * math.cos(math.radians(lat)))),
    )


def point_on_segment(point, start, end, origin):
    """Projeção de point no segmento start-end, em coordenadas geográficas."""
    px, py = _xy(point, origin)
    ax, ay = _xy(start, origin)
    bx, by = _xy(end, origin)
    vx, vy = bx - ax, by - ay
    den = vx * vx + vy * vy
    if den <= 0:
        return None
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / den))
    cx, cy = ax + t * vx, ay + t * vy
    side = (vx * (py - ay) - vy * (px - ax)) / math.sqrt(den)
    return {
        "point": _latlon(cx, cy, origin),
        "lateral_m": round(math.hypot(px - cx, py - cy), 2),
        "along_m": round(t * math.sqrt(den), 2),
        "side": "direita" if side < 0 else "esquerda",
        "track_deg": round((math.degrees(math.atan2(vx, vy)) + 360.0) % 360.0, 2),
    }


def navdata_runways(icao, airport, airports_db=None):
    """Monta pares de cabeceiras a partir do navdata (sem biblioteca de cenários).

    O NavDatabase guarda cada cabeceira como um ``Runway`` com lat/lon; quando o
    OurAirports traz os pares le/he eles são usados primeiro. Sem esse mapa, o
    pareamento usa a cabeceira mais próxima com rumo aproximadamente recíproco.
    """
    airport = airport or {}
    ends = []
    for runway in getattr(airport, "runways", []) or airport.get("runways", []) or []:
        if hasattr(runway, "lat"):
            ends.append({
                "ident": str(getattr(runway, "ident", "") or ""),
                "lat": finite_pair(getattr(runway, "lat", None)),
                "lon": finite_pair(getattr(runway, "lon", None)),
            })
        elif isinstance(runway, dict):
            ends.append({
                "ident": str(runway.get("ident") or ""),
                "lat": finite_pair(runway.get("lat")),
                "lon": finite_pair(runway.get("lon")),
            })
    ends = [e for e in ends if e["lat"] is not None and e["lon"] is not None]
    if not ends:
        return []

    opposite = {}
    rows = []
    if airports_db is not None:
        rows = (getattr(airports_db, "runways", {}) or {}).get(str(icao).upper(), []) or []
    for row in rows:
        le = str(row.get("le_ident") or "").strip().upper()
        he = str(row.get("he_ident") or "").strip().upper()
        if le and he:
            opposite[le], opposite[he] = he, le

    pairs = []
    used = set()
    for i, end in enumerate(ends):
        if i in used:
            continue
        ident = end["ident"].upper()
        j = None
        candidate = opposite.get(ident)
        if candidate:
            for k, other in enumerate(ends):
                if k != i and k not in used and other["ident"].upper() == candidate:
                    j = k
                    break
        if j is None:
            # fallback: cabeceira mais próxima, desde que o rumo seja recíproco
            best = None
            forward = None
            for k, other in enumerate(ends):
                if k == i or k in used:
                    continue
                distance = distance_m((end["lat"], end["lon"]), (other["lat"], other["lon"]))
                if distance is None or distance > 12000.0:
                    continue
                brg = bearing_deg((end["lat"], end["lon"]), (other["lat"], other["lon"]))
                back = bearing_deg((other["lat"], other["lon"]), (end["lat"], end["lon"]))
                if brg is None or back is None:
                    continue
                error = abs((back - brg + 180.0) % 360.0 - 180.0)
                if error > 25.0:
                    continue
                if best is None or distance < best:
                    best, j, forward = distance, k, brg
        if j is None:
            continue
        other = ends[j]
        used.update((i, j))
        forward = bearing_deg((end["lat"], end["lon"]), (other["lat"], other["lon"]))
        pairs.append({
            "ident": end["ident"],
            "reverse_ident": other["ident"],
            "lat": end["lat"],
            "lon": end["lon"],
            "reverse_lat": other["lat"],
            "reverse_lon": other["lon"],
            "heading_true": forward,
            "length_m": distance_m((end["lat"], end["lon"]), (other["lat"], other["lon"])),
        })
    return pairs


def finite_pair(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def runway_axis(point, runways):
    """Distância lateral de A ao eixo da pista mais próxima (dados apt.dat/AIRAC)."""
    point = _coords(point)
    candidates = []
    for rwy in runways or []:
        start = (rwy.get("lat"), rwy.get("lon"))
        end = (rwy.get("reverse_lat"), rwy.get("reverse_lon"))
        if _coords(start) is None or _coords(end) is None:
            continue
        proj = point_on_segment(point, start, end, point)
        if proj is None:
            continue
        candidates.append((proj["lateral_m"], rwy, proj))
    if not candidates:
        return {"available": False, "count": 0}
    lateral, rwy, proj = min(candidates, key=lambda item: item[0])
    v = vector(point, proj["point"], "eixo da pista {} / {}".format(
        rwy.get("ident") or "?", rwy.get("reverse_ident") or "?"))
    v.update({
        "available": True,
        "count": len(candidates),
        "runway": "{}/{}".format(rwy.get("ident") or "?", rwy.get("reverse_ident") or "?"),
        "lateral_m": lateral,
        "along_from_threshold_m": proj["along_m"],
        "track_deg": proj["track_deg"],
        "side_of_track": proj["side"],
        "threshold": {"lat": rwy.get("lat"), "lon": rwy.get("lon")},
        "reverse_threshold": {"lat": rwy.get("reverse_lat"), "lon": rwy.get("reverse_lon")},
        "expected_when_on_axis_m": 0,
        "note": "Com a aeronave no eixo da cabeceira, o desvio esperado é de poucos metros.",
    })
    return v


def _contains(point, polygon):
    px, py = _xy(point, point)
    pts = [_xy(p, point) for p in polygon]
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def osm_reference(point):
    """Referência OSM de SBGO para comparação; nunca usada como posição."""
    point = _coords(point)
    if point is None:
        return {"available": False}
    vertices = OSM_SBGO_APRON
    centroid = (
        sum(p[0] for p in vertices) / len(vertices),
        sum(p[1] for p in vertices) / len(vertices),
    )
    boundary = None
    for i in range(len(vertices)):
        proj = point_on_segment(point, vertices[i], vertices[(i + 1) % len(vertices)], point)
        if proj is None:
            continue
        if boundary is None or proj["lateral_m"] < boundary["lateral_m"]:
            boundary = proj
    return {
        "available": True,
        "source": "OpenStreetMap via Overpass (2026-11-19)",
        "note": "Geometria de diagnóstico; o app não usa OSM para posicionar a aeronave.",
        "apron_way": OSM_SBGO_APRON_WAY,
        "contains_telemetry": _contains(point, vertices),
        "centroid": vector(point, centroid, "centro do polígono OSM que contém A"),
        "boundary": vector(point, boundary["point"], "borda do polígono OSM") if boundary else None,
        "boundary_distance_m": boundary["lateral_m"] if boundary else None,
        "named_patio1_way": OSM_SBGO_PATIO1_WAY,
        "named_patio1": vector(point, OSM_SBGO_PATIO1_CENTER, 'polígono OSM nomeado "Pátio 1"'),
    }
