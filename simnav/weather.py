"""Aviation weather (METAR/TAF) from aviationweather.gov — keyless, worldwide.

The API returns JSON arrays with the raw observation plus decoded fields
(``wdir``, ``wspd``, ``visib``, ``altim``, ``clouds``, ``fltCat`` ...). Results are
cached for a few minutes because the METAR cycle updates hourly.
"""

import asyncio
import math
import time
from typing import List, Optional

import httpx

METAR_URL = "https://aviationweather.gov/api/data/metar"
TAF_URL = "https://aviationweather.gov/api/data/taf"

USER_AGENT = "SimNav/0.1 (flight deck)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def _first(payload):
    if isinstance(payload, list) and payload:
        return payload[0]
    if isinstance(payload, dict):
        return payload
    return None


def _qnh(altim):
    if altim is None:
        return None
    try:
        value = float(altim)
    except (TypeError, ValueError):
        return None
    if value < 100:          # reported in inHg
        return round(value * 33.8639, 1)
    return round(value, 1)


def _metar_dict(item) -> Optional[dict]:
    if not item:
        return None
    return {
        "raw": item.get("rawOb"),
        "obs_time": item.get("reportTime"),
        "wind_dir": item.get("wdir"),
        "wind_kt": item.get("wspd"),
        "gust_kt": item.get("wgst"),
        "visibility": item.get("visib"),
        "temp_c": item.get("temp"),
        "dewpoint_c": item.get("dewp"),
        "qnh_hpa": _qnh(item.get("altim")),
        "flight_category": item.get("fltCat"),
        "clouds": item.get("clouds") or [],
        "name": item.get("name"),
    }


def _taf_dict(item) -> Optional[dict]:
    if not item:
        return None
    return {
        "raw": item.get("rawTAF"),
        "issue_time": item.get("issueTime"),
        "name": item.get("name"),
        "forecasts": item.get("fcsts") or [],
    }


def runway_heading(ident: str) -> Optional[float]:
    digits = "".join(ch for ch in (ident or "") if ch.isdigit())
    if not digits:
        return None
    value = int(digits)
    if value <= 36:
        heading = value * 10.0
    elif value <= 360:
        heading = float(value)
    else:
        return None
    return heading % 360.0


def _angular_diff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _is_closed(value) -> bool:
    """OurAirports reports the closed flag as a '0'/'1' string, navdata as a bool."""
    if value is None or value is False:
        return False
    if value is True:
        return True
    return str(value).strip().lower() in ("1", "true", "yes")


def _runway_true_heading(ident: str, runway: dict) -> Optional[float]:
    """Best true heading for a runway end."""
    if not ident:
        return None
    ident = str(ident).upper()
    le = str(runway.get("le_ident") or "").upper()
    he = str(runway.get("he_ident") or "").upper()
    if ident == le:
        for k in ("le_heading_degT", "le_heading_deg", "heading_true"):
            v = runway.get(k)
            if v is not None:
                try: return float(v) % 360.0
                except Exception: pass
    if ident == he:
        for k in ("he_heading_degT", "he_heading_deg", "heading_true"):
            v = runway.get(k)
            if v is not None:
                try: return float(v) % 360.0
                except Exception: pass
    # fallback to ident
    h = runway_heading(ident)
    return h


