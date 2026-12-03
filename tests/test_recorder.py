# Caixa preta: o gravador vive no servidor, grava a telemetria em JSONL e
# gera KML/CSV/relatório. Este teste cobre o serviço e os endpoints HTTP.
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import build_router
from simnav.recorder import (
    FlightRecorder,
    build_csv,
    build_kml,
    build_report_html,
    build_summary,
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

    report = build_report_html(meta, SAMPLES)
    assert "<!DOCTYPE html>" in report
    assert "SBGR" in report and "SBSP" in report
    assert "Perfil de altitude" in report
    assert "3\u00a0500" in report

    csv_text = build_csv(SAMPLES)
    lines = csv_text.splitlines()
    assert lines[0].startswith("time_utc,latitude,longitude")
    assert len(lines) == 3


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

    csv_res = client.get(f"/api/recorder/flights/{flight_id}/csv")
    assert csv_res.status_code == 200
    assert csv_res.text.splitlines()[0].startswith("time_utc")

    report = client.get(f"/api/recorder/flights/{flight_id}/report")
    assert report.status_code == 200
    assert "text/html" in report.headers["content-type"]
    assert "Caixa preta" in report.text

    missing = client.get("/api/recorder/flights/nao-existe")
    assert missing.status_code == 404
    traversal = client.get("/api/recorder/flights/..%2F..")
    assert traversal.status_code == 404

    deleted = client.delete(f"/api/recorder/flights/{flight_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/recorder/flights/{flight_id}").status_code == 404
