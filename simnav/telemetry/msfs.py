import math
import threading
import time

from .base import TelemetrySource, empty_state

try:
    from SimConnect import AircraftRequests, SimConnect

    SIMCONNECT_AVAILABLE = True
except Exception:
    SIMCONNECT_AVAILABLE = False

LB_TO_KG = 0.45359237
GAL_TO_KG_JETA = 3.028
M_TO_NM = 1.0 / 1852.0
RANKINE_OFFSET = 491.67
PSI_TO_INHG = 2.03602
FLOW_WINDOW_S = 5.0
FLOW_MAX_AGE_S = 30.0
DEAD_CYCLES_LIMIT = 3


def meters_to_nm(value):
    """GPS_WP_DISTANCE vem em metros; o HUD usa milhas náuticas."""
    try:
        return float(value) * M_TO_NM
    except (TypeError, ValueError):
        return None


def radians_to_deg(value):
    """Proa/track do MSFS vêm em radianos; o contrato usa graus 0..360."""
    try:
        radians = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(radians):
        return None
    return math.degrees(radians) % 360.0


def radians_to_signed_deg(value):
    """Atitude (pitch/bank) em radianos para graus no intervalo -180..180."""
    try:
        radians = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(radians):
        return None
    return ((math.degrees(radians) + 180.0) % 360.0) - 180.0


def rankine_to_c(value):
    """Temperaturas de motor do MSFS vêm em Rankine."""
    try:
        rankine = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(rankine) or rankine <= 0.0:
        return None
    return (rankine - RANKINE_OFFSET) * 5.0 / 9.0


def psi_to_inhg(value):
    """Manifold pressure do MSFS vem em psi; o HUD usa inHg."""
    try:
        psi = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(psi) or psi <= 0.0:
        return None
    return psi * PSI_TO_INHG


MSFS_VARS = {
    "aircraft_title": "TITLE",
    "latitude": "PLANE_LATITUDE",
    "longitude": "PLANE_LONGITUDE",
    "altitude_msl_ft": "PLANE_ALTITUDE",
    "altitude_agl_ft": "PLANE_ALTITUDE_ABOVE_GROUND",
    "ground_altitude_ft": "GROUND_ALTITUDE",
    "indicated_airspeed_kt": "AIRSPEED_INDICATED",
    "true_airspeed_kt": "AIRSPEED_TRUE",
    "groundspeed_kt": "GROUND_VELOCITY",
    "vertical_speed_fpm": "VERTICAL_SPEED",
    # Heading/pitch/bank are radians despite the SimVar names.
    "heading_mag_rad": "PLANE_HEADING_DEGREES_MAGNETIC",
    "heading_true_rad": "PLANE_HEADING_DEGREES_TRUE",
    # GPS ground track is in radians; converted to degrees in _run().
    "gps_ground_track_rad": "GPS_GROUND_TRUE_TRACK",
    "gps_distance_m": "GPS_WP_DISTANCE",
    "gps_ete_s": "GPS_WP_ETE",
    "gps_eta_s": "GPS_WP_ETA",
    "pitch_rad": "PLANE_PITCH_DEGREES",
    "roll_rad": "PLANE_BANK_DEGREES",
    "on_ground": "SIM_ON_GROUND",
    "fuel_total_lb": "FUEL_TOTAL_QUANTITY_WEIGHT",
    "fuel_flow_pph": "ENG_FUEL_FLOW_PPH",
    # Motor 1. Percentual é fallback quando o RPM absoluto não é exposto.
    "engine_rpm": "GENERAL_ENG_RPM:1",
    "engine_rpm_pct": "GENERAL_ENG_PCT_MAX_RPM:1",
    "engine_map_psi": "RECIP_ENG_MANIFOLD_PRESSURE:1",
    "engine_oil_temp_r": "GENERAL_ENG_OIL_TEMPERATURE:1",
    "engine_cht_c": "RECIP_ENG_CYLINDER_HEAD_TEMPERATURE:1",
    "engine_egt_r": "GENERAL_ENG_EXHAUST_GAS_TEMPERATURE:1",
    "engine_n1_pct": "TURB_ENG_N1:1",
    "outside_temp_c": "AMBIENT_TEMPERATURE",
    "wind_speed_kt": "AMBIENT_WIND_VELOCITY",
    "wind_direction_deg": "AMBIENT_WIND_DIRECTION",
    "qnh_hpa": "KOHLSMAN_SETTING_MB",
    "mach": "AIRSPEED_MACH",
    "g_force": "G_FORCE",
}


def delta_fuel_flow(prev_fuel_kg, prev_ts, fuel_kg, ts, min_interval=2.0):
    """Fuel flow in kg/h estimated from fuel-quantity deltas.

    Works for any aircraft, regardless of which fuel vars the sim exposes.
    Returns None when data is missing, too noisy or the quantity increased
    (refuel).
    """
    if prev_fuel_kg is None or fuel_kg is None or prev_ts is None or ts is None:
        return None
    dt = ts - prev_ts
    if dt < min_interval:
        return None
    used = prev_fuel_kg - fuel_kg
    if used <= 0:
        return None
    return used / dt * 3600.0