def suggest_runway(wind_dir, wind_kt, runways: List[dict], roles: Optional[dict] = None) -> List[dict]:
    """Return runway ends with wind components for the current wind.

    Backward compatible: keeps runway/heading/headwind_kt/crosswind_kt/align_deg/role/active.
    Adds detailed fields for UI: ident, heading_true, theta_deg, cross_side, arrow_deg, status,
    in_use, length_ft, suggested.
    """
    if not runways:
        return []
    try:
        wind = float(wind_dir) if wind_dir is not None else None
    except (TypeError, ValueError):
        wind = None
    try:
        speed = float(wind_kt) if wind_kt is not None else 0.0
    except (TypeError, ValueError):
        speed = 0.0
    vrb = wind_dir is not None and str(wind_dir).upper() == "VRB"
    calm = (not vrb) and (speed < 0.5 or (speed < 3 and wind is None))

    role_map = {str(k).upper(): str(v).lower() for k, v in (roles or {}).items()}

    ends = []
    for runway in runways:
        if _is_closed(runway.get("closed")):
            continue
        le_ident = runway.get("le_ident")
        he_ident = runway.get("he_ident")
        length_ft = runway.get("length_ft") or runway.get("le_length_ft") or runway.get("he_length_ft")
        for ident in (le_ident, he_ident):
            if not ident:
                continue
            heading = _runway_true_heading(ident, runway)
            if heading is None:
                continue
            role = None
            for candidate in (ident, le_ident, he_ident):
                if candidate and str(candidate).upper() in role_map:
                    role = role_map[str(candidate).upper()]
                    break
            row = {
                "runway": ident,
                "ident": ident,
                "heading": round(heading, 0),
                "heading_true": round(heading, 1),
                "role": role,
                "length_ft": length_ft,
            }
            if vrb or calm or wind is None:
                row.update({
                    "headwind_kt": 0.0,
                    "crosswind_kt": 0.0,
                    "align_deg": 0.0,
                    "theta_deg": None,
                    "cross_side": None,
                    "arrow_deg": None,
                    "status": "calm" if (vrb or calm) else "invalid",
                })
            else:
                theta = ((wind - heading + 540.0) % 360.0) - 180.0
                head = speed * math.cos(math.radians(theta))
                cross = speed * math.sin(math.radians(theta))
                row.update({
                    "headwind_kt": round(head, 1),
                    "crosswind_kt": round(abs(cross), 1),
                    "align_deg": round(abs(theta), 1),
                    "theta_deg": round(theta, 1),
                    "cross_side": "direita" if cross >= 0 else "esquerda",
                    "arrow_deg": round(theta % 360.0, 1),  # points in aircraft/use direction relative to runway
                    "status": "ok",
                })
            ends.append(row)

    if not ends:
        return []

    # Determine suggested/active group - return ALL active ends, mark suggested/in_use
    valid = [e for e in ends if e.get("status") == "ok"]
    suggested_idents = set()
    if calm or vrb or not valid:
        for e in ends:
            suggested_idents.add(str(e.get("ident")))
    else:
        direction = min(valid, key=lambda r: r["align_deg"])["heading_true"]
        for r in ends:
            if r.get("status") == "ok" and _angular_diff(r["heading_true"], direction) <= 50:
                suggested_idents.add(str(r.get("ident")))

    for e in ends:
        ident = str(e.get("ident"))
        is_sug = ident in suggested_idents
        e["suggested"] = is_sug
        e["active"] = is_sug
        e["in_use"] = False

    ends.sort(key=lambda r: (
        0 if r.get("suggested") else 1,
        -float(r.get("headwind_kt", -9999)) if r.get("status") == "ok" else 9999,
        -(1 if r.get("role") else 0),
        -(float(r.get("length_ft") or 0)),
        str(r.get("ident")),
    ))
    seen = set()
    result = []
    for row in ends:
        ident = str(row.get("ident"))
        if ident in seen:
            continue
        seen.add(ident)
        result.append(row)
    best = next((r for r in result if r.get("suggested") and r.get("status") == "ok"), None)
    if best:
        best["in_use"] = True
    return result


class WeatherClient:
    def __init__(self, config: Optional[dict] = None):
        config = config or {}
        self.enabled = bool(config.get("enabled", True))
        self.cache_seconds = float(config.get("cache_seconds", 300))
        self.timeout = float(config.get("timeout_s", 12))
        self._cache: dict = {}

    def _cached(self, icao: str):
        entry = self._cache.get(icao)
        if entry and (time.time() - entry[0]) < self.cache_seconds:
            return entry[1]
        return None

    async def fetch(self, icao: str) -> dict:
        icao = (icao or "").strip().upper()
        result = {"icao": icao, "available": False, "metar": None, "taf": None, "error": None}
        if not self.enabled:
            result["error"] = "disabled"
            return result
        if len(icao) < 3:
            result["error"] = "invalid-icao"
            return result
        cached = self._cached(icao)
        if cached is not None:
            return cached
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=HEADERS) as client:
                metar_resp, taf_resp = await asyncio.gather(
                    client.get(METAR_URL, params={"ids": icao, "format": "json", "hours": 6}),
                    client.get(TAF_URL, params={"ids": icao, "format": "json"}),
                    return_exceptions=True,
                )
        except httpx.HTTPError as exc:
            result["error"] = str(exc)
            return result

        metar = _metar_dict(_first(metar_resp.json())) if _ok(metar_resp) else None
        taf = _taf_dict(_first(taf_resp.json())) if _ok(taf_resp) else None
        result["metar"] = metar
        result["taf"] = taf
        result["available"] = bool(metar or taf)
        if not result["available"]:
            result["error"] = "no-observation"
        self._cache[icao] = (time.time(), result)
        return result


def _ok(response) -> bool:
    return getattr(response, "status_code", None) == 200
