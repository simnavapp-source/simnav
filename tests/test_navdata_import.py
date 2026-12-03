"""Base de navegação importada e resolução LAN × offline.

O teste não usa dados licenciados reais: os arquivos são amostras mínimas
com o mesmo cabeçalho dos formatos do X-Plane.
"""
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import build_router
from simnav.navdata import NavDatabase
from simnav.navdata.imported import (
    clear_imported,
    current_cycle,
    cycle_end,
    import_navdata,
    imported_state,
)
from simnav.navdata.source import load_effective, source_status

NAV = """I
1100 Version - data cycle 2612, build 20261201
3 47.43538890 -122.30961110 354 11680 130 19.0 SEA K1 SEATTLE VORTAC
99
"""
FIX = """I
1100 Version - data cycle 2612
46.646819444 -123.722388889 AAYRR KSEA K1 4530263 AAYRR
99
"""
APT = """I
1000 Version - data cycle 2612
1 21 1 0 KBFI Boeing Field King Co Intl
100 29.87 1 0 0.15 0 2 1 13L 47.53801700 -122.30746100 73.15 0.00 2 0 0 1 31R 47.52919200 -122.30000000 110.95 0.00 2 0 0 1
99
"""
OLD_FIX = FIX.replace("2612", "2611")
NOW_2612 = datetime(2026, 12, 3, tzinfo=timezone.utc)


def test_import_detects_cycle_and_expiry(tmp_path: Path):
    base = tmp_path / "imported"
    info = import_navdata(
        base,
        [
            ("earth_nav.dat", NAV.encode()),
            ("earth_fix.dat", FIX.encode()),
            ("apt.dat", APT.encode()),
        ],
        now=NOW_2612,
    )
    assert info["present"] is True
    assert info["cycle"] == "2612"
    assert info["expires_ts"] == cycle_end("2612").timestamp()
    assert info["expired"] is False
    assert current_cycle(NOW_2612) == "2612"
    assert "earth_nav.dat" in info["files"]
    assert "apt.dat" in info["files"]
    assert (base / "earth_nav.dat").is_file()
    assert (base / "imported.json").is_file()


def test_expired_cycle_has_warning(tmp_path: Path):
    base = tmp_path / "imported"
    info = import_navdata(base, [("earth_fix.dat", OLD_FIX.encode())], now=NOW_2612)
    assert info["cycle"] == "2611"
    assert info["expired"] is True
    assert "vencida" in info["message"]
    assert "2612" in info["message"]


def test_import_without_cycle_falls_back_to_28_days(tmp_path: Path):
    base = tmp_path / "imported"
    text = FIX.replace(
        "1100 Version - data cycle 2612", "1100 Version"
    )
    info = import_navdata(base, [("earth_fix.dat", text.encode())], now=NOW_2612)
    assert info["cycle"] == ""
    assert info["expires_ts"] == NOW_2612.timestamp() + 28 * 86400
    assert info["expired"] is False


def test_zip_accepts_custom_data_cifp_and_apt(tmp_path: Path):
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("Custom Data/earth_fix.dat", FIX)
        archive.writestr("Custom Data/CIFP/SBGR.dat", "I\n1100 Version\n99\n")
        archive.writestr("Earth nav data/apt.dat", APT)
        archive.writestr("../fora.dat", "não deve ser extraído")
    info = import_navdata(
        tmp_path / "imported", [("base.zip", payload.getvalue())], now=NOW_2612
    )
    assert info["present"] is True
    assert "earth_fix.dat" in info["files"]
    assert "apt.dat" in info["files"]
    assert "CIFP/SBGR.dat" in info["files"]
    assert not (tmp_path / "fora.dat").exists()


def test_unknown_file_is_rejected(tmp_path: Path):
    try:
        import_navdata(tmp_path / "imported", [("leiame.txt", b"nada")])
    except ValueError as exc:
        assert "Nenhum arquivo" in str(exc)
    else:
        raise AssertionError("arquivo desconhecido deveria ser recusado")


def test_clear_removes_base(tmp_path: Path):
    base = tmp_path / "imported"
    import_navdata(base, [("earth_fix.dat", FIX.encode())], now=NOW_2612)
    assert imported_state(base, now=NOW_2612)["present"] is True
    info = clear_imported(base)
    assert info["present"] is False
    assert not base.exists()


