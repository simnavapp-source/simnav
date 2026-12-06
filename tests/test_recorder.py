# Flight Data Recorder (FDR): o gravador vive no servidor, grava em JSONL e
# gera KML/CSV/relatório. Este teste cobre o serviço e os endpoints HTTP.
import json
import time
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import build_router
from simnav.recorder import (
    FlightRecorder,
    build_csv,
    build_kml,
    build_report_html,
    build_summary,
    find_touchdown,
)

SAMPLES = [
    {
        "t": 1000.0, "lat": -15.0, "lon": -47.0, "alt": 3000.0, "agl": 500.0,
        "ias": 180.0, "gs": 100.0, "vs": 500.0, "hdg": 90.0, "fuel": 500.0,
        "ff": 800.0, "oat": 12.5,
    },
    {
        "t": 1060.0, "lat": -15.1, "lon": -47.1, "alt": 3500.0, "agl": 800.0,
        "ias": 190.0, "gs": 120.0, "vs": 800.0, "hdg": 95.0, "fuel": 470.0,
        "ff": 790.0, "oat": 10.0,
    },
]


class FakeTelemetry:
    def __init__(self):
        self.step = 0

    def get_state(self):
        self.step += 1
        return {
            "connected": True,
            "latitude": -15.0 + self.step * 0.01,
            "longitude": -47.0 + self.step * 0.01,
            "altitude_msl_ft": 2000 + self.step * 100,
            "altitude_agl_ft": 600 + self.step * 50,
            "indicated_airspeed_kt": 180,
            "groundspeed_kt": 190,
            "vertical_speed_fpm": 700,
            "heading_mag_deg": 90,
            "fuel_total_kg": 500 - self.step,
            "fuel_flow_kg_h": 800,
            "outside_temp_c": 15,
            "on_ground": False,
        }


def test_summary_and_kml():
    meta = {"dep": "SBGR", "arr": "SBSP", "started_ts": 1000.0, "finished_ts": 1060.0}
    summary = build_summary(SAMPLES, meta)
    assert summary["duration_s"] == 60.0
    assert summary["distance_nm"] > 8.0
    assert summary["max_alt_ft"] == 3500.0
    assert summary["min_alt_ft"] == 3000.0
    assert summary["fuel_used_kg"] == 30.0
    assert summary["sample_count"] == 2

    meta["summary"] = summary
    kml = build_kml(meta, SAMPLES)
    assert kml.count("<when>") == 2
    assert kml.count("<gx:coord>") == 2
    assert "-47.100000 -15.100000 1066.8" in kml
    assert "SBGR" in kml and "SBSP" in kml
    # gx:Track precisa de gx:altitudeMode; antes o Google Earth colava no solo.
    assert "<gx:altitudeMode>absolute</gx:altitudeMode>" in kml
    assert 'id="simnavCurtain"' in kml and "<Polygon>" in kml
    assert 'id="simnavBand0"' in kml and "<Folder>" in kml

    report = build_report_html(meta, SAMPLES)
    assert "<!DOCTYPE html>" in report
    assert "SBGR" in report and "SBSP" in report
    assert "Perfil de altitude" in report
    assert "3\u00a0500" in report
    assert "Trajetória" in report and 'class="route-map"' in report
    assert "<svg" in report
    assert 'class="record-grid"' in report and 'id="hide-telemetry"' in report

    csv_text = build_csv(SAMPLES)
    lines = csv_text.splitlines()
    assert lines[0].startswith("time_utc,latitude,longitude")
    assert lines[0].endswith(",on_ground,touchdown")
    assert len(lines) == 3


def test_date_line_route_is_split_and_continuous():
    """UHMA→PAOM cruza ±180°: KML/relatório não devem dar a volta no mundo."""
    from simnav.recorder import _antimeridian_segments, _continuous_lon_rows

    samples = [
        {"t": 0.0, "lat": 64.7, "lon": 179.0, "alt": 30000.0},
        {"t": 30.0, "lat": 64.7, "lon": 179.9, "alt": 30000.0},
        {"t": 60.0, "lat": 64.7, "lon": -179.9, "alt": 30000.0},
        {"t": 90.0, "lat": 64.7, "lon": -179.0, "alt": 30000.0},
    ]
    segments = _antimeridian_segments(samples)
    assert len(segments) == 2
    assert abs(segments[0][-1]["lon"] - 180.0) < 1e-6
    assert abs(segments[1][0]["lon"] + 180.0) < 1e-6
    for segment in segments:
        for before, after in zip(segment, segment[1:]):
            assert abs(after["lon"] - before["lon"]) <= 180.0

    continuous = _continuous_lon_rows(samples)
    assert abs(continuous[2]["lon"] - 180.1) < 1e-6

    meta = {
        "metadata": {"dep": "UHMA", "arr": "PAOM"},
        "started_ts": 0.0,
        "finished_ts": 90.0,
    }
    kml = build_kml(meta, samples)
    assert kml.count("<gx:Track>") == 2
    assert "180.000000" in kml
    assert "-180.000000" in kml
    report = build_report_html(meta, samples)
    assert "Trajetória" in report and "<svg" in report


