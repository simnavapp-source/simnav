"""Spatial queries for the moving map (bbox + zoom gated layers).

The X-Plane AIRAC files are worldwide, but a linear scan of ~400k features on
every pan is too slow.  A 5-degree grid is built once (and cached on disk) so a
viewport query only visits the cells it intersects.  Query results are also
cached in memory, keyed by bbox/zoom/layers and by the identity of the source
lists, which makes a reload invisible to the index.
"""

import hashlib
import math
import os
import pickle
from collections import OrderedDict, deque
from pathlib import Path

GATES = {
    "airports": {"min_zoom": 0, "max_items": 600},
    "navaids": {"min_zoom": 5, "max_items": 600},
    "fixes": {"min_zoom": 9, "max_items": 1000},
    "airways": {"min_zoom": 6, "max_items": 800},
}
# Limites crescem com o zoom: em zoom médio a Europa precisa de mais pontos do
# que o piso, e em zoom alto (área pequena) os menores podem aparecer.
_ZOOM_STEP = {"airports": 150, "navaids": 150, "fixes": 200, "airways": 100}
_ZOOM_FLOOR = {"airports": 7, "navaids": 8, "fixes": 10, "airways": 8}
_ZOOM_CEIL = {"airports": 1500, "navaids": 1600, "fixes": 2200, "airways": 1400}

AIRPORT_TYPE_IMPORTANCE = {
    "large_airport": 100,
    "medium_airport": 80,
    "small_airport": 60,
    "seaplane_base": 45,
    "heliport": 25,
    "closed": 0,
}
APT_TYPE_IMPORTANCE = {"airport": 50, "seaplane": 45, "heliport": 25}
NAV_TYPE_IMPORTANCE = {
    "VOR": 100, "VORDME": 96, "VORTAC": 96, "NDB": 70, "DME": 50,
    "ILS": 40, "LOC": 35, "GS": 20, "OM": 10, "MM": 10, "IM": 10,
}

KNOWN_LAYERS = tuple(GATES)
GRID_CELL = 5.0
# Mude ao alterar o esquema das feições (ex.: campo de importância).
# v6: aeroportos passaram a expor rwy_ft/surface para a adequação ETOPS.
GRID_VERSION = 6
# Gerações persistentes do navgrid mantidas (cada arquivo fica em ~40 MB).
NAVGRID_KEEP = 3
_QUERY_CACHE = OrderedDict()
_QUERY_CACHE_LIMIT = 64
_GRID_CACHE = {}


def _normalize_lon(lon):
    while lon > 180.0:
        lon -= 360.0
    while lon < -180.0:
        lon += 360.0
    return lon


def _normalize_bbox(bbox):
    """Guardar a viewport na forma que o índice entende.

    Uma tela que cruza a linha internacional de data pode chegar como
    ``min_lon > max_lon`` (168,-157) ou com longitudes fora de ±180
    (168,204 / -192,-157). Normalizamos para a primeira forma; assim
    ``_in_bbox`` e ``_bbox_cells`` consultam os dois lados do antimeridiano.
    """
    min_lon, min_lat, max_lon, max_lat = (float(v) for v in bbox)
    if max_lon - min_lon >= 360.0:
        return (-180.0, min_lat, 180.0, max_lat)
    while min_lon < -180.0:
        min_lon += 360.0
        max_lon += 360.0
    while min_lon >= 180.0:
        min_lon -= 360.0
        max_lon -= 360.0
    if max_lon > 180.0:
        max_lon -= 360.0
    return (min_lon, min_lat, max_lon, max_lat)


