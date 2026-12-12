import csv
import tempfile
import unittest
from pathlib import Path

from simnav.airports import AirportDatabase

AIRPORT_COLUMNS = [
    "id", "ident", "type", "name", "latitude_deg", "longitude_deg", "elevation_ft",
    "continent", "iso_country", "iso_region", "municipality", "scheduled_service",
    "gps_code", "iata_code", "local_code", "home_link", "wikipedia_link", "keywords",
]

AIRPORTS = [
    [1, "SBGR", "large_airport", "São Paulo/Guarulhos", "-23.43", "-46.47", "2461",
     "SA", "BR", "BR-SP", "São Paulo", "yes", "SBGR", "GRU", "", "", "", ""],
    [2, "KJFK", "large_airport", "John F Kennedy Intl", "40.64", "-73.78", "13",
     "NA", "US", "US-NY", "New York", "yes", "KJFK", "JFK", "", "", "", ""],
    [3, "SBSP", "medium_airport", "Congonhas", "-23.62", "-46.65", "2636",
     "SA", "BR", "BR-SP", "São Paulo", "yes", "SBSP", "CGH", "", "", "", ""],
]

RUNWAY_COLUMNS = [
    "id", "airport_ref", "airport_ident", "length_ft", "width_ft", "surface",
    "lighted", "closed", "le_ident", "he_ident",
]

RUNWAYS = [
    [1, 1, "SBGR", "12139", "148", "ASP", "1", "0", "09L", "27R"],
    [2, 1, "SBGR", "9843", "148", "ASP", "1", "0", "09R", "27L"],
    [3, 3, "SBSP", "6352", "148", "ASP", "1", "1", "17R", "35L"],  # closed
]

FREQ_COLUMNS = ["id", "airport_ref", "airport_ident", "type", "description", "frequency_mhz"]

FREQUENCIES = [
    [1, 1, "SBGR", "ATIS", "Informação", "127.5"],
    [2, 1, "SBGR", "GND", "Solo", "121.9"],
    [3, 1, "SBGR", "TWR", "Torre", "118.7"],
    [4, 3, "SBSP", "TWR", "Torre", "118.2"],
]


class AirportsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        cache = self.root / "ourairports"
        cache.mkdir(parents=True)
        with open(cache / "airports.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(AIRPORT_COLUMNS)
            writer.writerows(AIRPORTS)
        with open(cache / "runways.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(RUNWAY_COLUMNS)
            writer.writerows(RUNWAYS)
        with open(cache / "airport-frequencies.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(FREQ_COLUMNS)
            writer.writerows(FREQUENCIES)
        self.db = AirportDatabase(
            cache_dir=str(self.root),
            config={"enabled": True, "refresh_days": 99999},
        )
        self.db.load()

    def tearDown(self):
        self.tmp.cleanup()

    def test_load(self):
        stats = self.db.stats()
        self.assertEqual(stats["airports"], 3)
        self.assertTrue(stats["loaded"])

    def test_search_by_iata(self):
        results = self.db.search("gru")
        self.assertEqual(results[0]["ident"], "SBGR")

    def test_search_by_city(self):
        idents = {r["ident"] for r in self.db.search("São Paulo")}
        self.assertEqual(idents, {"SBGR", "SBSP"})

    def test_search_by_name(self):
        results = self.db.search("Kennedy")
        self.assertEqual(results[0]["ident"], "KJFK")

    def test_get_with_runways(self):
        detail = self.db.get("GRU")
        self.assertEqual(detail["ident"], "SBGR")
        self.assertEqual(detail["city"], "São Paulo")
        self.assertEqual(len(detail["runways"]), 2)
        self.assertEqual(detail["runways"][0]["surface"], "ASP")

    def test_frequencies(self):
        detail = self.db.get("SBGR")
        self.assertEqual(len(detail["frequencies"]), 3)
        # ATIS ranks ahead of GND/TWR regardless of file order
        self.assertEqual([f["type"] for f in detail["frequencies"]], ["ATIS", "GND", "TWR"])
        self.assertEqual(detail["frequencies"][0]["mhz"], 127.5)
        self.assertEqual(self.db.stats()["frequencies"], 4)

    def test_closed_runway_filtered(self):
        detail = self.db.get("SBSP")
        self.assertEqual(len(detail["runways"]), 0)
        self.assertEqual(len(detail["closed_runways"]), 1)
        self.assertEqual(detail["closed_runways"][0]["le_ident"], "17R")
        self.assertEqual(self.db.stats()["closed_runways"], 1)

    def test_get_unknown(self):
        self.assertIsNone(self.db.get("ZZZZ"))

    def test_reload_uses_parsed_cache(self):
        cache_file = Path(self.tmp.name) / "ourairports" / "parsed-v1.pkl"
        self.assertTrue(cache_file.is_file())

        db = AirportDatabase(
            cache_dir=str(self.root),
            config={"enabled": True, "refresh_days": 99999},
        )

        def boom(*_args, **_kwargs):
            raise AssertionError("CSV relido mesmo com cache válido")

        db._parse_airports = boom
        db._parse_runways = boom
        db._parse_frequencies = boom
        stats = db.load()
        self.assertTrue(stats["loaded"])
        self.assertEqual(stats["airports"], 3)
        self.assertEqual(db.search("gru")[0]["ident"], "SBGR")

    def test_cache_invalidated_when_csv_changes(self):
        csv_path = Path(self.tmp.name) / "ourairports" / "airports.csv"
        before = self.db.stats()["airports"]
        with open(csv_path, "a", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow([4, "SBPA", "large_airport", "Porto Alegre",
                             "-29.99", "-51.17", "11", "SA", "BR", "BR-RS",
                             "Porto Alegre", "yes", "SBPA", "POA", "", "", "", ""])
        db = AirportDatabase(
            cache_dir=str(self.root),
            config={"enabled": True, "refresh_days": 99999},
        )
        stats = db.load()
        self.assertEqual(stats["airports"], before + 1)
        self.assertEqual(db.search("POA")[0]["ident"], "SBPA")


class AirportDualCodeTest(unittest.TestCase):
    """SBNV (ICAO atual) e SWNV (código antigo do simulador) no mesmo aeródromo.

    O mesmo código SWNV também é o ICAO atual da Fazenda Baile, então o app
    precisa devolver os dois aeródromos e deixar o piloto escolher em vez de
    trocar um pelo outro silenciosamente.
    """

    AIRPORTS = [
        [568, "SWNV", "small_airport", "Aeródromo Nacional de Aviação",
         "-16.62584", "-49.348832", "2707", "SA", "BR", "BR-GO", "Goiânia",
         "no", "SBNV", "", "GO0002", "", "", "SWNV"],
        [343180, "BR-1505", "small_airport", "Fazenda Baile Airport",
         "-22.237046", "-53.371805", "1083", "SA", "BR", "BR-MS", "Nova Andradina",
         "no", "SWNV", "", "MS0507", "", "", ""],
    ]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        cache = self.root / "ourairports"
        cache.mkdir(parents=True)
        with open(cache / "airports.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(AIRPORT_COLUMNS)
            writer.writerows(self.AIRPORTS)
        with open(cache / "runways.csv", "w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerow(RUNWAY_COLUMNS)
        with open(cache / "airport-frequencies.csv", "w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerow(FREQ_COLUMNS)
        self.db = AirportDatabase(
            cache_dir=str(self.root),
            config={"enabled": True, "refresh_days": 99999},
        )
        self.db.load()

    def tearDown(self):
        self.tmp.cleanup()

    def test_current_icao_wins_and_alias_is_reported(self):
        detail = self.db.get("SWNV")
        self.assertEqual(detail["ident"], "BR-1505")
        self.assertEqual(detail["icao"], "SWNV")
        idents = {match["ident"] for match in detail["matches"]}
        self.assertEqual(idents, {"BR-1505", "SWNV"})

    def test_legacy_ident_still_resolves_to_goiania(self):
        detail = self.db.get("SBNV")
        self.assertEqual(detail["ident"], "SWNV")
        self.assertEqual(detail["icao"], "SBNV")
        self.assertEqual(len(detail["matches"]), 1)
        self.assertEqual(detail["matches"][0]["icao"], "SBNV")

    def test_search_prefers_real_icao_but_keeps_legacy_match(self):
        results = self.db.search("SWNV", limit=8)
        idents = [item["ident"] for item in results]
        self.assertEqual(idents[0], "BR-1505")
        self.assertIn("SWNV", idents)
        self.assertEqual(self.db.search("SBNV", limit=8)[0]["ident"], "SWNV")

    def test_local_and_gps_codes_are_searchable(self):
        self.assertEqual(self.db.get("GO0002")["ident"], "SWNV")
        self.assertEqual(self.db.get("MS0507")["ident"], "BR-1505")


if __name__ == "__main__":
    unittest.main()