TOUCHDOWN_SAMPLES = [
    {
        "t": 1000.0, "lat": -23.43, "lon": -46.47, "alt": 1200.0, "agl": 300.0,
        "ias": 140.0, "gs": 145.0, "vs": -700.0, "hdg": 95.0, "pitch": 3.0,
        "roll": 0.5, "wind_dir": 110.0, "wind_spd": 12.0, "onground": 0,
    },
    {
        "t": 1001.0, "lat": -23.431, "lon": -46.471, "alt": 900.0, "agl": 20.0,
        "ias": 135.0, "gs": 138.0, "vs": -650.0, "hdg": 95.0, "pitch": 2.0,
        "roll": 0.3, "wind_dir": 112.0, "wind_spd": 11.0, "onground": 0,
    },
    {
        "t": 1001.3, "lat": -23.4312, "lon": -46.4711, "alt": 887.0, "agl": 0.0,
        "ias": 132.0, "gs": 135.0, "vs": 0.0, "hdg": 95.0, "pitch": -1.0,
        "roll": 0.0, "wind_dir": 112.0, "wind_spd": 11.0, "onground": 1,
        "touchdown": 1,
    },
]


class TouchdownTelemetry:
    def __init__(self):
        self.step = 0

    def get_state(self):
        self.step += 1
        return {
            "latitude": -23.43 - self.step * 0.0001,
            "longitude": -46.47 - self.step * 0.0001,
            "altitude_msl_ft": 1200 - self.step * 100,
            "indicated_airspeed_kt": 140,
            "groundspeed_kt": 145,
            "vertical_speed_fpm": -700,
            "heading_mag_deg": 95,
            "wind_direction_deg": 110,
            "wind_speed_kt": 12,
            "on_ground": self.step > 1,
        }


def test_touchdown_details():
    meta = {
        "dep": "SBGR", "arr": "SBSP", "started_ts": 1000.0, "finished_ts": 1010.0,
        "metadata": {"dep": "SBGR", "arr": "SBSP"},
    }
    summary = build_summary(TOUCHDOWN_SAMPLES, meta)
    touchdown = summary["touchdown"]
    assert touchdown is not None
    assert touchdown["airport"] == "SBSP"
    assert touchdown["at"] == "1970-01-01T00:16:41Z"
    assert touchdown["vs_fpm"] == -650.0
    assert touchdown["wind_dir_deg"] == 112.0
    assert touchdown["wind_speed_kt"] == 11.0
    assert touchdown["ias_kt"] == 135.0

    meta["summary"] = summary
    kml = build_kml(meta, TOUCHDOWN_SAMPLES)
    assert "Pouso" in kml and "SBSP" in kml
    assert "VS -650 fpm" in kml
    report = build_report_html(meta, TOUCHDOWN_SAMPLES)
    assert "Pouso" in report and "Razão vertical" in report
    assert 'class="landing-card"' in report and 'id="hide-telemetry"' in report
    assert "SBSP" in report
    csv_text = build_csv(TOUCHDOWN_SAMPLES)
    assert csv_text.strip().splitlines()[-1].endswith(",1,1")

    fake_navdb = SimpleNamespace(airports=[
        SimpleNamespace(icao="SBSP", name="Congonhas", lat=-23.431, lon=-46.471),
        SimpleNamespace(icao="SBGR", name="Guarulhos", lat=-23.43, lon=-46.47),
    ])
    fallback = find_touchdown(TOUCHDOWN_SAMPLES, {"metadata": {}},
                              navdb=fake_navdb)
    assert fallback is not None
    assert fallback["airport"] == "SBSP"
    assert fallback["airport_name"] == "Congonhas"
    assert fallback["airport_distance_nm"] < 1.0


