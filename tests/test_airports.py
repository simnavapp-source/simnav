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


if __name__ == "__main__":
    unittest.main()
