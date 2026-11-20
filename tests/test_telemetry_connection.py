import time
import unittest

from simnav.telemetry.common import (
    telemetry_state_from_raw,
    valid_heading,
    valid_position,
)
from simnav.telemetry.manager import (
    PHASE_CONNECTED,
    PHASE_NO_SIGNAL,
    PHASE_SEARCHING,
    TelemetryManager,
)
from simnav.telemetry.xplane import DATAREFS
from simnav.telemetry.xplane_web import WEB_DATAREFS, XPlaneWebSource


class FakeSource:
    def __init__(self, name, live=False):
        self.name = name
        self.live = live
        self.running = False
        self.stopped = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False
        self.stopped = True

    def is_running(self):
        return self.running

    def available(self):
        return True

    def get_state(self):
        state = {
            "connected": self.live,
            "source": self.name,
            "latitude": -16.63 if self.live else None,
            "longitude": -49.22 if self.live else None,
            "transport": "WebSocket" if self.name == "xplane_web" else "UDP",
            "port": 8086 if self.name == "xplane_web" else 49000,
        }
        return state


def sample_state(live=True, latitude=-16.63, longitude=-49.22):
    return {
        "connected": live,
        "source": "xplane_web",
        "latitude": latitude,
        "longitude": longitude,
        "transport": "WebSocket",
        "port": 8086,
    }


def make_manager():
    config = {
        "telemetry": {"source": "auto", "debug": True},
        "xplane": {"enabled": False},
        "msfs": {"enabled": False},
    }
    manager = TelemetryManager(config)
    manager.xplane_web = FakeSource("xplane_web")
    manager.xplane = FakeSource("xplane")
    manager.msfs = FakeSource("msfs")
    return manager


class TelemetryValidationTest(unittest.TestCase):
    def test_rejects_invalid_positions(self):
        self.assertTrue(valid_position(-16.63, -49.22))
        for lat, lon in ((0, 0), (0.00001, 0.00001), (91, 10), (10, 181), (float("nan"), 10)):
            self.assertFalse(valid_position(lat, lon), (lat, lon))

    def test_validates_headings(self):
        self.assertEqual(valid_heading(359.8), 359.8)
        self.assertEqual(valid_heading(360), 0)
        self.assertIsNone(valid_heading(999))
        self.assertIsNone(valid_heading(float("nan")))

    def test_converts_datarefs_with_expected_contract(self):
        raw = {
            "latitude": -16.63328,
            "longitude": -49.22358,
            "elevation_m": 746.0,
            "y_agl_m": 0.0,
            "gs_ms": 12.0,
            "vvi_ms": 2.0,
            "true_psi": 211.6,
            "mag_psi": 999.0,
            "fuel_flow_kgs": 0.5,
            "qnh_inhg": 29.92,
            "on_ground": 1.0,
        }
        state = telemetry_state_from_raw(raw, "xplane_web", connected=True)
        self.assertTrue(state["connected"])
        self.assertAlmostEqual(state["altitude_msl_ft"], 746.0 * 3.28084, places=2)
        self.assertAlmostEqual(state["groundspeed_kt"], 12.0 * 1.943844, places=2)
        self.assertAlmostEqual(state["vertical_speed_fpm"], 2.0 * 196.8504, places=2)
        self.assertAlmostEqual(state["fuel_flow_kg_h"], 1800.0, places=2)
        self.assertAlmostEqual(state["qnh_hpa"], 29.92 * 33.8639, places=2)
        self.assertAlmostEqual(state["heading_true_deg"], 211.6, places=2)
        self.assertIsNone(state["heading_mag_deg"])
        self.assertTrue(state["on_ground"])


