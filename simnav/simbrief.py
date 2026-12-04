"""SimBrief flight plan import.

Uses SimBrief's public fetcher (https://www.simbrief.com/api/xml.fetcher.php),
documented by Navigraph. It returns the pilot's **latest** OFP as JSON when
``json=v2`` is passed. Per the terms of use this must only be called on a user
action (an explicit "Import" click), never polled in the background.
"""

from typing import Any, Optional

import httpx

SIMBRIEF_URL = "https://www.simbrief.com/api/xml.fetcher.php"
USER_AGENT = "SimNav/0.1 (flight deck)"


class SimBriefError(Exception):
    pass


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _as_str(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def _route_from_navlog(fixes):
    idents = []
    for fix in fixes or []:
        if not isinstance(fix, dict):
            continue
        ident = fix.get("ident") or fix.get("name") or fix.get("ident_page")
        if not ident:
            continue
        ident = str(ident).strip().upper()
        if not ident or ident in idents[-1:]:
            continue
        idents.append(ident)
    return " ".join(idents)


def _navlog_fixes(data, navlog):
    """Collect the list of navlog fixes from the many shapes SimBrief uses."""
    candidates = []
    if isinstance(navlog, dict):
        for key in ("fixes", "fix", "waypoints", "navlog"):
            value = navlog.get(key)
            if isinstance(value, list):
                candidates.extend(value)
            elif isinstance(value, dict):
                # sometimes a single fix object or a {"fix": [...]} wrapper
                inner = value.get("fix") or value.get("fixes")
                if isinstance(inner, list):
                    candidates.extend(inner)
    if not candidates and isinstance(data.get("fixes"), list):
        candidates = data.get("fixes") or []
    if not candidates and isinstance(data.get("navlog"), list):
        candidates = data.get("navlog") or []
    return candidates


def _parse_fix(fix):
    """Normalise a single navlog fix into a waypoint dict."""
    if not isinstance(fix, dict):
        return None
    ident = _as_str(fix.get("ident") or fix.get("name") or fix.get("ident_page"))
    if not ident:
        return None
    lat = _as_float(fix.get("pos_lat") or fix.get("lat") or fix.get("latitude"))
    lon = _as_float(fix.get("pos_long") or fix.get("lon") or fix.get("lng") or fix.get("longitude"))
    alt = _as_float(fix.get("altitude_feet") or fix.get("alt") or fix.get("altitude") or fix.get("level"))
    return {
        "ident": ident.upper(),
        "name": _as_str(fix.get("name")) or ident.upper(),
        "lat": lat,
        "lon": lon,
        "alt": alt,
        "via": _as_str(fix.get("via_airway") or fix.get("via") or fix.get("airway")),
        "type": _as_str(fix.get("type") or fix.get("fix_type")),
        "stage": _as_str(fix.get("stage")),
        "track_true": _as_int(fix.get("track_true")),
        "track_mag": _as_int(fix.get("track_mag")),
        "ground_speed": _as_float(fix.get("groundspeed") or fix.get("gs") or fix.get("ground_speed")),
        "tas": _as_float(fix.get("true_airspeed") or fix.get("tas")),
        "mach": _as_float(fix.get("mach")),
        "wind_dir": _as_int(fix.get("wind_dir") or fix.get("winddir")),
        "wind_spd": _as_float(fix.get("wind_spd") or fix.get("windspd")),
        "wind_component": _as_float(fix.get("wind_component")),
        "distance": _as_float(fix.get("distance") or fix.get("dist")),
        "time_leg": _as_str(fix.get("time_leg") or fix.get("leg_time")),
        "time_total": _as_str(fix.get("time_total") or fix.get("cumulative_time")),
        "fuel_flow": _as_float(fix.get("fuel_flow")),
        "fuel_leg": _as_float(fix.get("fuel_leg") or fix.get("fuel_burn") or fix.get("burn")),
        "fuel_totalused": _as_float(fix.get("fuel_totalused") or fix.get("fuel_rem") or fix.get("fuel_remaining")),
        "fuel_plan_onboard": _as_float(fix.get("fuel_plan_onboard") or fix.get("fuel_min_onboard")),
        "oat": _as_int(fix.get("oat")),
        "fir": _as_str(fix.get("fir")),
        "mora": _as_int(fix.get("mora")),
        "frequency": _as_str(fix.get("frequency")),
        # backward-compatible aliases
        "gs": _as_float(fix.get("groundspeed") or fix.get("gs") or fix.get("ground_speed")),
        "time": _as_str(fix.get("time_leg") or fix.get("time") or fix.get("leg_time")),
        "fuel_burn": _as_float(fix.get("fuel_leg") or fix.get("fuel_burn") or fix.get("burn")),
        "fuel_rem": _as_float(fix.get("fuel_totalused") or fix.get("fuel_rem") or fix.get("fuel_remaining")),
        "cumulative_time": _as_str(fix.get("time_total") or fix.get("cumulative_time") or fix.get("total_time")),
    }


def _parse_waypoints(fixes):
    waypoints = []
    seen_last = None
    for fix in fixes or []:
        wp = _parse_fix(fix)
        if wp is None:
            continue
        # collapse consecutive duplicates (SimBrief repeats the arrival ident)
        if wp["ident"] == seen_last:
            continue
        waypoints.append(wp)
        seen_last = wp["ident"]
    return waypoints


def _parse_weights(data, fuel):
    weights = data.get("weights") if isinstance(data.get("weights"), dict) else {}
    out = {
        "oew_kg": _as_float(weights.get("oew") or weights.get("operating_empty_weight")),
        "payload_kg": _as_float(weights.get("payload") or fuel.get("payload")),
        "zfw_kg": _as_float(weights.get("est_zfw") or weights.get("zfw") or weights.get("zero_fuel_weight")),
        "tow_kg": _as_float(weights.get("est_tow") or weights.get("tow") or weights.get("takeoff_weight")),
        "ldw_kg": _as_float(weights.get("est_ldw") or weights.get("ldw") or weights.get("landing_weight")),
        "ramp_kg": _as_float(weights.get("est_ramp")),
        "max_zfw_kg": _as_float(weights.get("max_zfw") or weights.get("mzfw")),
        "max_tow_kg": _as_float(weights.get("max_tow") or weights.get("mtow")),
        "max_ldw_kg": _as_float(weights.get("max_ldw") or weights.get("mlw")),
        "max_fuel_kg": _as_float(weights.get("max_fuel")),
        "pax": _as_int(weights.get("pax_count") or weights.get("pax")),
        "cargo_kg": _as_float(weights.get("cargo")),
    }
    if out["payload_kg"] is None:
        out["payload_kg"] = _as_float(fuel.get("payload"))
    return out


def _hhmmss_to_minutes(value):
    text = _as_str(value)
    if not text:
        return None
    parts = text.split(":")
    try:
        if len(parts) == 3:
            h, m, s = parts
            return int(h) * 60 + int(m) + (1 if int(s) >= 30 else 0)
        if len(parts) == 2:
            h, m = parts
            return int(h) * 60 + int(m)
    except ValueError:
        return None
    return None


def _parse_times(data, general):
    times = data.get("times") if isinstance(data.get("times"), dict) else {}
    out = {
        "sched_out": _as_str(times.get("sched_out")),
        "sched_off": _as_str(times.get("sched_off")),
        "sched_on": _as_str(times.get("sched_on")),
        "sched_in": _as_str(times.get("sched_in")),
        "sched_block": _as_str(times.get("sched_block")),
        "est_out": _as_str(times.get("est_out")),
        "est_off": _as_str(times.get("est_off")),
        "est_on": _as_str(times.get("est_on")),
        "est_in": _as_str(times.get("est_in")),
        "est_block": _as_str(times.get("est_block")),
        "est_time_enroute": _as_str(times.get("est_time_enroute")),
        "air_time": _as_str(times.get("est_time_enroute")),
        "taxi_out": _as_str(times.get("taxi_out")),
        "taxi_in": _as_str(times.get("taxi_in")),
        "taxi_out_min": _hhmmss_to_minutes(times.get("taxi_out")) or _as_int(times.get("taxi_out")),
        "taxi_in_min": _hhmmss_to_minutes(times.get("taxi_in")) or _as_int(times.get("taxi_in")),
        "reserve_time": _as_str(times.get("reserve_time")),
        "endurance": _as_str(times.get("endurance")),
        "contfuel_time": _as_str(times.get("contfuel_time")),
        "block_time": times.get("est_block") or general.get("total_time"),
    }
    return out


def _parse_alternates(data, alternate_raw):
    alternates = []
    # normalise the primary alternate(s)
    primary_list = alternate_raw if isinstance(alternate_raw, list) else [alternate_raw]
    primary_list = [a for a in primary_list if isinstance(a, dict)]
    if primary_list:
        primary = primary_list[0]
        ident = primary.get("icao_id") or primary.get("icao_code")
        if ident:
            alternates.append({
                "icao": str(ident).upper().strip(),
                "name": primary.get("name") or primary.get("short_name") or "",
                "rwy": _as_str(primary.get("rwy") or primary.get("runway")),
                "route": _as_str(primary.get("route")),
            })
        # any additional alternates bundled in the primary list
        for alt in primary_list[1:]:
            ident = alt.get("icao_id") or alt.get("icao_code") or alt.get("ident")
            if not ident:
                continue
            alternates.append({
                "icao": str(ident).upper().strip(),
                "name": alt.get("name") or alt.get("short_name") or "",
                "rwy": _as_str(alt.get("rwy") or alt.get("runway")),
                "route": _as_str(alt.get("route")),
            })
    # additional alternates (SimBrief v2: data["alternates"] list)
    extra = data.get("alternates")
    if isinstance(extra, list):
        for alt in extra:
            if not isinstance(alt, dict):
                continue
            ident = alt.get("icao_id") or alt.get("icao_code") or alt.get("ident")
            if not ident:
                continue
            alternates.append({
                "icao": str(ident).upper().strip(),
                "name": alt.get("name") or alt.get("short_name") or "",
                "rwy": _as_str(alt.get("rwy") or alt.get("runway")),
                "route": _as_str(alt.get("route")),
            })
    # de-duplicate by ICAO
    seen = set()
    unique = []
    for alt in alternates:
        if alt["icao"] in seen:
            continue
        seen.add(alt["icao"])
        unique.append(alt)
    return unique


def _parse_notams(data):
    notams = []
    raw = data.get("notams") or data.get("notam")
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                notams.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("notam") or item.get("body")
                if text:
                    notams.append(str(text))
    elif isinstance(raw, str) and raw.strip():
        notams.append(raw.strip())
    elif isinstance(raw, dict):
        for value in raw.values():
            if isinstance(value, str) and value.strip():
                notams.append(value.strip())
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, str):
                        notams.append(item)
    return notams



