import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import __version__
from .airports import AirportDatabase
from .api.routes import build_router
from .api.support_routes import build_support_router
from .charts import ChartService
from .navdata import NavDatabase
from .navdata.source import load_effective
from .paths import resource_path
from .recorder import FlightRecorder
from .storage import Database
from .telemetry import TelemetryManager
from .weather import WeatherClient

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
        await asyncio.to_thread(_load_navdata, navdb, config)
        await asyncio.to_thread(_load_airports, airports)
        telemetry.start()
        recorder.start_service()
        try:
            yield
        finally:
            recorder.shutdown()
            telemetry.stop()
            await weather.aclose()

    app = FastAPI(title="SimNav", version=__version__, lifespan=lifespan)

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

    app.state.simnav = state
    app.include_router(build_router(state))
    app.include_router(build_support_router(state))
    if STATIC_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
    return app
