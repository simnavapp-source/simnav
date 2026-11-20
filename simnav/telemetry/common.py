"""Helpers compartilhados entre as fontes de telemetria."""

import math
import time

MPS_TO_KT = 1.943844
MPS_TO_FPM = 196.8504
M_TO_FT = 3.28084
INHG_TO_HPA = 33.8639


def finite_number(value):
    """Converte para float finito ou retorna None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def valid_position(latitude, longitude):
    """Posição plausível: lat/lon válidos e não o par 0,0."""
    lat = finite_number(latitude)
    lon = finite_number(longitude)
    if lat is None or lon is None:
        return False
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return False
    if abs(lat) < 1e-4 and abs(lon) < 1e-4:
        return False
    return True


def valid_heading(value):
    """Rumo válido em graus (0..360, com pequena tolerância)."""
    heading = finite_number(value)
    if heading is None or heading < -0.5 or heading > 360.5:
        return None
    return heading % 360.0


def invalid_telemetry_reasons(state):
    """Sinaliza telemetria incoerente sem alterar nenhum valor medido.

    Regras conservadoras: só disparam quando a leitura é fisicamente
    impossível (AGL muito negativo com aeronave no solo, ou MSL zerada
    acompanhada de AGL negativo). A correção do dado não acontece aqui — o
    objetivo é tornar a falha visível no HUD e no painel de diagnóstico.
    """
    reasons = []
    agl = finite_number((state or {}).get("altitude_agl_ft"))
    msl = finite_number((state or {}).get("altitude_msl_ft"))
    on_ground = (state or {}).get("on_ground")

    if on_ground and agl is not None and agl < -10.0:
        reasons.append("AGL negativo com aeronave no solo ({:.0f} ft)".format(agl))
    if msl is not None and abs(msl) < 1e-6 and agl is not None and agl < -10.0:
        reasons.append("Elevação MSL zerada com AGL negativo")
    return reasons


def telemetry_state_from_raw(raw, source, connected=True, timestamp=None):
    """Converte datarefs crus no contrato de estado usado pela aplicação."""
    from .base import empty_state

    def get(key):
        return raw.get(key)

    state = empty_state(source)
    state["connected"] = bool(connected)
    state["source"] = source
    state["timestamp"] = timestamp if timestamp is not None else time.time()

    state["latitude"] = get("latitude")
    state["longitude"] = get("longitude")
    elev = get("elevation_m")
    state["altitude_msl_ft"] = elev * M_TO_FT if elev is not None else None
    agl = get("y_agl_m")
    state["altitude_agl_ft"] = agl * M_TO_FT if agl is not None else None
    state["indicated_airspeed_kt"] = get("ias_kt")
    tas = get("tas_ms")
    state["true_airspeed_kt"] = tas * MPS_TO_KT if tas is not None else None
    gs = get("gs_ms")
    state["groundspeed_kt"] = gs * MPS_TO_KT if gs is not None else None
    vvi = get("vvi_ms")
    state["vertical_speed_fpm"] = vvi * MPS_TO_FPM if vvi is not None else None
    state["heading_mag_deg"] = valid_heading(get("mag_psi"))
    state["heading_true_deg"] = valid_heading(get("true_psi"))
    state["track_deg"] = valid_heading(get("hpath"))
    state["pitch_deg"] = get("theta")
    state["roll_deg"] = get("phi")
    on_ground = get("on_ground")
    state["on_ground"] = bool(on_ground) if on_ground is not None else None
    state["fuel_total_kg"] = get("fuel_total_kg")
    flow = get("fuel_flow_kgs")
    state["fuel_flow_kg_h"] = flow * 3600.0 if flow is not None else None
    state["outside_temp_c"] = get("oat_c")
    state["wind_speed_kt"] = get("wind_kt")
    state["wind_direction_deg"] = valid_heading(get("wind_dir_mag"))
    qnh = get("qnh_inhg")
    state["qnh_hpa"] = qnh * INHG_TO_HPA if qnh is not None else None
    state["mach"] = get("mach")
    state["g_force"] = get("g_force")
    reasons = invalid_telemetry_reasons(state)
    state["telemetry_invalid"] = bool(reasons)
    state["telemetry_invalid_reasons"] = reasons
    return state
