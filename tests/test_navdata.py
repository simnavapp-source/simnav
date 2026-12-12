import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from simnav.navdata import NavDatabase
from simnav.navdata.parser import parse_awy_file

NAV = """I
1100 Version - data cycle 2401, build 20240101
3 47.43538890 -122.30961110 354 11680 130 19.0 SEA K1 SEATTLE VORTAC
2 47.63252778 -122.38952778 0 362 50 0.0 BF ENRT K1 NOLLA NDB
4 47.42939200 -122.30805600 338 11030 25 180.343 ISNQ KSEA 16L ILS-cat-I
12 47.43433300 -122.30630000 369 11030 25 0.000 ISNQ KSEA 16L DME-ILS
99
"""

FIX = """I
1100 Version - data cycle 2401
46.646819444 -123.722388889 AAYRR KSEA K1 4530263 AAYRR
37.770908333 -122.082811111 AAAME ENRT K2 4530263 AAAME
99
"""

APT = """I
1000 Version - data cycle 2401
1 21 1 0 KBFI Boeing Field King Co Intl
100 29.87 1 0 0.15 0 2 1 13L 47.53801700 -122.30746100 73.15 0.00 2 0 0 1 31R 47.52919200 -122.30000000 110.95 0.00 2 0 0 1
1 433 1 0 KSEA Seattle Tacoma Intl
100 45.00 1 0 0.15 0 2 1 16L 47.46381000 -122.31098500 0.00 0.00 0 0 0 0 34R 47.43797000 -122.31121000 0.00 0.00 0 0 0 0
99
"""


class NavdataTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "earth_nav.dat").write_text(NAV, encoding="utf-8")
        (self.root / "earth_fix.dat").write_text(FIX, encoding="utf-8")
        (self.root / "apt.dat").write_text(APT, encoding="utf-8")
        self.db = NavDatabase(cache_dir=str(self.root / "cache"))
        self.db.load(
            custom_data_path=str(self.root),
            apt_dat_path=str(self.root / "apt.dat"),
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_counts(self):
        stats = self.db.stats()
        self.assertEqual(stats["navaids"], 4)
        self.assertEqual(stats["fixes"], 2)
        self.assertEqual(stats["airports"], 2)

    def test_reload_uses_dat_cache(self):
        from simnav.navdata import parser as navparser

        db = NavDatabase(cache_dir=str(self.root / "cache"))

        def boom(*_args, **_kwargs):
            raise AssertionError("earth_fix.dat relido mesmo com cache válido")

        original = navparser.parse_fix_file
        navparser.parse_fix_file = boom
        try:
            db.load(
                custom_data_path=str(self.root),
                apt_dat_path=str(self.root / "apt.dat"),
            )
        finally:
            navparser.parse_fix_file = original
        stats = db.stats()
        self.assertEqual(stats["navaids"], 4)
        self.assertEqual(stats["fixes"], 2)
        self.assertEqual(stats["airports"], 2)

    def test_dat_cache_invalidated_when_file_changes(self):
        fix_path = self.root / "earth_fix.dat"
        fix_path.write_text(FIX.replace("AAYRR", "AAYRS"), encoding="utf-8")
        db = NavDatabase(cache_dir=str(self.root / "cache"))
        db.load(
            custom_data_path=str(self.root),
            apt_dat_path=str(self.root / "apt.dat"),
        )
        self.assertEqual(db.stats()["fixes"], 2)
        self.assertTrue(db.resolve("AAYRS"))

    def test_vor(self):
        vor = self.db.resolve("SEA")
        self.assertEqual(vor["type"], "VOR")
        self.assertEqual(vor["frequency_display"], "116.80 MHz")

    def test_ndb(self):
        ndb = self.db.resolve("BF")
        self.assertEqual(ndb["type"], "NDB")
        self.assertEqual(ndb["frequency_display"], "362 kHz")

    def test_ils_airport(self):
        ils = self.db.resolve("ISNQ")
        self.assertEqual(ils["type"], "ILS")
        self.assertEqual(ils["airport"], "KSEA")

    def test_fix(self):
        fix = self.db.resolve("AAYRR")
        self.assertEqual(fix["type"], "FIX")
        self.assertAlmostEqual(fix["lat"], 46.646819444, places=6)

    def test_airport_reference(self):
        apt = self.db.find_airport("KBFI")
        self.assertIsNotNone(apt)
        self.assertAlmostEqual(apt.lat, (47.53801700 + 47.52919200) / 2, places=4)
        self.assertEqual(len(apt.runways), 2)

    def test_search(self):
        results = self.db.search("SEA")
        idents = [r["ident"] for r in results]
        self.assertIn("SEA", idents)
        self.assertIn("KSEA", idents)


class DuplicateIdentResolutionTest(unittest.TestCase):
    """IDs repetidos precisam ser desempatados por distância real (NM)."""

    def test_near_uses_haversine_not_squared_degrees(self):
        db = NavDatabase(cache_dir=tempfile.mkdtemp())
        def navaid(lat, lon):
            return SimpleNamespace(ident="RG", lat=lat, lon=lon, name="RG", type="VOR",
                                   elevation_ft=None, airport=None, frequency_display="")
        rg_far = navaid(41.619583333, 60.601527778)
        rg_near = navaid(54.5395, 55.886944444)
        db.navaids_by_ident = {"RG": [rg_far, rg_near]}
        # ADODA (52.54N 75.09E): em graus quadrados o NDB de Urgench parece
        # mais perto; em NM o VOR de Ufa é o correto.
        found = db.resolve("RG", near=(52.541666667, 75.098333333))
        self.assertAlmostEqual(found["lat"], rg_near.lat, places=6)
        self.assertAlmostEqual(found["lon"], rg_near.lon, places=6)


class RunwayJunkRegressionTest(unittest.TestCase):
    def load_apt(self, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "apt.dat").write_text(text, encoding="utf-8")
        db = NavDatabase(cache_dir=str(root / "cache"))
        db.load(apt_dat_path=str(root / "apt.dat"))
        return db

    def test_displaced_threshold_values_are_not_runways(self):
        db = self.load_apt(
            "I\n1000 Version\n"
            "1 20 0 0 VYPN Pathein\n"
            "100 40.00 2 1 0.25 0 0 0  06 16.8064164 94.7618561 0 61 2 0 0 0"
            " 24 16.8177501 94.7857886 91 61 2 0 0 0\n"
            "99\n"
        )
        apt = db.find_airport("VYPN")
        self.assertIsNotNone(apt)
        idents = sorted(r.ident for r in apt.runways)
        self.assertEqual(idents, ["06", "24"])
        self.assertAlmostEqual(apt.lat, (16.8064164 + 16.8177501) / 2, places=6)
        self.assertAlmostEqual(apt.lon, (94.7618561 + 94.7857886) / 2, places=6)

    def test_heliport_kept_via_helipads(self):
        db = self.load_apt(
            "I\n1000 Version\n"
            "17      0 0 0 ENQA [H] Troll A Platform\n"
            "102 H1 60.6450000 3.7247220 0.0 12.00 12.00 15 0 0 0.00 0\n"
            "99\n"
        )
        apt = db.find_airport("ENQA")
        self.assertIsNotNone(apt)
        self.assertEqual(apt.runways, [])
        self.assertEqual(len(apt.helipads), 1)
        self.assertAlmostEqual(apt.lat, 60.645, places=6)
        self.assertAlmostEqual(apt.lon, 3.7247220, places=6)

    def test_airport_without_location_is_dropped(self):
        db = self.load_apt(
            "I\n1000 Version\n"
            "1 21 1 0 KBFI Boeing Field\n"
            "99\n"
        )
        self.assertIsNone(db.find_airport("KBFI"))
        self.assertEqual(db.stats()["airports"], 0)


class AirwayDirectionTest(unittest.TestCase):
    def test_xp1100_directional_restriction(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "earth_awy.dat"
        path.write_text(
            "I\n1100 Version - data cycle 2401\n"
            "EEEE K1 11 BBBB K2 11 N 2 180 450 J13\n"
            "CCCC K1 11 DDDD K2 11 F 1  40 180 V12\n"
            "99\n",
            encoding="utf-8",
        )
        segments = parse_awy_file(path)
        # O parser mantém o código bruto do X-Plane (N/F/B); a normalização para
        # "two-way"/"one-way" acontece em to_dict()/airways.py.
        self.assertEqual([s.direction for s in segments], ["N", "F"])
        self.assertEqual(segments[0].to_dict()["direction"], "two-way")
        self.assertEqual(segments[1].to_dict()["direction"], "one-way")
        self.assertEqual((segments[0].min_fl, segments[0].max_fl), (180, 450))


if __name__ == "__main__":
    unittest.main()
