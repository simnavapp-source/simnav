"""Testes das camadas meteorológicas gratuitas do mapa do plano (etapa 7).

Use respostas HTTP falsas: nenhum teste depende de rede.
"""

import asyncio
from unittest.mock import MagicMock, patch

from simnav.planweather import (
    FIELD_VARIABLES,
    GAIRMET,
    ISA_500_C,
    PlanWeatherClient,
    _cloud_top_fl,
    _pairs,
    _simplify,
)


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeClient:
    """httpx.AsyncClient falso que devolve respostas por URL."""

    def __init__(self, payloads):
        self.payloads = payloads
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def get(self, url, params=None):
        self.calls.append((url, params))
        if isinstance(self.payloads, Exception):
            raise self.payloads
        payload = self.payloads
        if isinstance(payload, dict):
            payload = payload.get(url, payload.get("default", []))
        return FakeResponse(payload)


def test_pairs_normaliza_e_descarta_coordenadas_invalidas():
    result = _pairs([
        {"lat": 50.1, "lon": 8.7},
        {"lat": "51.2", "lon": "9.3"},
        {"lat": 999, "lon": 0},
        {"lat": 10},
        None,
    ])
    assert result == [[50.1, 8.7], [51.2, 9.3]]


def test_simplify_reduz_aneis_densos_mantendo_extremos():
    points = [[i / 10.0, 0.0] for i in range(1000)]
    simplified = _simplify(points, 100)
    assert 100 <= len(simplified) <= 101
    assert simplified[0] == points[0]
    assert simplified[-1] == points[-1]
    assert _simplify(points[:10], 100) == points[:10]


def test_radar_retorna_frames_e_usa_cache():
    payload = {
        "host": "https://tilecache.rainviewer.com",
        "radar": {"past": [{"time": 1, "path": "/a"}, {"time": 2, "path": "/b"}]},
    }
    client = PlanWeatherClient()
    fake = FakeClient({"https://api.rainviewer.com/public/weather-maps.json": payload})
    with patch("simnav.planweather.httpx.AsyncClient", return_value=fake):
        first = asyncio.run(client.radar())
        second = asyncio.run(client.radar())
    assert first["available"] is True
    assert first["frames"] == [{"time": 1, "path": "/a"}, {"time": 2, "path": "/b"}]
    assert second == first
    assert len(fake.calls) == 1


def test_significant_normaliza_sigmet_e_airmet():
    sig = [{
        "firId": "EDVV", "firName": "HANNOVER", "hazard": "TURB",
        "validTimeFrom": 1, "validTimeTo": 2, "top": 300,
        "coords": [{"lon": 8.0, "lat": 50.0}, {"lon": 9.0, "lat": 51.0}, {"lon": 8.0, "lat": 50.0}],
        "rawSigmet": "TEST",
    }]
    isig = [{
        "icaoId": "KKCI", "hazard": "CONVECTIVE", "coords": [],
        "rawAirSigmet": "TEST2",
    }]
    airmet = [{"region": "AF", "hazard": "TURB", "validTimeFrom": 1}]
    payloads = {
        "https://aviationweather.gov/api/data/airsigmet": sig,
        "https://aviationweather.gov/api/data/isigmet": isig,
        "https://aviationweather.gov/api/data/airmet": airmet,
    }
    client = PlanWeatherClient()
    with patch("simnav.planweather.httpx.AsyncClient", return_value=FakeClient(payloads)):
        result = asyncio.run(client.significant())
    assert result["available"] is True
    assert len(result["sigmet"]) == 2
    assert result["sigmet"][0]["coords"] == [[50.0, 8.0], [51.0, 9.0], [50.0, 8.0]]
    assert result["sigmet"][0]["fir"] == "EDVV"
    assert result["sigmet"][1]["international"] is True
    assert result["airmet"][0]["region"] == "AF"


def test_tfr_converte_poligonos_para_lat_lon():
    feature = {
        "properties": {"NAME": "TEST TFR", "STATE": "TX"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [-100.0, 30.0], [-99.0, 30.0], [-99.0, 31.0], [-100.0, 30.0],
            ]],
        },
    }
    client = PlanWeatherClient()
    fake = FakeClient({"default": {"type": "FeatureCollection", "features": [feature]}})
    with patch("simnav.planweather.httpx.AsyncClient", return_value=fake):
        result = asyncio.run(client.tfr())
    assert result["available"] is True
    assert result["features"][0]["name"] == "TEST TFR"
    assert result["features"][0]["polygons"][0][0] == [30.0, -100.0]