class MSFSSource(TelemetrySource):
    name = "msfs"

    def __init__(self, poll_hz=10):
        self.poll_hz = max(1, int(poll_hz))
        self._state = empty_state(self.name)
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._sim = None
        self._requests = None
        self._error = None
        self._prev_fuel_kg = None
        self._prev_fuel_ts = None
        self._last_flow = None
        self._last_flow_ts = None
        self._dead_cycles = 0
        self._last_progress = None

    def available(self):
        return SIMCONNECT_AVAILABLE

    def start(self):
        if not SIMCONNECT_AVAILABLE:
            self._error = "SimConnect python package not installed"
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="msfs-telemetry", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)
        sim, self._sim, self._requests = self._sim, None, None
        close = getattr(sim, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                pass

    def _connect(self):
        if self._requests is not None:
            return True
        try:
            self._sim = SimConnect()
            self._requests = AircraftRequests(self._sim, _time=0)
            self._error = None
            return True
        except Exception as exc:
            self._error = str(exc)
            self._sim = None
            self._requests = None
            return False

    def _read(self, name):
        try:
            value = self._requests.get(name)
        except Exception:
            return None
        if isinstance(value, bytes):
            try:
                return value.decode("utf-8", errors="replace")
            except Exception:
                return None
        return value

    def _run(self):
        period = 1.0 / self.poll_hz
        while not self._stop.is_set():
            if not self._connect():
                time.sleep(5.0)
                continue
            state = empty_state(self.name)
            try:
                for key, var in MSFS_VARS.items():
                    state[key] = self._read(var)
            except Exception as exc:
                self._error = str(exc)
                self._requests = None
                time.sleep(2.0)
                continue

            distance_m = state.pop("gps_distance_m", None)
            state["gps_distance_nm"] = meters_to_nm(distance_m)
            track_rad = state.pop("gps_ground_track_rad", None)
            state["track_deg"] = radians_to_deg(track_rad)
            heading_mag_rad = state.pop("heading_mag_rad", None)
            state["heading_mag_deg"] = radians_to_deg(heading_mag_rad)
            heading_true_rad = state.pop("heading_true_rad", None)
            state["heading_true_deg"] = radians_to_deg(heading_true_rad)
            pitch_rad = state.pop("pitch_rad", None)
            state["pitch_deg"] = radians_to_signed_deg(pitch_rad)
            roll_rad = state.pop("roll_rad", None)
            state["roll_deg"] = radians_to_signed_deg(roll_rad)

            oil_r = state.pop("engine_oil_temp_r", None)
            state["engine_oil_temp_c"] = rankine_to_c(oil_r)
            egt_r = state.pop("engine_egt_r", None)
            state["engine_egt_c"] = rankine_to_c(egt_r)
            map_psi = state.pop("engine_map_psi", None)
            state["engine_map_inhg"] = psi_to_inhg(map_psi)

            fuel_lb = state.pop("fuel_total_lb", None)
            flow_pph = state.pop("fuel_flow_pph", None)
            state["fuel_total_kg"] = fuel_lb * LB_TO_KG if fuel_lb is not None else None
            state["fuel_flow_kg_h"] = flow_pph * LB_TO_KG if flow_pph is not None else None
            on_ground = state.get("on_ground")
            state["on_ground"] = bool(on_ground) if on_ground is not None else None
            state["timestamp"] = time.time()

            # Fuel flow fallback: estimate from quantity deltas when the sim
            # does not expose ENG_FUEL_FLOW_PPH (common on piston aircraft).
            # The reference sample only advances every FLOW_WINDOW_S seconds,
            # and the last computed value is held between windows (up to
            # FLOW_MAX_AGE_S) so consumers always see a stable reading.
            if state["fuel_flow_kg_h"] is None:
                flow = delta_fuel_flow(
                    self._prev_fuel_kg,
                    self._prev_fuel_ts,
                    state["fuel_total_kg"],
                    state["timestamp"],
                    min_interval=FLOW_WINDOW_S,
                )
                if flow is not None:
                    self._last_flow = flow
                    self._last_flow_ts = state["timestamp"]
                if (
                    self._last_flow is not None
                    and self._last_flow_ts is not None
                    and (state["timestamp"] - self._last_flow_ts) <= FLOW_MAX_AGE_S
                ):
                    state["fuel_flow_kg_h"] = self._last_flow
            if (
                self._prev_fuel_ts is None
                or (state["timestamp"] - self._prev_fuel_ts) >= FLOW_WINDOW_S
            ):
                self._prev_fuel_kg = state["fuel_total_kg"]
                self._prev_fuel_ts = state["timestamp"]

            # AGL fallback: MSL minus ground elevation when the AGL var is
            # unavailable.
            if state.get("altitude_agl_ft") is None:
                msl = state.get("altitude_msl_ft")
                ground = state.get("ground_altitude_ft")
                if msl is not None and ground is not None:
                    state["altitude_agl_ft"] = msl - ground

            state["connected"] = any(
                state.get(k) is not None
                for k in ("latitude", "longitude", "altitude_msl_ft", "groundspeed_kt")
            )

            with self._lock:
                self._state = state
            self._last_progress = time.time()

            if state["connected"]:
                self._dead_cycles = 0
            else:
                # A stale SimConnect handle (sim closed) makes reads return
                # None without raising, so tear the handle down explicitly
                # after a few dead cycles to force a clean reconnect.
                self._dead_cycles += 1
                if self._dead_cycles >= DEAD_CYCLES_LIMIT:
                    self._dead_cycles = 0
                    self._requests = None
                    self._sim = None
                    self._prev_fuel_kg = None
                    self._prev_fuel_ts = None
                    self._last_flow = None
                    self._last_flow_ts = None
                    time.sleep(1.0)
                    continue

            time.sleep(period)

    def get_state(self):
        with self._lock:
            state = dict(self._state)
        state["worker_alive"] = bool(self._thread and self._thread.is_alive())
        if self._last_progress is not None:
            state["progress_age_s"] = round(time.time() - self._last_progress, 1)
        if self._error:
            state["error"] = self._error
        return state
