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


def suggest_runway(wind_dir, wind_kt, runways: List[dict], roles: Optional[dict] = None) -> List[dict]:
    """Return every active runway end for the current wind.

    Parallel runways (for example 10L and 10R) share a heading, so the whole
    active group is returned instead of only the single best-aligned end.
    ``roles`` optionally maps a runway end (or its reciprocal) to ``"departure"``
    or ``"arrival"`` so the caller can label the pair.
    """
    if wind_dir is None or not runways:
        return []
    try:
        wind = float(wind_dir)
    except (TypeError, ValueError):
        return []
    try:
        speed = float(wind_kt) if wind_kt is not None else 0.0
    except (TypeError, ValueError):
        speed = 0.0

    role_map = {str(k).upper(): str(v).lower() for k, v in (roles or {}).items()}

    ends = []
    for runway in runways:
        if _is_closed(runway.get("closed")):
            continue
        le_ident = runway.get("le_ident")
        he_ident = runway.get("he_ident")
        for ident in (le_ident, he_ident):
            heading = runway_heading(ident)
            if heading is None:
                continue
            diff = _angular_diff(heading, wind)
            role = None
            for candidate in (ident, le_ident, he_ident):
                if candidate and str(candidate).upper() in role_map:
                    role = role_map[str(candidate).upper()]
                    break
            ends.append({
                "runway": ident,
                "heading": round(heading, 0),
                "headwind_kt": round(speed * math.cos(math.radians(diff)), 1),
                "crosswind_kt": round(abs(speed * math.sin(math.radians(diff))), 1),
                "align_deg": round(diff, 1),
                "role": role,
            })

    if not ends:
        return []

    if speed < 3:                       # calm: no favoured direction, show all ends
        active = ends
    else:
        direction = min(ends, key=lambda row: row["align_deg"])["heading"]
        active = [row for row in ends if _angular_diff(row["heading"], direction) <= 50]

    active.sort(key=lambda row: row["align_deg"])
    seen = set()
    result = []
    for row in active:
        if row["runway"] in seen:
            continue
        seen.add(row["runway"])
        row["active"] = True
        result.append(row)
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
