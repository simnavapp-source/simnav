"""Elevação ao longo de uma rota, com tiles Terrarium em cache local.

A decodificação e o download dos tiles acontecem em um pool de threads, fora do
loop principal da interface. Nada aqui altera a rota, a posição da aeronave ou
os limites oficiais de aerovia: o resultado é apenas uma estimativa.
"""

import math
import os
import threading
import zlib
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx

from ..flight.geo import destination_point, haversine_nm, initial_bearing_deg
from .base import (
    GLOBE_ATTRIBUTION,
    TILE_URL,
    GlobePolar,
    LocalTileBase,
    decode_terrarium_png,
)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/elevation"
M_PER_NM = 1852.0
M_PER_DEG_LAT = 111320.0
FT_PER_M = 3.28084
DEFAULT_ZOOM = 9
MAX_TILES_PER_LEG = 600
# Acima disso o Terrarium (Web Mercator) não cobre o polo com segurança.
TERRARIUM_MAX_LAT = 84.0

TERRAIN_ATTRIBUTION = (
    "Relevo: Mapzen/AWS Terrain Tiles — ArcticDEM/DigitalGlobe/NSF, Geoscience Australia 2017, "
    "offene Daten Österreichs, Open Government Licence – Canada, EU-DEM/Copernicus, ETOPO1 NOAA, "
    "INEGI 2016, NZ LINZ/Crown, Kartverket, Environment Agency 2015, "
    "3DEP/GMTED2010/SRTM courtesy USGS; fallback Open-Meteo Elevation (CC BY 4.0)"
)


def suggested_fl(max_elevation_ft, clearance_ft=1000.0, high_clearance_ft=2000.0,
                 high_threshold_ft=5000.0):
    """Nível sugerido: teto + folga, arredondado para cima em FL010."""
    if max_elevation_ft is None or not math.isfinite(float(max_elevation_ft)):
        return None
    clearance = float(high_clearance_ft if float(max_elevation_ft) > float(high_threshold_ft)
                      else clearance_ft)
    # FL é expresso em centenas de pés; "múltiplo de 10" = a cada 1.000 ft.
    return int(math.ceil((float(max_elevation_ft) + clearance) / 1000.0) * 10)


def latlon_to_tile(lat, lon, zoom):
    n = float(1 << zoom)
    x = (float(lon) + 180.0) / 360.0 * n
    lat_r = math.radians(float(lat))
    y = (1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n
    return int(math.floor(x)), int(math.floor(y))


def _tile_y_to_lat(y, zoom):
    """Latitude em uma coordenada Y fracionária de tile (borda norte = 0)."""
    n = float(1 << zoom)
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * float(y) / n))))


def tile_center_latlon(x, y, zoom):
    return (
        _tile_y_to_lat(float(y) + 0.5, zoom),
        (float(x) + 0.5) / (1 << zoom) * 360.0 - 180.0,
    )


def tile_bounds(lat, lon, zoom):
    """Intervalo [x0,x1,y0,y1] de tiles que cobrem a latitude/longitude."""
    x, y = latlon_to_tile(lat, lon, zoom)
    return x, x, y, y


