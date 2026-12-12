import asyncio
import base64
import html
import json
import re
import threading
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

import httpx
from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from .. import airport_resources
from .. import paths
from .. import updater
from .. import updates
from .. import license as simnav_license
from ..charts import pdfutil
from ..charts.base import DEFAULT_HEADERS
from ..config import discover_simulators, resolve_paths, save_config
from ..flight import route as route_calc
from ..flight.geo import haversine_nm
from ..flight.ferry import plan_ferry
from ..navdata.airways import expand_airway
from ..navdata.autoroute import build_autoroute
from ..navdata.imported import (
    MAX_IMPORT_BYTES,
    clear_imported,
    import_dir_for,
    import_navdata,
)
from ..navdata.source import (
    load_effective,
    needs_reload_after_import,
    source_status,
)
from ..telemetry.common import finite_number, valid_position
from ..telemetry.debug_geo import (
    navdata_runways,
    osm_reference,
    runway_axis,
    vector as geo_vector,
)
from ..terrain.base import base_status
from ..terrain.service import TERRAIN_ATTRIBUTION, TerrariumCache, analyze_route, terrain_jobs
from ..navdata.geo import KNOWN_LAYERS, query_geo
from ..planweather import PlanWeatherClient
from ..runway_headings import enrich_runways
from ..simbrief import SimBriefError, fetch_plan
from ..weather import suggest_runway

# Airway designators such as "UZ31", "UT31", "J45" or "L601" (letters + digits).
AIRWAY_RE = re.compile(r"^[A-Z]{1,3}\d{1,4}$")
# ICAO coordinate forms used by flight plans:
# - DDMM[.mm]N/DDDMM[.mm]E (4807N01132E)
# - DDMMSS[NS]DDDMMSS[EW] (155527S0484831W), como o SimNav grava pontos VFR
ICAO_COORD_RE = re.compile(
    r"^\s*(\d{2})(\d{2}(?:\.\d+)?)(?:(\d{2}(?:\.\d+)?))?\s*([NS])\s*"
    r"(\d{3})(\d{2}(?:\.\d+)?)(?:(\d{2}(?:\.\d+)?))?\s*([EW])\s*$",
    re.IGNORECASE,
)


def _parse_icao_coord(token):
    """Return (lat, lon) for '4807N01132E' or '155527S0484831W'."""
    match = ICAO_COORD_RE.match(token or "")
    if not match:
        return None
    (lat_deg, lat_min, lat_sec, lat_hem,
     lon_deg, lon_min, lon_sec, lon_hem) = match.groups()
    lat_min, lon_min = float(lat_min), float(lon_min)
    lat_sec = float(lat_sec) if lat_sec else 0.0
    lon_sec = float(lon_sec) if lon_sec else 0.0
    if lat_min >= 60 or lon_min >= 60 or lat_sec >= 60 or lon_sec >= 60:
        return None
    lat = int(lat_deg) + lat_min / 60.0 + lat_sec / 3600.0
    lon = int(lon_deg) + lon_min / 60.0 + lon_sec / 3600.0
    if lat > 90 or lon > 180:
        return None
    if lat_hem.upper() == "S":
        lat = -lat
    if lon_hem.upper() == "W":
        lon = -lon
    return lat, lon


class PlanRequest(BaseModel):
    points: List[Any]
    perf: Optional[dict] = None


class AutoRouteRequest(BaseModel):
    dep: str = ""
    arr: str = ""
    alt: str = ""
    rules: str = "IFR"
    cruise_fl: Optional[float] = None
    # "routefinder" usa a rota otimizada do ASALaS; "local" mantém o gerador
    # DCT do AIRAC (padrão, também usado nos testes sem rede).
    provider: str = "local"


class FerryPlanRequest(BaseModel):
    dep: str = ""
    arr: str = ""
    autonomy_nm: float = 0
    margin_pct: float = 10
    paved_only: bool = True
    min_runway_ft: float = 0
    international_only: bool = True
    avoid_countries: List[str] = []
    tas_kt: Optional[float] = None
    # Categorias cadastradas no perfil da aeronave (paved/grass/dirt/gravel/snow/sand).
    surfaces: List[str] = []
    # jet/avgas, cadastrado no perfil: define o filtro de aeroporto estruturado.
    fuel_type: str = "jet"


class SourceRequest(BaseModel):
    source: str


class RecorderStartRequest(BaseModel):
    metadata: Optional[dict] = None


class ConfigUpdate(BaseModel):
    aircraft: Optional[dict] = None
    telemetry: Optional[dict] = None
    navdata: Optional[dict] = None
    terrain: Optional[dict] = None
    charts: Optional[dict] = None
    airports: Optional[dict] = None
    weather: Optional[dict] = None
    simbrief: Optional[dict] = None
    runways: Optional[dict] = None
    map: Optional[dict] = None
    perfis: Optional[list] = None
    perfisCfg: Optional[dict] = None
    airac: Optional[dict] = None


class ValidateIdentsRequest(BaseModel):
    idents: List[str] = []


class SavePlanRequest(BaseModel):
    plan: dict


class TerrainRequest(BaseModel):
    points: List[Any] = []
    corridor_nm: float = 10.0
    clearance_ft: float = 1000.0
    high_clearance_ft: float = 2000.0
    high_threshold_ft: float = 5000.0
    zoom: int = 9
    cruise_fl: Optional[float] = None
    request_id: str = ""


class TerrainCancelRequest(BaseModel):
    request_id: str = ""


def resolve_point(token, navdb, airports=None, near=None):
    token = (token or "").strip()
    if not token:
        return None
    icao_coord = _parse_icao_coord(token)
    if icao_coord is not None:
        lat, lon = icao_coord
        return {
            "ident": re.sub(r"\s+", "", token).upper(),
            "name": "Lat/Lon",
            "type": "USER",
            "lat": lat,
            "lon": lon,
        }
    if "," in token:
        try:
            lat_str, lon_str = token.split(",", 1)
            lat = float(lat_str)
            lon = float(lon_str)
            return {
                "ident": f"{lat:.4f},{lon:.4f}",
                "name": "Lat/Lon",
                "type": "USER",
                "lat": lat,
                "lon": lon,
            }
        except ValueError:
            return None
    entry = navdb.resolve(token, near=near)
    if entry:
        return entry
    if airports is not None:
        found = airports.get(token)
        if found and found.get("lat") is not None:
            return {
                "ident": found["ident"],
                "name": found.get("name"),
                "type": "AIRPORT",
                "lat": found["lat"],
                "lon": found["lon"],
            }
    return None


def _custom_by_icao(config):
    custom = config.get("charts", {}).get("custom", {})
    if not isinstance(custom, dict):
        return {}
    by_icao = custom.get("by_icao")
    if isinstance(by_icao, dict):
        return by_icao
    return {k: v for k, v in custom.items() if isinstance(v, list)}


def chart_links(icao, config):
    """External links shown next to the charts.

    Only user-provided custom links remain: the generic service shortcuts
    (SkyVector, AirNav, AIP:Aero, OpenStreetMap) added noise without value for
    most airports, and the official source already appears in the country card.
    """
    icao = (icao or "").upper()
    links = []
    for chart in _custom_by_icao(config).get(icao, []):
        if isinstance(chart, dict) and chart.get("url"):
            links.append({"label": chart.get("name") or "Personalizada", "url": chart["url"]})
    return links


def _decode_data_url(body: bytes, media_type: str) -> Optional[bytes]:
    """Decode a ``data:application/pdf;base64,...`` payload, if present.

    A few official portals (e.g. Bahamas BANSA) only expose their PDFs as
    base64 data URLs through a text endpoint. The proxy decodes that payload
    and serves the official PDF bytes without storing anything.
    """
    if not body or "text/plain" not in str(media_type or "").lower():
        return None
    text = body.strip()
    if not text.startswith(b"data:"):
        return None
    try:
        header, payload = text.split(b",", 1)
    except ValueError:
        return None
    if b";base64" not in header.lower():
        return None
    try:
        return base64.b64decode(payload)
    except Exception:
        return None


# Rota otimizada do Route Finder (ASALaS). O serviço é externo e pode falhar;
# o gerador local continua como fallback. Cache curto evita consultas repetidas.
_ROUTEFINDER_URL = "https://rfinder.asalink.net/free/"
_ROUTEFINDER_ACTION = _ROUTEFINDER_URL + "autoroute_rtx.php"
_ROUTEFINDER_CACHE = {}
_ROUTEFINDER_TTL_S = 600.0


