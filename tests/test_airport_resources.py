import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav import airport_resources as ar
from simnav.api.routes import build_router


@pytest.fixture(autouse=True)
def clean_cache():
    ar.clear_cache()
    yield
    ar.clear_cache()


def test_norm_icao_and_portal_br():
    assert ar.norm_icao(" sb-gr ") == "SBGR"
    portal = ar.portal_for("BR", "SBGR")
    assert portal["name"] == "AISWEB · DECEA"
    assert "codigo=SBGR" in portal["url"]
    assert portal["country"] == "Brasil"


def test_configure_allows_local_aisweb_credentials():
    original_key, original_pass = ar.AISWEB_KEY, ar.AISWEB_PASS
    try:
        ar.configure({"apiKey": "minha-chave", "apiPass": "minha-senha"})
        assert ar.AISWEB_KEY == "minha-chave"
        assert ar.AISWEB_PASS == "minha-senha"
    finally:
        ar.AISWEB_KEY, ar.AISWEB_PASS = original_key, original_pass


def test_portal_unknown_country_falls_back_to_eurocontrol():
    portal = ar.portal_for("XX", "XXXX")
    assert portal["fallback"] is True
    assert "eurocontrol" in portal["url"]


def test_portal_inferred_from_icao_for_heathrow():
    portal = ar.portal_for("", "EGLL")
    assert portal["name"] == "NATS UK AIS"
    assert portal["country"] == "Reino Unido"
    assert portal["iso_country"] == "GB"


def test_aisweb_notam_normalization(monkeypatch):
    xml = """<?xml version="1.0"?>
    <aisweb><notam>
      <item id="1"><n>F7309/26</n><tp>NOTAMN</tp><dt>2026-12-03 23:01:00</dt>
        <e>AD SUSPENSAS AS OPS</e><cod>QFAXX</cod><loc>SBGR</loc><b>2612070000</b><c>2612112359</c></item>
      <item id="2"><n>F5317/26</n><tp>NOTAMR</tp><dt>2026-09-08 22:46:00</dt>
        <e>OBST MONTADO</e><cod>QOBCE</cod><loc>SBGR</loc></item>
    </notam></aisweb>"""
    monkeypatch.setattr(ar, "_http_get", lambda url: xml)
    result = ar.fetch_notams("SBGR", "BR")
    assert result["source"] == "AISWEB/DECEA"
    assert result["total"] == 2
    assert result["latest"]["number"] == "F7309/26"
    assert result["latest"]["text"] == "AD SUSPENSAS AS OPS"
    assert "i=notam" in result["source_url"]


def test_amenai_notam_fallback_for_international_airport(monkeypatch):
    payload = {
        "data": {
            "summary": {"total_notams": 2},
            "notams": [
                {"number": "A4239/26", "type": "N", "description": "CRANE OPR", "simple_description": "Crane", "validity": "From ..."},
                {"number": "A4550/26", "type": "N", "description": "UAS OPR", "validity": "From ..."},
            ],
        }
    }
    monkeypatch.setattr(ar, "_http_get", lambda url: json.dumps(payload))
    result = ar.fetch_notams("EGLL", "GB")
    assert result["source"] == "NOTAM Briefer (feed FAA)"
    assert result["latest"]["number"] == "A4550/26"
    assert result["official"] is False


def test_aisweb_failure_falls_back_to_amenai(monkeypatch):
    payload = {"data": {"summary": {"total_notams": 1}, "notams": [
        {"number": "J0948/26", "type": "N", "description": "OBST", "validity": "From ..."},
    ]}}

    def fake_get(url):
        if "decea" in url:
            raise RuntimeError("AISWEB fora do ar")
        return json.dumps(payload)

    monkeypatch.setattr(ar, "_http_get", fake_get)
    result = ar.fetch_notams("SBGR", "BR")
    assert result["latest"]["number"] == "J0948/26"
    assert result["source"] == "NOTAM Briefer (feed FAA)"


def test_diagram_keeps_runways_and_labels(monkeypatch):
    payload = {"features": [
        {"type": "Feature", "properties": {"aeroway": "runway", "ref": "15/33"},
         "geometry": {"type": "LineString", "coordinates": [[0, 0], [0.001, 0.001], [0.002, 0.002]]}},
        {"type": "Feature", "properties": {"aeroway": "building"},
         "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}},
    ]}
    monkeypatch.setattr(ar, "_http_get", lambda url: json.dumps(payload))
    result = ar.fetch_diagram("SBFI")
    assert result["count"] == 1
    assert result["features"][0]["properties"]["ref"] == "15/33"
    assert "OpenStreetMap" in result["attribution"]


def test_get_airport_resources_includes_both_feeds(monkeypatch):
    monkeypatch.setattr(ar, "fetch_notams", lambda icao, country: {"icao": icao, "total": 0})
    monkeypatch.setattr(ar, "fetch_diagram", lambda icao: {"icao": icao, "count": 0})
    result = ar.get_airport_resources("EGLL", "GB")
    assert result["notam"]["total"] == 0
    assert result["diagram"]["count"] == 0
    assert result["portal"]["name"] == "NATS UK AIS"


def test_resources_endpoint_uses_airport_catalog_country(monkeypatch):
    seen = {}

    def fake(code, country, include="all"):
        seen.update(code=code, country=country, include=include)
        return {"icao": code, "country": country, "portal": {"name": "AISWEB · DECEA"}}

    monkeypatch.setattr(ar, "get_airport_resources", fake)
    state = {
        "navdb": None, "telemetry": None, "config": {"navdata": {}, "charts": {}},
        "charts": None, "airports": {"SBGR": {"iso_country": "BR"}},
        "weather": None, "db": None,
    }
    app = FastAPI()
    app.include_router(build_router(state))
    res = TestClient(app).get("/api/airports/SBGR/resources?include=portal")
    assert res.status_code == 200, res.text
    assert res.json()["portal"]["name"] == "AISWEB · DECEA"
    assert seen == {"code": "SBGR", "country": "BR", "include": "portal"}