class TerrariumCache:
    """Cache online (disco + LRU) e base local de tiles Terrarium.

    A ordem de consulta é: memória, base local (z9 exato ou z8 ampliado) e,
    quando a rede é permitida, cache online em disco e download. O modo
    ``local`` nunca acessa a rede; o modo ``online`` ignora a base local.
    """

    def __init__(self, cache_dir="cache/terrain", timeout_s=12.0, max_memory=128,
                 base_dir=None, base="auto", globe_dir=None):
        self.dir = Path(cache_dir)
        self.timeout_s = float(timeout_s)
        self.max_memory = int(max_memory)
        self._memory = OrderedDict()
        self._origins = {}
        self._lock = threading.RLock()
        self.stats = {
            "tiles_hit": 0,
            "tiles_fetched": 0,
            "tiles_failed": 0,
            "local_hits": 0,
        }
        self.base_mode = "auto"
        self.base_dir = None
        self.globe_dir = None
        self.local = None
        self.globe = None
        self.allow_network = True
        self.configure(base=base, base_dir=base_dir, globe_dir=globe_dir)

    def configure(self, base=None, base_dir=None, globe_dir=None, timeout_s=None):
        if base is not None:
            self.base_mode = base if base in ("auto", "local", "online") else "auto"
        if timeout_s is not None:
            self.timeout_s = float(timeout_s)
        if base_dir is not None:
            self.base_dir = Path(base_dir)
        if globe_dir is not None:
            self.globe_dir = Path(globe_dir)
        elif self.base_dir is not None:
            self.globe_dir = self.base_dir / "globe"
        self.allow_network = self.base_mode != "local"
        if self.base_mode == "online" or self.base_dir is None:
            self.local = None
        else:
            self.local = LocalTileBase(self.base_dir)
        if self.globe_dir is None:
            self.globe = None
        else:
            old = self.globe
            self.globe = GlobePolar(self.globe_dir)
            if old is not None:
                old.close()

    def _path(self, zoom, x, y):
        return self.dir / str(zoom) / str(x) / ("%d.png" % y)

    def _remember(self, key, elevations):
        with self._lock:
            self._memory[key] = elevations
            self._memory.move_to_end(key)
            while len(self._memory) > self.max_memory:
                self._memory.popitem(last=False)

    def origin(self, zoom, x, y):
        with self._lock:
            return self._origins.get((int(zoom), int(x), int(y)))

    def describe_base(self):
        return {
            "mode": self.base_mode,
            "allow_network": self.allow_network,
            "local": self.local.describe() if self.local else None,
            "globe": self.globe.describe() if self.globe else None,
        }

    def get(self, zoom, x, y, cancel=None):
        key = (int(zoom), int(x), int(y))
        with self._lock:
            cached = self._memory.get(key)
            if cached is not None:
                self._memory.move_to_end(key)
                self.stats["tiles_hit"] += 1
                return cached
        if cancel is not None and cancel():
            return None
        if self.local is not None:
            values = self.local.get(*key)
            if values is not None:
                with self._lock:
                    self.stats["local_hits"] += 1
                    self._origins[key] = "local"
                self._remember(key, values)
                return values
        if not self.allow_network:
            return None
        path = self._path(*key)
        try:
            if path.is_file():
                width, height, values = decode_terrarium_png(path.read_bytes())
                if width == height == 256:
                    with self._lock:
                        self.stats["tiles_hit"] += 1
                        self._origins[key] = "online"
                    self._remember(key, values)
                    return values
        except (OSError, ValueError, zlib.error):
            pass
        if cancel is not None and cancel():
            return None
        try:
            response = httpx.get(
                TILE_URL.format(z=key[0], x=key[1], y=key[2]),
                timeout=self.timeout_s,
                headers={"User-Agent": "SimNav/1.0 (terrain estimate)"},
                follow_redirects=True,
            )
            response.raise_for_status()
            width, height, values = decode_terrarium_png(response.content)
            if width != 256 or height != 256:
                raise ValueError("tile com dimensão inesperada")
        except (httpx.HTTPError, ValueError, zlib.error):
            with self._lock:
                self.stats["tiles_failed"] += 1
            return None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(response.content)
            os.replace(tmp, path)
        except OSError:
            pass
        with self._lock:
            self.stats["tiles_fetched"] += 1
            self._origins[key] = "online"
        self._remember(key, values)
        return values


class _CancelEvent(threading.Event):
    """Evento que também pode ser chamado como ``cancel()`` pelo pipeline."""

    def __call__(self):
        return self.is_set()


class TerrainJobRegistry:
    """Eventos de cancelamento dos cálculos em andamento, por id de requisição."""

    def __init__(self):
        self._jobs = {}
        self._lock = threading.RLock()

    def start(self, job_id):
        event = _CancelEvent()
        with self._lock:
            self._jobs[str(job_id)] = event
        return event

    def cancel(self, job_id):
        with self._lock:
            event = self._jobs.get(str(job_id))
        if event is not None:
            event.set()
            return True
        return False

    def finish(self, job_id, event):
        with self._lock:
            if self._jobs.get(str(job_id)) is event:
                self._jobs.pop(str(job_id), None)


terrain_jobs = TerrainJobRegistry()


