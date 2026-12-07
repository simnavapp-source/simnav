import asyncio
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from simnav.weather import (
    WeatherClient,
    _is_brazil_icao,
    _redemet_api_key,
    _redemet_metar_dict,
    _redemet_taf_dict,
)


class Response:
    def __init__(self, payload, status_code=200):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class StubClient:
    def __init__(self, responses=None):
        self.responses = responses or {}
        self.calls = []
        self.is_closed = False

    async def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.get(url, Response({"status": True, "data": {"data": []}}))

    async def aclose(self):
        pass


class WeatherRedemetTest(unittest.TestCase):
    def test_brazil_prefixes(self):
        for icao in ("SBNV", "SWNV", "SBGR", "SDCO", "SNBR", "SSAZ", "SWNV"):
            self.assertTrue(_is_brazil_icao(icao), icao)
        for icao in ("EGLL", "KJFK", "SAEZ", "SPJC", "SB", ""):
            self.assertFalse(_is_brazil_icao(icao), icao)

    def test_api_key_from_env_and_local_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "config.local.json"
            local.write_text(json.dumps({
                "weather": {"redemet": {"api_key": "chave-local"}}
            }), encoding="utf-8")
            with patch.dict(os.environ, {"SIMNAV_LOCAL_CONFIG": str(local)}, clear=False):
                os.environ.pop("REDEMET_API_KEY", None)
                self.assertEqual(_redemet_api_key(), "chave-local")
                with patch.dict(os.environ, {"REDEMET_API_KEY": "chave-env"}):
                    self.assertEqual(_redemet_api_key(), "chave-env")

    def test_parse_redemet_messages(self):
        metar = _redemet_metar_dict({
            "id_localidade": "SBNV",
            "validade_inicial": "2026-12-04 15:00:00",
            "recebimento": "2026-12-04 14:54:24",
            "mens": "METAR SBNV 041500Z 12007KT 9999 SCT030 29/19 Q1020=",
        })
        self.assertEqual(metar["raw"], "METAR SBNV 041500Z 12007KT 9999 SCT030 29/19 Q1020=")
        self.assertEqual(metar["obs_time"], "2026-12-04T15:00:00Z")
        self.assertEqual(metar["wind_dir"], 120)
        self.assertEqual(metar["wind_kt"], 7)
        self.assertEqual(metar["qnh_hpa"], 1020)
        self.assertEqual(metar["source"], "redemet")

        taf = _redemet_taf_dict({
            "id_localidade": "SBGR",
            "validade_inicial": "2026-12-04 12:00:00",
            "validade_final": "2026-12-05 18:00:00",
            "recebimento": "2026-12-04 09:13:08",
            "mens": "TAF SBGR 040900Z 0412/0518 11006KT 9999 BKN017=",
        })
        self.assertIn("0412/0518", taf["raw"])
        self.assertEqual(taf["issue_time"], "2026-12-04T09:13:08Z")
        self.assertEqual(taf["name"], "SBGR")
        self.assertEqual(taf["source"], "redemet")

    def test_fetch_metar_prefers_redemet_in_brazil(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        payload = {"status": True, "message": 200, "data": {"data": [{
            "id_localidade": "SBNV",
            "validade_inicial": now.strftime("%Y-%m-%d %H:%M:%S"),
            "mens": (
                "METAR SBNV " + now.strftime("%d%H%M") +
                "Z 12007KT 9999 SCT030 29/19 Q1020="
            ),
        }]}}
        stub = StubClient({
            "https://api-redemet.decea.mil.br/mensagens/metar/SBNV": Response(payload)
        })
        with patch.dict(os.environ, {"REDEMET_API_KEY": "chave-teste"}):
            client = WeatherClient({"enabled": True, "redemet": {"enabled": True}})
        client._client = stub
        calls = []

        async def forbidden_sources(client, icao, grace=0.35):
            calls.append(icao)
            return None, None

        with patch("simnav.weather._metar_sources", new=forbidden_sources):
            data = asyncio.run(client.fetch_metar("SBNV"))
        self.assertEqual(calls, [])
        self.assertTrue(data["available"])
        self.assertEqual(data["source"], "REDMET")
        self.assertIn("12007KT", data["metar"]["raw"])
        self.assertEqual(stub.calls[0][1]["headers"]["X-Api-Key"], "chave-teste")

    def test_fetch_falls_back_outside_brazil(self):
        with patch.dict(os.environ, {"REDEMET_API_KEY": "chave-teste"}):
            client = WeatherClient({"enabled": True, "redemet": {"enabled": True}})
        self.assertFalse(client._use_redemet("EGLL"))
        stub = StubClient()
        client._client = stub
        fake = Response([{"rawOb": "EGLL 041500Z 22010KT 9999 FEW020 15/10 Q1020"}])
        calls = []

        async def fake_sources(client, icao, grace=0.35):
            calls.append(icao)
            return fake, None

        with patch("simnav.weather._metar_sources", new=fake_sources):
            data = asyncio.run(client.fetch_metar("EGLL"))
        self.assertEqual(calls, ["EGLL"])
        self.assertEqual(data["source"], "AWC/NOAA")
        self.assertEqual(stub.calls, [])

    def test_fetch_falls_back_when_redemet_has_no_observation(self):
        empty = Response({"status": True, "data": {"data": []}})
        stub = StubClient({
            "https://api-redemet.decea.mil.br/mensagens/metar/SBNV": empty
        })
        with patch.dict(os.environ, {"REDEMET_API_KEY": "chave-teste"}):
            client = WeatherClient({"enabled": True, "redemet": {"enabled": True}})
        client._client = stub
        fake = Response([{"rawOb": "SBNV 041500Z 12007KT 9999 SCT030 29/19 Q1020"}])
        async def fake_sources(client, icao, grace=0.35):
            return fake, None

        with patch("simnav.weather._metar_sources", new=fake_sources):
            data = asyncio.run(client.fetch_metar("SBNV"))
        self.assertEqual(data["source"], "AWC/NOAA")
        self.assertTrue(data["available"])


if __name__ == "__main__":
    unittest.main()