class ConnectionStateMachineTest(unittest.TestCase):
    def test_auto_prefers_web_and_disables_udp(self):
        manager = make_manager()
        manager.xplane_web.live = True
        manager.xplane.running = True
        manager._auto_tick()
        self.assertEqual(manager.get_state()["active_source"], "xplane_web")
        self.assertEqual(manager._phase, PHASE_CONNECTED)
        self.assertFalse(manager.xplane.running)

    def test_no_signal_then_searching_again(self):
        manager = make_manager()
        manager.xplane_web.live = True
        manager._auto_tick()
        self.assertEqual(manager._phase, PHASE_CONNECTED)

        manager.xplane_web.live = False
        manager.xplane.live = False
        manager._auto_tick()
        self.assertEqual(manager._phase, PHASE_NO_SIGNAL)

        manager._last_live -= 20
        manager._auto_tick()
        self.assertEqual(manager._phase, PHASE_SEARCHING)

    def test_falls_back_to_udp_after_grace(self):
        manager = make_manager()
        manager.xplane_web.live = False
        manager.xplane.live = True
        manager._web_lost_at = time.time() - 3
        manager._auto_tick()
        self.assertTrue(manager.xplane.running)
        self.assertEqual(manager.get_state()["active_source"], "xplane")
        self.assertEqual(manager._phase, PHASE_CONNECTED)

    def test_state_exposes_phase_and_transport(self):
        manager = make_manager()
        manager.xplane_web.live = True
        manager._auto_tick()
        state = manager.get_state()
        self.assertEqual(state["phase"], PHASE_CONNECTED)
        self.assertEqual(state["connection_phase"], PHASE_CONNECTED)
        self.assertEqual(state["transport"], "WebSocket")
        self.assertEqual(state["port"], 8086)
        self.assertEqual(manager.status()["source"], "xplane_web")

    def test_debug_ring_buffer(self):
        manager = make_manager()
        manager._debug_log("primeiro")
        self.assertIn("primeiro", manager.debug_entries()[0]["message"])


class XPlaneWebProtocolTest(unittest.TestCase):
    def test_port_scan_and_dataref_resolution(self):
        source = XPlaneWebSource()
        calls = []

        def fake_http(port, path, params=None):
            calls.append((port, path, params))
            if path == "/api/capabilities":
                return {
                    "api": {"versions": ["v1", "v2", "v3"]},
                    "x-plane": {"version": "12.4.4"},
                }
            return {
                "data": [
                    {
                        "id": 123,
                        "name": "sim/flightmodel/position/latitude",
                        "value_type": "double",
                    }
                ]
            }

        source._http_json = fake_http
        self.assertEqual(source._find_port(), 8086)
        by_name = source._resolve_datarefs(8086)
        self.assertEqual(by_name["sim/flightmodel/position/latitude"][0], 123)
        self.assertTrue(any(params and params[0][0] == "filter[name]" for _, _, params in calls))

    def test_resolves_each_dataref_and_survives_one_missing_name(self):
        source = XPlaneWebSource()
        seen = []

        def fake_http(port, path, params=None):
            name = dict(params or {}).get("filter[name]")
            seen.append(name)
            if name == DATAREFS["latitude"]:
                raise OSError("404")
            return {
                "data": [
                    {"id": 9, "name": name, "value_type": "float_array"}
                ]
            }

        source._http_json = fake_http
        by_name = source._resolve_datarefs(8086)
        self.assertEqual(len(seen), len(WEB_DATAREFS))
        self.assertNotIn(DATAREFS["latitude"], by_name)
        self.assertIn(WEB_DATAREFS["fuel_flow_kgs"], by_name)

    def test_merges_websocket_updates_by_id(self):
        source = XPlaneWebSource()
        source._merge_values({"123": [-16.63], "999": 42}, {"123": "latitude"})
        self.assertEqual(source._raw["latitude"], -16.63)
        self.assertNotIn("999", source._raw)

    def test_maps_full_dataref_names_to_short_keys(self):
        source = XPlaneWebSource()
        name_to_key = source._name_to_key()
        by_name = {
            DATAREFS["latitude"]: (123, "double"),
            DATAREFS["longitude"]: (124, "double"),
        }
        id_to_key = {
            str(dref_id): name_to_key[name]
            for name, (dref_id, _value_type) in by_name.items()
        }
        source._merge_values({"123": [-16.63], "124": [-49.22]}, id_to_key)
        self.assertEqual(source._raw["latitude"], -16.63)
        self.assertEqual(source._raw["longitude"], -49.22)
        self.assertNotIn(DATAREFS["latitude"], source._raw)


if __name__ == "__main__":
    unittest.main()
