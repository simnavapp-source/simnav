def empty_state(source=None):
    return {
        "connected": False,
        "source": source,
        "timestamp": 0.0,
        # Unidades canônicas do contrato. O HUD lê estes rótulos para que uma
        # fonte futura possa trocar kg/h por lb/h (ou °C por °F) sem alterar o HTML.
        "units": {
            "altitude": "ft",
            "vertical_speed": "fpm",
            "speed": "kt",
            "distance": "nm",
            "fuel_total": "kg",
            "fuel_flow": "kg/h",
            "endurance": "min",
            "temperature": "°C",
            "qnh": "hPa",
            "wind": "kt",
            "engine_rpm": "rpm",
            "engine_map": "inHg",
            "engine_n1": "%",
        },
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
        # GPS do simulador (MSFS): distância/ETE do waypoint ativo. A ETA é
        # exibida como agora + ETE, porque a unidade de GPS_WP_ETA não é
        # inequívoca entre versões.
        "gps_distance_nm": None,
        "gps_ete_s": None,
        "gps_eta_s": None,
        "pitch_deg": None,
        "roll_deg": None,
        "on_ground": None,
        "fuel_total_kg": None,
        "fuel_flow_kg_h": None,
        # Motor (MSFS): valores já convertidos para as unidades do HUD.
        "engine_rpm": None,
        "engine_rpm_pct": None,
        "engine_map_inhg": None,
        "engine_oil_temp_c": None,
        "engine_cht_c": None,
        "engine_egt_c": None,
        "engine_n1_pct": None,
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
