import asyncio
import logging
import mimetypes
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import __version__
from . import license as simnav_license
from .airports import AirportDatabase
from .api.routes import build_router
from .api.support_routes import build_support_router
from .chart_tiles_pack import TilePack, build_tile_router
from .charts import ChartService
from .navdata import NavDatabase
from .navdata.source import load_effective
from .paths import resource_path
from .recorder import FlightRecorder
from .storage import Database
from .telemetry import TelemetryManager
from .weather import WeatherClient

# O pacote de cartas usa WebP; o registro padrão do Windows/Python pode não
# conhecer a extensão e servir application/octet-stream.
mimetypes.add_type("image/webp", ".webp")

STATIC_DIR = Path(__file__).parent / "static"
if not STATIC_DIR.is_dir():
    STATIC_DIR = resource_path("simnav", "static")


def _load_navdata(navdb, config):
    # LAN/servidor é o padrão; a base importada é o fallback offline. A
    # resolução e o aviso de ciclo vencido ficam em navdata.source.
    return load_effective(navdb, config)


def _load_airports(airports):
    return airports.load()


def create_app(config, request_restart=None, control_token=None):
    # Instalação empacotada: os tiles vivem em um único tiles.pack. Em
    # desenvolvimento o diretório de PNGs continua sendo servido pelo mount.
    chart_tiles = TilePack(STATIC_DIR / "chart_tiles")
    navdb = NavDatabase(cache_dir=str(Path("cache")))
    telemetry = TelemetryManager(config)
    charts = ChartService(config)
    airports = AirportDatabase(cache_dir=str(Path("cache")),
                               config=config.get("airports", {}).get("ourairports", {}))
    weather = WeatherClient(config.get("weather", {}))
    db = Database(config.get("storage", {}).get("db_path", "simnav.db"))
    recorder = FlightRecorder(telemetry, config, navdb=navdb, airports=airports)
    state = {
        "navdb": navdb,
        "telemetry": telemetry,
        "config": config,
        "charts": charts,
        "airports": airports,
        "weather": weather,
        "db": db,
        "recorder": recorder,
        # O launcher injeta a função que encerra a janela/backend para aplicar
        # uma atualização já baixada. Sem launcher fica None.
        "request_restart": request_restart,
        # Token usado pelo launcher para encerrar o backend de forma graciosa.
        "control_token": control_token,
    }

    @asynccontextmanager
    async def lifespan(app):
        # As duas bases são independentes: carregar em paralelo corta o tempo de
        # abertura no primeiro uso (a base fria leva dezenas de segundos).
        started = time.perf_counter()
        timings = {}

        async def timed(label, fn, *args):
            begin = time.perf_counter()
            result = await asyncio.to_thread(fn, *args)
            timings[label] = time.perf_counter() - begin
            return result

        jobs = [
            timed("navdata", _load_navdata, navdb, config),
            timed("airports", _load_airports, airports),
        ]
        if chart_tiles.available:
            jobs.append(timed("tiles", chart_tiles.load))
        await asyncio.gather(*jobs)
        logging.getLogger("uvicorn.error").info(
            "Startup: bases em %.2fs (%s)",
            time.perf_counter() - started,
            ", ".join(f"{k}={v:.2f}s" for k, v in sorted(timings.items())),
        )
        telemetry.start()
        recorder.start_service()
        try:
            yield
        finally:
            recorder.shutdown()
            telemetry.stop()
            await weather.aclose()
            chart_tiles.close()

    app = FastAPI(title="SimNav", version=__version__, lifespan=lifespan)

    @app.middleware("http")
    async def license_gate(request, call_next):
        # Sem licença: modo leitura. Permite abrir a interface e consultar
        # status/ativação, mas bloqueia operações de uso.
        path = request.url.path or "/"
        method = (request.method or "GET").upper()
        if method in ("GET", "HEAD", "OPTIONS"):
            return await call_next(request)
        allowed_prefixes = (
            "/api/license/",
            "/api/terms/",
            "/api/app/update",
            "/api/app/shutdown",
            "/api/support/report",
        )
        allowed_exact = {
            "/api/config",  # salvar config local
        }
        if path in allowed_exact or any(path.startswith(p) for p in allowed_prefixes):
            return await call_next(request)
        # Arquivos estáticos já foram tratados pelo mount em GET; POSTs fora da API não existem.
        if not path.startswith("/api/"):
            return await call_next(request)
        try:
            st = simnav_license.status()
        except Exception:
            st = {"can_use": False, "message": "Não foi possível validar a licença."}
        if st.get("can_use"):
            return await call_next(request)
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=403, content={
            "detail": st.get("message") or "Ative uma licença para usar o SimNav.",
            "code": "LICENSE_REQUIRED",
            "license": st,
        })

    @app.middleware("http")
    async def cache_chart_tiles(request, call_next):
        # As URLs dos tiles carregam o token do manifesto; por isso o conteúdo
        # pode ser cacheado para sempre e o navegador não revalida a cada pan.
        response = await call_next(request)
        parts = request.url.path.split("/")
        is_tile = (
            len(parts) == 6
            and parts[1] == "chart_tiles"
            and parts[5].endswith((".webp", ".png"))
        )
        if is_tile and response.status_code in (200, 304):
            response.headers.setdefault(
                "Cache-Control", "public, max-age=31536000, immutable"
            )
        return response

    @app.middleware("http")
    async def no_cache_app_assets(request, call_next):
        # app.js/style.css mudam com cada correção; evitar que um navegador
        # (ou tablet) continue usando uma versão antiga depois do reload.
        response = await call_next(request)
        if request.url.path in {
            "/", "/index.html", "/app.js", "/style.css",
            "/support.js", "/support.css",
        }:
            response.headers["Cache-Control"] = "no-store"
        return response

    logging.getLogger("uvicorn.error").info(
        "Cartas: pacote=%s (available=%s, static=%s, cwd=%s)",
        chart_tiles.root, chart_tiles.available, STATIC_DIR, Path.cwd(),
    )

    @app.get("/health")
    def health():
        # Sonda barata usada por clientes/monitoramento; não toca nas bases.
        return {"ok": True, "version": __version__}

    @app.get("/api/app/paths")
    def app_paths():
        # Diagnóstico de suporte: confirma de onde o processo empacotado está
        # lendo o static e se o tiles.pack foi encontrado.
        probe = chart_tiles.read("wac/10/379/581") if chart_tiles.available else None
        index = chart_tiles.load() if chart_tiles.available else {}
        return {
            "static_dir": str(STATIC_DIR),
            "chart_root": str(chart_tiles.root),
            "available": chart_tiles.available,
            "pack": chart_tiles.pack_path.is_file(),
            "index": chart_tiles.index_path.is_file(),
            "entries": len(index),
            "probe_bytes": len(probe or b""),
            "probe_head": (probe or b"")[:4].hex(),
            "cwd": str(Path.cwd()),
        }

    app.state.simnav = state
    app.include_router(build_router(state))
    app.include_router(build_support_router(state))
    if chart_tiles.available:
        # Antes do mount: o tile sai do arquivo único, com cache imutável.
        app.include_router(build_tile_router(chart_tiles))
    if STATIC_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
    return app
