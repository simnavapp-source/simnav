import unittest

from simnav.telemetry.base import empty_state
from simnav.telemetry.msfs import (
    delta_fuel_flow,
    meters_to_nm,
    psi_to_inhg,
    radians_to_deg,
    radians_to_signed_deg,
    rankine_to_c,
)


class GpsUnitConversionTest(unittest.TestCase):
    def test_meters_to_nm(self):
        self.assertAlmostEqual(meters_to_nm(1852.0), 1.0)
        self.assertAlmostEqual(meters_to_nm(3704.0), 2.0)
        self.assertIsNone(meters_to_nm(None))
        self.assertIsNone(meters_to_nm("n/a"))

    def test_radians_to_deg(self):
        self.assertAlmostEqual(radians_to_deg(0.0), 0.0)
        self.assertAlmostEqual(radians_to_deg(3.141592653589793), 180.0)
        self.assertAlmostEqual(radians_to_deg(-1.5707963267948966), 270.0)
        self.assertAlmostEqual(radians_to_signed_deg(-1.5707963267948966), -90.0)
        self.assertAlmostEqual(radians_to_signed_deg(0.35), 20.0535, places=4)
        self.assertIsNone(radians_to_deg(None))
        self.assertIsNone(radians_to_deg("n/a"))
        self.assertIsNone(radians_to_signed_deg(None))
        self.assertIsNone(radians_to_signed_deg("n/a"))


class TelemetryUnitsTest(unittest.TestCase):
    def test_canonical_units_contract(self):
        units = empty_state("test")["units"]
        self.assertEqual(units["fuel_total"], "kg")
        self.assertEqual(units["fuel_flow"], "kg/h")
        self.assertEqual(units["temperature"], "°C")
        self.assertEqual(units["qnh"], "hPa")


class EngineUnitConversionTest(unittest.TestCase):
    def test_rankine_to_c(self):
        self.assertAlmostEqual(rankine_to_c(491.67), 0.0)
        self.assertAlmostEqual(rankine_to_c(671.67), 100.0)
        self.assertIsNone(rankine_to_c(0.0))
        self.assertIsNone(rankine_to_c(None))
        self.assertIsNone(rankine_to_c("n/a"))

    def test_psi_to_inhg(self):
        self.assertAlmostEqual(psi_to_inhg(14.6959), 29.92, places=2)
        self.assertIsNone(psi_to_inhg(0.0))
        self.assertIsNone(psi_to_inhg(None))
        self.assertIsNone(psi_to_inhg("n/a"))


class DeltaFuelFlowTest(unittest.TestCase):
    def test_basic_burn(self):
        # 100 kg burning to 98 kg over 60 s -> 120 kg/h
        self.assertAlmostEqual(delta_fuel_flow(100.0, 0.0, 98.0, 60.0), 120.0)

    def test_too_short_interval_returns_none(self):
        self.assertIsNone(delta_fuel_flow(100.0, 0.0, 99.9, 1.0))

    def test_missing_data_returns_none(self):
        self.assertIsNone(delta_fuel_flow(None, 0.0, 99.0, 60.0))
        self.assertIsNone(delta_fuel_flow(100.0, 0.0, None, 60.0))
        self.assertIsNone(delta_fuel_flow(100.0, None, 99.0, 60.0))
        self.assertIsNone(delta_fuel_flow(100.0, 0.0, 99.0, None))

    def test_refuel_increases_returns_none(self):
        self.assertIsNone(delta_fuel_flow(100.0, 0.0, 120.0, 60.0))

    def test_no_change_returns_none(self):
        self.assertIsNone(delta_fuel_flow(100.0, 0.0, 100.0, 60.0))


if __name__ == "__main__":
    unittest.main()
