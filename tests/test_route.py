import unittest

from simnav.flight import route


class RouteTest(unittest.TestCase):
    def test_build_route(self):
        points = [
            {"ident": "A", "lat": 0.0, "lon": 0.0},
            {"ident": "B", "lat": 1.0, "lon": 0.0},
            {"ident": "C", "lat": 1.0, "lon": 1.0},
        ]
        perf = {
            "cruise_tas_kt": 120.0,
            "cruise_fuel_flow_kg_h": 60.0,
            "climb_fuel_kg": 10.0,
            "taxi_fuel_kg": 5.0,
            "reserve_minutes": 30,
            "contingency_pct": 5.0,
        }
        result = route.build_route(points, perf)
        self.assertEqual(len(result["legs"]), 2)
        self.assertAlmostEqual(result["legs"][0]["bearing_deg"], 0.0, delta=0.5)
        self.assertAlmostEqual(result["legs"][1]["bearing_deg"], 90.0, delta=0.5)
        self.assertGreater(result["total_distance_nm"], 110)
        self.assertGreater(result["fuel"]["total_kg"], result["fuel"]["cruise_kg"])


if __name__ == "__main__":
    unittest.main()
