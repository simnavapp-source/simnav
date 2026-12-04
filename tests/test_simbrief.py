import unittest

from simnav.simbrief import SimBriefError, parse


def make_payload(**overrides):
    payload = {
        "data": {
            "general": {
                "route": "SBGO ULTIMO2 ULTIMO SBSP",
                "initial_altitude": 34000,
                "flight_number": "G31231",
                "total_time": "01:10",
            },
            "aircraft": {"icaocode": "B738", "name": "737-800"},
            "origin": {"icao_id": "SBGO", "name": "Goiania"},
            "destination": {"icao_id": "SBSP", "name": "Congonhas"},
            "alternate": {"icao_id": "SBGR", "name": "Guarulhos"},
            "fuel": {
                "block_fuel": 6200,
                "taxi_fuel": 250,
                "reserve": 1600,
                "payload": 12000,
                "contingency_fuel": 310,
            },
            "navlog": {"fixes": []},
        }
    }
    payload.update(overrides)
    return payload


class SimBriefTest(unittest.TestCase):
    def test_parse_core_fields(self):
        plan = parse(make_payload())
        self.assertEqual(plan["dep"], "SBGO")
        self.assertEqual(plan["arr"], "SBSP")
        self.assertEqual(plan["alt"], "SBGR")
        self.assertEqual(plan["route"], "SBGO ULTIMO2 ULTIMO SBSP")
        self.assertEqual(plan["cruise_alt"], 34000)
        self.assertEqual(plan["aircraft"], "B738")
        self.assertEqual(plan["fuel"]["block_kg"], 6200)
        self.assertEqual(plan["fuel"]["taxi_kg"], 250)
        self.assertEqual(plan["fuel"]["reserve_kg"], 1600)

    def test_route_falls_back_to_navlog(self):
        payload = make_payload()
        payload["data"]["general"] = {}
        payload["data"]["navlog"] = {
            "fixes": [
                {"ident": "SBGO"},
                {"ident": "ESBOD"},
                {"ident": "UTLOT"},
                {"ident": "SBSP"},
                {"ident": "SBSP"},  # duplicate is collapsed
            ]
        }
        plan = parse(payload)
        self.assertEqual(plan["route"], "SBGO ESBOD UTLOT SBSP")

    def test_legacy_shape_without_data_wrapper(self):
        plan = parse({"general": {"route": "KJFK DCT BDL"}, "origin": {"icao_id": "KJFK"},
                      "destination": {"icao_id": "KBOS"}})
        self.assertEqual(plan["dep"], "KJFK")
        self.assertEqual(plan["arr"], "KBOS")
        self.assertEqual(plan["route"], "KJFK DCT BDL")

    def test_fuel_values_are_floats(self):
        plan = parse(make_payload())
        self.assertIsInstance(plan["fuel"]["block_kg"], float)

    def test_raises_without_airports(self):
        with self.assertRaises(SimBriefError):
            parse({"data": {"general": {}}})

    def test_richer_payload_extracts_new_fields(self):
        payload = make_payload()
        payload["data"]["navlog"] = {
            "fixes": [
                {"ident": "SBGO", "lat": -16.6, "lon": -49.2, "alt": 3000, "via": "",
                 "gs": 450, "wind_dir": 90, "wind_spd": 15, "fuel_burn": 100,
                 "fuel_rem": 6100, "time": "00:05", "dist": 0},
                {"ident": "ESBOD", "lat": -17.0, "lon": -48.5, "alt": 34000, "via": "UL300",
                 "gs": 455, "wind_dir": 95, "wind_spd": 20, "fuel_burn": 200,
                 "fuel_rem": 5900, "time": "00:20", "dist": 120},
                {"ident": "SBSP", "lat": -23.6, "lon": -46.6, "alt": 2500, "via": "DCT",
                 "gs": 440, "wind_dir": 100, "wind_spd": 10, "fuel_burn": 150,
                 "fuel_rem": 5750, "time": "00:10", "dist": 80},
            ]
        }
        payload["data"]["weights"] = {"oew": 45000, "payload": 12000, "zfw": 57000,
                                      "tow": 62000, "ldw": 58000, "pax": 150}
        payload["data"]["times"] = {"taxi_out": 10, "taxi_in": 5, "air_time": "01:00",
                                    "sched_out": "12:00", "sched_in": "13:20"}
        payload["data"]["alternates"] = [{"icao_id": "SBGR", "name": "Guarulhos"},
                                         {"icao_id": "SBRJ", "name": "Santos Dumont"}]
        payload["data"]["general"]["icao"] = "SBGO ULTIMO2 ULTIMO SBSP"
        payload["data"]["notams"] = ["NOTAM A", "NOTAM B"]
        plan = parse(payload)
        self.assertEqual(len(plan["waypoints"]), 3)
        self.assertEqual(plan["waypoints"][1]["ident"], "ESBOD")
        self.assertEqual(plan["waypoints"][1]["via"], "UL300")
        self.assertEqual(plan["weights"]["zfw_kg"], 57000)
        self.assertEqual(plan["weights"]["pax"], 150)
        self.assertEqual(plan["times"]["taxi_out_min"], 10)
        self.assertEqual(plan["times"]["sched_out"], "12:00")
        self.assertEqual(len(plan["alternates"]), 2)
        self.assertEqual(plan["alternates"][1]["icao"], "SBRJ")
        self.assertEqual(plan["flight_plan"], "SBGO ULTIMO2 ULTIMO SBSP")
        self.assertEqual(plan["notams"], ["NOTAM A", "NOTAM B"])
        # duplicate collapse
        dup = make_payload()
        dup["data"]["navlog"] = {"fixes": [{"ident": "SBGO"}, {"ident": "SBGO"}]}
        self.assertEqual([w["ident"] for w in parse(dup)["waypoints"]], ["SBGO"])

    def test_network_item10_and_item18_are_exposed(self):
        payload = make_payload()
        payload["data"]["aircraft"].update({
            "reg": "N208UH",
            "equip": "M-SADE3FGHIJ3J4J7P2RWXY/HB1D1",
            "equip_category": "M",
            "equip_navigation": "SADE3FGHIJ3J4J7P2RWXY",
            "equip_transponder": "HB1D1",
        })
        payload["data"]["atc"] = {
            "callsign": "WIG2784",
            "flight_type": "S",
            "flight_rules": "I",
            "section18": "PBN/A1B1C1D1L1O1S2 DOF/261114 REG/N208UH OPR/WIG PER/C RMK/TCAS",
        }
        plan = parse(payload)
        info = plan["ofp"]["aircraft_info"]
        self.assertEqual(info["equip_navigation"], "SADE3FGHIJ3J4J7P2RWXY")
        self.assertEqual(info["equip_transponder"], "HB1D1")
        self.assertEqual(info["equip_category"], "M")
        atc = plan["ofp"]["atc"]
        self.assertEqual(atc["flight_type"], "S")
        self.assertEqual(atc["flight_rules"], "I")
        self.assertIn("PBN/A1B1C1D1L1O1S2", atc["section18"])

    def test_navlog_legacy_fixes_list(self):
        payload = {"general": {"route": "KJFK DCT BDL"}, "origin": {"icao_id": "KJFK"},
                   "destination": {"icao_id": "KBOS"}, "fixes": [{"ident": "KJFK"},
                   {"ident": "ALB"}, {"ident": "KBOS"}]}
        plan = parse(payload)
        self.assertEqual([w["ident"] for w in plan["waypoints"]], ["KJFK", "ALB", "KBOS"])

    def test_alternate_primary_only(self):
        payload = make_payload()
        plan = parse(payload)
        self.assertEqual(plan["alternates"][0]["icao"], "SBGR")

if __name__ == "__main__":
    unittest.main()