def test_load_effective_prefers_simulator_and_falls_back(tmp_path: Path):
    sim = tmp_path / "sim"
    sim.mkdir()
    (sim / "earth_fix.dat").write_text(FIX, encoding="utf-8")
    (sim / "apt.dat").write_text(APT, encoding="utf-8")
    imported = tmp_path / "imported"
    import_navdata(imported, [("earth_fix.dat", FIX.encode())], now=NOW_2612)
    config = {
        "navdata": {
            "source": "auto",
            "custom_data_path": str(sim),
            "apt_dat_path": str(sim / "apt.dat"),
            "import_dir": str(imported),
        }
    }
    navdb = NavDatabase(cache_dir=str(tmp_path / "cache"))
    load_effective(navdb, config)
    assert navdb.source_kind == "simulator"
    assert navdb.cycle == "2612"

    # Sem base do simulador, a importada assume e o status mostra o vencimento.
    config["navdata"]["custom_data_path"] = None
    config["navdata"]["apt_dat_path"] = None
    navdb2 = NavDatabase(cache_dir=str(tmp_path / "cache2"))
    load_effective(navdb2, config)
    assert navdb2.source_kind == "imported"
    status = source_status(navdb2, config, host="192.168.0.20", now=NOW_2612)
    assert status["effective"] == "imported"
    assert status["remote"] is True
    assert "LAN" in status["label"]
    assert status["expired"] is False


def test_load_effective_falls_back_when_parser_fails(tmp_path: Path, monkeypatch):
    sim = tmp_path / "sim"
    sim.mkdir()
    (sim / "earth_fix.dat").write_text(FIX, encoding="utf-8")
    imported = tmp_path / "imported"
    import_navdata(imported, [("earth_fix.dat", FIX.encode())], now=NOW_2612)
    config = {
        "navdata": {
            "source": "auto",
            "custom_data_path": str(sim),
            "apt_dat_path": None,
            "import_dir": str(imported),
        }
    }
    from simnav.navdata import database as database_module

    real_parse = database_module.parser.parse_fix_file

    def broken(path):
        if str(path).startswith(str(sim)):
            raise OSError("arquivo ilegível")
        return real_parse(path)

    monkeypatch.setattr(database_module.parser, "parse_fix_file", broken)
    navdb = NavDatabase(cache_dir=str(tmp_path / "cache"))
    load_effective(navdb, config)
    assert navdb.source_kind == "imported"
    assert navdb.cycle == "2612"


class DummyTelemetry:
    def status(self):
        return {}


class DummyCharts:
    def provider_status(self):
        return {}


class DummyAirports:
    def stats(self):
        return {}


def _api_client(tmp_path: Path):
    imported = tmp_path / "imported"
    navdb = NavDatabase(cache_dir=str(tmp_path / "cache"))
    config = {
        "navdata": {
            "source": "auto",
            "custom_data_path": None,
            "apt_dat_path": None,
            "import_dir": str(imported),
        },
        "charts": {},
        "terrain": {},
        "weather": {},
        "airports": {},
    }
    state = {
        "navdb": navdb,
        "telemetry": DummyTelemetry(),
        "config": config,
        "charts": DummyCharts(),
        "airports": DummyAirports(),
        "weather": None,
        "db": None,
        "recorder": None,
    }
    app = FastAPI()
    app.include_router(build_router(state))
    return TestClient(app), navdb


def test_import_and_clear_api(tmp_path: Path):
    client, navdb = _api_client(tmp_path)

    response = client.post(
        "/api/navdata/import",
        files=[
            ("files", ("earth_fix.dat", FIX.encode(), "text/plain")),
            ("files", ("apt.dat", APT.encode(), "text/plain")),
        ],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["imported"]["present"] is True
    assert body["imported"]["cycle"] == "2612"
    assert body["source"]["effective"] == "imported"
    assert navdb.source_kind == "imported"

    source = client.get("/api/navdata/source")
    assert source.status_code == 200
    assert source.json()["effective"] == "imported"
    assert source.json()["imported"]["cycle"] == "2612"

    status = client.get("/api/status")
    assert status.status_code == 200
    assert status.json()["navdata_source"]["effective"] == "imported"
    assert status.json()["navdata_paths"]["import_dir"].endswith("imported")

    cleared = client.post("/api/navdata/import/clear")
    assert cleared.status_code == 200
    assert cleared.json()["source"]["imported"]["present"] is False
    assert navdb.source_kind == "none"


def test_import_api_rejects_unknown_file(tmp_path: Path):
    client, _ = _api_client(tmp_path)
    response = client.post(
        "/api/navdata/import",
        files=[("files", ("leiame.txt", b"nada", "text/plain"))],
    )
    assert response.status_code == 400
    assert "Nenhum arquivo" in response.json()["detail"]


def test_imported_metadata_is_json(tmp_path: Path):
    base = tmp_path / "imported"
    import_navdata(base, [("earth_fix.dat", FIX.encode())], now=NOW_2612)
    meta = json.loads((base / "imported.json").read_text(encoding="utf-8"))
    assert meta["provider"] == "user"
    assert meta["source"] == "manual"
    assert meta["cycle"] == "2612"
