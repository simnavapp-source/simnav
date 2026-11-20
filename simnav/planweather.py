"""Free, keyless weather feeds for the flight-plan map (stage 7).

Every upstream is public and needs no API key:

* RainViewer - global radar tile frame index;
* aviationweather.gov - SIGMET (domestic + international) and AIRMET;
* FAA ArcGIS FeatureServer - national-defense TFR polygons;
* Open-Meteo - gridded 10 m wind for the current map bounds.

Responses are cached in memory. An upstream failure never raises to the caller:
it returns ``{"available": False, "error": ...}`` so the map can degrade
gracefully, keeping any previously rendered features.
"""

import asyncio
import math
import time
from typing import Any, Dict, List, Optional

import httpx

RAINVIEWER_META = "https://api.rainviewer.com/public/weather-maps.json"
AVIATION_BASE = "https://aviationweather.gov/api/data"
TFR_QUERY = (
    "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/"
    "National_Defense_Airspace_TFR_Areas/FeatureServer/0/query"
)
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
GAIRMET = f"{AVIATION_BASE}/gairmet"

# Variáveis current= do Open-Meteo usadas pelas camadas adicionais. Todas são
# públicas, sem chave, sob CC BY 4.0 (limite <10.000 chamadas/dia).
FIELD_VARIABLES = (
    "cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,"
    "visibility,pressure_msl,cape,"
    "wind_speed_250hPa,wind_direction_250hPa,wind_speed_300hPa,wind_direction_300hPa,"
    "temperature_500hPa,temperature_400hPa,temperature_300hPa,temperature_250hPa,"
    "temperature_200hPa,temperature_150hPa,temperature_100hPa,"
    "geopotential_height_500hPa,geopotential_height_400hPa,geopotential_height_300hPa,"
    "geopotential_height_250hPa,geopotential_height_200hPa,geopotential_height_150hPa,"
    "geopotential_height_100hPa,geopotential_height_850hPa,geopotential_height_700hPa,"
    "cloud_cover_850hPa,cloud_cover_700hPa,cloud_cover_500hPa,cloud_cover_400hPa,"
    "cloud_cover_300hPa,cloud_cover_250hPa,cloud_cover_200hPa"
)
ISA_500_C = 15.0 - 0.0065 * 44330.0 * (1.0 - (500.0 / 1013.25) ** (1.0 / 5.255))

HEADERS = {"User-Agent": "SimNav/0.1 (flight deck)", "Accept": "application/json"}
MAX_WIND_POINTS = 60


