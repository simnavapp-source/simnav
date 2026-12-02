import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import build_router
from simnav.navdata.autoroute import build_autoroute


class AutoRouteTest(unittest.TestCase):
    def test_builds_dct_route_from_fixes_near_great_circle(self):
        dep = {"ident": "SBGO", "lat": -16.0, "lon": -49.0}
        arr = {"ident": "SBSP", "lat": -23.0, "lon": -46.0}
        fixes = [
            {"ident": "FIX1", "lat": -17.2, "lon": -48.9},
            {"ident": "FIX2", "lat": -18.3, "lon": -48.7},
            {"ident": "FIX3", "lat": -19.5, "lon": -48.4},
            {"ident": "FIX4", "lat": -20.8, "lon": -48.1},
            {"ident": "FAR", "lat": -30.0, "lon": -60.0},
        ]
        route, chosen = build_autoroute(
            dep, arr, fixes, dep_ident="SBGO", arr_ident="SBSP", spacing_nm=90.0
        )
        parts = route.split()
        self.assertEqual(parts[0], "SBGO")
        self.assertEqual(parts[-1], "SBSP")
        self.assertGreaterEqual(len(chosen), 2)
        self.assertIn("DCT", parts)
        self.assertNotIn("FAR", parts)
        for fix in chosen:
            self.assertIn(fix["ident"], parts)

    def test_fallback_direct_when_no_fix_in_corridor(self):
        dep = {"lat": 0.0, "lon": 0.0}
        arr = {"lat": 0.0, "lon": 5.0}
        fixes = [{"ident": "LONGE", "lat": 40.0, "lon": 40.0}]
        route, chosen = build_autoroute(dep, arr, fixes, dep_ident="AAAA", arr_ident="BBBB")
        self.assertEqual(route, "AAAA DCT BBBB")
        self.assertEqual(chosen, [])

    def test_rejects_same_origin_destination(self):
        with self.assertRaises(ValueError):
            build_autoroute(
                {"lat": 0.0, "lon": 0.0}, {"lat": 0.0, "lon": 0.0}, []
            )

    def test_endpoint_returns_route_and_alternate(self):
        airports = SimpleNamespace(get=lambda code: {
            "SBGO": {"ident": "SBGO", "lat": -16.0, "lon": -49.0},
            "SBSP": {"ident": "SBSP", "lat": -23.0, "lon": -46.0},
            "SBGL": {"ident": "SBGL", "lat": -22.0, "lon": -43.0},
        }.get(code))
        navdb = SimpleNamespace(
            fixes=[
                SimpleNamespace(ident="AAA", lat=-17.2, lon=-48.9, type=""),
                SimpleNamespace(ident="BBB", lat=-19.0, lon=-48.3, type=""),
                SimpleNamespace(ident="CCC", lat=-21.0, lon=-47.5, type=""),
            ],
            navaids=[],
            airports_by_icao={},
            cycle="2611",
        )
        app = FastAPI()
        app.include_router(build_router({
            "navdb": navdb, "airports": airports, "telemetry": None,
            "config": {"navdata": {}, "charts": {}}, "charts": None,
            "weather": None, "db": None,
        }))
        res = TestClient(app).post("/api/route/autoroute", json={
            "dep": "SBGO", "arr": "SBSP", "alt": "SBGL", "rules": "IFR",
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["route"].startswith("SBGO DCT "))
        self.assertTrue(data["route"].endswith(" DCT SBSP"))
        self.assertEqual(data["cycle"], "2611")
        self.assertEqual(data["alt"]["ident"], "SBGL")
        self.assertEqual(data["rules"], "IFR")
        self.assertEqual(data["source"], "local")

    def test_endpoint_uses_routefinder_when_requested(self):
        airports = SimpleNamespace(get=lambda code: {
            "SBGO": {"ident": "SBGO", "lat": -16.0, "lon": -49.0},
            "SBSP": {"ident": "SBSP", "lat": -23.0, "lon": -46.0},
        }.get(code))
        navdb = SimpleNamespace(
            fixes=[
                SimpleNamespace(ident="AAA", lat=-17.2, lon=-48.9, type="FIX"),
            ],
            navaids=[],
            airports_by_icao={},
            airway_segments=[],
            cycle="2611",
        )
        navdb.resolve = lambda token, near=None: next(
            ({"ident": f.ident, "lat": f.lat, "lon": f.lon}
             for f in navdb.fixes if f.ident == token), None
        )
        app = FastAPI()
        app.include_router(build_router({
            "navdb": navdb, "airports": airports, "telemetry": None,
            "config": {"navdata": {}, "charts": {}}, "charts": None,
            "weather": None, "db": None,
        }))
        with patch("simnav.api.routes.routefinder_route",
                   return_value=("SBGO DCT AAA DCT SBSP", "2611")):
            res = TestClient(app).post("/api/route/autoroute", json={
                "dep": "SBGO", "arr": "SBSP", "provider": "routefinder",
            })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["route"], "SBGO DCT AAA DCT SBSP")
        self.assertEqual(data["source"], "routefinder")
        self.assertEqual([f["ident"] for f in data["fixes"]], ["AAA"])


if __name__ == "__main__":
    unittest.main()