def routefinder_route(dep, arr, cruise_fl=None):
    """Devolve (route_text, cycle) consultando o Route Finder com a mesma sessão.

    Levanta exceção em qualquer falha upstream; quem chama decide o fallback.
    """
    dep = (dep or "").strip().upper()
    arr = (arr or "").strip().upper()
    level = max(0, min(410, int(round(float(cruise_fl or 330)))))
    key = (dep, arr, level)
    now = time.monotonic()
    cached = _ROUTEFINDER_CACHE.get(key)
    if cached and now - cached[0] < _ROUTEFINDER_TTL_S:
        return cached[1]

    with httpx.Client(timeout=15.0, follow_redirects=True, headers={
        "User-Agent": "SimNav/0.1 (flight deck)",
    }) as client:
        page = client.get(_ROUTEFINDER_URL)
        page.raise_for_status()
        html = page.text
        token = (
            re.search(r'name=["\']?k["\']?[^>]*value=["\']?([^"\'\s>]+)', html, re.I)
            or re.search(r'value=["\']?([^"\'\s>]+)["\']?\s+name=["\']?k["\']?', html, re.I)
        )
        cycle = re.search(
            r'<select[^>]*name=["\']?dbid["\']?[^>]*>\s*<option[^>]*value=["\']?(\d{4})',
            html, re.I,
        )
        if not token or not token.group(1):
            raise RuntimeError("token do Route Finder indisponível")
        fl = "FL" + str(level).zfill(3)
        response = client.post(_ROUTEFINDER_ACTION, data={
            "id1": dep, "id2": arr,
            "minalt": fl, "maxalt": fl, "lvl": "B",
            "dbid": cycle.group(1) if cycle else "",
            "usesid": "Y", "usestar": "Y", "easet": "Y",
            "rnav": "Y", "tacan": "Y", "nats": "R",
            "k": token.group(1),
        })
        response.raise_for_status()
        # O Route Finder devolve dois blocos <tt>: o primeiro é a tabela
        # detalhada (com "Cruise altitude between...") e o último é a rota ATC
        # limpa, ex.: "SBGO SID ESBOD UZ31 UTLOT STAR SBSP".
        blocks = re.findall(r"<tt>(.*?)</tt>", response.text, re.I | re.S)
        compact = blocks[-1] if blocks else None
        route = re.sub(r"<[^>]+>", " ", compact) if compact else ""
        route = re.sub(r"\s+", " ", route).strip()
        if not route or dep not in route or arr not in route:
            raise RuntimeError("o Route Finder não devolveu uma rota")
        result = (route, cycle.group(1) if cycle else "")
        _ROUTEFINDER_CACHE[key] = (now, result)
        return result


