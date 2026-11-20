import socket
import struct
import threading
import time

from .base import TelemetrySource, empty_state
from .common import telemetry_state_from_raw

DATAREFS = {
    "latitude": "sim/flightmodel/position/latitude",
    "longitude": "sim/flightmodel/position/longitude",
    "elevation_m": "sim/flightmodel/position/elevation",
    "y_agl_m": "sim/flightmodel/position/y_agl",
    "ias_kt": "sim/flightmodel/position/indicated_airspeed",
    "tas_ms": "sim/flightmodel/position/true_airspeed",
    "gs_ms": "sim/flightmodel/position/groundspeed",
    "vvi_ms": "sim/flightmodel/position/vh_ind",
    "mag_psi": "sim/flightmodel/position/mag_psi",
    "true_psi": "sim/flightmodel/position/true_psi",
    "hpath": "sim/flightmodel/position/hpath",
    "theta": "sim/flightmodel/position/theta",
    "phi": "sim/flightmodel/position/phi",
    "on_ground": "sim/flightmodel/failures/onground_any",
    "fuel_total_kg": "sim/flightmodel/weight/m_fuel_total",
    "fuel_flow_kgs": "sim/cockpit2/engine/indicators/fuel_flow_kg_sec[0]",
    "oat_c": "sim/cockpit2/temperature/outside_air_temp_degc",
    "wind_kt": "sim/cockpit2/gauges/indicators/wind_speed_kts",
    "wind_dir_mag": "sim/cockpit2/gauges/indicators/wind_heading_deg_mag",
    "qnh_inhg": "sim/weather/barometer_sealevel_inhg",
    "mach": "sim/flightmodel/misc/machno",
    "g_force": "sim/flightmodel2/misc/gforce_normal",
}


class XPlaneSource(TelemetrySource):
    name = "xplane"

    def __init__(self, host="127.0.0.1", port=49000, frequency_hz=10):
        self.host = host
        self.port = int(port)
        self.frequency = max(1, int(frequency_hz))
        self._sock = None
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._raw = {}
        self._state = empty_state(self.name)
        self._last_rx = 0.0
        self._keys = list(DATAREFS.keys())
        self._index_to_key = {idx: key for idx, key in enumerate(self._keys)}

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind(("", 0))
        self._sock.settimeout(1.0)
        self._thread = threading.Thread(target=self._run, name="xplane-telemetry", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _send_requests(self):
        for idx, key in enumerate(self._keys):
            message = struct.pack(
                "<5sii400s", b"RREF\0", self.frequency, idx, DATAREFS[key].encode("utf-8")
            )
            try:
                self._sock.sendto(message, (self.host, self.port))
            except OSError:
                return

    def _run(self):
        self._send_requests()
        last_send = time.time()
        while not self._stop.is_set():
            try:
                data, _addr = self._sock.recvfrom(8192)
            except socket.timeout:
                if time.time() - self._last_rx > 3.0:
                    with self._lock:
                        self._state["connected"] = False
                if time.time() - last_send > 10.0:
                    self._send_requests()
                    last_send = time.time()
                continue
            except OSError:
                break

            if data[:4] != b"RREF":
                continue
            payload = data[5:]
            count = len(payload) // 8
            for i in range(count):
                idx, value = struct.unpack("<if", payload[i * 8 : i * 8 + 8])
                key = self._index_to_key.get(idx)
                if key is not None:
                    self._raw[key] = value
            self._last_rx = time.time()
            if time.time() - last_send > 10.0:
                self._send_requests()
                last_send = time.time()
            self._refresh_state()

    def _refresh_state(self):
        state = telemetry_state_from_raw(
            self._raw, self.name, connected=True, timestamp=time.time()
        )
        state["source_detail"] = "UDP RREF · {}:{}".format(self.host, self.port)
        state["transport"] = "UDP"
        state["port"] = self.port
        state["last_update_at"] = self._last_rx
        with self._lock:
            self._state = state

    def get_state(self):
        with self._lock:
            state = dict(self._state)
            if state.get("connected") and time.time() - self._last_rx > 3.0:
                state["connected"] = False
            return state

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())