def _pick(source, keys):
    """Copy only keys that really exist in the SimBrief response."""
    if not isinstance(source, dict):
        return {}
    return {k: source[k] for k in keys if k in source and source[k] not in (None, "")}


def _parse_tlr(tlr):
    """Map the real TLR (takeoff/landing report) fields, without inventing values."""
    if not isinstance(tlr, dict):
        return {}
    out = {}
    for phase in ("takeoff", "landing"):
        section = tlr.get(phase)
        if not isinstance(section, dict):
            continue
        obj = {"conditions": _pick(section.get("conditions") or {}, [
            "airport_icao", "planned_runway", "planned_weight", "wind_direction",
            "wind_speed", "temperature", "altimeter", "surface_condition",
        ])}
        runways = []
        for rw in section.get("runway") or []:
            if not isinstance(rw, dict):
                continue
            rw_keys = [
                "identifier", "length", "length_tora", "length_lda", "elevation",
                "gradient", "magnetic_course", "headwind_component", "crosswind_component",
                "ils_frequency", "flap_setting", "thrust_setting", "max_weight",
                "max_weight_dry", "max_weight_wet", "speeds_v1", "speeds_vr", "speeds_v2",
                "distance_decide", "distance_reject", "distance_continue", "distance_margin",
            ]
            runways.append(_pick(rw, rw_keys))
        if runways:
            obj["runways"] = runways
        if phase == "landing":
            obj.update(_pick(section, ["distance_dry", "distance_wet"]))
        out[phase] = obj
    return out