def test_report_reads_nested_metadata_and_airports():
    fake_navdb = SimpleNamespace(airports=[
        SimpleNamespace(icao="SBGR", name="Guarulhos", lat=-23.43, lon=-46.47,
                        elevation_ft=2461, runways=[]),
        SimpleNamespace(icao="SBSP", name="Congonhas", lat=-23.431, lon=-46.471,
                        elevation_ft=2631, runways=[]),
    ])
    meta = {
        "id": "20261203-090000-SBGR-SBSP",
        "status": "interrupted",
        "started_ts": 1000.0,
        "finished_ts": 1060.0,
        "metadata": {
            "dep": "SBGR", "arr": "SBSP", "flight_number": "G3 1234",
            "aircraft_type": "B738", "aircraft_reg": "PR-GXY",
            "operator": "GOL", "source": "msfs", "airac": "2612",
        },
    }
    summary = build_summary(SAMPLES, meta, navdb=fake_navdb)
    meta["summary"] = summary
    report = build_report_html(meta, SAMPLES)
    assert "B738" in report and "PR-GXY" in report and "G3 1234" in report
    assert "Guarulhos" in report and "Congonhas" in report
    assert "Decolagem (UTC)" in report and "Pouso (UTC)" in report
    assert "Flight Data Recorder (FDR)" in report and "Caixa preta" not in report
    assert 'class="header-meta"' in report and 'class="airport-grid"' in report
    assert report.count('class="airport-card"') == 2
    assert "Interrompido" in report
    assert "interrompida antes do pouso" in report
    kml = build_kml(meta, SAMPLES)
    assert "SBGR → SBSP" in kml and "B738" in kml and "PR-GXY" in kml


def test_touchdown_identifies_runway_by_heading():
    fake_navdb = SimpleNamespace(airports=[
        SimpleNamespace(
            icao="SBSP", name="Congonhas", lat=-23.431, lon=-46.471,
            elevation_ft=2631,
            runways=[
                SimpleNamespace(ident="10", lat=-23.431, lon=-46.471,
                                heading_true=100.0),
                SimpleNamespace(ident="28", lat=-23.430, lon=-46.469,
                                heading_true=280.0),
            ],
        ),
    ])
    touchdown = find_touchdown(
        TOUCHDOWN_SAMPLES, {"metadata": {"arr": "SBSP"}}, navdb=fake_navdb
    )
    assert touchdown is not None
    assert touchdown["ident"] == "10"
    assert touchdown["airport_name"] == "Congonhas"
    assert touchdown["oat_c"] is None


def test_auto_stop_after_landing(tmp_path: Path):
    recorder = FlightRecorder(
        TouchdownTelemetry(),
        {"recorder": {
            "dir": str(tmp_path / "recordings"), "sample_hz": 10,
            "landing_stop_s": 5,
        }},
    )
    started = recorder.start({"dep": "SBGR", "arr": "SBSP"})
    flight_id = started["status"]["id"]
    rec = recorder._active
    rec["last_sample"] = 0.0
    recorder._tick(rec)  # ainda no ar
    rec["last_sample"] = 0.0
    recorder._tick(rec)  # toque: marca touchdown e inicia a espera
    assert recorder._active is rec
    rec["landing_at"] = time.time() - 6
    recorder._tick(rec)  # pouso assentado: encerra sozinho
    assert recorder._active is None
    meta = recorder.get_meta(flight_id)
    assert meta["status"] == "finished"
    assert meta["summary"]["touchdown"] is not None
    assert (tmp_path / "recordings" / flight_id / "report.html").is_file()


class AirborneTelemetry:
    def get_state(self):
        return {
            "connected": True,
            "latitude": -15.0, "longitude": -47.0,
            "altitude_msl_ft": 3000, "altitude_agl_ft": 900,
            "indicated_airspeed_kt": 180, "groundspeed_kt": 190,
            "vertical_speed_fpm": 0, "heading_mag_deg": 90,
            "fuel_total_kg": 500, "on_ground": False,
        }


