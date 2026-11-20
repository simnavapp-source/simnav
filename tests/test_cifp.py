import csv
import tempfile
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.routes import build_router
from simnav.navdata import NavDatabase, cifp

CIFP_TEXT = """SID:010,5,AMSA1Y,RW07,DG072,ED,P,C,EY  , ,   ,DF, , , , , ,      ,    ,    ,    ,    , ,     ,     ,05000, ,   ,    ,   ,EDDG,ED,P,A, , , , ;
SID:020,5,AMSA1Y,RW07,DG073,ED,P,C,E   ,L,   ,DF, , , , , ,      ,    ,    ,    ,    , ,     ,     ,     , ,   ,    ,   , , , , , , , , ;
SID:030,5,AMSA1Y,RW07,AMSAN,ED,E,A,EE  , ,   ,TF, , , , , ,      ,    ,    ,    ,    , ,     ,     ,     , ,   ,    ,   , , , , , , , , ;
SID:010,5,AMSA1W,RW25,DG259,ED,P,C,E   , ,   ,DF, , , , , ,      ,    ,    ,    ,    , ,     ,     ,05000, ,   ,    ,   ,EDDG,ED,P,A, , , , ;
STAR:010,5,HMM1A,RW07,HMM,ED,D, ,V  H, ,   ,IF, , , , , ,      ,    ,    ,    ,    ,+,05000,     ,     , ,   ,    ,   ,EDDG,ED,P,A, , , , ;
STAR:020,5,HMM1A,RW07,SUVOX,ED,E,A,EE H, ,   ,TF, , , , , ,      ,    ,    ,    ,    ,+,05000,     ,     , ,   ,    ,   , , , , , , , , ;
APPCH:010,A,I07-Y,HMM,HMM,ED,D, ,V  C, ,   ,FD, ,HMM,ED,D, ,      ,0000,0000,3100,0100,+,05000,     ,     , ,   ,    ,   , , , , , ,0,D,S;
APPCH:020,A,I07-Y,HMM,D310P,ED,P,C,EY  , ,   ,CF, ,HMM,ED,D, ,      ,3100,0155,3100,0055,+,03000,     ,     , ,   ,    ,   , , , , , ,0,D,S;
APPCH:030,I,I07-Y, ,RW07,ED,P,G,G  M, ,   ,CF, ,IMOE,ED,P,I,      ,2471,0013,0670,0088, ,00212,     ,     , ,   ,-300,   , , , , , ,0,D,S;
RWY:RW07 ,+0031,      ,00156, ,IMOE,1,   ;N52075347,E007401218,0000;
RWY:RW25 ,-0031,      ,00158, ,IMOW,3,   ;N52081416,E007415012,0656;
~ copia de teste, nao e procedimento
"""

FIX = """I
1100 Version - data cycle 2401
52.140327778 7.711480556 DG072 EDDG ED 4464727 DG072
52.139000000 7.705000000 DG073 EDDG ED 4464727 DG073
99
"""

NAV = """I
1100 Version - data cycle 2401
3 51.856866667 7.708294444 217 11565 130 2.000 HMM ENRT ED HAMM VOR/DME
99
"""

APT = """I
1000 Version - data cycle 2401
1 159 0 0 EDDG Muenster
100 45.11 1 0 0.00 1 3 0  07 52.1315120 7.6700750 0 0 3 6 0 0 25 52.1378410 7.7000160 190 0 3 2 1 1
99
"""

SHORT_CIFP = """SID:010,5,AMSA1Y,RW07,DG072,ED,P,C,DF
SID:020,5,AMSA1Y,RW07,DG073,ED,P,C,TF
SID:030,5,AMSA1Y,RW07,HMM,ED,E,A,TF
SID:040,5,AMSA1Y,RW07,ZZZZZ,ED,E,A,TF
RWY:RW07 ,+0031,      ,00156, ,IMOE,1,   ;N52075347,E007401218,0000;
RWY:RW25 ,-0031,      ,00158, ,IMOW,3,   ;N52081416,E007415012,0656;
APPCH:030,I,I07-Y, ,RW07,ED,P,G,CF
"""