def _pairs(coords: Any) -> List[List[float]]:
    """Normalize an aviationweather ``coords`` array into [[lat, lon], ...]."""
    result: List[List[float]] = []
    for point in coords or []:
        try:
            lat = float(point["lat"])
            lon = float(point["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            result.append([lat, lon])
    return result


def _simplify(points: List[List[float]], max_points: int = 160) -> List[List[float]]:
    """Decimate dense TFR rings before sending them to the browser (Canvas friendly)."""
    if len(points) <= max_points:
        return points
    step = len(points) / float(max_points)
    out = [points[int(i * step)] for i in range(max_points)]
    if out[-1] != points[-1]:
        out.append(points[-1])
    return out


def _number(value: Any) -> Optional[float]:
    """Converte um valor de API para float finito ou None."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _cloud_top_fl(cover_by_level: Dict[int, Optional[float]],
                  height_by_level: Dict[int, Optional[float]],
                  levels: tuple, threshold: float = 30.0) -> Optional[float]:
    """Topo estimado: menor nível de pressão com cobertura acima do limiar."""
    tops = []
    for level in levels:
        cover = cover_by_level.get(level)
        height = height_by_level.get(level)
        if cover is not None and cover >= threshold and height is not None:
            tops.append((level, height * 3.28084 / 100.0))
    if not tops:
        return None
    _, flight_level = min(tops, key=lambda item: item[0])
    return round(flight_level / 5.0) * 5


class PlanWeatherClient:
    """Async, cached access to the free weather layers used by the plan map."""

    def __init__(self, timeout_s: float = 12.0):
        self.timeout = float(timeout_s)
        self._cache: Dict[str, tuple] = {}

    def _cached(self, key: str, ttl: float):
        entry = self._cache.get(key)
        if entry and (time.time() - entry[0]) < ttl:
            return entry[1]
        return None

    def _store(self, key: str, value: dict) -> dict:
        self._cache[key] = (time.time(), value)
        return value

    async def _json(self, client: httpx.AsyncClient, url: str, params: Optional[dict] = None):
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    async def radar(self) -> dict:
        """RainViewer host + the last six radar frames (public metadata)."""
        cached = self._cached("radar", 600)
        if cached is not None:
            return cached
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                raw = await self._json(client, RAINVIEWER_META)
            frames = []
            past = (raw.get("radar") or {}).get("past") or []
            for frame in past[-6:]:
                path = frame.get("path")
                if path:
                    frames.append({"time": frame.get("time"), "path": path})
            return self._store("radar", {
                "available": True,
                "host": raw.get("host") or "https://tilecache.rainviewer.com",
                "frames": frames,
                "generated": raw.get("generated"),
            })
        except Exception as exc:
            return {"available": False, "frames": [], "error": str(exc)}

    async def significant(self) -> dict:
        """SIGMET polygons (domestic + international) and AIRMET summaries."""
        cached = self._cached("significant", 300)
        if cached is not None:
            return cached
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                domestic, international, airmet = await asyncio.gather(
                    self._json(client, f"{AVIATION_BASE}/airsigmet", {"format": "json"}),
                    self._json(client, f"{AVIATION_BASE}/isigmet", {"format": "json"}),
                    self._json(client, f"{AVIATION_BASE}/airmet", {"format": "json"}),
                    return_exceptions=True,
                )

            sigmet: List[dict] = []
            for source, international_flag in ((domestic, False), (international, True)):
                if isinstance(source, BaseException) or not isinstance(source, list):
                    continue
                for item in source:
                    if not isinstance(item, dict):
                        continue
                    sigmet.append({
                        "kind": "sigmet",
                        "international": international_flag,
                        "fir": item.get("firId") or item.get("icaoId") or "",
                        "firName": item.get("firName") or "",
                        "hazard": item.get("hazard") or "",
                        "qualifier": item.get("qualifier") or "",
                        "type": item.get("airSigmetType") or "SIGMET",
                        "validFrom": item.get("validTimeFrom"),
                        "validTo": item.get("validTimeTo"),
                        "base": item.get("base") or item.get("altitudeLow1"),
                        "top": item.get("top") or item.get("altitudeHi1"),
                        "coords": _pairs(item.get("coords")),
                        "raw": (item.get("rawSigmet") or item.get("rawAirSigmet") or "")[:600],
                    })

            airmet_items: List[dict] = []
            if not isinstance(airmet, BaseException) and isinstance(airmet, list):
                for item in airmet:
                    if not isinstance(item, dict):
                        continue
                    airmet_items.append({
                        "kind": "airmet",
                        "region": item.get("region") or "",
                        "hazard": item.get("hazard") or "",
                        "validFrom": item.get("validTimeFrom"),
                        "validTo": item.get("validTimeTo"),
                        "top": item.get("top"),
                        "coords": _pairs(item.get("coords")),
                    })

            return self._store("significant", {
                "available": bool(sigmet or airmet_items),
                "sigmet": sigmet,
                "airmet": airmet_items,
            })
        except Exception as exc:
            return {"available": False, "sigmet": [], "airmet": [], "error": str(exc)}

    async def tfr(self) -> dict:
        """FAA national-defense TFR polygons (public ArcGIS FeatureServer)."""
        cached = self._cached("tfr", 3600)
        if cached is not None:
            return cached
        try:
            params = {
                "where": "1=1",
                "outFields": "NAME,TYPE_CODE,LOCAL_TYPE,CITY,STATE",
                "f": "geojson",
                "outSR": "4326",
            }
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                raw = await self._json(client, TFR_QUERY, params)
            features: List[dict] = []
            for feature in raw.get("features") or []:
                geometry = feature.get("geometry") or {}
                props = feature.get("properties") or {}
                raw_rings = geometry.get("coordinates") or []
                # GeoJSON Polygon = [ring, ...]; MultiPolygon = [[ring, ...], ...].
                groups = raw_rings if geometry.get("type") == "MultiPolygon" else [raw_rings]
                polygons = []
                for rings in groups:
                    outer = rings[0] if rings else []
                    coords = [[float(p[1]), float(p[0])] for p in outer
                              if isinstance(p, (list, tuple)) and len(p) >= 2]
                    if len(coords) >= 3:
                        polygons.append(_simplify(coords))
                if not polygons:
                    continue
                features.append({
                    "name": props.get("NAME") or "TFR",
                    "state": props.get("STATE") or "",
                    "type": props.get("TYPE_CODE") or "",
                    "polygons": polygons,
                })
            return self._store("tfr", {"available": bool(features), "features": features})
        except Exception as exc:
            return {"available": False, "features": [], "error": str(exc)}

    async def wind(self, lats: List[float], lons: List[float]) -> dict:
        """10 m wind at the requested points (Open-Meteo, keyless, CORS-friendly)."""
        points = []
        for lat, lon in zip(lats, lons):
            try:
                la, lo = float(lat), float(lon)
            except (TypeError, ValueError):
                continue
            if -90 <= la <= 90 and -180 <= lo <= 180:
                points.append([la, lo])
        if not points:
            return {"available": False, "winds": [], "error": "sem pontos válidos"}
        points = points[:MAX_WIND_POINTS]
        key = "wind:" + ";".join(f"{la:.3f},{lo:.3f}" for la, lo in points)
        cached = self._cached(key, 600)
        if cached is not None:
            return cached
        try:
            params = {
                "latitude": ",".join(f"{la:.4f}" for la, _ in points),
                "longitude": ",".join(f"{lo:.4f}" for _, lo in points),
                "current": "wind_speed_10m,wind_direction_10m",
                "wind_speed_unit": "kn",
            }
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                raw = await self._json(client, OPEN_METEO, params)
            rows = raw if isinstance(raw, list) else [raw]
            winds = []
            for row in rows:
                try:
                    la = float(row.get("latitude"))
                    lo = float(row.get("longitude"))
                    current = row.get("current") or {}
                    speed = float(current.get("wind_speed_10m"))
                    direction = float(current.get("wind_direction_10m"))
                except (TypeError, ValueError, AttributeError):
                    continue
                winds.append({"lat": la, "lon": lo, "kt": speed, "dir": direction})
            return self._store(key, {"available": bool(winds), "winds": winds})
        except Exception as exc:
            return {"available": False, "winds": [], "error": str(exc)}

    async def gairmet(self) -> dict:
        """G-AIRMET público da AWC: turbulência, gelo, IFR e LLWS com polígonos."""
        cached = self._cached("gairmet", 300)
        if cached is not None:
            return cached
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                raw = await self._json(client, GAIRMET, {"format": "json"})
            features: List[dict] = []
            for item in raw if isinstance(raw, list) else []:
                if not isinstance(item, dict):
                    continue
                coords = _pairs(item.get("coords"))
                if not coords:
                    continue
                features.append({
                    "hazard": str(item.get("hazard") or "").upper(),
                    "tag": item.get("tag") or "",
                    "severity": item.get("severity") or "",
                    "status": item.get("status") or "",
                    "dueTo": item.get("due_to") or "",
                    "base": item.get("base"),
                    "top": item.get("top"),
                    "fzlTop": item.get("fzltop"),
                    "validTime": item.get("validTime"),
                    "coords": coords,
                })
            return self._store("gairmet", {"available": bool(features), "features": features})
        except Exception as exc:
            return {"available": False, "features": [], "error": str(exc)}

    async def fields(self, lats: List[float], lons: List[float]) -> dict:
        """Campos do Open-Meteo em níveis de pressão, derivados no servidor.

        Devolve jet stream (250/300 hPa), desvio ISA, MSLP, visibilidade,
        tropopausa e topos de nuvem alta/média/baixa nos pontos pedidos.
        """
        points = []
        for lat, lon in zip(lats, lons):
            try:
                la, lo = float(lat), float(lon)
            except (TypeError, ValueError):
                continue
            if -90 <= la <= 90 and -180 <= lo <= 180:
                points.append([la, lo])
        if not points:
            return {"available": False, "points": [], "error": "sem pontos válidos"}
        points = points[:MAX_WIND_POINTS]
        key = "fields:" + ";".join(f"{la:.3f},{lo:.3f}" for la, lo in points)
        cached = self._cached(key, 600)
        if cached is not None:
            return cached
        try:
            params = {
                "latitude": ",".join(f"{la:.4f}" for la, _ in points),
                "longitude": ",".join(f"{lo:.4f}" for _, lo in points),
                "current": FIELD_VARIABLES,
                "wind_speed_unit": "kn",
            }
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                raw = await self._json(client, OPEN_METEO, params)
            rows = raw if isinstance(raw, list) else [raw]
            result: List[dict] = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                current = row.get("current") or {}

                def val(name: str) -> Optional[float]:
                    return _number(current.get(name))

                cover = {
                    level: val(f"cloud_cover_{level}hPa")
                    for level in (200, 250, 300, 400, 500, 700, 850)
                }
                height = {
                    level: val(f"geopotential_height_{level}hPa")
                    for level in (100, 150, 200, 250, 300, 400, 500, 700, 850)
                }
                temps = {
                    level: val(f"temperature_{level}hPa")
                    for level in (100, 150, 200, 250, 300, 400, 500)
                }
                tropo_fl = None
                available_temps = [level for level, temp in temps.items() if temp is not None]
                if available_temps:
                    coldest = min(available_temps, key=lambda level: temps[level])
                    gh = height.get(coldest)
                    if gh is not None:
                        tropo_fl = round(gh * 3.28084 / 100.0 / 5.0) * 5
                temp_500 = val("temperature_500hPa")
                lat = _number(row.get("latitude"))
                lon = _number(row.get("longitude"))
                if lat is None or lon is None:
                    continue
                result.append({
                    "lat": lat,
                    "lon": lon,
                    "cover": val("cloud_cover"),
                    "coverLow": val("cloud_cover_low"),
                    "coverMid": val("cloud_cover_mid"),
                    "coverHigh": val("cloud_cover_high"),
                    "visM": val("visibility"),
                    "mslp": val("pressure_msl"),
                    "cape": val("cape"),
                    "wind250kt": val("wind_speed_250hPa"),
                    "wind250dir": val("wind_direction_250hPa"),
                    "wind300kt": val("wind_speed_300hPa"),
                    "wind300dir": val("wind_direction_300hPa"),
                    "temp500": temp_500,
                    "isa500": ISA_500_C,
                    "isaDelta": (temp_500 - ISA_500_C) if temp_500 is not None else None,
                    "tropoFl": tropo_fl,
                    "cloudTopHighFl": _cloud_top_fl(cover, height, (200, 250, 300, 400)),
                    "cloudTopMidFl": _cloud_top_fl(cover, height, (400, 500, 700)),
                    "cloudTopLowFl": _cloud_top_fl(cover, height, (850,), threshold=25.0),
                })
            # Horário do `current` do Open-Meteo: usado pelo inspetor do mapa.
            times = [str((row.get("current") or {}).get("time") or "") for row in rows
                     if isinstance(row, dict) and (row.get("current") or {}).get("time")]
            return self._store(key, {
                "available": bool(result),
                "points": result,
                "time": times[0] if times else "",
            })
        except Exception as exc:
            return {"available": False, "points": [], "error": str(exc)}


__all__ = ["PlanWeatherClient"]
