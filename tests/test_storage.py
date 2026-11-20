import tempfile
import unittest
from pathlib import Path

from simnav.storage import Database

PLAN = {
    "dep": "SBGO",
    "arr": "SBSP",
    "alt": "SBGR",
    "route": "UGRO DCT OTBOL",
    "flight_number": "G3123",
    "aircraft": "A20N",
    "cruise_alt": 33000.0,
    "fuel": {"block_kg": 5000.0},
}


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(str(Path(self.tmp.name) / "test.db"))

    def test_save_and_get_roundtrip(self):
        plan_id = self.db.save_plan(PLAN)
        entry = self.db.get_plan(plan_id)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["dep"], "SBGO")
        self.assertEqual(entry["arr"], "SBSP")
        self.assertEqual(entry["flight_number"], "G3123")
        self.assertEqual(entry["plan"]["route"], "UGRO DCT OTBOL")
        self.assertEqual(entry["plan"]["fuel"]["block_kg"], 5000.0)

    def test_list_newest_first(self):
        first = self.db.save_plan({**PLAN, "flight_number": "AA1"})
        second = self.db.save_plan({**PLAN, "dep": "SBGR", "flight_number": "AA2"})
        plans = self.db.list_plans()
        self.assertEqual(len(plans), 2)
        self.assertEqual(plans[0]["id"], second)
        self.assertEqual(plans[1]["id"], first)

    def test_delete(self):
        plan_id = self.db.save_plan(PLAN)
        self.assertTrue(self.db.delete_plan(plan_id))
        self.assertIsNone(self.db.get_plan(plan_id))
        self.assertEqual(self.db.count(), 0)
        self.assertFalse(self.db.delete_plan(plan_id))

    def test_rejects_plan_without_ends(self):
        with self.assertRaises(ValueError):
            self.db.save_plan({"route": "ONLYROUTE"})
        with self.assertRaises(ValueError):
            self.db.save_plan("not a dict")
        self.assertEqual(self.db.count(), 0)

    def test_get_unknown_returns_none(self):
        self.assertIsNone(self.db.get_plan(999))

    def test_limit(self):
        for i in range(15):
            self.db.save_plan({**PLAN, "flight_number": f"X{i}"})
        self.assertEqual(len(self.db.list_plans(limit=5)), 5)
        self.assertEqual(len(self.db.list_plans(limit=100)), 15)

    def test_persistence_across_instances(self):
        plan_id = self.db.save_plan(PLAN)
        path = str(Path(self.tmp.name) / "test.db")
        again = Database(path)
        self.assertIsNotNone(again.get_plan(plan_id))


if __name__ == "__main__":
    unittest.main()
