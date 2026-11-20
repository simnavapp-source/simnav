import math
import threading
import time

from ..flight import geo
from .base import TelemetrySource, empty_state


class MockSource(TelemetrySource):
    name = "mock"

    def __init__(
        self,
        lat=-23.4356,
        lon=-46.4731,
        heading=90.0,
        cruise_alt_ft=35000.0,
        cruise_speed_kt=450.0,
    ):
        self.lat = lat
        self.lon = lon
        self.heading = heading
        self.cruise_alt_ft = cruise_alt_ft
        self.cruise_speed_kt = cruise_speed_kt
        self.alt_ft = 0.0
        self.speed_kt = 0.0
        self.fuel_kg = 3000.0
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._state = empty_state(self.name)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="mock-telemetry", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def _run(self):
        last = time.time()
        while not self._stop.is_set():
            now = time.time()
            dt = max(0.01, now - last)
            last = now
            self._tick(dt)
            time.sleep(0.25)

    def _tick(self, dt):
        if self.speed_kt < self.cruise_speed_kt:
            self.speed_kt = min(self.cruise_speed_kt, self.speed_kt + 12.0 * dt)
        if self.alt_ft < self.cruise_alt_ft:
            self.alt_ft = min(self.cruise_alt_ft, self.alt_ft + 2200.0 * dt / 60.0)
        self.heading = (self.heading + 0.4 * dt) % 360.0

        dist_nm = self.speed_kt * dt / 3600.0
        new_lat, new_lon = geo.destination_point(self.lat, self.lon, self.heading, dist_nm)
        self.lat, self.lon = new_lat, new_lon

        flow_kg_h = 800.0 + (self.alt_ft / self.cruise_alt_ft) * 400.0
        self.fuel_kg = max(0.0, self.fuel_kg - flow_kg_h * dt / 3600.0)

        state = empty_state(self.name)
        state.update(
            {
                "connected": True,
                "timestamp": time.time(),
                "latitude": self.lat,
                "longitude": self.lon,
                "altitude_msl_ft": self.alt_ft,
                "altitude_agl_ft": max(0.0, self.alt_ft - 2500.0),
                "indicated_airspeed_kt": self.speed_kt * 0.82,
                "true_airspeed_kt": self.speed_kt,
                "groundspeed_kt": self.speed_kt,
                "vertical_speed_fpm": 0.0 if self.alt_ft >= self.cruise_alt_ft else 1800.0,
                "heading_mag_deg": self.heading,
                "heading_true_deg": self.heading,
                "track_deg": self.heading,
                "pitch_deg": 2.5 if self.alt_ft < self.cruise_alt_ft else 0.0,
                "roll_deg": 0.0,
                "on_ground": self.alt_ft <= 5.0,
                "fuel_total_kg": self.fuel_kg,
                "fuel_flow_kg_h": flow_kg_h,
                "outside_temp_c": 15.0 - self.alt_ft / 1000.0 * 2.0,
                "wind_speed_kt": 25.0,
                "wind_direction_deg": 270.0,
                "qnh_hpa": 1013.25,
                "mach": self.speed_kt / 573.0,
                "g_force": 1.0,
            }
        )
        with self._lock:
            self._state = state

    def get_state(self):
        with self._lock:
            return dict(self._state)