def _parse_ofp(data, navlog_fixes):
    """Expose the complete OFP using only keys present in the real JSON payload."""
    params = data.get("params") if isinstance(data.get("params"), dict) else {}
    general = data.get("general") if isinstance(data.get("general"), dict) else {}
    files = data.get("files") if isinstance(data.get("files"), dict) else {}
    text = data.get("text") if isinstance(data.get("text"), dict) else {}
    weather = data.get("weather") if isinstance(data.get("weather"), dict) else {}
    origin = data.get("origin") if isinstance(data.get("origin"), dict) else {}
    destination = data.get("destination") if isinstance(data.get("destination"), dict) else {}
    aircraft = data.get("aircraft") if isinstance(data.get("aircraft"), dict) else {}
    atc = data.get("atc") if isinstance(data.get("atc"), dict) else {}
    fuel = data.get("fuel") if isinstance(data.get("fuel"), dict) else {}
    weights = data.get("weights") if isinstance(data.get("weights"), dict) else {}
    times = data.get("times") if isinstance(data.get("times"), dict) else {}
    if isinstance(origin, list) and origin and isinstance(origin[0], dict):
        origin = origin[0]
    if isinstance(destination, list) and destination and isinstance(destination[0], dict):
        destination = destination[0]
    if isinstance(aircraft, list) and aircraft and isinstance(aircraft[0], dict):
        aircraft = aircraft[0]

    pdf = files.get("pdf") if isinstance(files.get("pdf"), dict) else {}
    pdf_link = _as_str(pdf.get("link"))
    pdf_dir = _as_str(files.get("directory"))

    ofp = {
        "generated_at": _as_str(params.get("time_generated")),
        "airac": _as_str(params.get("airac")),
        "units": _as_str(params.get("units")),
        "layout": _as_str(params.get("ofp_layout")),
        "xml_file": _as_str(params.get("xml_file")),
        "callsign": (_as_str(general.get("icao_airline")) + _as_str(general.get("flight_number"))) or None,
        "pdf_url": (pdf_dir + pdf_link) if (pdf_dir and pdf_link) else None,
        "plan_html": _as_str(text.get("plan_html")),
        "origin": _pick(origin, ["icao_code", "iata_code", "name", "plan_rwy",
                                 "metar", "taf", "pos_lat", "pos_long"]),
        "destination": _pick(destination, ["icao_code", "iata_code", "name", "plan_rwy",
                                           "metar", "taf", "pos_lat", "pos_long"]),
        "aircraft_info": _pick(aircraft, [
            "icaocode", "icao_code", "base_type", "iata_code", "name", "reg", "engines",
            # Item 10 da ficha do SimBrief: permite preencher VATSIM/IVAO sem
            # depender de um perfil local já cadastrado.
            "equip", "equip_category", "equip_navigation", "equip_transponder",
        ]),
        "atc": _pick(atc, [
            "flightplan_text", "route", "callsign", "flight_type", "flight_rules",
            "initial_spd", "initial_spd_unit", "initial_alt", "initial_alt_unit",
            "section18",
        ]),
        "summary": _pick(general, [
            "release", "flight_number", "is_etops", "cruise_profile", "climb_profile",
            "descent_profile", "alternate_profile", "reserve_profile", "costindex",
            "cont_rule", "initial_altitude", "stepclimb_string", "avg_temp_dev",
            "avg_tropopause", "avg_wind_comp", "avg_wind_dir", "avg_wind_spd",
            "gc_distance", "route_distance", "air_distance", "total_burn", "route",
        ]),
        "fuel": _pick(fuel, [
            "taxi", "enroute_burn", "contingency", "alternate_burn", "reserve", "etops",
            "extra", "min_takeoff", "plan_takeoff", "plan_ramp", "plan_landing",
            "avg_fuel_flow", "max_tanks",
        ]),
        "weights": _pick(weights, [
            "oew", "pax_count", "bag_count", "pax_weight", "bag_weight", "freight_added",
            "cargo", "payload", "est_zfw", "max_zfw", "est_tow", "max_tow",
            "max_tow_struct", "est_ldw", "max_ldw", "est_ramp",
        ]),
        "times": _pick(times, [
            "est_time_enroute", "est_out", "est_off", "est_on", "est_in", "est_block",
            "taxi_out", "taxi_in", "reserve_time", "endurance", "contfuel_time",
        ]),
        "remarks": {
            "dispatch": [str(x) for x in (general.get("dx_rmk") or []) if str(x).strip() and str(x).strip().upper() != "NONE"],
            "system": [str(x) for x in (general.get("sys_rmk") or []) if str(x).strip()],
        },
        "weather": _pick(weather, ["orig_metar", "orig_taf", "dest_metar", "dest_taf"]),
        "tlr": _parse_tlr(data.get("tlr")),
    }
    alternates = data.get("alternate")
    if isinstance(alternates, list):
        alt = alternates[0] if alternates and isinstance(alternates[0], dict) else {}
    else:
        alt = alternates if isinstance(alternates, dict) else {}
    ofp["alternate"] = _pick(alt, ["icao_code", "iata_code", "name", "metar", "taf", "plan_rwy"])
    if isinstance(weather.get("altn_metar"), list) and weather["altn_metar"]:
        ofp["alternate"]["metar"] = _as_str(weather["altn_metar"][0])
    if isinstance(weather.get("altn_taf"), list) and weather["altn_taf"]:
        ofp["alternate"]["taf"] = _as_str(weather["altn_taf"][0])

    navlog = []
    for fix in navlog_fixes or []:
        if not isinstance(fix, dict):
            continue
        navlog.append(_pick(fix, [
            "ident", "name", "type", "stage", "via_airway", "is_sid_star",
            "pos_lat", "pos_long", "altitude_feet", "distance", "track_mag",
            "track_true", "time_leg", "time_total", "fuel_plan_onboard", "fuel_leg",
            "wind_dir", "wind_spd", "wind_component", "oat", "frequency", "mora",
        ]))
    ofp["navlog"] = navlog
    return {k: v for k, v in ofp.items() if v not in (None, "", {}, [])}