def test_recent_airborne_recording_resumes(tmp_path: Path):
    root = tmp_path / "recordings"
    folder = root / "20261203-120000-SBGR-SBSP"
    folder.mkdir(parents=True)
    now = time.time()
    samples = [
        dict(SAMPLES[0], t=now - 30),
        dict(SAMPLES[1], t=now - 20),
    ]
    meta = {
        "id": folder.name, "status": "recording", "started_ts": now - 600,
        "started_at": "", "finished_ts": None, "finished_at": "",
        "metadata": {"dep": "SBGR", "arr": "SBSP", "aircraft_type": "B738"},
        "sample_count": len(samples), "summary": None,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with open(folder / "flight.jsonl", "w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample) + "\n")
    recorder = FlightRecorder(
        AirborneTelemetry(), {"recorder": {"dir": str(root), "sample_hz": 10}}
    )
    recorder.prepare_resume()
    assert recorder._resume is not None
    recorder._try_resume()
    assert recorder._active is not None
    assert recorder._active["id"] == folder.name
    recorder._sample(recorder._active)
    stopped = recorder.stop()
    assert stopped["flight"]["status"] == "finished"
    assert stopped["flight"]["sample_count"] >= 3
    assert recorder.get_meta(folder.name)["resume_count"] == 1


def test_old_interrupted_recording_is_finalized(tmp_path: Path):
    root = tmp_path / "recordings"
    folder = root / "20261203-120000-SBGR-SBSP"
    folder.mkdir(parents=True)
    samples = [dict(SAMPLES[0], t=time.time() - 7200),
               dict(SAMPLES[1], t=time.time() - 7100)]
    meta = {
        "id": folder.name, "status": "recording", "started_ts": time.time() - 7200,
        "started_at": "", "finished_ts": None, "finished_at": "",
        "metadata": {"dep": "SBGR", "arr": "SBSP"}, "sample_count": 2,
        "summary": None,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with open(folder / "flight.jsonl", "w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample) + "\n")
    recorder = FlightRecorder(None, {"recorder": {"dir": str(root)}})
    recorder.prepare_resume()
    assert recorder._resume is None
    assert recorder.get_meta(folder.name)["status"] == "interrupted"


def test_old_report_is_regenerated_on_demand(tmp_path: Path):
    root = tmp_path / "recordings"
    folder = root / "20261203-090000-SBGR-SBSP"
    folder.mkdir(parents=True)
    meta = {
        "id": folder.name, "status": "interrupted",
        "started_ts": 1000.0, "started_at": "1970-01-01T00:16:40Z",
        "finished_ts": 1060.0, "finished_at": "",
        "metadata": {
            "dep": "SBGR", "arr": "SBSP", "flight_number": "G3 1234",
            "aircraft_type": "B738", "aircraft_reg": "PR-GXY",
        },
        "sample_count": 2, "summary": None,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with open(folder / "flight.jsonl", "w", encoding="utf-8") as handle:
        for sample in SAMPLES:
            handle.write(json.dumps(sample) + "\n")
    (folder / "report.html").write_text("<html>antigo</html>", encoding="utf-8")
    recorder = FlightRecorder(None, {"recorder": {"dir": str(root)}})
    recorder.ensure_artifacts(folder.name)
    report = (folder / "report.html").read_text(encoding="utf-8")
    assert "antigo" not in report
    assert "B738" in report and "PR-GXY" in report
    assert recorder.get_meta(folder.name)["artifacts_version"] >= 2
    assert (folder / "track.kml").is_file()


def test_touchdown_transition_is_flagged(tmp_path: Path):
    recorder = FlightRecorder(
        TouchdownTelemetry(),
        {"recorder": {"dir": str(tmp_path / "recordings"), "sample_hz": 10}},
        navdb=SimpleNamespace(airports=[
            SimpleNamespace(icao="SBSP", name="Congonhas", lat=-23.431, lon=-46.471),
        ]),
    )
    started = recorder.start({"dep": "SBGR", "arr": "SBSP"})
    flight_id = started["status"]["id"]
    rec = recorder._active
    rec["last_sample"] = 0.0
    recorder._tick(rec)  # primeira amostra: ainda no ar
    rec["last_sample"] = 0.0
    recorder._tick(rec)  # transição para o solo: amostra marcada
    stopped = recorder.stop()
    touchdown = stopped["flight"]["summary"]["touchdown"]
    assert touchdown is not None
    assert touchdown["airport"] == "SBSP"
    assert touchdown["vs_fpm"] == -700.0
    assert touchdown["at"]
    meta = recorder.get_meta(flight_id)
    assert meta["status"] == "finished"
    assert (tmp_path / "recordings" / flight_id / "report.html").is_file()


def test_interrupted_recording_is_recovered(tmp_path: Path):
    root = tmp_path / "recordings"
    folder = root / "20261203-120000-SBGR-SBSP"
    folder.mkdir(parents=True)
    meta = {
        "id": folder.name, "status": "recording", "started_ts": 1000.0,
        "started_at": "", "finished_ts": None, "finished_at": "",
        "metadata": {"dep": "SBGR", "arr": "SBSP"}, "sample_count": 0,
        "summary": None,
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    with open(folder / "flight.jsonl", "w", encoding="utf-8") as handle:
        for sample in TOUCHDOWN_SAMPLES:
            handle.write(json.dumps(sample) + "\n")
    recorder = FlightRecorder(None, {"recorder": {"dir": str(root)}})
    recorder.recover_interrupted()
    recovered = recorder.get_meta(folder.name)
    assert recovered["status"] == "interrupted"
    assert recovered["sample_count"] == 3
    assert recovered["summary"]["touchdown"] is not None
    assert (folder / "track.kml").is_file()
    assert (folder / "report.html").is_file()


def test_recorder_lifecycle(tmp_path: Path):
    telemetry = FakeTelemetry()
    recorder = FlightRecorder(
        telemetry, {"recorder": {"dir": str(tmp_path / "recordings"), "sample_hz": 10}}
    )
    started = recorder.start({"dep": "sbgr", "arr": "sbsp", "aircraft_type": "B738"})
    assert started["ok"] and started["status"]["recording"]
    flight_id = started["status"]["id"]
    assert recorder._active is not None
    for _ in range(3):
        recorder._sample(recorder._active)
    stopped = recorder.stop()
    assert stopped["flight"]["status"] == "finished"
    assert stopped["flight"]["sample_count"] == 3
    assert stopped["flight"]["summary"]["sample_count"] == 3

    folder = tmp_path / "recordings" / flight_id
    assert (folder / "flight.jsonl").is_file()
    assert (folder / "track.kml").is_file()
    assert (folder / "track.csv").is_file()
    assert (folder / "report.html").is_file()

    status = recorder.status()
    assert not status["recording"]
    assert status["recent"][0]["id"] == flight_id
    assert recorder.get_meta(flight_id)["metadata"]["dep"] == "SBGR"

    assert recorder.delete(flight_id) is True
    assert not folder.exists()


def test_recorder_api(tmp_path: Path):
    telemetry = FakeTelemetry()
    recorder = FlightRecorder(
        telemetry, {"recorder": {"dir": str(tmp_path / "recordings"), "sample_hz": 10}}
    )
    state = {
        "navdb": None,
        "telemetry": telemetry,
        "config": {"navdata": {}, "charts": {}, "terrain": {}, "weather": {}},
        "charts": None,
        "airports": None,
        "weather": None,
        "db": None,
        "recorder": recorder,
    }
    app = FastAPI()
    app.include_router(build_router(state))
    client = TestClient(app)

    start = client.post(
        "/api/recorder/start",
        json={"metadata": {"dep": "SBGR", "arr": "SBSP", "aircraft_reg": "PR-GXY"}},
    )
    assert start.status_code == 200
    flight_id = start.json()["status"]["id"]
    for _ in range(4):
        recorder._sample(recorder._active)

    live = client.get("/api/recorder/status")
    assert live.json()["recording"] is True
    assert live.json()["samples"] == 4

    detail = client.get(f"/api/recorder/flights/{flight_id}")
    assert detail.status_code == 200
    assert detail.json()["meta"]["status"] == "recording"
    assert detail.json()["total_samples"] == 4

    stop = client.post("/api/recorder/stop")
    assert stop.status_code == 200
    assert stop.json()["flight"]["summary"]["sample_count"] == 4

    flights = client.get("/api/recorder/flights").json()["flights"]
    assert flights[0]["id"] == flight_id
    assert flights[0]["dep"] == "SBGR"

    kml = client.get(f"/api/recorder/flights/{flight_id}/kml")
    assert kml.status_code == 200
    assert b"<gx:Track>" in kml.content
    assert "attachment" in kml.headers["content-disposition"]
    assert "SBGR-SBSP" in kml.headers["content-disposition"]

    csv_res = client.get(f"/api/recorder/flights/{flight_id}/csv")
    assert csv_res.status_code == 200
    assert csv_res.text.splitlines()[0].startswith("time_utc")

    report = client.get(f"/api/recorder/flights/{flight_id}/report")
    assert report.status_code == 200
    assert "text/html" in report.headers["content-type"]
    assert "Flight Data Recorder (FDR)" in report.text

    missing = client.get("/api/recorder/flights/nao-existe")
    assert missing.status_code == 404
    traversal = client.get("/api/recorder/flights/..%2F..")
    assert traversal.status_code == 404

    deleted = client.delete(f"/api/recorder/flights/{flight_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/recorder/flights/{flight_id}").status_code == 404
