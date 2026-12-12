import tempfile
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import _parse_icao_coord, build_router
from simnav.navdata import NavDatabase
from simnav.navdata.airways import expand_airway
from simnav.navdata.models import AirwaySegment
from simnav.navdata.parser import parse_awy_file

FIX = """I
1100 Version - data cycle 2611
-17.298000 -49.084000 ESBOD ENRT SB 11 ESBOD
-17.732000 -48.995000 ILPAV ENRT SB 11 ILPAV
-18.200000 -48.906000 OPKIL ENRT SB 11 OPKIL
-19.170000 -48.666000 UDIGI ENRT SB 11 UDIGI
-22.474000 -47.892000 UTLOT ENRT SB 11 UTLOT
99
"""

AWY = """I
1100 Version - data cycle 2611
ESBOD SB 11 ILPAV SB 11 F 2 260 600 UZ31
ILPAV SB 11 OPKIL SB 11 F 2 260 600 UZ31
OPKIL SB 11 UDIGI SB 11 F 2 260 600 UZ31
UDIGI SB 11 UTLOT SB 11 F 2 260 600 UZ31
99
"""


def seg(a, b, direction="two-way", airway="T1"):
    return AirwaySegment(
        airway=airway, fix1=a, region1="SB", fix2=b, region2="SB",
        lat1=0.0, lon1=0.0, lat2=1.0, lon2=1.0, direction=direction,
    )


class ParseAwyPrefixTest(unittest.TestCase):
    def test_fix_ident_starting_with_i_is_not_treated_as_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "earth_awy.dat"
            path.write_text(AWY, encoding="utf-8")
            segments = parse_awy_file(path)
        self.assertEqual(len(segments), 4)
        self.assertEqual([s.fix1 for s in segments][1], "ILPAV")
        self.assertEqual(segments[1].fix2, "OPKIL")


class ExpandAirwayTest(unittest.TestCase):
    def test_inserts_intermediate_fixes_in_order(self):
        segments = [seg("A", "B"), seg("B", "C"), seg("C", "D")]
        path = expand_airway(segments, "T1", "A", "D")
        self.assertEqual([p["ident"] for p in path], ["B", "C"])

    def test_direct_segment_has_no_intermediate(self):
        self.assertEqual(expand_airway([seg("A", "B")], "T1", "A", "B"), [])

    def test_one_way_direction_is_respected(self):
        segments = [seg("A", "B", "one-way"), seg("B", "C", "one-way")]
        self.assertEqual([p["ident"] for p in expand_airway(segments, "T1", "A", "C")], ["B"])
        self.assertIsNone(expand_airway(segments, "T1", "C", "A"))

    def test_two_way_allows_reverse(self):
        segments = [seg("A", "B"), seg("B", "C")]
        self.assertEqual([p["ident"] for p in expand_airway(segments, "T1", "C", "A")], ["B"])

    def test_unrelated_airway_or_missing_endpoint(self):
        segments = [seg("A", "B", airway="T2")]
        self.assertIsNone(expand_airway(segments, "T1", "A", "B"))
        self.assertIsNone(expand_airway(segments, "T2", "A", "Z"))


class ManualRouteAirwayTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        custom = root / "custom"
        custom.mkdir()
        (custom / "earth_fix.dat").write_text(FIX, encoding="utf-8")
        (custom / "earth_awy.dat").write_text(AWY, encoding="utf-8")
        navdb = NavDatabase(cache_dir=str(root / "cache"))
        navdb.load(custom_data_path=str(custom))
        state = {
            "navdb": navdb, "telemetry": None, "config": {"navdata": {}, "charts": {}},
            "charts": None, "airports": None, "weather": None, "db": None,
        }
        app = FastAPI()
        app.include_router(build_router(state))
        self.client = TestClient(app)

    def test_manual_route_expands_airway_fixes(self):
        res = self.client.post(
            "/api/route/plan", json={"points": ["ESBOD", "UZ31", "UTLOT"], "perf": {}}
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(
            [p["ident"] for p in data["points"]],
            ["ESBOD", "ILPAV", "OPKIL", "UDIGI", "UTLOT"],
        )
        self.assertEqual(data["points"][1]["via"], "UZ31")
        self.assertEqual(data["airways"], ["UZ31"])
        self.assertEqual(data["airways_expanded"], ["UZ31"])
        self.assertEqual(data["airways_unexpanded"], [])
        self.assertEqual(len(data["legs"]), 4)
        self.assertEqual(data["missing"], [])
        self.assertIn("UZ31", data["note"])

    def test_airway_against_direction_is_reported(self):
        res = self.client.post(
            "/api/route/plan", json={"points": ["UTLOT", "UZ31", "ESBOD"], "perf": {}}
        )
        data = res.json()
        self.assertEqual([p["ident"] for p in data["points"]], ["UTLOT", "ESBOD"])
        self.assertEqual(data["airways_unexpanded"], ["UZ31"])
        self.assertIn("não foi possível expandir", data["note"].lower())

    def test_procedure_markers_are_ignored(self):
        res = self.client.post(
            "/api/route/plan",
            json={"points": ["ESBOD", "SID", "UZ31", "UTLOT", "STAR"], "perf": {}},
        )
        data = res.json()
        self.assertEqual(data["missing"], [])
        self.assertEqual([p["ident"] for p in data["points"]][0], "ESBOD")
        self.assertEqual(data["points"][-1]["ident"], "UTLOT")

    def test_icao_coordinates_are_parsed(self):
        self.assertAlmostEqual(_parse_icao_coord("4807N01132E")[0], 48 + 7 / 60, places=5)
        self.assertAlmostEqual(_parse_icao_coord("4807N01132E")[1], 11 + 32 / 60, places=5)
        self.assertAlmostEqual(_parse_icao_coord("3412S05634W")[0], -(34 + 12 / 60), places=5)
        self.assertAlmostEqual(_parse_icao_coord("3412S05634W")[1], -(56 + 34 / 60), places=5)
        # Forma DDMMSS usada pelos pontos salvos do usuário (VFR).
        lat, lon = _parse_icao_coord("155527S0484831W")
        self.assertAlmostEqual(lat, -(15 + 55 / 60 + 27 / 3600), places=6)
        self.assertAlmostEqual(lon, -(48 + 48 / 60 + 31 / 3600), places=6)
        lat, lon = _parse_icao_coord("161200S0483000W")
        self.assertAlmostEqual(lat, -(16 + 12 / 60), places=6)
        self.assertAlmostEqual(lon, -(48 + 30 / 60), places=6)
        self.assertIsNone(_parse_icao_coord("ABCD"))

    def test_dct_and_icao_coordinate_in_route(self):
        res = self.client.post(
            "/api/route/plan",
            json={"points": ["4807N01132E", "DCT", "4912N01234E"], "perf": {}},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["missing"], [])
        self.assertEqual(
            [p["ident"] for p in data["points"]],
            ["4807N01132E", "4912N01234E"],
        )
        self.assertEqual(data["points"][1]["via"], "DCT")
        self.assertEqual(data["airways"], [])

    def test_compact_seconds_coordinate_in_route(self):
        res = self.client.post(
            "/api/route/plan",
            json={"points": ["155527S0484831W", "DCT", "161200S0483000W"], "perf": {}},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["missing"], [])
        self.assertEqual(
            [p["ident"] for p in data["points"]],
            ["155527S0484831W", "161200S0483000W"],
        )
        lat, lon = data["points"][0]["lat"], data["points"][0]["lon"]
        self.assertAlmostEqual(lat, -15.9241667, places=5)
        self.assertAlmostEqual(lon, -48.8086111, places=5)

    def test_procedure_markers_are_annotated(self):
        res = self.client.post(
            "/api/route/plan",
            json={"points": ["SID", "ESBOD", "STAR", "4807N01132E"], "perf": {}},
        )
        data = res.json()
        self.assertEqual(data["points"][0].get("procedure"), "SID")
        self.assertEqual(data["points"][-1].get("procedure"), "STAR")
        self.assertEqual(data["missing"], [])


if __name__ == "__main__":
    unittest.main()
