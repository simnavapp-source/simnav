"""Testes do gerador de traslado (sem rede, sem servidor)."""

import unittest

from simnav.flight.ferry import _plan_ferry_attempt, plan_ferry, runway_info


class FakeAirports:
    def __init__(self):
        self.airports = []
        self.runways = {}

    def add(self, ident, lat, lon, country="BR", kind="large_airport", scheduled="yes", name=""):
        entry = {
            "ident": ident, "icao": ident, "iata": "", "name": name or ident,
            "type": kind, "city": "", "iso_country": country,
            "lat": lat, "lon": lon, "scheduled_service": scheduled,
        }
        self.airports.append(entry)
        return entry

    def add_runway(self, ident, length_ft, surface="ASPH", lighted=False):
        self.runways.setdefault(ident, []).append({
            "length_ft": length_ft, "surface": surface,
            "lighted": "1" if lighted else "0",
        })

    def get(self, ident):
        for entry in self.airports:
            if entry["ident"] == ident.upper():
                return dict(entry)
        return None


def database():
    db = FakeAirports()
    db.add("SBGO", -16.7, -49.2, name="Brasilia")
    db.add("SBSP", -23.4, -46.5, name="Sao Paulo")
    db.add("SBGR", -23.4, -46.5, name="Guarulhos")
    db.add("SBSV", -12.9, -38.5, name="Salvador")
    for ident in ("SBGO", "SBSP", "SBGR", "SBSV"):
        db.add_runway(ident, 10000)
    return db


