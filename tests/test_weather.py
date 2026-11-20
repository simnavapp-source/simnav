import unittest

from simnav.weather import runway_heading, suggest_runway


class WeatherTest(unittest.TestCase):
    def test_runway_heading(self):
        self.assertEqual(runway_heading("09L"), 90)
        self.assertEqual(runway_heading("27R"), 270)
        self.assertEqual(runway_heading("14"), 140)
        self.assertEqual(runway_heading("9"), 90)
        self.assertEqual(runway_heading("36"), 0)
        self.assertIsNone(runway_heading(""))
        self.assertIsNone(runway_heading(None))

    def test_suggest_into_wind(self):
        runways = [{"le_ident": "18", "he_ident": "36"}]
        ranked = suggest_runway(180, 10, runways)
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]["runway"], "18")
        self.assertEqual(ranked[0]["headwind_kt"], 10.0)
        self.assertEqual(ranked[0]["crosswind_kt"], 0.0)
        self.assertTrue(ranked[0]["active"])

    def test_suggest_crosswind(self):
        runways = [{"le_ident": "09", "he_ident": "27"}]
        # wind from 070 => runway 09 is close but not perfectly aligned
        ranked = suggest_runway(70, 20, runways)
        self.assertEqual(ranked[0]["runway"], "09")
        self.assertGreater(ranked[0]["crosswind_kt"], 0)
        self.assertLess(ranked[0]["crosswind_kt"], 20)

    def test_suggest_needs_input(self):
        self.assertEqual(suggest_runway(None, 10, [{"le_ident": "18"}]), [])
        self.assertEqual(suggest_runway(180, 10, []), [])
        self.assertEqual(suggest_runway("VRB", 10, [{"le_ident": "18"}]), [])

    def test_suggest_parallel_pair(self):
        # SBGR-style: 10L/28R and 10R/28L. Both 10 ends must be suggested.
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
        ]
        ranked = suggest_runway(100, 12, runways)
        names = sorted(row["runway"] for row in ranked)
        self.assertEqual(names, ["10L", "10R"])
        self.assertTrue(all(row["active"] for row in ranked))

    def test_suggest_reverses_with_wind(self):
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
        ]
        ranked = suggest_runway(280, 12, runways)
        names = sorted(row["runway"] for row in ranked)
        self.assertEqual(names, ["28L", "28R"])

    def test_suggest_roles_and_closed(self):
        runways = [
            {"le_ident": "10L", "he_ident": "28R"},
            {"le_ident": "10R", "he_ident": "28L"},
            {"le_ident": "09C", "he_ident": "27C", "closed": True},
        ]
        roles = {"10L": "departure", "28R": "departure", "10R": "arrival", "28L": "arrival"}
        ranked = suggest_runway(100, 10, runways, roles=roles)
        by_name = {row["runway"]: row for row in ranked}
        self.assertEqual(by_name["10L"]["role"], "departure")
        self.assertEqual(by_name["10R"]["role"], "arrival")
        self.assertNotIn("09C", by_name)

    def test_suggest_multiple_ends(self):
        runways = [{"le_ident": "14R", "he_ident": "32L"},
                   {"le_ident": "14L", "he_ident": "32R"}]
        ranked = suggest_runway(140, 12, runways)
        self.assertEqual(ranked[0]["runway"], "14R")
        self.assertEqual(ranked[0]["headwind_kt"], 12.0)


if __name__ == "__main__":
    unittest.main()