def test_wind_keyless_e_limitado():
    payload = [
        {"latitude": 50.1, "longitude": 8.7, "current": {"wind_speed_10m": 12.5, "wind_direction_10m": 240}},
        {"latitude": 50.2, "longitude": 8.8, "current": {"wind_speed_10m": 8.0, "wind_direction_10m": 220}},
    ]
    client = PlanWeatherClient()
    fake = FakeClient({"https://api.open-meteo.com/v1/forecast": payload})
    with patch("simnav.planweather.httpx.AsyncClient", return_value=fake):
        result = asyncio.run(client.wind([50.1, 50.2], [8.7, 8.8]))
    assert result["available"] is True
    assert result["winds"][0]["kt"] == 12.5
    assert result["winds"][0]["dir"] == 240
    assert len(fake.calls) == 1
    params = fake.calls[0][1]
    assert params["wind_speed_unit"] == "kn"
    assert params["latitude"] == "50.1000,50.2000"


def test_falha_de_upstream_degrada_sem_excecao():
    client = PlanWeatherClient()
    with patch("simnav.planweather.httpx.AsyncClient", return_value=FakeClient(RuntimeError("offline"))):
        radar = asyncio.run(client.radar())
        tfr = asyncio.run(client.tfr())
    assert radar["available"] is False and radar["frames"] == [] and radar["error"]
    assert tfr["available"] is False and tfr["features"] == [] and tfr["error"]


def test_wind_sem_pontos_validos():
    result = asyncio.run(PlanWeatherClient().wind([], []))
    assert result["available"] is False
    assert result["winds"] == []


def test_cloud_top_fl_usa_menor_pressao_com_cobertura():
    cover = {200: 10, 250: 50, 400: 90}
    height = {200: 13000, 250: 9144, 400: 7200}
    assert _cloud_top_fl(cover, height, (200, 250, 400)) == 300
    assert _cloud_top_fl(cover, height, (850,)) is None


def test_gairmet_normaliza_poligonos_e_usa_cache():
    payload = [
        {"hazard": "TURB-LO", "severity": "MOD", "top": "180",
         "due_to": "MOD TURB", "coords": [{"lat": "50", "lon": "8"}, {"lat": 51, "lon": 9}]},
        {"hazard": "ICE", "coords": []},
    ]
    client = PlanWeatherClient()
    fake = FakeClient({GAIRMET: payload})
    with patch("simnav.planweather.httpx.AsyncClient", return_value=fake):
        first = asyncio.run(client.gairmet())
        second = asyncio.run(client.gairmet())
    assert first["available"] is True
    assert first["features"][0]["hazard"] == "TURB-LO"
    assert first["features"][0]["coords"] == [[50.0, 8.0], [51.0, 9.0]]
    assert len(first["features"]) == 1  # sem coordenadas, o item é descartado
    assert second == first
    assert len(fake.calls) == 1


def test_fields_deriva_jet_isa_mslp_tropopausa_e_tops():
    current = {
        "cloud_cover": 80, "cloud_cover_low": 40, "cloud_cover_mid": 60,
        "cloud_cover_high": 50, "visibility": 9000, "pressure_msl": 995,
        "cape": 200, "wind_speed_250hPa": 75, "wind_direction_250hPa": 270,
        "wind_speed_300hPa": 40, "temperature_500hPa": -25,
        "temperature_250hPa": -60, "temperature_300hPa": -50,
        "geopotential_height_250hPa": 9144, "geopotential_height_400hPa": 7200,
        "geopotential_height_850hPa": 1500,
        "cloud_cover_250hPa": 50, "cloud_cover_400hPa": 90, "cloud_cover_850hPa": 40,
    }
    payload = [{"latitude": 50.1, "longitude": 8.7, "current": current}]
    client = PlanWeatherClient()
    fake = FakeClient({"https://api.open-meteo.com/v1/forecast": payload})
    with patch("simnav.planweather.httpx.AsyncClient", return_value=fake):
        result = asyncio.run(client.fields([50.1], [8.7]))
    assert result["available"] is True
    point = result["points"][0]
    assert (point["lat"], point["lon"]) == (50.1, 8.7)
    assert point["wind250kt"] == 75
    assert point["mslp"] == 995
    assert point["tropoFl"] == 300
    assert point["cloudTopHighFl"] == 300
    assert point["cloudTopMidFl"] == 235
    assert point["cloudTopLowFl"] == 50
    assert round(point["isaDelta"], 1) == round(-25 - ISA_500_C, 1)
    params = fake.calls[0][1]
    assert params["current"] == FIELD_VARIABLES
    assert params["wind_speed_unit"] == "kn"
    assert "api_key" not in params


def test_novas_camadas_degradam_sem_excecao():
    client = PlanWeatherClient()
    with patch("simnav.planweather.httpx.AsyncClient", return_value=FakeClient(RuntimeError("offline"))):
        gairmet = asyncio.run(client.gairmet())
        fields = asyncio.run(client.fields([50.1], [8.7]))
    assert gairmet["available"] is False and gairmet["features"] == [] and gairmet["error"]
    assert fields["available"] is False and fields["points"] == [] and fields["error"]


def test_fields_sem_pontos_validos():
    result = asyncio.run(PlanWeatherClient().fields([], []))
    assert result["available"] is False
    assert result["points"] == []