class FerryTest(unittest.TestCase):
    def test_direct_flight_within_range(self):
        result = plan_ferry(database(), "SBGO", "SBSP", 1000)
        self.assertTrue(result["ok"], result)
        self.assertEqual(len(result["legs"]), 1)
        self.assertEqual(result["legs"][0]["from"], "SBGO")
        self.assertEqual(result["legs"][0]["to"], "SBSP")
        self.assertLess(result["legs"][0]["distance_nm"], 1000)

    def test_one_stop_between_origin_and_destination(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0)
        db.add("BBBB", 0, 0.5)
        db.add("CCCC", 0, 1.0)
        for ident in ("AAAA", "BBBB", "CCCC"):
            db.add_runway(ident, 9000)
        result = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0)
        self.assertTrue(result["ok"], result)
        self.assertEqual([leg["to"] for leg in result["legs"]], ["BBBB", "CCCC"])

    def test_paved_and_min_runway_filters(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0)
        db.add("BBBB", 0, 0.5)
        db.add("CCCC", 0, 1.0)
        db.add_runway("AAAA", 9000)
        db.add_runway("BBBB", 9000, surface="GRAVEL")
        db.add_runway("CCCC", 9000)
        fail = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, paved_only=True)
        self.assertFalse(fail["ok"])
        ok = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, paved_only=False)
        self.assertTrue(ok["ok"], ok)

        db.runways["BBBB"] = [{"length_ft": 3000, "surface": "ASPH"}]
        fail2 = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, min_runway_ft=6000)
        self.assertFalse(fail2["ok"])

    def test_international_and_avoid_country(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0)
        db.add("BBBB", 0, 0.5, country="XX", scheduled="no")
        db.add("CCCC", 0, 1.0)
        for ident in ("AAAA", "BBBB", "CCCC"):
            db.add_runway(ident, 9000)
        # BBBB é estruturado (pista balizada), mas não é internacional: serve
        # para testar apenas a flexibilização do filtro de internacional.
        db.runways["BBBB"] = [{"length_ft": 9000, "surface": "ASPH", "lighted": "1"}]
        flexed = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0)
        self.assertTrue(flexed["ok"], flexed)
        self.assertFalse(flexed["adjusted"]["international_only"])
        self.assertTrue(any("internacional" in w.lower() for w in flexed["warnings"]))
        self.assertTrue(plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, international_only=False)["ok"])
        # Países evitados nunca são flexibilizados automaticamente.
        avoided = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, avoid_countries=["XX"])
        self.assertFalse(avoided["ok"])

    def test_margin_reduces_usable_range(self):
        result = plan_ferry(database(), "SBGO", "SBSP", 1000, margin_pct=10)
        self.assertAlmostEqual(result["usable_nm"], 900.0)

    def test_reduces_margin_when_the_chain_just_misses(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0.0)
        db.add("BBBB", 0, 0.9)
        db.add("CCCC", 0, 1.8)
        for ident in ("AAAA", "BBBB", "CCCC"):
            db.add_runway(ident, 9000)
        strict = _plan_ferry_attempt(db, "AAAA", "CCCC", 60, margin_pct=10)
        self.assertFalse(strict["ok"])
        result = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=10)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["adjusted"]["margin_pct"], 5.0)
        self.assertTrue(any("margem reduzida" in w.lower() for w in result["warnings"]))
        self.assertEqual([leg["to"] for leg in result["legs"]], ["BBBB", "CCCC"])

    def test_backtracks_when_the_greedy_stop_is_a_dead_end(self):
        # X avanca muito, mas fica isolado a ~60 NM do destino: nenhum vizinho
        # alcancavel aproxima dele. A malha real contorna pela lateral.
        db = FakeAirports()
        db.add("AAAA", 0.0, 0.0)
        db.add("XXXX", 0.0, 2.0)
        db.add("YYYY", 0.8, 0.5)
        db.add("ZZZZ", 0.8, 1.1)
        db.add("WWWW", 0.8, 1.7)
        db.add("VVVV", 0.85, 2.55)
        db.add("CCCC", 0.0, 3.0)
        for ident in ("AAAA", "XXXX", "YYYY", "ZZZZ", "WWWW", "VVVV", "CCCC"):
            db.add_runway(ident, 9000)
        result = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0)
        self.assertTrue(result["ok"], result)
        self.assertEqual(
            [leg["to"] for leg in result["legs"]],
            ["YYYY", "ZZZZ", "WWWW", "VVVV", "CCCC"],
        )

    def test_allows_short_setback_when_progress_only_chain_dead_ends(self):
        # X avança quase até o destino, mas fica isolado. A única continuação
        # começa com Y, que aumenta a distância direta — era descartado antes e
        # fazia LFBO→SBGR parar em Cabo Verde.
        db = FakeAirports()
        for ident, lat, lon in [
            ("AAAA", 0.0, 0.0), ("XXXX", 0.0, 0.9), ("YYYY", 0.8, 0.1),
            ("ZZZZ", 1.2, 0.8), ("VVVV", 0.8, 1.6), ("CCCC", 0.0, 2.0),
        ]:
            db.add(ident, lat, lon)
            db.add_runway(ident, 9000)
        result = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0)
        self.assertTrue(result["ok"], result)
        self.assertEqual(
            [leg["to"] for leg in result["legs"]],
            ["YYYY", "ZZZZ", "VVVV", "CCCC"],
        )

    def test_explores_past_seven_dead_end_shortcuts(self):
        # Reproduz o Atlântico de UASP→SBGO/SBBR: vários atalhos para Cabo Verde
        # pontuam mais que a Ilha da Ascensão, mas não têm continuação. O caminho
        # válido só aparece em 8º lugar; com MAX_BRANCH=4 a malha falhava.
        db = FakeAirports()
        db.add("AAAA", 0.0, 0.0, name="origem")
        for i in range(7):
            db.add(f"T{i}", i * 0.01, 0.99 - i * 0.004, name=f"beco {i}")
        chain = [
            ("G1", 0.95, 0.20), ("G2", 1.01, 0.80), ("G3", 1.00, 1.70),
            ("G4", 0.90, 2.60), ("G5", 0.80, 3.50), ("G6", 0.70, 4.40),
            ("G7", 0.60, 5.30), ("G8", 0.50, 6.20), ("G9", 0.40, 7.10),
        ]
        for ident, lat, lon in chain:
            db.add(ident, lat, lon, name=ident)
        db.add("CCCC", 0.0, 8.0, name="destino")
        for airport in db.airports:
            db.add_runway(airport["ident"], 9000)

        result = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0)
        self.assertTrue(result["ok"], result)
        self.assertEqual(
            [leg["to"] for leg in result["legs"]],
            ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "CCCC"],
        )

    def test_unreachable_reports_failure(self):
        result = plan_ferry(database(), "SBGO", "SBSP", 10)
        self.assertFalse(result["ok"])
        self.assertIn("autonomia", result["error"].lower())

    def test_runway_info(self):
        info = runway_info([{"length_ft": 8000, "surface": "ASPH"}, {"length_ft": 4000, "surface": "TURF"}])
        self.assertTrue(info["ok"])
        self.assertEqual(info["max_length_ft"], 8000)
        self.assertFalse(runway_info([], paved_only=True)["ok"])

    def test_runway_info_exposes_lighting(self):
        info = runway_info([
            {"length_ft": 8000, "surface": "ASPH", "lighted": "0"},
            {"length_ft": 6000, "surface": "ASPH", "lighted": "1"},
        ])
        self.assertTrue(info["lighted"])
        self.assertFalse(runway_info([
            {"length_ft": 8000, "surface": "ASPH", "lighted": "0"}
        ])["lighted"])

    def test_structured_filter_rejects_unlit_farm_strip(self):
        db = FakeAirports()
        db.add("AAAA", 0.0, 0.0)
        db.add("FARM", 0.0, 0.4, kind="small_airport", scheduled="no")
        db.add("STRIP", 0.0, 0.5, kind="small_airport", scheduled="no")
        db.add("CCCC", 0.0, 1.0)
        db.add_runway("AAAA", 9000)
        db.add_runway("FARM", 9000, lighted=False)
        db.add_runway("STRIP", 9000, lighted=True)
        db.add_runway("CCCC", 9000)
        avgas = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0,
                           international_only=False, fuel_type="avgas")
        self.assertTrue(avgas["ok"], avgas)
        self.assertEqual([leg["to"] for leg in avgas["legs"]], ["STRIP", "CCCC"])
        self.assertTrue(any("abastecimento" in w.lower() for w in avgas["warnings"]))
        # Jato não usa pista de fazenda pequena, iluminada ou não.
        jet = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0,
                         international_only=False, fuel_type="jet")
        self.assertFalse(jet["ok"])

    def test_structured_filter_is_not_relaxed(self):
        db = FakeAirports()
        db.add("AAAA", 0.0, 0.0)
        db.add("FARM", 0.0, 0.5, kind="small_airport", scheduled="no")
        db.add("CCCC", 0.0, 1.0)
        for ident in ("AAAA", "FARM", "CCCC"):
            db.add_runway(ident, 9000, lighted=False)
        result = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0,
                            international_only=False, fuel_type="avgas")
        self.assertFalse(result["ok"], "fazenda sem balizamento não pode virar escala por flexibilização")

    def test_surfaces_come_from_aircraft_profile(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0)
        db.add("BBBB", 0, 0.5)
        db.add("CCCC", 0, 1.0)
        db.add_runway("AAAA", 9000)
        db.add_runway("BBBB", 9000, surface="GRAVEL")
        db.add_runway("CCCC", 9000)
        gravel = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, surfaces=["gravel"])
        self.assertTrue(gravel["ok"], gravel)
        self.assertEqual([leg["to"] for leg in gravel["legs"]], ["BBBB", "CCCC"])
        paved = plan_ferry(db, "AAAA", "CCCC", 60, margin_pct=0, surfaces=["paved"])
        self.assertFalse(paved["ok"])

    def test_leg_has_coordinates_and_nearest_alternate(self):
        db = FakeAirports()
        db.add("AAAA", 0, 0)
        db.add("BBBB", 0, 0.5)
        db.add("CCCC", 0, 1.0)
        db.add("DDDD", 0.1, 0.55)
        for ident in ("AAAA", "BBBB", "CCCC", "DDDD"):
            db.add_runway(ident, 9000)
        result = plan_ferry(db, "AAAA", "CCCC", 40, margin_pct=0)
        self.assertTrue(result["ok"], result)
        first = result["legs"][0]
        self.assertIsNotNone(first["from_lat"])
        self.assertIsNotNone(first["to_lon"])
        self.assertEqual(first["alternate"]["ident"], "BBBB")
        last = result["legs"][-1]
        self.assertEqual(last["alternate"]["ident"], "BBBB")
        self.assertNotIn(last["alternate"]["ident"], (last["from"], last["to"]))


if __name__ == "__main__":
    unittest.main()