def _open_meteo(coords, timeout_s=12.0, cancel=None):
    """Fallback para pontos cujo tile não pôde ser lido (lote máximo de 100)."""
    elevations = []
    for start in range(0, len(coords), 100):
        if cancel is not None and cancel():
            return None
        batch = coords[start:start + 100]
        try:
            response = httpx.get(
                OPEN_METEO_URL,
                params={
                    "latitude": ",".join("%.6f" % p[0] for p in batch),
                    "longitude": ",".join("%.6f" % p[1] for p in batch),
                },
                timeout=timeout_s,
                headers={"User-Agent": "SimNav/1.0 (terrain estimate)"},
            )
            response.raise_for_status()
            values = response.json().get("elevation")
            if not isinstance(values, list) or len(values) != len(batch):
                return None
            elevations.extend(float(v) for v in values if v is not None)
            if len(elevations) < start + len(batch):
                return None
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return None
    return elevations


def _sample_points(a, b, corridor_nm, sample_nm, lateral_nm=None):
    """Pontos esparsos para Open-Meteo (ou varrimento polar do GLOBE)."""
    distance = haversine_nm(a[0], a[1], b[0], b[1])
    steps = max(1, int(math.ceil(distance / max(0.5, float(sample_nm)))))
    track = initial_bearing_deg(a[0], a[1], b[0], b[1])
    lateral = (float(lateral_nm) if lateral_nm
               else max(1.0, min(2.0, corridor_nm / 5.0)))
    offsets = [0.0]
    count = max(2, int(round(2.0 * corridor_nm / max(0.25, lateral))))
    for i in range(count + 1):
        offsets.append(-corridor_nm + 2.0 * corridor_nm * i / count)
    points = []
    for step in range(steps + 1):
        t = step / steps
        lat = a[0] + (b[0] - a[0]) * t
        lon = a[1] + (b[1] - a[1]) * t
        for offset in offsets:
            points.append(destination_point(lat, lon, track + 90.0, offset) if offset else (lat, lon))
    return points


def _tile_range(a, b, corridor_nm, zoom, lat_pad, lon_pad):
    min_lat = min(a[0], b[0]) - lat_pad
    max_lat = max(a[0], b[0]) + lat_pad
    min_lon = min(a[1], b[1]) - lon_pad
    max_lon = max(a[1], b[1]) + lon_pad
    x0, y1 = latlon_to_tile(min_lat, min_lon, zoom)
    x1, y0 = latlon_to_tile(max_lat, max_lon, zoom)
    n = 1 << zoom
    return (max(0, x0), min(n - 1, x1), max(0, y0), min(n - 1, y1))


def _scan_leg(a, b, corridor_nm, zoom, cache, cancel):
    lat_pad = corridor_nm / 59.0
    mean_lat = (a[0] + b[0]) / 2.0
    cos_lat = max(0.05, math.cos(math.radians(mean_lat)))
    lon_pad = min(60.0, corridor_nm / (59.0 * cos_lat))
    x0, x1, y0, y1 = _tile_range(a, b, corridor_nm, zoom, lat_pad, lon_pad)
    count = (x1 - x0 + 1) * (y1 - y0 + 1)
    if count > MAX_TILES_PER_LEG:
        return None, None, True, set()

    ax = a[1] * M_PER_DEG_LAT * cos_lat
    ay = a[0] * M_PER_DEG_LAT
    bx = b[1] * M_PER_DEG_LAT * cos_lat
    by = b[0] * M_PER_DEG_LAT
    vx, vy = bx - ax, by - ay
    length2 = vx * vx + vy * vy
    if length2 <= 0:
        return None, None, False, set()
    corridor_m = corridor_nm * M_PER_NM

    keys = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    tiles = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {}
        for x, y in keys:
            if cancel is not None and cancel():
                for future in futures:
                    future.cancel()
                return None, None, True, set()
            futures[pool.submit(cache.get, zoom, x, y, cancel)] = (x, y)
        for future in as_completed(futures):
            if cancel is not None and cancel():
                for pending in futures:
                    pending.cancel()
                return None, None, True, set()
            tiles[futures[future]] = future.result()

    best = None
    peak = None
    missing = False
    origins = set()
    for (x, y), values in tiles.items():
        if values is None:
            missing = True
            continue
        origin = cache.origin(zoom, x, y) if hasattr(cache, "origin") else None
        if origin:
            origins.add(origin)
        # Pré-computa a latitude de cada linha e a longitude de cada coluna.
        row_lat = [_tile_y_to_lat(y + (py + 0.5) / 256.0, zoom) for py in range(256)]
        _, lon0 = tile_center_latlon(x, y, zoom)
        step_lon = 360.0 / (256.0 * (1 << zoom))
        col_lon = [lon0 + (px - 127.5) * step_lon for px in range(256)]
        for py in range(256):
            wy = row_lat[py] * M_PER_DEG_LAT
            row_offset = py * 256
            for px in range(256):
                wx = col_lon[px] * M_PER_DEG_LAT * cos_lat
                dx = wx - ax
                dy = wy - ay
                t = (dx * vx + dy * vy) / length2
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                cx = ax + t * vx
                cy = ay + t * vy
                if (wx - cx) ** 2 + (wy - cy) ** 2 > corridor_m * corridor_m:
                    continue
                value = values[row_offset + px]
                if value is not None and (best is None or value > best):
                    best = value
                    peak = (row_lat[py], col_lon[px])
    return best, peak, missing, origins