def parse(payload: dict) -> dict:
    """Extract a route/fuel/weight/time summary from a SimBrief OFP.

    Supports both the v2 (``json=v2``) and legacy shapes, as well as the
    many field-name variants SimBrief has used across versions.
    """
    if not isinstance(payload, dict):
        raise SimBriefError("Resposta inesperada do SimBrief")
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload

    general = data.get("general") or {}
    fuel = data.get("fuel") or {}
    origin = data.get("origin") or {}
    if isinstance(origin, list):
        origin = origin[0] if origin and isinstance(origin[0], dict) else {}
    destination = data.get("destination") or {}
    if isinstance(destination, list):
        destination = destination[0] if destination and isinstance(destination[0], dict) else {}
    alternate_raw = data.get("alternate")
    if isinstance(alternate_raw, list):
        alternate = alternate_raw[0] if alternate_raw and isinstance(alternate_raw[0], dict) else {}
    else:
        alternate = alternate_raw or {}
    aircraft = data.get("aircraft") or {}
    if isinstance(aircraft, list):
        aircraft = aircraft[0] if aircraft and isinstance(aircraft[0], dict) else {}
    navlog = data.get("navlog") or {}
    origin_info = origin.get("data") if isinstance(origin.get("data"), dict) else origin

    dep = origin.get("icao_id") or origin.get("icao_code") or ""
    arr = destination.get("icao_id") or destination.get("icao_code") or ""
    alt = alternate.get("icao_id") or alternate.get("icao_code") or ""

    route = (general.get("route") or general.get("route_string") or "").strip()
    fixes = _navlog_fixes(data, navlog)
    if not route:
        route = _route_from_navlog(fixes)

    waypoints = _parse_waypoints(fixes)
    times = _parse_times(data, general)
    weights = _parse_weights(data, fuel)
    alternates = _parse_alternates(data, alternate_raw)

    summary = {
        "dep": str(dep).upper().strip(),
        "arr": str(arr).upper().strip(),
        "alt": str(alt).upper().strip(),
        "route": route,
        "cruise_alt": _as_float(general.get("initial_altitude") or general.get("cruise_alt")),
        "aircraft": aircraft.get("icaocode") or aircraft.get("name") or general.get("aircraft_icao"),
        "flight_number": general.get("flight_number") or data.get("flight_number"),
        "etd": general.get("on_time") or general.get("off_block") or times.get("sched_out") or origin_info.get("time_sched_dep"),
        "eta": general.get("on_block") or times.get("sched_in") or destination.get("time_sched_arr"),
        "block_time": general.get("total_time"),
        "fuel": {
            "block_kg": _as_float(fuel.get("plan_ramp") or fuel.get("block_fuel")),
            "taxi_kg": _as_float(fuel.get("taxi") or fuel.get("taxi_fuel")),
            "reserve_kg": _as_float(fuel.get("reserve") or fuel.get("reserve_fuel")),
            "payload_kg": _as_float(fuel.get("payload")),
            "contingency_kg": _as_float(fuel.get("contingency") or fuel.get("contingency_fuel")),
            "trip_kg": _as_float(fuel.get("enroute_burn") or fuel.get("trip_fuel")),
            "alternate_kg": _as_float(fuel.get("alternate_burn") or fuel.get("altn_burn")),
            "extra_kg": _as_float(fuel.get("extra") or fuel.get("extra_fuel") or fuel.get("added_fuel")),
            "takeoff_kg": _as_float(fuel.get("plan_takeoff") or fuel.get("min_takeoff")),
            "landing_kg": _as_float(fuel.get("plan_landing")),
            "avg_flow_kg_h": _as_float(fuel.get("avg_fuel_flow")),
        },
        "origin": origin.get("name") or origin.get("short_name") or "",
        "destination": destination.get("name") or destination.get("short_name") or "",
        "origin_icao": str(dep).upper().strip(),
        "destination_icao": str(arr).upper().strip(),
        "origin_rwy": _as_str(origin.get("plan_rwy")),
        "destination_rwy": _as_str(destination.get("plan_rwy")),
        "origin_lat": _as_float(origin.get("pos_lat")),
        "origin_lon": _as_float(origin.get("pos_long")),
        "destination_lat": _as_float(destination.get("pos_lat")),
        "destination_lon": _as_float(destination.get("pos_long")),
        "origin_metar": _as_str(origin.get("metar")),
        "destination_metar": _as_str(destination.get("metar")),
        "origin_taf": _as_str(origin.get("taf")),
        "destination_taf": _as_str(destination.get("taf")),
        "origin_elev": _as_str(origin.get("elevation")),
        "destination_elev": _as_str(destination.get("elevation")),
        "suggested_runway": None,
        "waypoints": waypoints,
        "weights": weights,
        "times": times,
        "alternates": alternates,
        "flight_plan": _as_str(
            general.get("icao") or general.get("flight_plan") or data.get("atc") or data.get("flight_plan")
        ),
        "notams": _parse_notams(data),
        "params": data.get("params") if isinstance(data.get("params"), dict) else {},
        "ofp": _parse_ofp(data, fixes),
    }
    if not summary["dep"] and not summary["arr"]:
        raise SimBriefError("Não foi possível ler o plano de voo do SimBrief")
    return summary