def _center(bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon:  # travessia da linha de data
        east = max_lon + 360.0
        return (min_lat + max_lat) / 2.0, _normalize_lon(min_lon + (east - min_lon) / 2.0)
    return (min_lat + max_lat) / 2.0, (min_lon + max_lon) / 2.0


def _dist2(lat, lon, center_lat, center_lon):
    mean_lat = (lat + center_lat) / 2.0
    dx = (lon - center_lon) * 0.0174533 * _cos(mean_lat)
    dy = (lat - center_lat) * 0.0174533
    return dx * dx + dy * dy


def _cos(deg):
    return math.cos(math.radians(deg))


def _in_bbox(lat, lon, bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    if not (min_lat <= lat <= max_lat):
        return False
    if min_lon <= max_lon:
        return min_lon <= lon <= max_lon
    # bbox cruzando o antimeridiano: [min_lon, 180] ∪ [-180, max_lon]
    return lon >= min_lon or lon <= max_lon


def _max_items(name, zoom):
    """Limite por camada, com folga progressiva conforme o zoom aumenta."""
    return min(
        _ZOOM_CEIL[name],
        GATES[name]["max_items"] + max(0, int(zoom) - _ZOOM_FLOOR[name]) * _ZOOM_STEP[name],
    )


def _cap_cell_size(bbox, max_items):
    """Grade global ancorada no mundo: 360° / 2^n.

    O tamanho vem da extensão do bbox (quantizado em potência de 2), de modo
    que o número de células fique na faixa do limite de itens — todos os cantos
    da viewport recebem marcadores.  A quantização mantém a célula estável
    quando o mapa é deslocado alguns km, evitando que os marcadores pisquem.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon:
        max_lon += 360.0
    lon_span = max(max_lon - min_lon, 1e-6)
    lat_span = max(max_lat - min_lat, 1e-6)
    aspect = max(0.25, min(lon_span / lat_span, 4.0))
    target_cols = max(1.0, math.sqrt(max_items * aspect))
    desired = lon_span / target_cols
    exponent = int(round(math.log2(360.0 / max(desired, 1e-6)))) if desired > 0 else 8
    exponent = max(2, min(16, exponent))
    return 360.0 / (2 ** exponent)


def _cap_cell(lat, lon, cell_size):
    return int(math.floor(lat / cell_size)), int(math.floor(lon / cell_size))


def _priority_key(item, zoom=0):
    """Ordena por importância; em zoom alto a importância pesa menos."""
    imp = _val(item, "importance")
    if imp is None:
        ntype = str(_val(item, "type") or "").upper()
        imp = NAV_TYPE_IMPORTANCE.get(ntype, 0)
    weight = 1.0 if zoom < 8 else max(0.15, 1.0 - (zoom - 8) * 0.12)
    return (-float(imp) * weight, str(_val(item, "id") or ""))


def _distributed_cap(items, max_items, bbox, point_key, zoom):
    """Cobre a viewport inteira em vez de concentrar os pontos no centro.

    O cap antigo ordenava por distância ao centro e devolvia os N mais
    próximos.  Num bbox continental (Europa, z5) havia milhares de aeroportos
    no AirAC, então os 400 devolvidos ficavam todos em torno do centro (sul da
    Alemanha/Suíça) e o resto do mapa aparecia vazio.  A grade agora é ancorada
    no mundo e os itens são retirados em rodízio entre as células; dentro de
    cada célula os mais importantes saem primeiro.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon:  # bbox cruzando o antimeridiano
        max_lon += 360.0
    lon_span = max_lon - min_lon
    lat_span = max_lat - min_lat
    if not (lon_span > 0 and lat_span > 0):
        return items[:max_items]
    cell_size = _cap_cell_size(bbox, max_items)
    buckets = {}
    for item in items:
        lat, lon = point_key(item)
        if lon < min_lon:
            lon += 360.0
        buckets.setdefault(_cap_cell(lat, lon, cell_size), []).append(item)
    queues = {}
    for cell_id, bucket in buckets.items():
        bucket.sort(key=lambda it: _priority_key(it, zoom))
        queues[cell_id] = deque(bucket)
    # Ordem determinística e independente da posição do bbox.
    order = sorted(queues)
    out = []
    while len(out) < max_items:
        added = False
        for cell_id in order:
            queue = queues[cell_id]
            if not queue:
                continue
            out.append(queue.popleft())
            added = True
            if len(out) >= max_items:
                break
        if not added:
            break
    return out


def _cap(items, max_items, center_lat, center_lon, dist_key, bbox=None, zoom=0):
    if len(items) <= max_items:
        return items, False
    if bbox is not None:
        return _distributed_cap(items, max_items, bbox, dist_key, zoom), True
    items = sorted(items, key=lambda it: _dist2(dist_key(it)[0], dist_key(it)[1], center_lat, center_lon))
    return items[:max_items], True


def _airport_importance(airport, airports_db):
    """Importância OurAirports (large > medium > small > heliport/closed)."""
    icao = str(getattr(airport, "icao", "") or "").upper()
    entry = None
    if airports_db is not None:
        entry = (getattr(airports_db, "by_ident", {}) or {}).get(icao)
    oa_type = str((entry or {}).get("type") or "").lower()
    base = AIRPORT_TYPE_IMPORTANCE.get(oa_type)
    if base is None:
        base = APT_TYPE_IMPORTANCE.get(
            str(getattr(airport, "type", "") or "").lower(), 30
        )
    real = 1 if len(icao) == 4 and not icao.startswith("X") else 0
    rwys = min(len(getattr(airport, "runways", None) or ()), 4)
    scheduled = 1 if (entry or {}).get("scheduled_service") == "yes" else 0
    return base + real * 12 + rwys + scheduled * 2


def _airport_runway_summary(airport, airports_db=None):
    """Maior pista ativa (ft) e superfície, quando o OurAirports tem o dado.

    O apt.dat/X-Plane usado pelo navdata só traz as cabeceiras; comprimento e
    superfície vêm do índice OurAirports. Quando não há registro, devolve 0/""
    para o frontend tratar como "não verificado" em vez de inventar valores.
    """
    if airports_db is None:
        return 0.0, ""
    icao = str(getattr(airport, "icao", "") or "").upper()
    rows = (getattr(airports_db, "runways", {}) or {}).get(icao) or []
    best_ft = 0.0
    best_surface = ""
    for row in rows:
        try:
            length_ft = float((row or {}).get("length_ft") or 0)
        except (TypeError, ValueError, AttributeError):
            continue
        if length_ft > best_ft:
            best_ft = length_ft
            best_surface = str((row or {}).get("surface") or "")
    return best_ft, best_surface


def _airport_feature(airport, airports_db=None):
    rwy_ft, surface = _airport_runway_summary(airport, airports_db)
    return {
        "id": airport.icao,
        "name": airport.name,
        "lat": airport.lat,
        "lon": airport.lon,
        "elev": airport.elevation_ft,
        "rwys": len(airport.runways),
        "rwy_ft": rwy_ft,
        "surface": surface,
        "type": getattr(airport, "type", "") or "",
        "importance": _airport_importance(airport, airports_db),
    }


def _navaid_feature(navaid):
    ntype = str(navaid.type or "").upper()
    return {
        "id": navaid.ident,
        "type": ntype,
        "name": navaid.name,
        "freq": navaid.frequency_display,
        "lat": navaid.lat,
        "lon": navaid.lon,
        "importance": NAV_TYPE_IMPORTANCE.get(ntype, 0),
    }


def _fix_feature(fix, high_idents=()):
    return {
        "id": fix.ident,
        "name": fix.name,
        "lat": fix.lat,
        "lon": fix.lon,
        "importance": 25 if str(fix.ident or "").upper() in high_idents else 0,
    }


def _val(obj, key):
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key)


def _cell_of(lat, lon):
    return int(math.floor(lat / GRID_CELL)), int(math.floor(lon / GRID_CELL))


def _point_cells(feature):
    lat = _val(feature, "lat")
    lon = _val(feature, "lon")
    if lat is None or lon is None:
        return ()
    return (_cell_of(lat, lon),)


def _segment_cells(segment):
    lat1 = _val(segment, "lat1")
    lon1 = _val(segment, "lon1")
    lat2 = _val(segment, "lat2")
    lon2 = _val(segment, "lon2")
    if None in (lat1, lon1, lat2, lon2):
        return ()
    return _range_cells(min(lat1, lat2), min(lon1, lon2), max(lat1, lat2), max(lon1, lon2))


def _range_cells(min_lat, min_lon, max_lat, max_lon):
    lat0, lon0 = _cell_of(min_lat, min_lon)
    lat1, lon1 = _cell_of(max_lat, max_lon)
    for lat in range(lat0, lat1 + 1):
        for lon in range(lon0, lon1 + 1):
            yield lat, lon


def _bbox_cells(bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon:
        for cell in _range_cells(min_lat, min_lon, max_lat, 180.0):
            yield cell
        for cell in _range_cells(min_lat, -180.0, max_lat, max_lon):
            yield cell
    else:
        for cell in _range_cells(min_lat, min_lon, max_lat, max_lon):
            yield cell


def _source_signature(navdb, airports_db=None):
    """Identity of the source lists/content, so fixture swaps invalidate the index."""
    return (
        getattr(navdb, "cycle", ""),
        len(getattr(navdb, "airports", [])),
        len(getattr(navdb, "navaids", [])),
        len(getattr(navdb, "fixes", [])),
        len(getattr(navdb, "airway_segments", [])),
        id(getattr(navdb, "airports", None)),
        id(getattr(navdb, "navaids", None)),
        id(getattr(navdb, "fixes", None)),
        id(getattr(navdb, "airway_segments", None)),
        id(airports_db) if airports_db is not None else None,
        getattr(airports_db, "loaded_at", None),
    )


def _cache_key(navdb, bbox, zoom, layers, airports_db=None):
    return (
        _source_signature(navdb, airports_db),
        tuple(float(v) for v in bbox),
        float(zoom),
        tuple(sorted(layers)),
    )


def _high_airway_fixes(navdb):
    out = set()
    for seg in getattr(navdb, "airway_segments", ()) or ():
        if getattr(seg, "high", False):
            out.add(str(getattr(seg, "fix1", "") or "").upper())
            out.add(str(getattr(seg, "fix2", "") or "").upper())
    return out


def build_geo_index(navdb, persist=True, airports_db=None):
    """Build the 5-degree grid once and optionally save it next to other caches."""
    grids = {name: {} for name in KNOWN_LAYERS}
    high_fixes = _high_airway_fixes(navdb)
    builders = (
        ("airports", navdb.airports,
         lambda a: _airport_feature(a, airports_db), _point_cells),
        ("navaids", navdb.navaids, _navaid_feature, _point_cells),
        ("fixes", navdb.fixes, lambda f: _fix_feature(f, high_fixes), _point_cells),
        ("airways", navdb.airway_segments, lambda s: s.to_dict(), _segment_cells),
    )
    for name, items, build_feature, cells_for in builders:
        grid = grids[name]
        for item in items:
            feature = build_feature(item)
            if name == "airways":
                # Fixtures (e to_dict parciais) podem omitir as coordenadas;
                # o índice precisa delas para saber quais células visitar.
                for key in ("lat1", "lon1", "lat2", "lon2"):
                    if feature.get(key) is None:
                        feature[key] = _val(item, key)
            for cell in cells_for(feature):
                grid.setdefault(cell, []).append(feature)
    payload = {"cell": GRID_CELL, "version": GRID_VERSION, "grids": grids}
    signature = _source_signature(navdb, airports_db)
    _GRID_CACHE[signature] = payload
    navdb._geo_grid = payload
    if persist:
        _persist_grid(navdb, payload, airports_db)
    return payload


def _airport_cache_signature(airports_db):
    """Assinatura estável do ourairports, sem o timestamp de carregamento.

    `loaded_at` muda a cada start; usá-lo na chave do arquivo fazia o cache
    persistente nunca ser reaproveitado e acumular uma geração órfã por boot.
    """
    if airports_db is None:
        return ""
    parts = []
    cache_dir = getattr(airports_db, "cache_dir", None)
    if cache_dir:
        for name in ("airports.csv", "runways.csv", "airport-frequencies.csv"):
            try:
                stat = (Path(cache_dir) / name).stat()
            except OSError:
                continue
            parts.append(f"{name}:{int(stat.st_mtime)}:{stat.st_size}")
    if not parts:
        # Sem os CSVs (ex.: fixtures), cai para a contagem — ainda estável.
        parts.append(f"airports:{len(getattr(airports_db, 'airports', ()) or ())}")
    return "|ourairports:" + ",".join(parts)


def _prune_grid_files(cache_dir, keep=NAVGRID_KEEP):
    """Mantém só as `keep` gerações mais recentes do navgrid."""
    try:
        files = sorted(
            Path(cache_dir).glob("navgrid_*.pkl"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return
    for old in files[keep:]:
        try:
            old.unlink()
        except OSError:
            pass


def _grid_file(navdb, airports_db=None):
    cache_dir = getattr(navdb, "cache_dir", None)
    if not cache_dir:
        return None
    airport_sig = _airport_cache_signature(airports_db)
    signature = "|".join(
        [getattr(navdb, "cycle", ""), f"v{GRID_VERSION}", airport_sig] +
        [f"{path}|{os.path.getmtime(path)}|{os.path.getsize(path)}"
         for path in getattr(navdb, "sources", []) if os.path.exists(path)]
    )
    digest = hashlib.md5(signature.encode("utf-8", "replace")).hexdigest()[:16]
    return Path(cache_dir) / f"navgrid_{digest}.pkl"


def _persist_grid(navdb, payload, airports_db=None):
    path = _grid_file(navdb, airports_db)
    if not path:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as handle:
            pickle.dump(payload, handle, protocol=pickle.HIGHEST_PROTOCOL)
        _prune_grid_files(path.parent)
    except (OSError, pickle.PickleError, TypeError):
        pass


def geo_index(navdb, airports_db=None):
    signature = _source_signature(navdb, airports_db)
    payload = _GRID_CACHE.get(signature)
    if payload is not None:
        return payload
    path = _grid_file(navdb, airports_db)
    if path and path.exists():
        try:
            with open(path, "rb") as handle:
                payload = pickle.load(handle)
            if (payload.get("cell") == GRID_CELL and
                    payload.get("version") == GRID_VERSION and
                    set(payload.get("grids", {})) == set(KNOWN_LAYERS)):
                _GRID_CACHE[signature] = payload
                navdb._geo_grid = payload
                return payload
        except (OSError, pickle.PickleError, EOFError, AttributeError):
            pass
    return build_geo_index(navdb, airports_db=airports_db)


def _candidates(navdb, name, bbox, airports_db=None):
    grid = geo_index(navdb, airports_db)["grids"][name]
    seen = set()
    out = []
    for cell in _bbox_cells(bbox):
        for feature in grid.get(cell, ()):
            key = id(feature)
            if key in seen:
                continue
            seen.add(key)
            out.append(feature)
    return out


def query_geo(navdb, bbox, zoom, layers, airports_db=None):
    """Return capped features per layer inside bbox, gated by zoom.

    Layers requested below their gate zoom come back ``gated: true`` with an
    empty feature list so the UI can explain why the layer is not showing.
    Only the cells intersecting the viewport are visited; repeated pans inside
    the same bbox are served from a small LRU cache.
    """
    bbox = _normalize_bbox(bbox)
    zoom = float(zoom)
    center_lat, center_lon = _center(bbox)
    key = _cache_key(navdb, bbox, zoom, layers, airports_db)
    cached = _QUERY_CACHE.get(key)
    if cached is not None:
        _QUERY_CACHE.move_to_end(key)
        return cached

    out = {}
    for name in KNOWN_LAYERS:
        gate = GATES[name]
        if name not in layers:
            continue
        if zoom < gate["min_zoom"]:
            out[name] = {"count": 0, "truncated": False, "gated": True, "features": []}
            continue
        max_items = _max_items(name, zoom)
        candidates = _candidates(navdb, name, bbox, airports_db)
        if name == "airways":
            matches = [s for s in candidates if _segment_intersects(s, bbox)]
            dist = lambda s: ((s["lat1"] + s["lat2"]) / 2.0, (s["lon1"] + s["lon2"]) / 2.0)
            features = [s for s in _cap(
                matches, max_items, center_lat, center_lon, dist, bbox, zoom)[0]]
            truncated = len(matches) > max_items
        else:
            matches = [f for f in candidates if _in_bbox(f["lat"], f["lon"], bbox)]
            capped, truncated = _cap(
                matches, max_items, center_lat, center_lon,
                lambda f: (f["lat"], f["lon"]), bbox, zoom
            )
            features = capped

        out[name] = {
            "count": len(features),
            "truncated": truncated,
            "gated": False,
            "features": features,
        }

    result = {"bbox": list(bbox), "zoom": zoom, "layers": out}
    _QUERY_CACHE[key] = result
    if len(_QUERY_CACHE) > _QUERY_CACHE_LIMIT:
        _QUERY_CACHE.popitem(last=False)
    return result


def _clip_segment(lon1, lat1, lon2, lat2, bbox):
    """Liang-Barsky: true when the segment itself crosses the viewport rect."""
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon:
        # bbox cruzando o antimeridiano: desloca o trecho para o espaço
        # contínuo [min_lon, max_lon + 360].
        east = max_lon + 360.0

        def to_space(value):
            while value < min_lon:
                value += 360.0
            while value > east:
                value -= 360.0
            return value

        return _clip_segment(to_space(lon1), lat1, to_space(lon2), lat2,
                             (min_lon, min_lat, east, max_lat))
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    p = (-dlon, dlon, -dlat, dlat)
    q = (lon1 - min_lon, max_lon - lon1, lat1 - min_lat, max_lat - lat1)
    t0, t1 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return False
            continue
        r = qi / pi
        if pi < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return True


def _segment_intersects(seg, bbox):
    lat1 = float(_val(seg, "lat1"))
    lon1 = float(_val(seg, "lon1"))
    lat2 = float(_val(seg, "lat2"))
    lon2 = float(_val(seg, "lon2"))
    if not all(math.isfinite(v) for v in (lat1, lon1, lat2, lon2)):
        return False
    # Um retângulo de coordenadas não basta: em z18 ele faria centenas de
    # segmentos longos "passarem" pela tela. Testa a linha em si.
    if not _clip_segment(lon1, lat1, lon2, lat2, bbox):
        # Antimeridiano: a mesma linha pode ser representada com lon ± 360.
        shifted = lon2 + 360 if lon2 - lon1 < -180 else lon2 - 360 if lon2 - lon1 > 180 else None
        if shifted is None or not _clip_segment(lon1, lat1, shifted, lat2, bbox):
            return False
    return True