def _source_label(sources):
    parts = []
    if "local" in sources:
        parts.append("local")
    if "online" in sources:
        parts.append("terrarium")
    if "globe" in sources:
        parts.append("globe")
    if "open-meteo" in sources:
        parts.append("open-meteo")
    return "+".join(parts)


def _scan_polar_leg(a, b, corridor_nm, globe, cancel, sample_nm=0.5):
    """Varre a faixa lateral usando o GLOBE, para latitudes polares."""
    points = _sample_points(a, b, corridor_nm, sample_nm, lateral_nm=0.5)
    best = None
    peak = None
    missing = False
    for lat, lon in points:
        if cancel is not None and cancel():
            return None, None, True
        value = globe.sample(lat, lon)
        if value is None:
            missing = True
            continue
        if best is None or value > best:
            best = value
            peak = (lat, lon)
    return best, peak, missing


def analyze_route(points, corridor_nm=10.0, clearance_ft=1000.0,
                  high_clearance_ft=2000.0, high_threshold_ft=5000.0,
                  zoom=DEFAULT_ZOOM, sample_nm=1.0, cache=None, cancel=None,
                  airway_limits=None):
    """Analisa cada trecho e a rota inteira.

    ``points`` é uma lista de ``{"lat","lon","ident"?,"via"?}``. Opcionalmente
    ``airway_limits[i]`` traz o limite inferior da aerovia do trecho i; ele é
    apenas exibido, nunca misturado ao cálculo de terreno.
    """
    clean = []
    for point in points or []:
        try:
            lat, lon = float(point["lat"]), float(point["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(lat) and math.isfinite(lon) and abs(lat) <= 90 and abs(lon) <= 180:
            clean.append({"lat": lat, "lon": lon, "ident": str(point.get("ident") or "")})
    if len(clean) < 2:
        return {"available": False, "reason": "A rota precisa de pelo menos dois pontos com coordenadas."}

    corridor_nm = min(20.0, max(0.5, float(corridor_nm)))
    zoom = int(min(11, max(6, zoom or DEFAULT_ZOOM)))
    cache = cache or TerrariumCache()
    limits = airway_limits or [None] * (len(clean) - 1)
    allow_network = bool(getattr(cache, "allow_network", True))
    timeout_s = float(getattr(cache, "timeout_s", 12.0))
    globe = getattr(cache, "globe", None)
    legs = []
    overall_m = None
    overall_peak = None
    overall_leg = 0
    used_open_meteo = False
    had_missing = False
    origins = set()

    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        if cancel is not None and cancel():
            return {"available": False, "reason": "cancelado"}
        polar = max(abs(a["lat"]), abs(b["lat"])) > TERRARIUM_MAX_LAT
        missing = False
        leg_sources = set()
        if polar:
            best_m = peak = None
            missing = True
            if globe is not None and globe.available:
                best_m, peak, missing = _scan_polar_leg(
                    (a["lat"], a["lon"]), (b["lat"], b["lon"]), corridor_nm, globe, cancel
                )
                if best_m is not None:
                    leg_sources.add("globe")
        else:
            best_m, peak, missing, leg_origins = _scan_leg(
                (a["lat"], a["lon"]), (b["lat"], b["lon"]), corridor_nm, zoom, cache, cancel
            )
            leg_sources.update(leg_origins)
        had_missing = had_missing or bool(missing)
        if missing and allow_network:
            fallback_points = _sample_points((a["lat"], a["lon"]), (b["lat"], b["lon"]),
                                             corridor_nm, sample_nm)
            values = _open_meteo(fallback_points, timeout_s, cancel)
            if values:
                used_open_meteo = True
                leg_sources.add("open-meteo")
                idx = max(range(len(values)), key=lambda k: values[k])
                if best_m is None or values[idx] > best_m:
                    best_m, peak = values[idx], fallback_points[min(idx, len(fallback_points) - 1)]
        best_ft = None if best_m is None else best_m * FT_PER_M
        if best_ft is not None and (overall_m is None or best_ft > overall_m):
            overall_m, overall_peak, overall_leg = best_ft, peak, i
        if not leg_sources and best_m is not None:
            leg_sources.add("local" if getattr(cache, "base_mode", None) == "local" else "online")
        origins.update(leg_sources)
        legs.append({
            "index": i,
            "from": a["ident"],
            "to": b["ident"],
            "from_lat": a["lat"],
            "from_lon": a["lon"],
            "to_lat": b["lat"],
            "to_lon": b["lon"],
            "distance_nm": round(haversine_nm(a["lat"], a["lon"], b["lat"], b["lon"]), 2),
            "max_elev_ft": None if best_ft is None else round(best_ft),
            "peak_lat": peak[0] if peak else None,
            "peak_lon": peak[1] if peak else None,
            "suggested_fl": suggested_fl(best_ft, clearance_ft, high_clearance_ft, high_threshold_ft),
            "airway_min_fl": limits[i] if i < len(limits) else None,
            "source": _source_label(leg_sources),
        })

    if not origins:
        local_base = getattr(cache, "local", None)
        if getattr(cache, "base_mode", None) == "local" or (local_base and local_base.has_data):
            origins.add("local")
        else:
            origins.add("online")
    if used_open_meteo:
        origins.add("open-meteo")
    source = _source_label(origins)
    partial = bool(had_missing and not used_open_meteo)
    degraded = used_open_meteo or "globe" in origins or partial
    attribution = TERRAIN_ATTRIBUTION
    if "globe" in origins:
        attribution = attribution + " | " + GLOBE_ATTRIBUTION
    base_info = cache.describe_base() if hasattr(cache, "describe_base") else None

    if overall_m is None:
        if getattr(cache, "base_mode", None) == "local":
            reason = "Relevo indisponível: a base local não cobre esta rota (modo offline)."
        else:
            reason = "Relevo indisponível: sem tiles locais ou online para esta rota."
        return {
            "available": False,
            "reason": reason,
            "legs": legs,
            "source": source,
            "degraded": True,
            "partial": partial,
            "base": base_info,
        }
    return {
        "available": True,
        "source": source,
        "degraded": degraded,
        "partial": partial,
        "zoom": zoom,
        "corridor_nm": corridor_nm,
        "clearance_ft": float(clearance_ft),
        "high_clearance_ft": float(high_clearance_ft),
        "high_threshold_ft": float(high_threshold_ft),
        "peak_elev_ft": round(overall_m),
        "peak_lat": overall_peak[0] if overall_peak else None,
        "peak_lon": overall_peak[1] if overall_peak else None,
        "peak_leg": overall_leg,
        "peak_leg_label": "%s–%s" % (
            legs[overall_leg]["from"] or "origem", legs[overall_leg]["to"] or "destino"
        ),
        "suggested_fl": suggested_fl(overall_m, clearance_ft, high_clearance_ft, high_threshold_ft),
        "legs": legs,
        "attribution": attribution,
        "base": base_info,
    }