async def fetch_plan(username: Optional[str] = None,
                     userid: Optional[str] = None,
                     timeout: float = 30.0) -> dict:
    username = (username or "").strip()
    userid = (userid or "").strip()
    if not username and not userid:
        raise SimBriefError("Informe o Pilot ID ou o username do SimBrief")
    params = {"json": "v2", "client": "simnav"}
    if userid:
        params["userid"] = userid
    else:
        params["username"] = username
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True,
                                     headers={"User-Agent": USER_AGENT}) as client:
            response = await client.get(SIMBRIEF_URL, params=params)
    except httpx.HTTPError as exc:
        raise SimBriefError(f"Falha de rede: {exc}") from exc
    if response.status_code != 200:
        if response.status_code == 400:
            raise SimBriefError("Pilot ID / username inválido no SimBrief")
        raise SimBriefError(f"SimBrief respondeu {response.status_code}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise SimBriefError("Resposta do SimBrief não é JSON válido") from exc
    # SimBrief wraps the result in a "fetch" object reporting success/error.
    fetch_info = payload.get("fetch") if isinstance(payload, dict) else None
    if isinstance(fetch_info, dict):
        status = str(fetch_info.get("status") or "").lower()
        if status and status not in ("success", "ok", "1", "true"):
            message = (
                fetch_info.get("error")
                or fetch_info.get("message")
                or fetch_info.get("text")
                or "SimBrief não retornou um plano de voo"
            )
            raise SimBriefError(str(message))
    if isinstance(payload, dict) and payload.get("error"):
        raise SimBriefError(str(payload.get("error")))
    return parse(payload)