def build_router(state):
    router = APIRouter()
    navdb = state["navdb"]
    telemetry = state["telemetry"]
    config = state["config"]
    airport_resources.configure((config.get("charts") or {}).get("aisweb") or {})
    chart_service = state["charts"]
    airports = state["airports"]
    weather = state["weather"]
    db = state["db"]
    recorder = state.get("recorder")
    terrain_cfg = config.get("terrain", {})
    terrain = TerrariumCache(
        cache_dir=terrain_cfg.get("cache_dir", "cache/terrain"),
        timeout_s=float(terrain_cfg.get("timeout_s", 12)),
        base=terrain_cfg.get("base", "auto"),
        base_dir=terrain_cfg.get("base_dir", "cache/terrain-base"),
        globe_dir=terrain_cfg.get("globe_dir") or None,
    )
    plan_weather = PlanWeatherClient(
        timeout_s=float(config.get("weather", {}).get("timeout_s", 12))
    )
    update_manager = updater.UpdateManager(
        config, restart_cb=state.get("request_restart")
    )
    state["update_manager"] = update_manager

    @router.get("/api/status")
    def status(request: Request):
        return {
            "navdata": navdb.stats(),
            "navdata_source": source_status(
                navdb, config, host=request.url.hostname
            ),
            "telemetry": telemetry.status(),
            "airports": airports.stats(),
            "chart_providers": chart_service.provider_status(),
            "navdata_paths": {
                "xplane_root": config["navdata"].get("xplane_root"),
                "custom_data_path": config["navdata"].get("custom_data_path"),
                "apt_dat_path": config["navdata"].get("apt_dat_path"),
                "bgl_paths": config["navdata"].get("bgl_paths") or [],
                "import_dir": str(import_dir_for(config["navdata"])),
            },
        }

    @router.get("/api/app/version")
    def app_version():
        return updates.version_info()

    @router.get("/api/app/update")
    def app_update(force: bool = False):
        return update_manager.check(force=force)

    @router.get("/api/app/update/status")
    def app_update_status():
        return update_manager.status()

    @router.post("/api/app/update/start")
    def app_update_start(request: Request):
        client = request.client.host if request.client else ""
        if client not in ("127.0.0.1", "::1", "localhost") and not client.startswith("127."):
            raise HTTPException(status_code=403, detail="atualização só pelo próprio computador")
        try:
            return update_manager.start()
        except updater.UpdateError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/app/update/cancel")
    def app_update_cancel():
        return update_manager.cancel()

    @router.post("/api/app/shutdown")
    def app_shutdown(request: Request):
        """Encerramento gracioso solicitado pelo launcher."""
        token = state.get("control_token")
        if token and request.headers.get("X-SimNav-Control") != token:
            raise HTTPException(status_code=403, detail="token de controle inválido")
        callback = state.get("request_restart")
        if not callback:
            raise HTTPException(status_code=409, detail="encerramento não disponível")
        threading.Timer(0.25, callback).start()
        return {"ok": True}

    @router.get("/api/telemetry")
    def telemetry_state():
        return telemetry.get_state()

    @router.get("/api/telemetry/status")
    def telemetry_status():
        return telemetry.status()

    def parking_debug(state):
        """Referência B: posição histórica GA 30.

        Sem geometria externa, o vetor B vira uma anotação histórica estática
        (mantida apenas para comparação com o relatório A/B/C/D). Nenhum dado
        de posição da aeronave é alterado por isto.
        """
        lat = finite_number((state or {}).get("latitude"))
        lon = finite_number((state or {}).get("longitude"))
        result = {
            "icao": "SBGO",
            "reference": "Pátio 1, posição 3",
            "record": "referência histórica (antigo 1300/1301)",
            "available": False,
            "count": 0,
            "nearest": None,
        }
        if not valid_position(lat, lon):
            result["error"] = "posição indisponível"
            return result
        target = (-16.633349, -49.223627)  # antiga GA 30 da referência histórica
        result["available"] = True
        result["count"] = 1
        result["nearest"] = {
            "name": "GA 30 (referência histórica)",
            "lat": target[0],
            "lon": target[1],
            "heading_true_deg": 30.0,
            "aircraft_type": None,
            "distance_m": round(haversine_nm(lat, lon, *target) * 1852.0, 2),
            "reference": "Pátio 1, posição 3 (GA 30)",
            "source_name": "referência estática do relatório A/B/C/D",
        }
        result["vector_ab"] = geo_vector((lat, lon), target, "B · referência GA 30 (histórica)")
        return result

    def runway_debug(state, parking):
        """Eixo da pista do navdata a partir de cabeceiras pareadas."""
        lat = finite_number((state or {}).get("latitude"))
        lon = finite_number((state or {}).get("longitude"))
        if not valid_position(lat, lon):
            return {"available": False}
        try:
            airport = navdb.find_airport("SBGO")
        except Exception as exc:
            return {"available": False, "error": str(exc)}
        if airport is None:
            return {"available": False, "error": "aeroporto ausente no navdata"}
        runways = navdata_runways("SBGO", airport, airports)
        result = runway_axis((lat, lon), runways)
        result["source_name"] = "navdata/AIRAC (cabeceiras pareadas)"
        result["record"] = "cabeceiras do navdata"
        result["runway_count"] = len(runways)
        return result

    @router.get("/api/telemetry/debug")
    def telemetry_debug():
        result = {"enabled": telemetry.debug_enabled, "entries": telemetry.debug_entries()}
        if telemetry.debug_enabled:
            state = telemetry.get_state()
            snapshot = telemetry.debug_snapshot()
            parking = parking_debug(state)
            result["snapshot"] = snapshot
            result["parking"] = parking
            result["runway"] = runway_debug(state, parking)
            point = (finite_number((state or {}).get("latitude")),
                     finite_number((state or {}).get("longitude")))
            result["osm"] = osm_reference(point)
            result["vectors"] = {
                "A": {
                    "label": "A · telemetria",
                    "available": valid_position(
                        finite_number((state or {}).get("latitude")),
                        finite_number((state or {}).get("longitude")),
                    ),
                    "lat": finite_number((state or {}).get("latitude")),
                    "lon": finite_number((state or {}).get("longitude")),
                },
                "B": parking.get("vector_ab") or {"available": False},
                "C": (result["osm"].get("centroid") or {"available": False}),
                "C_named": (result["osm"].get("named_patio1") or {"available": False}),
                "D": result["runway"],
            }
            try:
                arp = navdb.find_airport("SBGO")
                arp_point = (getattr(arp, "lat", None), getattr(arp, "lon", None))
            except Exception:
                arp_point = (None, None)
            result["vectors"]["E"] = geo_vector(
                point, arp_point, "E · ARP do navdata (círculo ciano da camada Aeroportos)"
            )
        return result

    @router.post("/api/telemetry/source")
    def set_telemetry_source(body: SourceRequest):
        telemetry.set_source(body.source)
        return {"ok": True, "source": telemetry.source_name}

    @router.post("/api/navdata/load")
    def reload_navdata():
        stats = load_effective(navdb, config)
        return {"ok": True, "navdata": stats}

    @router.get("/api/navdata/source")
    def navdata_source(request: Request):
        """Fonte efetiva: LAN/servidor, base importada ou indisponível."""
        return source_status(navdb, config, host=request.url.hostname)

    @router.post("/api/navdata/import")
    async def navdata_import(
        request: Request, files: List[UploadFile] = File(...)
    ):
        """Importa arquivos que o próprio usuário selecionou (nada é baixado)."""
        uploads = []
        total = 0
        for upload in files:
            data = await upload.read()
            total += len(data)
            if total > MAX_IMPORT_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="A base de navegação é grande demais para importar.",
                )
            uploads.append((upload.filename or "", data))
        try:
            info = await asyncio.to_thread(
                import_navdata, import_dir_for(config["navdata"]), uploads
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if needs_reload_after_import(navdb, config):
            stats = await asyncio.to_thread(load_effective, navdb, config)
        else:
            stats = navdb.stats()
        return {
            "ok": True,
            "imported": info,
            "navdata": stats,
            "source": source_status(navdb, config, host=request.url.hostname),
        }

    @router.post("/api/navdata/import/clear")
    def navdata_import_clear(request: Request):
        info = clear_imported(import_dir_for(config["navdata"]))
        if needs_reload_after_import(navdb, config):
            stats = load_effective(navdb, config)
        else:
            stats = navdb.stats()
        return {
            "ok": True,
            "imported": info,
            "navdata": stats,
            "source": source_status(navdb, config, host=request.url.hostname),
        }

    @router.get("/api/airac/check")
    def airac_check():
        """Reads only the first 4 KB of each Custom Data header (no network)."""
        import os
        from pathlib import Path
        # navdb.custom_data_path aponta para a fonte efetiva (simulador ou
        # base importada), então o AIRAC exibido é o que está realmente em uso.
        custom = getattr(navdb, "custom_data_path", None) or (
            config["navdata"].get("custom_data_path")
            or config["navdata"].get("xplane_root")
        )
        loaded = str(getattr(navdb, "cycle", "") or "")
        names = {"fix": "earth_fix.dat", "nav": "earth_nav.dat", "awy": "earth_awy.dat"}
        files = {}
        for key, name in names.items():
            path = (Path(custom) / name) if custom else None
            cycle, error = "", ""
            if path is not None:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as handle:
                        head = handle.read(4096)
                    match = re.search(r"data cycle\s+(\d{4})", head, re.IGNORECASE)
                    if match:
                        cycle = match.group(1)
                    else:
                        error = "ciclo nao encontrado no cabecalho"
                except OSError as exc:
                    error = str(exc)
            files[key] = {"path": str(path) if path is not None else "", "cycle": cycle, "error": error}
        cycles = [v["cycle"] for v in files.values() if v["cycle"]]
        if any(v["error"] for v in files.values()):
            status = "missing"
        elif len(set(cycles)) > 1:
            status = "mismatch"
        elif cycles and loaded and cycles[0] != loaded:
            status = "updated"
        else:
            status = "ok"
        return {
            "status": status,
            "loaded": loaded,
            "files": files,
            "diskCycle": cycles[0] if cycles else "",
            "checkedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        }

    @router.get("/api/simulators/discover")
    def simulators_discover(force: bool = False):
        """Detecta X-Plane e MSFS/Navigraph sem baixar nada nem pedir caminhos."""
        return discover_simulators(config, ignore_config=force)

    @router.get("/api/airac/discover")
    def airac_discover():
        """Compatibilidade com o botão antigo: só os caminhos do X-Plane."""
        info = discover_simulators(config)
        xp = info["xplane"]
        out = {
            "found": bool(xp["found"]),
            "xplane_root": xp["xplane_root"],
            "custom_data_path": xp["custom_data_path"],
            "apt_dat_path": xp["apt_dat_path"],
        }
        if not xp["found"]:
            out["tried"] = [p["local_cache"] for p in info["msfs"]["versions"]]
        return out

    @router.post("/api/navdata/validate")
    def validate_idents(body: ValidateIdentsRequest):
        missing = []
        checked = 0
        for raw in body.idents:
            ident = re.sub(r"[^A-Z0-9]", "", str(raw or "").upper())
            if not ident:
                continue
            checked += 1
            if ident in navdb.fixes_by_ident or ident in navdb.navaids_by_ident:
                continue
            if any(getattr(seg, "airway", "") == ident for seg in navdb.airway_segments):
                continue
            missing.append(ident)
        return {"checked": checked, "missing": sorted(set(missing))}

    @router.get("/api/navdata/search")
    def search(q: str = "", limit: int = 25):
        return {"query": q, "results": navdb.search(q, limit=max(1, min(limit, 100)))}

    @router.get("/api/navdata/airport/{icao}")
    def airport(icao: str):
        found = navdb.find_airport(icao)
        if not found:
            return {"icao": icao.upper(), "found": False}
        return {"found": True, **found.to_dict()}

    @router.get("/api/navdata/resolve")
    def resolve(idents: str = ""):
        tokens = [t for t in idents.split(",") if t.strip()]
        resolved = []
        missing = []
        for token in tokens:
            entry = resolve_point(token, navdb, airports)
            if entry:
                resolved.append(entry)
            else:
                missing.append(token.strip())
        return {"points": resolved, "missing": missing}

    @router.get("/api/navdata/geo")
    def navdata_geo(bbox: str = "", zoom: float = 0, layers: str = ""):
        try:
            parts = tuple(float(x) for x in bbox.split(","))
        except ValueError:
            parts = ()
        if len(parts) != 4:
            raise HTTPException(status_code=400, detail="bbox=minLon,minLat,maxLon,maxLat")
        requested = [t.strip() for t in layers.split(",") if t.strip()] or list(KNOWN_LAYERS)
        unknown = [t for t in requested if t not in KNOWN_LAYERS]
        if unknown:
            raise HTTPException(status_code=400, detail=f"camadas desconhecidas: {unknown}")
        return query_geo(navdb, parts, zoom, requested, airports_db=airports)

    # ---------- Análise de relevo da rota (estimativa para simulação) ----------

    def _terrain_points(body):
        points = []
        for raw in body.points or []:
            if not isinstance(raw, dict):
                continue
            points.append(raw)
        return points

    @router.post("/api/terrain/analyze")
    def terrain_analyze(body: TerrainRequest):
        request_id = str(body.request_id or "")
        cancel = None
        if request_id:
            cancel = terrain_jobs.start(request_id)
        try:
            result = analyze_route(
                _terrain_points(body),
                corridor_nm=body.corridor_nm,
                clearance_ft=body.clearance_ft,
                high_clearance_ft=body.high_clearance_ft,
                high_threshold_ft=body.high_threshold_ft,
                zoom=body.zoom,
                cache=terrain,
                cancel=cancel,
            )
        finally:
            if request_id and cancel is not None:
                terrain_jobs.finish(request_id, cancel)
        if result.get("available") and body.cruise_fl is not None:
            cruise = float(body.cruise_fl)
            suggested = result.get("suggested_fl")
            if suggested is not None and cruise < suggested:
                result["conflict"] = True
                result["conflict_message"] = (
                    "Nível de cruzeiro FL%03d está abaixo da estimativa FL%03d para o relevo."
                    % (int(round(cruise)), int(suggested))
                )
            else:
                result["conflict"] = False
        else:
            result.setdefault("conflict", False)
        result.setdefault("attribution", TERRAIN_ATTRIBUTION)
        return result

    @router.post("/api/terrain/cancel")
    def terrain_cancel(body: TerrainCancelRequest):
        return {"ok": terrain_jobs.cancel(body.request_id)}

    @router.get("/api/terrain/base")
    def terrain_base():
        globe_dir = terrain.globe.dir if terrain.globe is not None else None
        status = base_status(terrain.base_dir, globe_dir)
        return {
            "ok": True,
            "mode": terrain.base_mode,
            "allow_network": terrain.allow_network,
            "attribution": TERRAIN_ATTRIBUTION,
            **status,
        }

    @router.get("/api/procedures")
    def procedures(icao: str = ""):
        icao = (icao or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{3,4}", icao):
            raise HTTPException(status_code=400, detail="icao invalida (use 3 a 4 letras/digitos)")
        return navdb.load_procedures(icao, airports_db=airports)

    @router.post("/api/route/plan")
    def plan_route(body: PlanRequest):
        resolved = []
        missing = []
        airways = []
        expanded = []
        unexpanded = []
        prev = None
        pending_airway = None
        airway_start = None
        pending_procedure = None

        def add_point(entry, via=None):
            nonlocal prev, pending_procedure
            if via:
                entry["via"] = via
            if pending_procedure:
                entry["procedure"] = pending_procedure
                pending_procedure = None
            resolved.append(entry)
            prev = (entry["lat"], entry["lon"])

        for token in body.points:
            if isinstance(token, dict):
                ident = str(token.get("ident") or token.get("name") or "").strip().upper()
                lat = token.get("lat")
                lon = token.get("lon")
                try:
                    lat = float(lat); lon = float(lon)
                except (TypeError, ValueError):
                    lat = lon = None
                if ident and lat is not None and lon is not None:
                    entry = {"ident": ident, "lat": lat, "lon": lon}
                    # Preserve extra fields provided by the client (via, frequency, etc.)
                    for key in ("via", "frequency", "freq", "distance", "track_mag"):
                        if key in token and token.get(key) is not None:
                            entry[key] = token.get(key)
                    add_point(entry)
                    continue
                if ident:
                    entry = resolve_point(ident, navdb, airports, near=prev)
                    if entry:
                        add_point(entry)
                    else:
                        missing.append(ident)
                continue
            token = str(token).strip()
            if not token:
                continue
            upper = token.upper()
            # Marcadores de procedimento na rota ATC não são fixos nem aerovias;
            # são anotados no próximo ponto (SID/STAR reais vêm da aba de procedimentos).
            if upper in ("SID", "STAR"):
                pending_procedure = upper
                continue
            # DCT é um trecho direto explícito: não expande aerovia, mas marca o via.
            if upper == "DCT":
                pending_airway = "DCT"
                airway_start = resolved[-1].get("ident") if resolved else None
                continue
            if AIRWAY_RE.match(upper):
                if upper not in airways:
                    airways.append(upper)
                pending_airway = upper
                airway_start = resolved[-1].get("ident") if resolved else None
                continue
            entry = resolve_point(token, navdb, airports, near=prev)
            if not entry:
                missing.append(token)
                continue
            if pending_airway:
                via = pending_airway
                if via != "DCT":
                    path = expand_airway(
                        navdb.airway_segments, via, airway_start, entry.get("ident")
                    )
                    if path is None:
                        if via not in unexpanded:
                            unexpanded.append(via)
                    else:
                        for fix in path:
                            add_point(dict(fix), via)
                        if via not in expanded:
                            expanded.append(via)
                pending_airway = None
                airway_start = None
                add_point(entry, via)
                continue
            add_point(entry)
        result = route_calc.build_route(resolved, perf=body.perf)
        result["missing"] = missing
        result["airways"] = airways
        result["airways_expanded"] = expanded
        result["airways_unexpanded"] = unexpanded
        if unexpanded:
            result["note"] = (
                "Não foi possível expandir a(s) aerovia(s) " + ", ".join(unexpanded) +
                "; trechos ligados diretamente."
            )
        elif expanded:
            cycle = f" AIRAC {navdb.cycle}" if getattr(navdb, "cycle", "") else ""
            result["note"] = (
                "Aerovia(s) " + ", ".join(expanded) + " expandida(s) com os fixos do" +
                cycle + "."
            )
        return result

    @router.post("/api/route/autoroute")
    def route_autoroute(body: AutoRouteRequest):
        """Rota IFR otimizada (Route Finder) com fallback DCT do AIRAC."""

        def airport_coords(code):
            icao = (code or "").strip().upper()
            if not icao:
                return None
            found = airports.get(icao)
            if found and found.get("lat") is not None and found.get("lon") is not None:
                return {"ident": found.get("ident") or icao, "lat": found["lat"], "lon": found["lon"]}
            entry = getattr(navdb, "airports_by_icao", {}).get(icao)
            if entry is not None:
                lat = getattr(entry, "lat", None)
                lon = getattr(entry, "lon", None)
                if lat is not None and lon is not None:
                    return {"ident": getattr(entry, "ident", icao), "lat": lat, "lon": lon}
            return None

        def fix_list_from_route(text):
            """Converte a rota textual em fixes com coordenadas, expandindo aerovias."""
            out = []
            prev = None
            pending_airway = None
            airway_start = None
            for token in str(text or "").split():
                upper = token.strip().upper()
                if not upper or upper in ("SID", "STAR"):
                    continue
                if upper == "DCT":
                    pending_airway = "DCT"
                    airway_start = out[-1]["ident"] if out else None
                    continue
                if AIRWAY_RE.match(upper):
                    pending_airway = upper
                    airway_start = out[-1]["ident"] if out else None
                    continue
                entry = resolve_point(upper, navdb, airports, near=prev)
                if not entry or entry.get("lat") is None or entry.get("lon") is None:
                    continue
                lat, lon = float(entry["lat"]), float(entry["lon"])
                if pending_airway and pending_airway != "DCT" and airway_start:
                    path = expand_airway(
                        navdb.airway_segments, pending_airway, airway_start, entry.get("ident")
                    ) or []
                    for fix in path:
                        ident = str(fix.get("ident") or "").upper()
                        if ident in (dep["ident"], arr["ident"]) or ident in {f["ident"] for f in out}:
                            continue
                        if fix.get("lat") is None or fix.get("lon") is None:
                            continue
                        out.append({
                            "ident": ident, "lat": float(fix["lat"]), "lon": float(fix["lon"]),
                            "xtk": 0, "along": 0,
                        })
                pending_airway = None
                airway_start = None
                ident = str(entry.get("ident") or upper).upper()
                if ident not in (dep["ident"], arr["ident"]) and ident not in {f["ident"] for f in out}:
                    out.append({"ident": ident, "lat": lat, "lon": lon, "xtk": 0, "along": 0})
                prev = (lat, lon)
            return out

        dep = airport_coords(body.dep)
        arr = airport_coords(body.arr)
        if not dep or not arr:
            raise HTTPException(status_code=400, detail="Informe origem e destino válidos (ICAO).")
        route = ""
        fixes = []
        source = "local"
        warning = ""
        cycle = getattr(navdb, "cycle", "")
        if str(body.provider or "").lower() in ("routefinder", "rf", "asalias", "asalas"):
            try:
                route, rf_cycle = routefinder_route(dep["ident"], arr["ident"], body.cruise_fl)
                fixes = fix_list_from_route(route)
                source = "routefinder"
                if rf_cycle:
                    cycle = rf_cycle
            except Exception as exc:
                warning = f"Route Finder indisponível ({exc}); usando o gerador local."
        if not route:
            points = list(getattr(navdb, "fixes", []) or []) + list(getattr(navdb, "navaids", []) or [])
            route, fixes = build_autoroute(
                dep, arr, points,
                dep_ident=dep["ident"], arr_ident=arr["ident"],
                spacing_nm=120.0, corridor_nm=55.0,
            )
        alt = airport_coords(body.alt) if body.alt else None
        result = {
            "ok": True,
            "route": route,
            "fixes": fixes,
            "dep": dep,
            "arr": arr,
            "alt": alt,
            "rules": "IFR",
            "cycle": cycle,
            "source": source,
        }
        if warning:
            result["warning"] = warning
        return result

    @router.get("/api/routefinder/token")
    async def routefinder_token():
        """Token/ciclo do formulário ASALaS, para abrir o site já preenchido."""
        url = "https://rfinder.asalink.net/free/"
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers={
                "User-Agent": "SimNav/0.1 (flight deck)",
            }) as client:
                response = await client.get(url)
                response.raise_for_status()
                html = response.text
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Não foi possível consultar o Route Finder: {exc}")
        token_match = (
            re.search(r'name=["\']?k["\']?\s+value=["\']?([^"\'\s>]+)', html, re.I)
            or re.search(r'value=["\']?([^"\'\s>]+)["\']?\s+name=["\']?k["\']?', html, re.I)
        )
        cycle_match = re.search(
            r'<select[^>]*name=["\']?dbid["\']?[^>]*>\s*<option[^>]*value=["\']?(\d{4})',
            html, re.I,
        )
        return {
            "ok": True,
            "token": token_match.group(1) if token_match else "",
            "dbid": cycle_match.group(1) if cycle_match else "",
            "action": url + "autoroute_rtx.php",
        }

    @router.get("/api/routefinder/open", response_class=HTMLResponse)
    async def routefinder_open(dep: str = "", arr: str = "", fl: int = 330):
        """Página local que envia o formulário preenchido ao ASALaS.

        O app abre esta URL (http local) no navegador padrão, evitando o
        ``window.open("")`` que o Windows não consegue resolver. A página faz o
        POST com o token do ciclo, então o Route Finder abre já preenchido.
        """
        base = "https://rfinder.asalink.net/free/"
        try:
            info = await routefinder_token()
        except Exception:  # noqa: BLE001 - site/fora do ar: abre o formulário vazio
            info = {}
        token = str(info.get("token") or "")
        if not token:
            return HTMLResponse(
                "<!doctype html><meta charset='utf-8'>"
                "<meta http-equiv='refresh' content='0;url=" + base + "'>"
                "<title>Route Finder</title><p>Abrindo o Route Finder…</p>"
            )
        dep = re.sub(r"[^A-Za-z0-9]", "", dep).upper()[:6]
        arr = re.sub(r"[^A-Za-z0-9]", "", arr).upper()[:6]
        level = max(10, min(450, int(fl or 330)))
        altitude = f"FL{level:03d}"
        fields = {
            "id1": dep,
            "id2": arr,
            "minalt": altitude,
            "maxalt": altitude,
            "lvl": "B",
            "dbid": str(info.get("dbid") or ""),
            "usesid": "Y",
            "usestar": "Y",
            "easet": "Y",
            "rnav": "Y",
            "tacan": "Y",
            "nats": "R",
            "k": token,
        }
        inputs = "".join(
            '<input type="hidden" name="' + html.escape(name, quote=True) +
            '" value="' + html.escape(str(value), quote=True) + '">'
            for name, value in fields.items() if value not in ("", None)
        )
        action = html.escape(
            str(info.get("action") or (base + "autoroute_rtx.php")), quote=True
        )
        page = (
            "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
            "<title>Abrindo Route Finder…</title></head>"
            "<body style='font-family:sans-serif;text-align:center;padding:40px'>"
            "<p>Abrindo o Route Finder com origem e destino preenchidos…</p>"
            "<form id='rf' method='post' action='" + action + "'>" + inputs + "</form>"
            "<script>document.getElementById('rf').submit();</script>"
            "</body></html>"
        )
        return HTMLResponse(page)

    @router.get("/api/charts/catalog")
    def charts_catalog():
        return chart_service.catalog_summary()

    @router.get("/api/charts/py_dinac")
    def py_dinac_chart(icao: str = "", file: str = "", page: int = 1):
        """Serve a page of a cached DINAC Paraguay AD 2 PDF.

        Chart URLs emitted by the provider already carry ``page``; the UI opens
        local URLs directly, so the exact sheet is extracted here instead of
        relying on the remote proxy.
        """
        icao = (icao or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{4}", icao):
            raise HTTPException(status_code=400, detail="ICAO inválido")
        provider = chart_service.provider("py_dinac")
        if provider is None:
            raise HTTPException(status_code=404, detail="Provider indisponível")
        path = provider.pdf_path(icao, file)
        if path is None:
            raise HTTPException(status_code=404, detail="Carta não encontrada")
        try:
            body = path.read_bytes()
        except OSError:
            raise HTTPException(status_code=404, detail="Carta não encontrada")
        if page > 1:
            extracted = pdfutil.extract_page(body, page)
            if extracted is None:
                raise HTTPException(status_code=502, detail="Página indisponível")
            body = extracted
        name = path.stem or "chart.pdf"
        return Response(
            body,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'inline; filename="{name}.pdf"',
                "Cache-Control": "public, max-age=3600",
            },
        )

    @router.get("/api/charts/uy_dinacia")
    def uy_dinacia_chart(
        icao: str = "", page: int = 1, end: int = 0
    ):
        """Serve the indexed AD 2 sheet(s) of a cached DINACIA Uruguay PDF."""
        icao = (icao or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{4}", icao):
            raise HTTPException(status_code=400, detail="ICAO inválido")
        provider = chart_service.provider("uy_dinacia")
        if provider is None:
            raise HTTPException(status_code=404, detail="Provider indisponível")
        path = provider.pdf_path(icao)
        if path is None:
            raise HTTPException(status_code=404, detail="Carta não encontrada")
        try:
            body = path.read_bytes()
        except OSError:
            raise HTTPException(status_code=404, detail="Carta não encontrada")
        pages = [int(page)]
        last = int(end) if end > 0 else pages[0]
        for number in range(pages[0] + 1, last + 1):
            pages.append(number)
        if len(pages) > 1:
            extracted = pdfutil.extract_pages(body, pages)
            if extracted is None:
                raise HTTPException(status_code=502, detail="Páginas indisponíveis")
            body = extracted
        elif pages[0] > 1:
            extracted = pdfutil.extract_page(body, pages[0])
            if extracted is None:
                raise HTTPException(status_code=502, detail="Página indisponível")
            body = extracted
        return Response(
            body,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'inline; filename="{icao}-AD2-{pages[0]}.pdf"',
                "Cache-Control": "public, max-age=3600",
            },
        )

    @router.get("/api/charts")
    async def charts(icao: str = ""):
        icao = icao.upper()
        found = await chart_service.get(icao)
        country = chart_service.catalog.for_icao(icao)
        if country:
            country = {
                "code": country.get("code"),
                "name": country.get("name"),
                "authority": country.get("authority"),
                "portal": country.get("portal"),
                "connector": country.get("connector"),
                "status": country.get("status"),
                "last_verified": country.get("last_verified"),
                "notes": country.get("notes"),
            }
        return {
            "icao": icao,
            "charts": [chart.to_dict() for chart in found],
            "links": chart_links(icao, config),
            "providers": chart_service.provider_status(),
            "country": country,
        }

    @router.get("/api/charts/proxy")
    async def chart_proxy(url: str, page: int = 0):
        if not chart_service.url_allowed(url):
            raise HTTPException(status_code=403, detail="Origem n\u00e3o permitida")
        request_headers = dict(DEFAULT_HEADERS)
        request_headers.update(chart_service.headers_for(url))

        async def _open(verify=True):
            client = httpx.AsyncClient(
                timeout=180, headers=request_headers, follow_redirects=True, verify=verify
            )
            try:
                request = client.build_request("GET", url)
                response = await client.send(request, stream=True)
                return client, response, None
            except httpx.HTTPError as exc:
                await client.aclose()
                return None, None, exc

        async def _read_all(verify=True):
            client, response, exc = await _open(verify=verify)
            if exc is not None or response is None or client is None:
                return None, None, None, exc
            if response.status_code != 200:
                status = response.status_code
                await response.aclose()
                await client.aclose()
                return status, response.headers, None, None
            try:
                body = await response.aread()
                hdrs = response.headers
                await response.aclose()
                await client.aclose()
                return 200, hdrs, body, None
            except Exception as exc2:
                try:
                    await response.aclose()
                    await client.aclose()
                except Exception:
                    pass
                return None, None, None, exc2

        if page > 0:
            status, resp_headers, body, exc = await _read_all(verify=True)
            if exc is not None or body is None:
                status, resp_headers, body, exc = await _read_all(verify=False)
            if status is not None and status != 200 and body is None and exc is None:
                raise HTTPException(status_code=status, detail="N\u00e3o foi poss\u00edvel baixar a carta")
            if exc is not None or body is None or resp_headers is None:
                raise HTTPException(status_code=502, detail=f"Falha de rede: {exc}")
            media_type = resp_headers.get("content-type", "application/pdf")
            decoded = _decode_data_url(body, media_type)
            if decoded is not None:
                body, media_type = decoded, "application/pdf"
            filename = url.split("/")[-1].split("?")[0] or "chart.pdf"
            if "pdf" not in str(media_type).lower() and not filename.lower().endswith(".pdf"):
                filename += ".pdf"
            # O pypdf copia a página inteira em CPU (e fica bem mais lento sem
            # fontTools). Fora do event loop para não travar mapa/tiles.
            extracted = await asyncio.to_thread(
                pdfutil.extract_page, body, int(page)
            )
            if extracted is None:
                raise HTTPException(status_code=502, detail="N\u00e3o foi poss\u00edvel extrair a p\u00e1gina")
            out_name = f'{filename.rsplit(".pdf", 1)[0]}-p{page}.pdf'
            return Response(
                extracted,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'inline; filename="{out_name}"',
                    "Cache-Control": "public, max-age=3600",
                },
            )

        client, response, exc = await _open(verify=True)
        if exc is not None:
            client, response, exc = await _open(verify=False)
        if exc is not None or response is None or client is None:
            raise HTTPException(status_code=502, detail=f"Falha de rede: {exc}")
        if response.status_code != 200:
            await response.aclose()
            await client.aclose()
            raise HTTPException(
                status_code=response.status_code, detail="N\u00e3o foi poss\u00edvel baixar a carta"
            )
        media_type = response.headers.get("content-type", "application/pdf")
        if "text/plain" in media_type.lower():
            try:
                body = await response.aread()
            finally:
                await response.aclose()
                await client.aclose()
            decoded = _decode_data_url(body, media_type)
            if decoded is not None:
                return Response(
                    decoded,
                    media_type="application/pdf",
                    headers={
                        "Content-Disposition": 'inline; filename="chart.pdf"',
                        "Cache-Control": "public, max-age=3600",
                    },
                )
            return Response(body, media_type=media_type)
        filename = url.split("/")[-1].split("?")[0] or "chart.pdf"
        if "pdf" in media_type.lower() and not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        headers_out = {
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "public, max-age=3600",
        }

        async def streamer():
            try:
                async for chunk in response.aiter_bytes():
                    yield chunk
            finally:
                await response.aclose()
                await client.aclose()

        return StreamingResponse(streamer(), media_type=media_type, headers=headers_out)

    @router.get("/api/chartfox/status")
    def chartfox_status():
        provider = chart_service.provider("chartfox")
        if not provider:
            return {"configured": False, "authenticated": False}
        return provider.auth.status()

    @router.post("/api/chartfox/login")
    def chartfox_login():
        provider = chart_service.provider("chartfox")
        if not provider:
            raise HTTPException(status_code=404, detail="Provider ChartFox indisponível")
        try:
            url = provider.auth.start_login()
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return {"authorize_url": url, "redirect_uri": provider.auth.redirect_uri}

    @router.post("/api/chartfox/token")
    def chartfox_token(body: dict):
        provider = chart_service.provider("chartfox")
        if not provider:
            raise HTTPException(status_code=404, detail="Provider ChartFox indisponível")
        token = (body or {}).get("token", "")
        if not token:
            raise HTTPException(status_code=400, detail="Token vazio")
        provider.auth.set_token(token)
        return provider.auth.status()

    @router.post("/api/chartfox/logout")
    def chartfox_logout():
        provider = chart_service.provider("chartfox")
        if provider:
            provider.auth.logout()
        return {"authenticated": False}

    @router.get("/chartfox/callback")
    async def chartfox_callback(code: str = "", state: str = "", error: str = ""):
        provider = chart_service.provider("chartfox")
        message = "Falha na autenticação com o ChartFox."
        ok = False
        if error:
            message = f"ChartFox recusou a autorização: {error}"
        elif not provider:
            message = "Provider ChartFox indisponível."
        else:
            try:
                if await provider.auth.handle_callback(code, state):
                    ok = True
                    message = "Autenticado com o ChartFox. Você já pode fechar esta aba."
            except RuntimeError as exc:
                message = str(exc)
        color = "#35e0c0" if ok else "#ff6b6b"
        html = (
            "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
            "<title>SimNav · ChartFox</title></head>"
            "<body style='font-family:sans-serif;background:#0a1018;color:#eaf3fb;"
            "display:flex;align-items:center;justify-content:center;height:100vh;margin:0'>"
            f"<div style='text-align:center;max-width:420px'>"
            f"<h2 style='color:{color}'>{'Sucesso' if ok else 'Erro'}</h2>"
            f"<p>{message}</p></div>"
            "<script>setTimeout(function(){window.close();},2500);</script>"
            "</body></html>"
        )
        return HTMLResponse(content=html, status_code=200 if ok else 400)

    @router.get("/api/chartfox/chart/{chart_id}")
    async def chartfox_chart(chart_id: str):
        provider = chart_service.provider("chartfox")
        if not provider or not provider.auth.authenticated():
            raise HTTPException(status_code=401, detail="ChartFox não autenticado")
        client = httpx.AsyncClient(
            timeout=30, headers=DEFAULT_HEADERS, follow_redirects=True
        )
        try:
            real_url = await provider.resolve_url(client, chart_id)
            if not real_url:
                raise HTTPException(status_code=502, detail="Carta indisponível")
            response = await provider.auth.request(client, real_url)
            if response.status_code != 200:
                raise HTTPException(status_code=502, detail="Falha ao baixar a carta")
            content = response.content
            media_type = response.headers.get("content-type", "application/pdf")
        except HTTPException:
            raise
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Falha de rede: {exc}")
        finally:
            await client.aclose()
        return Response(
            content=content,
            media_type=media_type,
            headers={"Cache-Control": "public, max-age=3600"},
        )

    @router.get("/api/airports/search")
    def airports_search(q: str = "", limit: int = 25):
        return {
            "query": q,
            "results": airports.search(q, limit=max(1, min(limit, 50))),
        }

    @router.post("/api/ferry/plan")
    def ferry_plan(body: FerryPlanRequest):
        """Sequência de escalas para traslado — não gera OFP nem rotas de fixos."""
        return plan_ferry(
            airports,
            body.dep,
            body.arr,
            body.autonomy_nm,
            margin_pct=body.margin_pct,
            paved_only=body.paved_only,
            min_runway_ft=body.min_runway_ft,
            international_only=body.international_only,
            avoid_countries=body.avoid_countries,
            tas_kt=body.tas_kt,
            surfaces=body.surfaces,
            fuel_type=body.fuel_type,
        )

    @router.get("/api/airports/{ident}")
    async def airport_detail(
        ident: str,
        response: Response,
        weather_q: bool = True,
        refresh_weather: bool = False,
    ):
        response.headers["Cache-Control"] = "no-store"
        found = airports.get(ident)
        # O ICAO atual e o ident legado do simulador podem ser diferentes para o
        # mesmo aeródromo (ex.: SBNV no AISWEB e SWNV no X-Plane). O cadastro do
        # simulador é indexado pelo ident, então tentamos os dois códigos sem
        # misturar aeródromos diferentes que compartilham o mesmo código.
        local = None
        candidates = []
        for code in [ident] + ([found.get("icao"), found.get("ident")] if found else []):
            code = (code or "").strip().upper()
            if code and code not in candidates:
                candidates.append(code)
        for code in candidates:
            candidate = navdb.find_airport(code)
            if not candidate:
                continue
            if found and found.get("lat") is not None and getattr(candidate, "lat", None) is not None:
                if (abs(float(candidate.lat) - float(found["lat"])) > 0.05 or
                        abs(float(candidate.lon) - float(found["lon"])) > 0.05):
                    continue
            local = candidate
            break
        local_dict = local.to_dict() if local else None
        payload = {
            "ident": ident.upper(),
            "found": bool(found) or bool(local_dict),
            "source": "ourairports" if found else ("navdata" if local_dict else None),
            "local": local_dict,
        }
        if found:
            payload.update(found)
        # Proa magnética de cada cabeceira. O OurAirports só publica a proa
        # verdadeira; a magnética é derivada do WMM-2025 e fica marcada como
        # calculada para não se confundir com um valor publicado na AIP.
        for key in ("runways", "closed_runways"):
            if payload.get(key):
                payload[key] = enrich_runways(
                    payload[key],
                    payload.get("lat"),
                    payload.get("lon"),
                    payload.get("elevation_ft"),
                )
        # Contadores de solo do apt.dat (quando o aeroporto existe no navdata).
        payload["ground"] = (local_dict or {}).get("ground") or {}
        if weather_q:
            icao = payload.get("icao") or ident
            payload["weather"] = await weather.fetch(icao, force=refresh_weather)
            metar = payload["weather"].get("metar") or {}
            roles = (config.get("runways", {}).get("by_icao", {}) or {}).get(icao.upper())
            payload["suggested_runway"] = suggest_runway(
                metar.get("wind_dir"), metar.get("wind_kt"), payload.get("runways") or [],
                roles=roles,
            )
        return payload

    @router.get("/api/airports/{ident}/resources")
    def airport_resources_for(ident: str, response: Response, country: str = "", include: str = "all"):
        """NOTAM e portal AIS da tela Pesquisar."""
        response.headers["Cache-Control"] = "no-store"
        code = airport_resources.norm_icao(ident)
        if not code:
            raise HTTPException(status_code=400, detail="ICAO inválido")
        found = airports.get(ident) if airports else None
        country = str(country or (found or {}).get("iso_country") or "").upper()
        return airport_resources.get_airport_resources(code, country, include=include)

    @router.get("/api/weather/{icao}")
    async def weather_for(
        icao: str,
        response: Response,
        refresh: bool = False,
        metar_only: bool = False,
    ):
        response.headers["Cache-Control"] = "no-store"
        ident = (icao or "").strip().upper()
        if metar_only:
            data = await weather.fetch_metar(ident, force=refresh)
            data["taf"] = None
        else:
            data = await weather.fetch(ident, force=refresh)
        try:
            # Reaproveita o índice OurAirports já carregado no estado da API.
            # A versão anterior tentava instanciar outro banco e falhava em
            # silêncio, deixando o METAR decodificado sem pistas sugeridas.
            ap = airports.get(ident)
            if ap:
                metar = data.get("metar") or {}
                roles = (config.get("runways", {}).get("by_icao", {}) or {}).get(ident)
                data["airport"] = {
                    "ident": ap.get("ident"),
                    "name": ap.get("name"),
                    "city": ap.get("municipality") or ap.get("city"),
                    "region": (ap.get("iso_region") or "").split("-")[-1],
                    "country": ap.get("iso_country"),
                    "lat": ap.get("lat"),
                    "lon": ap.get("lon"),
                    "runways": ap.get("runways") or [],
                }
                if metar:
                    data["suggested_runway"] = suggest_runway(
                        metar.get("wind_dir"), metar.get("wind_kt"), ap.get("runways") or [],
                        roles=roles,
                    )
                else:
                    # Sem observação local não há vento do campo; a pista é
                    # calculada no cartão a partir da estação vizinha, quando
                    # existir, e fica vazia quando não existir.
                    data["suggested_runway"] = []
                if not data.get("metar"):
                    # Estação sem observação atual (ex.: PAML, cujo arquivo NOAA
                    # parou em 2014). Mostra a estação vizinha mais próxima,
                    # sempre rotulada com a distância, em vez de um METAR velho.
                    nearest = await weather.fetch_nearest_metar(
                        ap.get("lat"), ap.get("lon"), exclude=(ident,)
                    )
                    if nearest:
                        data["nearest_station"] = {
                            "icao": nearest.get("station_icao"),
                            "name": nearest.get("station_name"),
                            "distance_km": nearest.get("station_distance_km"),
                            "metar": nearest,
                        }
                        data["error"] = None
        except Exception:
            pass
        if not data.get("metar") and not data.get("taf") and not data.get("nearest_station"):
            data["error"] = data.get("error") or "Sem METAR/TAF para este aeroporto."
        return data

    @router.get("/api/taf/{icao}")
    async def taf_for(icao: str, response: Response, refresh: bool = False):
        response.headers["Cache-Control"] = "no-store"
        ident = (icao or "").strip().upper()
        return await weather.fetch_taf(ident, force=refresh)

    @router.get("/api/simbrief/import")
    async def simbrief_import(username: str = "", userid: str = ""):
        if not config.get("simbrief", {}).get("enabled", True):
            raise HTTPException(status_code=403, detail="Importação do SimBrief desativada")
        username = username or config.get("simbrief", {}).get("username", "")
        userid = userid or config.get("simbrief", {}).get("userid", "")
        try:
            plan = await fetch_plan(username=username, userid=userid)
        except SimBriefError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return {"ok": True, "plan": plan}

    @router.post("/api/simbrief/plans")
    def save_simbrief_plan(body: SavePlanRequest):
        try:
            plan_id = db.save_plan(body.plan)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return {"ok": True, "id": plan_id}

    @router.get("/api/simbrief/plans")
    def list_simbrief_plans(limit: int = 20):
        return {"plans": db.list_plans(limit)}

    @router.get("/api/simbrief/plans/{plan_id}")
    def get_simbrief_plan(plan_id: int):
        entry = db.get_plan(plan_id)
        if entry is None:
            raise HTTPException(status_code=404, detail="Plano não encontrado")
        return {"ok": True, **entry}

    @router.delete("/api/simbrief/plans/{plan_id}")
    def delete_simbrief_plan(plan_id: int):
        if not db.delete_plan(plan_id):
            raise HTTPException(status_code=404, detail="Plano não encontrado")
        return {"ok": True}

    @router.post("/api/airports/update")
    def airports_update():
        stats = airports.load(force=True)
        return {"ok": True, "airports": stats}

    @router.get("/api/license/status")
    def license_status():
        return simnav_license.status()

    @router.post("/api/license/activate")
    def license_activate(body: dict):
        key = ""
        if isinstance(body, dict):
            key = str(body.get("license_key") or body.get("key") or body.get("license") or "").strip()
        # Ativação requer internet: valida no servidor (Render) para registrar
        # o dispositivo e aplicar limite de seats.
        server_result = None
        try:
            import urllib.request, json as _json
            bot_url = str(((config.get("support") or {}).get("bot_url") or "")).strip().rstrip("/")
            if not bot_url:
                bot_url = "https://simnav-bot-1ik4.onrender.com"
            payload = _json.dumps({
                "license_key": key,
                "machine_id": simnav_license.machine_id(),
                "machine_code": simnav_license.machine_code(),
            }).encode("utf-8")
            req = urllib.request.Request(bot_url + "/api/license/activate", data=payload, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=20) as resp:
                server_result = _json.loads(resp.read().decode("utf-8"))
            if not server_result.get("ok"):
                raise ValueError(server_result.get("detail") or "Servidor recusou a ativação.")
        except HTTPException:
            raise
        except Exception as exc:
            msg = str(exc)
            body_detail = None
            status = getattr(exc, "code", None)
            try:
                if hasattr(exc, "read"):
                    body_detail = _json.loads(exc.read().decode("utf-8")).get("detail")
            except Exception:
                body_detail = None
            if body_detail:
                code = 403 if ("dispositivo" in str(body_detail).lower() or "revogada" in str(body_detail).lower()) else 400
                raise HTTPException(status_code=code, detail=str(body_detail)) from exc
            # Endpoint ainda nao publicado / servidor indisponivel: fallback para
            # validação local da assinatura (permite teste antes do deploy do Render).
            if status in (404, 501, 503) or "URLError" in type(exc).__name__ or "timeout" in msg.lower() or "connection" in msg.lower() or "getaddrinfo" in msg.lower():
                server_result = {"ok": True, "offline_fallback": True}
            else:
                raise HTTPException(status_code=400, detail=f"Não foi possível validar a licença online. Verifique sua internet. ({msg})") from exc
        try:
            return {"ok": True, "status": simnav_license.activate(key), "server": server_result}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Não foi possível ativar a licença: {exc}") from exc

    @router.post("/api/license/clear")
    def license_clear(request: Request):
        client = request.client.host if request.client else ""
        if client not in ("127.0.0.1", "::1", "localhost") and not str(client).startswith("127."):
            raise HTTPException(status_code=403, detail="ação permitida apenas no próprio computador")
        simnav_license.clear_license()
        return {"ok": True, "status": simnav_license.status()}

    @router.get("/api/terms")
    def terms_status():
        path = paths.data_path("terms_accepted.json")
        if not path.is_file():
            return {"accepted": False, "version": None, "accepted_at": None}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        return {
            "accepted": bool(data.get("accepted")),
            "version": data.get("version"),
            "accepted_at": data.get("accepted_at"),
        }

    @router.post("/api/terms/accept")
    def terms_accept(body: dict):
        version = str((body or {}).get("version") or "").strip() or None
        data = {
            "accepted": True,
            "version": version,
            "accepted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        path = paths.data_path("terms_accepted.json")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:  # noqa: BLE001 - não impede o uso
            raise HTTPException(status_code=500, detail=f"não foi possível registrar o aceite: {exc}") from exc
        return {"ok": True, **data}

    @router.get("/api/config")
    def get_config():
        return {
            "aircraft": config["aircraft"],
            "telemetry": config["telemetry"],
            "navdata": config["navdata"],
            "updates": config.get("updates", {}),
            "charts": config["charts"],
            "airports": config["airports"],
            "terrain": config.get("terrain", {}),
            "weather": config.get("weather", {}),
            "simbrief": config.get("simbrief", {}),
            "runways": config.get("runways", {}),
            "map": config.get("map", {}),            "perfis": config.get("perfis", []),
            "perfisCfg": config.get("perfisCfg", {}),
            "airac": config.get("airac", {}),
        }

    @router.post("/api/config")
    def update_config(body: ConfigUpdate):
        if body.aircraft:
            config["aircraft"].update(body.aircraft)
        if body.telemetry:
            config["telemetry"].update(body.telemetry)
            if "source" in body.telemetry:
                telemetry.set_source(body.telemetry["source"])
            if "debug" in body.telemetry:
                telemetry.set_debug(body.telemetry["debug"])
        if body.charts:
            charts_in = dict(body.charts)
            custom = charts_in.pop("custom", None)
            for key, value in charts_in.items():
                if isinstance(value, dict) and isinstance(config["charts"].get(key), dict):
                    config["charts"][key].update(value)
                else:
                    config["charts"][key] = value
            if custom is not None:
                merged = config["charts"].setdefault("custom", {})
                merged.update(custom)
            chart_service.refresh(config)
        if body.airports:
            ourairports = config["airports"].setdefault("ourairports", {})
            ourairports.update(body.airports.get("ourairports", body.airports))
            airports.enabled = bool(ourairports.get("enabled", True))
            airports.refresh_days = float(ourairports.get("refresh_days", 30))
        if body.weather:
            config.setdefault("weather", {}).update(body.weather)
            weather.enabled = bool(config["weather"].get("enabled", True))
            weather.cache_seconds = float(config["weather"].get("cache_seconds", 300))
        if body.simbrief:
            config.setdefault("simbrief", {}).update(body.simbrief)
        if body.runways:
            section = config.setdefault("runways", {})
            incoming = dict(body.runways)
            by_icao = incoming.pop("by_icao", None)
            section.update(incoming)
            if by_icao is not None:
                merged = section.setdefault("by_icao", {})
                for key, value in by_icao.items():
                    if value:
                        merged[str(key).upper()] = value
                    else:
                        merged.pop(str(key).upper(), None)
        if body.navdata:
            section = config["navdata"]
            before_paths = (
                section.get("xplane_root"),
                section.get("custom_data_path"),
                section.get("apt_dat_path"),
                section.get("source"),
                section.get("import_dir"),
            )
            section.update(body.navdata)
            resolve_paths(config)
            after_paths = (
                section.get("xplane_root"),
                section.get("custom_data_path"),
                section.get("apt_dat_path"),
                section.get("source"),
                section.get("import_dir"),
            )
            # Recarregar a base inteira custa alguns segundos. Só faz sentido
            # quando os caminhos ou a fonte mudaram; salvar outras preferências
            # não pode segurar o botão Salvar.
            if after_paths != before_paths:
                load_effective(navdb, config)
        if body.terrain:
            section = config.setdefault("terrain", {})
            section.update(body.terrain)
            terrain.configure(
                base=section.get("base", terrain.base_mode),
                base_dir=section.get("base_dir", terrain.base_dir),
                globe_dir=section.get("globe_dir") or None,
                timeout_s=section.get("timeout_s", terrain.timeout_s),
            )
            if section.get("cache_dir"):
                terrain.dir = Path(str(section["cache_dir"]))
        if body.map:
            section = config.setdefault("map", {})
            for key, value in body.map.items():
                if isinstance(value, dict) and isinstance(section.get(key), dict):
                    section[key].update(value)
                else:
                    section[key] = value
        if body.perfis is not None:
            config["perfis"] = body.perfis
        if body.perfisCfg:
            config.setdefault("perfisCfg", {}).update(body.perfisCfg)
        if body.airac:
            config.setdefault("airac", {}).update(body.airac)
        save_config(config)
        return {"ok": True, "config": get_config()}

    # ---------- Camadas meteorológicas gratuitas do mapa de plano ----------
    # Prefixo próprio para não colidir com /api/weather/{icao} (METAR/TAF).

    def parse_coords(raw: str) -> List[float]:
        out: List[float] = []
        for token in (raw or "").split(","):
            token = token.strip()
            if not token:
                continue
            try:
                out.append(float(token))
            except ValueError:
                continue
        return out

    @router.get("/api/plan-weather/radar")
    async def plan_weather_radar():
        return await plan_weather.radar()

    @router.get("/api/plan-weather/significant")
    async def plan_weather_significant():
        return await plan_weather.significant()

    @router.get("/api/plan-weather/tfr")
    async def plan_weather_tfr():
        return await plan_weather.tfr()

    @router.get("/api/plan-weather/gairmet")
    async def plan_weather_gairmet():
        return await plan_weather.gairmet()

    @router.get("/api/plan-weather/fields")
    async def plan_weather_fields(lat: str = "", lon: str = ""):
        return await plan_weather.fields(parse_coords(lat), parse_coords(lon))

    @router.get("/api/plan-weather/wind")
    async def plan_weather_wind(lat: str = "", lon: str = ""):
        return await plan_weather.wind(parse_coords(lat), parse_coords(lon))

    # ------------------------- Caixa preta (gravador de voo) -----------------
    def recorder_or_503():
        if recorder is None:
            raise HTTPException(status_code=503, detail="Gravador de voo indisponível")
        return recorder

    def recorder_filename(meta, ext):
        meta = meta or {}
        info = meta.get("metadata") or {}
        dep = str(info.get("dep") or meta.get("dep") or "XXXX").upper()
        arr = str(info.get("arr") or meta.get("arr") or "XXXX").upper()
        started = str(meta.get("started_at") or "")
        base = f"SimNav-{dep}-{arr}-{started or meta.get('id') or 'voo'}"
        base = re.sub(r"[^A-Za-z0-9_-]+", "-", base).strip("-") or "SimNav-voo"
        return f"{base}.{ext}"

    def recorder_file(flight_id, name, ext, media_type, inline=False):
        service = recorder_or_503()
        try:
            meta = service.get_meta(flight_id)
            service.ensure_artifacts(flight_id)
            body = service.artifact(flight_id, name)
        except KeyError:
            raise HTTPException(status_code=404, detail="Gravação não encontrada")
        disposition = "inline" if inline else "attachment"
        return Response(
            body,
            media_type=media_type,
            headers={
                "Content-Disposition":
                    f'{disposition}; filename="{recorder_filename(meta, ext)}"',
                "Cache-Control": "no-store",
            },
        )

    @router.get("/api/recorder/status")
    def recorder_status():
        return recorder_or_503().status()

    @router.get("/api/recorder/flights")
    def recorder_flights():
        service = recorder_or_503()
        return {"flights": service.summaries(limit=200)}

    @router.get("/api/recorder/flights/{flight_id}")
    def recorder_flight(flight_id: str, max_samples: int = 600):
        service = recorder_or_503()
        try:
            return service.flight_detail(
                flight_id, max_samples=max(1, min(5000, int(max_samples)))
            )
        except KeyError:
            raise HTTPException(status_code=404, detail="Gravação não encontrada")

    @router.post("/api/recorder/start")
    def recorder_start(body: Optional[RecorderStartRequest] = None):
        service = recorder_or_503()
        return service.start((body.metadata if body else None) or {})

    @router.post("/api/recorder/stop")
    def recorder_stop():
        return recorder_or_503().stop()

    @router.delete("/api/recorder/flights/{flight_id}")
    def recorder_delete(flight_id: str):
        service = recorder_or_503()
        try:
            service.delete(flight_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="Gravação não encontrada")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        return {"ok": True}

    @router.get("/api/recorder/flights/{flight_id}/kml")
    def recorder_kml(flight_id: str):
        return recorder_file(
            flight_id, "track.kml", "kml",
            "application/vnd.google-earth.kml+xml",
        )

    @router.get("/api/recorder/flights/{flight_id}/csv")
    def recorder_csv(flight_id: str):
        return recorder_file(flight_id, "track.csv", "csv", "text/csv")

    @router.get("/api/recorder/flights/{flight_id}/report")
    def recorder_report(flight_id: str):
        return recorder_file(
            flight_id, "report.html", "html", "text/html; charset=utf-8", inline=True
        )

    @router.websocket("/ws/telemetry")
    async def ws_telemetry(websocket: WebSocket):
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(telemetry.get_state())
                await asyncio.sleep(0.4)
        except (WebSocketDisconnect, RuntimeError):
            return
        except Exception:
            return

    return router


__all__ = ["build_router", "resolve_point", "chart_links", "deepcopy"]
