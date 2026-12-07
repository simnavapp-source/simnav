import asyncio
import unittest
from datetime import datetime, timezone

from simnav.weather import (
    WeatherClient,
    _distance_nm,
    _metar_is_fresh,
    _newest_metar,
    _noaa_metar,
    parse_metar_raw,
    runway_heading,
    suggest_runway,
)


class WeatherTest(unittest.TestCase):
    def test_runway_heading(self):
        self.assertEqual(runway_heading("09L"), 90)
        self.assertEqual(runway_heading("27R"), 270)
        self.assertEqual(runway_heading("14"), 140)
        self.assertEqual(runway_heading("9"), 90)
        self.assertEqual(runway_heading("36"), 0)
        self.assertIsNone(runway_heading(""))
        self.assertIsNone(runway_heading(None))

    def test_suggest_into_wind(self):
        runways = [{"le_ident": "18", "he_ident": "36"}]
        ranked = suggest_runway(180, 10, runways)
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]["runway"], "18")
        self.assertEqual(ranked[0]["headwind_kt"], 10.0)
        self.assertEqual(ranked[0]["crosswind_kt"], 0.0)
        self.assertTrue(ranked[0]["active"])

    def test_suggest_crosswind(self):
        runways = [{"le_ident": "09", "he_ident": "27"}]
        # wind from 070 => runway 09 is close but not perfectly aligned
        ranked = suggest_runway(70, 20, runways)
        self.assertEqual(ranked[0]["runway"], "09")
        self.assertGreater(ranked[0]["crosswind_kt"], 0)
        self.assertLess(ranked[0]["crosswind_kt"], 20)

    def test_suggest_needs_input(self):
        self.assertEqual(suggest_runway(None, 10, [{"le_ident": "18"}]), [])
        self.assertEqual(suggest_runway(180, 10, []), [])
        self.assertEqual(suggest_runway("VRB", 10, [{"le_ident": "18"}]), [])

    def test_suggest_parallel_pair(self):
        # SBGR-style: 10L/28R and 10R/28L. Both 10 ends must be suggested.
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
        ]
        ranked = suggest_runway(100, 12, runways)
        names = sorted(row["runway"] for row in ranked)
        self.assertEqual(names, ["10L", "10R"])
        self.assertTrue(all(row["active"] for row in ranked))

    def test_suggest_reverses_with_wind(self):
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
        ]
        ranked = suggest_runway(280, 12, runways)
        names = sorted(row["runway"] for row in ranked)
        self.assertEqual(names, ["28L", "28R"])

    def test_suggest_roles_and_closed(self):
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
            {"le_ident": "09C", "he_ident": "27C", "closed": True},
        ]
        roles = {"10L": "departure", "28R": "departure", "10R": "arrival", "28L": "arrival"}
        ranked = suggest_runway(100, 10, runways, roles=roles)
        by_name = {row["runway"]: row for row in ranked}
        self.assertEqual(by_name["10L"]["role"], "departure")
        self.assertEqual(by_name["10R"]["role"], "arrival")
        self.assertNotIn("09C", by_name)

    def test_suggest_multiple_ends(self):
        runways = [{"le_ident": "14R", "he_ident": "32L"},
                   {"le_ident": "14L", "he_ident": "32R"}]
        ranked = suggest_runway(140, 12, runways)
        self.assertEqual(ranked[0]["runway"], "14R")
        self.assertEqual(ranked[0]["headwind_kt"], 12.0)

    def test_parse_metar_raw_eglf(self):
        raw = ("EGLF 021550Z 19007KT 160V220 3500 -RA BR "
               "SCT008 SCT020 BKN025 12/12 Q1022 RERA")
        metar = parse_metar_raw(
            raw, reference=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(metar["obs_time"], "2026-12-02T15:50:00Z")
        self.assertEqual(metar["wind_dir"], 190)
        self.assertEqual(metar["wind_kt"], 7)
        self.assertEqual(metar["visibility"], 3500.0)
        self.assertEqual(metar["temp_c"], 12)
        self.assertEqual(metar["dewpoint_c"], 12)
        self.assertEqual(metar["qnh_hpa"], 1022.0)
        self.assertEqual(
            [(c["cover"], c["base"]) for c in metar["clouds"]],
            [("SCT", 800), ("SCT", 2000), ("BKN", 2500)],
        )
        self.assertEqual(metar["flight_category"], "IFR")

    def test_parse_metar_raw_cavok(self):
        metar = parse_metar_raw(
            "EGLL 021550Z 22008KT CAVOK 13/13 Q1022",
            reference=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(metar["visibility"], 9999.0)
        self.assertEqual(metar["flight_category"], "VFR")
        self.assertEqual(metar["clouds"], [])

    def test_parse_metar_raw_statute_miles(self):
        metar = parse_metar_raw(
            "KJFK 021551Z 18010KT 10SM FEW250 12/05 A3001",
            reference=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(metar["wind_dir"], 180)
        self.assertEqual(metar["wind_kt"], 10)
        self.assertAlmostEqual(metar["visibility"], 16093.4, places=1)
        self.assertAlmostEqual(metar["qnh_hpa"], 1016.3, places=1)
        self.assertEqual(metar["flight_category"], "VFR")

    def test_noaa_station_file_uses_header_date(self):
        text = (
            "2026/12/02 15:50\n"
            "EGLF 021550Z 19007KT 160V220 3500 -RA BR "
            "SCT008 SCT020 BKN025 12/12 Q1022 RERA\n"
        )
        metar = _noaa_metar(text, "EGLF")
        self.assertIsNotNone(metar)
        self.assertEqual(metar["obs_time"], "2026-12-02T15:50:00Z")
        self.assertEqual(metar["source"], "noaa")
        self.assertIsNone(_noaa_metar(text, "EGLL"))

    def test_newest_metar_prefers_fresher_noaa_speci(self):
        stale = {
            "raw": "METAR EGLF 021420Z 20006KT 9000 -RA SCT028 BKN040 13/12 Q1022",
            "obs_time": "2026-12-02T14:20:00.000Z",
            "source": "aviationweather",
        }
        fresh = _noaa_metar(
            "2026/12/02 15:50\n"
            "EGLF 021550Z 19007KT 160V220 3500 -RA BR "
            "SCT008 SCT020 BKN025 12/12 Q1022 RERA\n",
            "EGLF",
        )
        best = _newest_metar(stale, fresh)
        self.assertEqual(best["obs_time"], "2026-12-02T15:50:00Z")
        self.assertIn("021550Z", best["raw"])

    def test_stale_noaa_station_file_is_not_current(self):
        # PAML stopped reporting in 2014. The NOAA station file still carries
        # that last observation, marked NOSPECI LAST; it must not be shown as
        # today's weather.
        metar = _noaa_metar(
            "2014/05/01 02:55\n"
            "PAML 010255Z 00000KT 10SM SCT080 BKN200 15/02 A3041 "
            "RMK 401561022 NOSPECI LAST\n",
            "PAML",
        )
        self.assertIsNotNone(metar)
        self.assertFalse(_metar_is_fresh(
            metar, now=datetime(2026, 12, 7, 11, 0, tzinfo=timezone.utc).timestamp()
        ))
        self.assertTrue(_metar_is_fresh(
            metar, now=datetime(2014, 5, 1, 3, 0, tzinfo=timezone.utc).timestamp()
        ))

    def test_fetch_metar_rejects_stale_observation(self):
        class TextResponse:
            status_code = 200
            text = (
                "2014/05/01 02:55\n"
                "PAML 010255Z 00000KT 10SM SCT080 BKN200 15/02 A3041 "
                "RMK 401561022 NOSPECI LAST\n"
            )

        client = WeatherClient({"enabled": True})

        async def stale_sources(_client, _icao, grace=0.35):
            return None, TextResponse()

        import simnav.weather as weather_module

        original = weather_module._metar_sources
        weather_module._metar_sources = stale_sources
        try:
            data = asyncio.run(client.fetch_metar("PAML"))
        finally:
            weather_module._metar_sources = original
        self.assertFalse(data["available"])
        self.assertIsNone(data["metar"])
        self.assertEqual(data["error"], "stale-observation")
        self.assertIn("NOSPECI LAST", data["stale_metar"]["raw"])

    def test_nearest_metar_fallback_picks_closest_fresh_station(self):
        class Response:
            status_code = 200

            def __init__(self, payload):
                self._payload = payload

            def json(self):
                return self._payload

        class StubClient:
            is_closed = False

            def __init__(self, payload):
                self.payload = payload

            async def get(self, url, **kwargs):
                return Response(self.payload)

        now = datetime.now(timezone.utc).replace(microsecond=0)
        stamp = now.isoformat().replace("+00:00", "Z")
        payload = [
            {
                "icaoId": "PAML", "reportTime": stamp, "lat": 64.99, "lon": -150.64,
                "rawOb": "PAML 071100Z 00000KT 10SM CLR 01/M02 A3000",
            },
            {
                "icaoId": "PATA", "reportTime": stamp, "lat": 65.173, "lon": -152.107,
                "rawOb": "PATA 071052Z AUTO A2930 RMK AO2",
            },
            {
                "icaoId": "PANN", "reportTime": stamp, "lat": 64.547, "lon": -149.087,
                "rawOb": "PANN 071053Z AUTO 00000KT 10SM CLR M25/M28 A2922",
            },
        ]
        client = WeatherClient({"enabled": True})
        client._client = StubClient(payload)
        nearest = asyncio.run(client.fetch_nearest_metar(
            64.9879, -150.6476, exclude=("PAML",)
        ))
        self.assertIsNotNone(nearest)
        self.assertEqual(nearest["station_icao"], "PATA")
        self.assertGreater(nearest["station_distance_km"], 60)
        self.assertLess(nearest["station_distance_km"], 80)
        self.assertAlmostEqual(_distance_nm(0, 0, 0, 1), 60.04, places=1)


if __name__ == "__main__":
    unittest.main()
