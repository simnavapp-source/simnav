"""Proa magnética das pistas: WMM-2025 + proa verdadeira do OurAirports."""

from __future__ import annotations

import math
import unittest

from simnav.magnetic import declination
from simnav.runway_headings import enrich_runways

SBGO_RUNWAY = {
    "length_ft": 7500.0,
    "width_ft": 148.0,
    "surface": "ASP",
    "closed": "0",
    "le_ident": "14",
    "he_ident": "32",
    "le_heading_degT": 120.0,
    "he_heading_degT": 300.0,
    "le_latitude_deg": -16.626300811767578,
    "le_longitude_deg": -49.231201171875,
    "he_latitude_deg": -16.63759994506836,
    "he_longitude_deg": -49.21099853515625,
}


class RunwayHeadingsTest(unittest.TestCase):
    def test_wmm2025_seattle_reference(self):
        # Valor de referência do próprio WMM-2025/pygeomag.
        value = declination(47.6205, -122.3493, 0.0, 2025.25)
        self.assertTrue(math.isclose(value, 15.0656, abs_tol=0.01), value)

    def test_declination_goiania_matches_aip(self):
        # AIP SBGO AD 2.11: 22°W (2023) / 0°7'W por ano. Em 2026 o WMM-2025
        # fica em ~21,7°W, dentro do arredondamento publicado.
        value = declination(-16.632, -49.220, 747.0, 2026.93)
        self.assertTrue(math.isclose(value, -21.7, abs_tol=0.4), value)

    def test_sbgo_runway_14_and_32_magnetic_headings(self):
        runways = enrich_runways([SBGO_RUNWAY], -16.63243265, -49.2202506, 2453.0, 2026.93)
        runway = runways[0]
        self.assertEqual(runway["magnetic_model"], "WMM-2025")
        self.assertTrue(math.isclose(runway["magnetic_variation_deg"], -21.74, abs_tol=0.1))
        # Proa publicada 120°T + 21,74°W = 141,74°M; a AIP publica 142°.
        self.assertTrue(math.isclose(runway["le_heading_degM"], 141.74, abs_tol=0.15))
        self.assertTrue(math.isclose(runway["he_heading_degM"], 321.74, abs_tol=0.15))
        self.assertEqual(runway["le_heading_source"], "publicada")
        self.assertEqual(runway["he_heading_source"], "publicada")

    def test_coordinates_fill_missing_published_heading(self):
        runway = {
            "le_ident": "14",
            "he_ident": "32",
            "le_latitude_deg": SBGO_RUNWAY["le_latitude_deg"],
            "le_longitude_deg": SBGO_RUNWAY["le_longitude_deg"],
            "he_latitude_deg": SBGO_RUNWAY["he_latitude_deg"],
            "he_longitude_deg": SBGO_RUNWAY["he_longitude_deg"],
        }
        enriched = enrich_runways([runway], -16.63243265, -49.2202506, 2453.0, 2026.93)[0]
        self.assertEqual(enriched["le_heading_source"], "coordenadas")
        # 120,28°T + 21,74°W = 142,02°M.
        self.assertTrue(math.isclose(enriched["le_heading_degM"], 142.02, abs_tol=0.15))
        self.assertTrue(math.isclose(enriched["he_heading_degM"], 322.01, abs_tol=0.15))

    def test_published_true_heading_is_used_without_coordinates(self):
        runway = {
            "le_ident": "09",
            "he_ident": "27",
            "le_heading_degT": 90.0,
            "he_heading_degT": 270.0,
        }
        enriched = enrich_runways([runway], -23.627, -46.656, 2634.0, 2026.93)[0]
        self.assertEqual(enriched["le_heading_source"], "publicada")
        self.assertEqual(enriched["he_heading_source"], "publicada")
        self.assertTrue(math.isclose(enriched["le_heading_degM"], 111.9, abs_tol=0.15))

    def test_runway_without_heading_or_coordinates_stays_unknown(self):
        enriched = enrich_runways(
            [{"le_ident": "18", "he_ident": "36"}], None, None, None, 2026.93
        )[0]
        self.assertNotIn("le_heading_degM", enriched)
        self.assertNotIn("he_heading_degM", enriched)


if __name__ == "__main__":
    unittest.main()
