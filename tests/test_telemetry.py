import unittest

from simnav.telemetry.msfs import delta_fuel_flow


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
