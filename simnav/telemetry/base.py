def empty_state(source=None):
    return {
        "connected": False,
        "source": source,
        "timestamp": 0.0,
        "latitude": None,
        "longitude": None,
        "altitude_msl_ft": None,
        "altitude_agl_ft": None,
        "indicated_airspeed_kt": None,
        "true_airspeed_kt": None,
        "groundspeed_kt": None,
        "vertical_speed_fpm": None,
        "heading_mag_deg": None,
        "heading_true_deg": None,
        "track_deg": None,
        "pitch_deg": None,
        "roll_deg": None,
        "on_ground": None,
        "fuel_total_kg": None,
        "fuel_flow_kg_h": None,
        "outside_temp_c": None,
        "wind_speed_kt": None,
        "wind_direction_deg": None,
        "qnh_hpa": None,
        "mach": None,
        "g_force": None,
        "telemetry_invalid": False,
        "telemetry_invalid_reasons": [],
    }


class TelemetrySource:
    name = "base"

    def start(self):
        return None

    def stop(self):
        return None

    def get_state(self):
        return empty_state(self.name)

    def available(self):
        return True

    def debug_snapshot(self):
        """Fontes sem datarefs nomeados ainda devem alimentar o painel."""
        return {
            "available": False,
            "source": self.name,
            "telemetry": self.get_state(),
            "datarefs": [],
        }
