import tempfile
import unittest
from pathlib import Path

from simnav.navdata.database import NavDatabase
from simnav.navdata.geo import _max_items, query_geo
from simnav.navdata.parser import parse_awy_file


class Obj:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


AWY_SAMPLE = """I
1100 Version - data cycle 2610, build 20260927, metadata AwyXP1100.
07EBA DT 11 GILEX DT 11 N 1  95 245 G869
SEVEN IN 11 PATHEIN IN 11 N 1   0 195 W31
BADLINE
SEVEN IN 11 PATHEIN IN 11 N 1   0 195 999
J100 IN 11 SEVEN IN 11 N 1 180 450 J100
99
"""

class ParseAwyTest(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "earth_awy.dat"
            path.write_text(text, encoding="utf-8")
            return parse_awy_file(path)

    def test_parses_valid_lines_and_skips_junk(self):
        segments = self.parse(AWY_SAMPLE)
        self.assertEqual(len(segments), 3)
        names = [s.airway for s in segments]
        self.assertEqual(names, ["G869", "W31", "J100"])

    def test_fields(self):
        seg = self.parse(AWY_SAMPLE)[1]
        self.assertEqual(seg.fix1, "SEVEN")
        self.assertEqual(seg.region1, "IN")
        self.assertEqual(seg.fix2, "PATHEIN")
        self.assertEqual(seg.region2, "IN")
        self.assertEqual(seg.min_fl, 0)
        self.assertEqual(seg.max_fl, 195)

    def test_high_classification(self):
        segments = self.parse(AWY_SAMPLE)
        by_name = {s.airway: s for s in segments}
        self.assertFalse(by_name["W31"].high)
        self.assertTrue(by_name["J100"].high)


class ResolveTest(unittest.TestCase):
    def test_load_and_resolve_airways(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom = Path(tmp)
            (custom / "earth_fix.dat").write_text(
                "I\n1100 Version\n"
                "17.440000 85.810000 SEVEN ENRT IN 11 FIX POINT\n"
                "16.900000 94.780000 PATHEIN ENRT IN 11 FIX POINT\n"
                "22.000000 84.000000 07EBA ENRT DT 11 FIX POINT\n"
                "21.000000 86.000000 GILEX ENRT DT 11 FIX POINT\n"
                "18.000000 87.000000 J100 ENRT IN 11 FIX POINT\n"
                "99\n",
                encoding="utf-8",
            )
            (custom / "earth_awy.dat").write_text(AWY_SAMPLE, encoding="utf-8")
            navdb = NavDatabase(cache_dir=str(custom / "cache"))
            stats = navdb.load(custom_data_path=str(custom))
            self.assertEqual(stats["airways"], 3)
            self.assertEqual(stats["airways_resolved"], 3)
            self.assertEqual(stats["airways_skipped"], 0)
            seg = next(s for s in navdb.airway_segments if s.airway == "W31")
            self.assertAlmostEqual(seg.lat1, 17.44, places=4)
            self.assertAlmostEqual(seg.lon1, 85.81, places=4)
            self.assertAlmostEqual(seg.lat2, 16.90, places=4)
            self.assertAlmostEqual(seg.lon2, 94.78, places=4)


class QueryGeoTest(unittest.TestCase):
    def setUp(self):
        self.navdb = Obj(
            airports=[
                Obj(icao="VEBS", name="Bhubaneswar", lat=20.2478, lon=85.8182,
                    elevation_ft=138, runways=[]),
                Obj(icao="VYPN", name="Pathein", lat=16.8112, lon=94.7754,
                    elevation_ft=20, runways=[]),
                Obj(icao="KJFK", name="New York", lat=40.6398, lon=-73.7789,
                    elevation_ft=13, runways=[]),
            ],
            navaids=[
                Obj(ident="BBI", name="BHUBANESWAR", type="VOR", lat=20.2440,
                    lon=85.8170, frequency_display="114.60 MHz"),
                Obj(ident="AAE", name="ELSEWHERE", type="VOR", lat=32.0, lon=-80.0,
                    frequency_display="115.00 MHz"),
            ],
            fixes=[
                Obj(ident="SEVEN", name="SEVEN", lat=17.44, lon=85.81),
                Obj(ident="FARAWAY", name="FARAWAY", lat=10.0, lon=10.0),
            ],
            airway_segments=[],
        )

    def test_bbox_filter_airports(self):
        out = query_geo(self.navdb, (80.0, 15.0, 100.0, 22.0), 7, ["airports"])
        layer = out["layers"]["airports"]
        self.assertEqual(layer["count"], 2)
        self.assertFalse(layer["gated"])
        ids = {f["id"] for f in layer["features"]}
        self.assertEqual(ids, {"VEBS", "VYPN"})

    def test_airport_runway_fields_from_ourairports(self):
        airports_db = Obj(
            runways={"VEBS": [{"length_ft": 9000, "surface": "ASP"}]},
            by_ident={},
        )
        out = query_geo(
            self.navdb, (80.0, 15.0, 100.0, 22.0), 7, ["airports"],
            airports_db=airports_db,
        )
        feats = {f["id"]: f for f in out["layers"]["airports"]["features"]}
        self.assertEqual(feats["VEBS"]["rwy_ft"], 9000)
        self.assertEqual(feats["VEBS"]["surface"], "ASP")
        self.assertEqual(feats["VYPN"]["rwy_ft"], 0)
        self.assertEqual(feats["VYPN"]["surface"], "")

    def test_bbox_across_dateline_returns_both_sides(self):
        self.navdb.airports = [
            Obj(icao="UHMA", name="Ugolny", lat=64.73, lon=177.74,
                elevation_ft=0, runways=[]),
            Obj(icao="PAGM", name="Gambell", lat=63.78, lon=-171.73,
                elevation_ft=0, runways=[]),
            Obj(icao="KJFK", name="New York", lat=40.64, lon=-73.78,
                elevation_ft=0, runways=[]),
        ]
        # Formas aceitas: travessia explícita (min > max), a leste de 180
        # (168..203) e a oeste de -180 (-192..-157). Todas são a mesma tela.
        for bbox in ((168.0, 60.0, -157.0, 70.0),
                     (168.0, 60.0, 203.0, 70.0),
                     (-192.0, 60.0, -157.0, 70.0)):
            out = query_geo(self.navdb, bbox, 7, ["airports"])
            ids = {f["id"] for f in out["layers"]["airports"]["features"]}
            self.assertEqual(ids, {"UHMA", "PAGM"}, bbox)
            self.assertTrue(out["bbox"][0] > out["bbox"][2], bbox)

    def test_zoom_gating(self):
        out = query_geo(self.navdb, (80.0, 15.0, 100.0, 22.0), 5,
                        ["fixes", "navaids", "airways"])
        self.assertTrue(out["layers"]["fixes"]["gated"])
        self.assertFalse(out["layers"]["navaids"]["gated"])
        self.assertEqual(out["layers"]["navaids"]["count"], 1)
        self.assertTrue(out["layers"]["airways"]["gated"])

    def test_fixes_shown_at_high_zoom(self):
        out = query_geo(self.navdb, (80.0, 15.0, 100.0, 22.0), 9, ["fixes"])
        layer = out["layers"]["fixes"]
        self.assertFalse(layer["gated"])
        self.assertEqual(layer["count"], 1)
        self.assertEqual(layer["features"][0]["id"], "SEVEN")

    def test_cap_marks_truncated(self):
        many = [
            Obj(icao=f"K{i:04d}", name="Field", lat=20.0 + i * 0.001, lon=85.0 + i * 0.001,
                elevation_ft=0, runways=[])
            for i in range(700)
        ]
        self.navdb.airports = many
        out = query_geo(self.navdb, (80.0, 15.0, 100.0, 25.0), 7, ["airports"])
        layer = out["layers"]["airports"]
        self.assertEqual(layer["count"], _max_items("airports", 7))
        self.assertTrue(layer["truncated"])

    def test_cap_distributes_across_bbox(self):
        # 700 aeroportos espalhados pela Europa, acima do limite da camada.
        many = [
            Obj(icao=f"K{i:04d}", name="Field",
                lat=36.0 + (i % 28) * 0.85, lon=-9.0 + (i // 28) * 1.5,
                elevation_ft=0, runways=[])
            for i in range(700)
        ]
        self.navdb.airports = many
        out = query_geo(self.navdb, (-10.0, 35.0, 30.0, 60.0), 7, ["airports"])
        layer = out["layers"]["airports"]
        self.assertEqual(layer["count"], _max_items("airports", 7))
        self.assertTrue(layer["truncated"])
        lons = [f["lon"] for f in layer["features"]]
        lats = [f["lat"] for f in layer["features"]]
        # O cap antigo devolvia só os pontos mais próximos do centro do bbox.
        self.assertLess(min(lons), -5.0)
        self.assertGreater(max(lons), 20.0)
        self.assertLess(min(lats), 38.0)
        self.assertGreater(max(lats), 55.0)

    def test_cap_prefers_icao_airports_over_local_strips(self):
        strips = [
            Obj(icao=f"X{i:05d}", name="Strip",
                lat=47.4 + (i % 20) * 0.01, lon=8.0 + (i // 20) * 0.01,
                elevation_ft=0, runways=[])
            for i in range(450)
        ]
        real = [
            Obj(icao="EGLL", name="London", lat=51.47, lon=-0.45, elevation_ft=83, runways=[]),
            Obj(icao="LFPG", name="Paris", lat=49.01, lon=2.55, elevation_ft=392, runways=[]),
            Obj(icao="EDDF", name="Frankfurt", lat=50.03, lon=8.56, elevation_ft=364, runways=[]),
            Obj(icao="LEMD", name="Madrid", lat=40.47, lon=-3.56, elevation_ft=1998, runways=[]),
        ]
        self.navdb.airports = strips + real
        out = query_geo(self.navdb, (-10.0, 35.0, 30.0, 60.0), 7, ["airports"])
        ids = {f["id"] for f in out["layers"]["airports"]["features"]}
        self.assertTrue({"EGLL", "LFPG", "EDDF", "LEMD"}.issubset(ids))

    def test_cap_distributes_navaids(self):
        many = [
            Obj(ident=f"N{i:04d}", name="Nav", type="VOR" if i % 2 else "NDB",
                lat=36.0 + (i % 28) * 0.85, lon=-9.0 + (i // 28) * 1.5,
                frequency_display="114.00 MHz")
            for i in range(700)
        ]
        self.navdb.navaids = many
        out = query_geo(self.navdb, (-10.0, 35.0, 30.0, 60.0), 6, ["navaids"])
        layer = out["layers"]["navaids"]
        self.assertEqual(layer["count"], _max_items("navaids", 6))
        self.assertTrue(layer["truncated"])
        lons = [f["lon"] for f in layer["features"]]
        self.assertLess(min(lons), -5.0)
        self.assertGreater(max(lons), 20.0)

    def test_cap_grid_is_world_anchored(self):
        # Dois bboxes deslocados ~20 km devem escolher praticamente os mesmos
        # itens na área em comum (sem "piscar" marcadores ao panear).
        many = [
            Obj(icao=f"K{i:04d}", name="Field",
                lat=44.0 + (i % 30) * 0.35, lon=-5.0 + (i // 30) * 0.5,
                elevation_ft=0, runways=[])
            for i in range(1200)
        ]
        self.navdb.airports = many
        a = query_geo(self.navdb, (-5.0, 44.0, 15.0, 54.0), 7, ["airports"])
        b = query_geo(self.navdb, (-4.8, 44.2, 15.2, 54.2), 7, ["airports"])

        def common(features):
            return {
                f["id"] for f in features
                if 44.2 <= f["lat"] <= 54.0 and -4.8 <= f["lon"] <= 15.0
            }

        sa = common(a["layers"]["airports"]["features"])
        sb = common(b["layers"]["airports"]["features"])
        overlap = len(sa & sb) / max(1, len(sa | sb))
        self.assertGreater(overlap, 0.9, f"sobreposição baixa: {overlap:.2f}")

    def test_cap_prefers_large_airports(self):
        big_codes = ["EGLL", "LFPG", "EDDF", "LEMD", "EHAM", "LIRF"]
        airports_db = Obj(by_ident={
            code: {"type": "large_airport", "scheduled_service": "yes"}
            for code in big_codes
        })
        strips = [
            Obj(icao=f"X{i:05d}", name="Strip",
                lat=36.0 + (i % 30) * 0.8, lon=-9.0 + (i // 30) * 2.0,
                elevation_ft=0, runways=[])
            for i in range(900)
        ]
        coords = [(51.5, -0.5), (49.0, 2.5), (50.0, 8.5), (40.5, -3.5),
                  (52.3, 4.8), (41.8, 12.2)]
        bigs = [
            Obj(icao=code, name=code, lat=lat, lon=lon, elevation_ft=0,
                runways=[Obj(lat=lat, lon=lon)])
            for code, (lat, lon) in zip(big_codes, coords)
        ]
        self.navdb.airports = strips + bigs
        out = query_geo(self.navdb, (-10.0, 35.0, 30.0, 60.0), 7,
                        ["airports"], airports_db=airports_db)
        ids = {f["id"] for f in out["layers"]["airports"]["features"]}
        self.assertTrue(set(big_codes).issubset(ids))

    def test_limits_grow_with_zoom(self):
        self.assertLess(_max_items("airports", 7), _max_items("airports", 12))
        self.assertLess(_max_items("navaids", 6), _max_items("navaids", 12))
        self.assertLess(_max_items("fixes", 9), _max_items("fixes", 12))

    def test_airway_intersection(self):
        cross = Obj(lat1=10.0, lon1=80.0, lat2=25.0, lon2=100.0,
                    min_fl=0, max_fl=195, airway="W31",
                    fix1="A", fix2="B")
        cross.to_dict = lambda: {"airway": cross.airway}
        far = Obj(lat1=-40.0, lon1=-70.0, lat2=-35.0, lon2=-60.0,
                  min_fl=0, max_fl=195, airway="A100",
                  fix1="C", fix2="D")
        far.to_dict = lambda: {"airway": far.airway}
        self.navdb.airway_segments = [cross, far]
        out = query_geo(self.navdb, (84.0, 16.0, 96.0, 21.0), 7, ["airways"])
        layer = out["layers"]["airways"]
        self.assertEqual(layer["count"], 1)
        self.assertEqual(layer["features"][0]["airway"], "W31")

    def test_airway_bbox_overlap_without_crossing(self):
        # A bbox do segmento cobre a viewport, mas a linha passa fora dela.
        corner = Obj(lat1=10.0, lon1=80.0, lat2=25.0, lon2=100.0,
                     min_fl=0, max_fl=195, airway="W31", fix1="A", fix2="B")
        corner.to_dict = lambda: {"airway": corner.airway}
        self.navdb.airway_segments = [corner]
        out = query_geo(self.navdb, (84.0, 21.5, 86.0, 23.0), 7, ["airways"])
        self.assertEqual(out["layers"]["airways"]["count"], 0)

    def test_unknown_zoom_bbox_error_shape(self):
        out = query_geo(self.navdb, (-180.0, -90.0, 180.0, 90.0), 3, ["airports"])
        self.assertEqual(out["layers"]["airports"]["gated"], False)


if __name__ == "__main__":
    unittest.main()
