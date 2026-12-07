"""Distância/rumo de trechos que cruzam a linha internacional de data."""

import unittest

from simnav.flight import geo, route
from simnav.flight.ferry import fast_nm, prepare_geo

UHMA = (64.7349415, 177.741668)
PAOM = (64.5143062, -165.4420382)


class AntimeridianGeoTest(unittest.TestCase):
    def test_haversine_short_arc_across_dateline(self):
        self.assertAlmostEqual(geo.haversine_nm(0.0, 179.9, 0.0, -179.9), 12.0, places=1)
        self.assertAlmostEqual(
            geo.haversine_nm(*UHMA, *PAOM), 431.62, places=1)

    def test_bearing_uses_short_arc(self):
        # UHMA fica a leste de PAOM cruzando a linha de data: rumo inicial ~084°.
        self.assertAlmostEqual(
            geo.initial_bearing_deg(*UHMA, *PAOM), 84.13, places=1)
        self.assertAlmostEqual(
            geo.initial_bearing_deg(*PAOM, *UHMA), 279.35, places=1)

    def test_cross_track_at_dateline(self):
        brg = geo.initial_bearing_deg(*UHMA, *PAOM)
        mid = geo.destination_point(UHMA[0], UHMA[1], brg, 215.8)
        xtk, along = geo.cross_track_and_distance(
            mid[0], mid[1], UHMA[0], UHMA[1], PAOM[0], PAOM[1])
        self.assertAlmostEqual(xtk, 0.0, delta=1.0)
        self.assertAlmostEqual(along, 215.8, delta=1.0)

    def test_build_route_across_dateline(self):
        result = route.build_route(
            [
                {"ident": "UHMA", "lat": UHMA[0], "lon": UHMA[1]},
                {"ident": "PAOM", "lat": PAOM[0], "lon": PAOM[1]},
            ],
            {"cruise_tas_kt": 400.0, "cruise_fuel_flow_kg_h": 1200.0},
        )
        self.assertEqual(len(result["legs"]), 1)
        leg = result["legs"][0]
        self.assertAlmostEqual(leg["distance_nm"], 431.62, places=1)
        self.assertAlmostEqual(leg["bearing_deg"], 84.13, places=1)
        self.assertGreater(leg["fuel_kg"], 0.0)
        self.assertAlmostEqual(
            result["total_distance_nm"], leg["distance_nm"], places=6)

    def test_ferry_fast_distance_across_dateline(self):
        a = prepare_geo({"lat": UHMA[0], "lon": UHMA[1]})
        b = prepare_geo({"lat": PAOM[0], "lon": PAOM[1]})
        self.assertAlmostEqual(fast_nm(a, b), 431.62, places=1)


if __name__ == "__main__":
    unittest.main()