class CifpParserTest(unittest.TestCase):
    def setUp(self):
        self.runways, self.procedures = cifp.parse_cifp_text(CIFP_TEXT)

    def test_parse_runways(self):
        self.assertEqual(set(self.runways), {"07", "25"})
        rw07 = self.runways["07"]
        self.assertAlmostEqual(rw07.lat, 52 + 7 / 60 + 53.47 / 3600, places=6)
        self.assertAlmostEqual(rw07.lon, 7 + 40 / 60 + 12.18 / 3600, places=6)
        rw25 = self.runways["25"]
        self.assertAlmostEqual(rw25.lat, 52 + 8 / 60 + 14.16 / 3600, places=6)
        self.assertAlmostEqual(rw25.lon, 7 + 41 / 60 + 50.12 / 3600, places=6)

    def test_group_sid_with_three_legs(self):
        sids = [p for p in self.procedures if p.kind == "SID" and p.ident == "AMSA1Y"]
        self.assertEqual(len(sids), 1)
        proc = sids[0]
        self.assertEqual(proc.transition, "RW07")
        self.assertEqual(proc.runway, "07")
        self.assertEqual(proc.path, ["DG072", "DG073", "AMSAN"])
        self.assertEqual([fix.ident for fix in proc.fixes], proc.path)
        self.assertEqual([leg.type for leg in proc.legs], ["DF", "DF", "TF"])
        self.assertEqual(proc.legs[0].level_off, 5000)

    def test_ident_transition_and_fix(self):
        star = next(p for p in self.procedures if p.kind == "STAR")
        self.assertEqual(star.ident, "HMM1A")
        self.assertEqual(star.transition, "RW07")
        self.assertEqual([fix.ident for fix in star.fixes], ["HMM", "SUVOX"])

        approaches = [p for p in self.procedures if p.kind == "APPCH"]
        self.assertEqual(len(approaches), 2)
        arrival = approaches[0]
        self.assertEqual(arrival.ident, "I07-Y")
        self.assertEqual(arrival.transition, "HMM")
        self.assertEqual(arrival.runway, "07")  # derivada do ident I07-Y
        self.assertEqual([fix.ident for fix in arrival.fixes], ["HMM", "D310P"])
        final = approaches[1]
        self.assertEqual(final.transition, "")
        self.assertEqual([fix.ident for fix in final.fixes], ["RW07"])
        self.assertEqual(final.runway, "07")

    def test_ignores_other_lines(self):
        self.assertEqual(len(self.procedures), 5)

    def test_approach_types(self):
        cases = {
            "I07-Y": "ILS",
            "I09L": "ILS",
            "ILS25": "ILS",
            "L07": "LOC",
            "LOC07": "LOC",
            "RNAV07": "RNAV",
            "RNP07": "RNAV",
            "GNSS27": "RNAV",
            "V07": "VOR",
            "N07": "NDB",
            "XYZ": "UNKNOWN",
        }
        for ident, expected in cases.items():
            with self.subTest(ident=ident):
                self.assertEqual(cifp.classify_approach_type(ident), expected)
        approach = next(p for p in self.procedures if p.kind == "APPCH")
        self.assertEqual(approach.approach_type, "ILS")
        self.assertEqual(approach.to_dict()["approach_type"], "ILS")
        self.assertEqual(cifp.runway_from_ident("I09L", "APPCH"), "09L")
        self.assertEqual(cifp.runway_from_ident("RNP27", "APPCH"), "27")
        self.assertEqual(cifp.runway_from_ident("AMSA1W", "SID"), "")

    def test_bearing(self):
        bearing = cifp.geographic_bearing(52.1315120, 7.6700750, 52.1378410, 7.7000160)
        self.assertAlmostEqual(bearing, 71.0, delta=0.5)


class NavProceduresTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.custom = self.root / "custom"
        self.custom.mkdir()
        (self.custom / "earth_nav.dat").write_text(NAV, encoding="utf-8")
        (self.custom / "earth_fix.dat").write_text(FIX, encoding="utf-8")
        (self.custom / "apt.dat").write_text(APT, encoding="utf-8")
        cache = self.root / "cache"
        (cache / "ourairports").mkdir(parents=True)
        with open(cache / "ourairports" / "runways.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["airport_ident", "length_ft", "closed", "le_ident", "he_ident"])
            writer.writerow(["EDDG", "7119", "0", "07", "25"])
        self.db = NavDatabase(cache_dir=str(cache))
        self.db.load(custom_data_path=str(self.custom), apt_dat_path=str(self.custom / "apt.dat"))

    def test_found_false(self):
        result = self.db.load_procedures("ZZZZ")
        self.assertEqual(result, {
            "icao": "ZZZZ",
            "found": False,
            "source": None,
            "runways": [],
            "sids": [],
            "stars": [],
            "approaches": [],
        })

    def test_invalid_icao_is_rejected(self):
        result = self.db.load_procedures("..\\secret")
        self.assertFalse(result["found"])

    def test_end_to_end(self):
        cifp_dir = self.custom / "CIFP"
        cifp_dir.mkdir()
        (cifp_dir / "EDDG.dat").write_text(SHORT_CIFP, encoding="utf-8")
        result = self.db.load_procedures("EDDG")

        self.assertEqual(set(result), {
            "icao", "found", "source", "runways", "sids", "stars", "approaches"
        })
        self.assertEqual(result["icao"], "EDDG")
        self.assertTrue(result["found"])
        self.assertEqual(result["source"], str(cifp_dir / "EDDG.dat"))

        self.assertEqual(len(result["runways"]), 1)
        runway = result["runways"][0]
        self.assertEqual(runway["ident"], "07")
        self.assertAlmostEqual(runway["lat"], 52.1315120, places=6)
        self.assertAlmostEqual(runway["lon"], 7.6700750, places=6)
        self.assertEqual(runway["length_m"], 2170)
        self.assertEqual(runway["heading"], 71)

        self.assertEqual(len(result["sids"]), 1)
        sid = result["sids"][0]
        self.assertEqual(set(sid), {"ident", "transition", "runway", "fixes", "legs"})
        self.assertEqual([leg["type"] for leg in sid["legs"]], ["DF", "TF", "TF", "TF"])
        self.assertIsNone(sid["legs"][3]["lat"])
        self.assertEqual(sid["ident"], "AMSA1Y")
        self.assertEqual(sid["transition"], "RW07")
        self.assertEqual(sid["runway"], "07")
        by_ident = {fix["ident"]: fix for fix in sid["fixes"]}
        self.assertAlmostEqual(by_ident["DG072"]["lat"], 52.140327778, places=6)
        self.assertAlmostEqual(by_ident["DG073"]["lon"], 7.705000000, places=6)
        self.assertAlmostEqual(by_ident["HMM"]["lat"], 51.856866667, places=6)
        self.assertIsNone(by_ident["ZZZZZ"]["lat"])
        self.assertIsNone(by_ident["ZZZZZ"]["lon"])
        self.assertTrue(all(set(fix) == {"ident", "lat", "lon"} for fix in sid["fixes"]))

        self.assertEqual(len(result["approaches"]), 1)
        approach = result["approaches"][0]
        self.assertEqual(set(approach), {
            "ident", "approach_type", "runway", "transition", "fixes", "legs"
        })
        self.assertEqual(approach["ident"], "I07-Y")
        self.assertEqual(approach["approach_type"], "ILS")
        self.assertEqual(approach["runway"], "07")
        self.assertAlmostEqual(approach["fixes"][0]["lat"], 52.1315120, places=6)

    def test_cache(self):
        cifp_dir = self.custom / "CIFP"
        cifp_dir.mkdir()
        (cifp_dir / "EDDG.dat").write_text(SHORT_CIFP, encoding="utf-8")
        first = self.db.load_procedures("EDDG")
        (cifp_dir / "EDDG.dat").write_text("", encoding="utf-8")
        self.assertIs(self.db.load_procedures("EDDG"), first)


class ProceduresRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        custom = self.root / "custom"
        custom.mkdir()
        (custom / "earth_nav.dat").write_text(NAV, encoding="utf-8")
        (custom / "earth_fix.dat").write_text(FIX, encoding="utf-8")
        (custom / "apt.dat").write_text(APT, encoding="utf-8")
        (custom / "CIFP").mkdir()
        (custom / "CIFP" / "EDDG.dat").write_text(SHORT_CIFP, encoding="utf-8")
        self.db = NavDatabase(cache_dir=str(self.root / "cache"))
        self.db.load(custom_data_path=str(custom), apt_dat_path=str(custom / "apt.dat"))
        state = {
            "navdb": self.db,
            "telemetry": None,
            "config": {"navdata": {}, "charts": {}},
            "charts": None,
            "airports": None,
            "weather": None,
            "db": None,
        }
        app = FastAPI()
        app.include_router(build_router(state))
        self.client = TestClient(app)

    def test_missing_icao(self):
        self.assertEqual(self.client.get("/api/procedures").status_code, 400)

    def test_traversal_icao(self):
        self.assertEqual(self.client.get("/api/procedures", params={"icao": "../secret"}).status_code, 400)

    def test_ok(self):
        response = self.client.get("/api/procedures", params={"icao": "eddg"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["found"])
        self.assertEqual(response.json()["icao"], "EDDG")


if __name__ == "__main__":
    unittest.main()
