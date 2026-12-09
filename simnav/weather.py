"""Aviation weather (METAR/TAF).

Brazil uses REDEMET/DECEA when an API key is available; everywhere else (and as
a fallback) the keyless AWC/NOAA feeds are used. AWC returns JSON arrays with
the raw observation plus decoded fields (``wdir``, ``wspd``, ``visib``,
``altim``, ``clouds``, ``fltCat`` ...). Results are cached for a few minutes
because the METAR cycle updates hourly.
"""

import asyncio
import json
import math
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import httpx

from . import paths

METAR_URL = "https://aviationweather.gov/api/data/metar"
TAF_URL = "https://aviationweather.gov/api/data/taf"
# NOAA's station file is updated as soon as the observation is received and is
# often ahead of the aviationweather.gov JSON feed. It carries the raw METAR (or
# the latest SPECI) plus a header with the observation date/time.
NOAA_METAR_URL = "https://tgftp.nws.noaa.gov/data/observations/metar/stations/{icao}.TXT"

# A NOAA station file keeps the last report forever, even after the station
# stops reporting (PAML's file still contains a May/2014 observation marked
# "NOSPECI LAST"). Presence of the file therefore does not mean a current METAR
# exists. Six hours covers stations that report every few hours; anything older
# is treated as an old observation, never as the current weather.
MAX_METAR_AGE_SECONDS = 6 * 3600

USER_AGENT = "SimNav/0.1 (flight deck)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}

# REDMET/DECEA: fonte primária de METAR/TAF no Brasil. Fora do Brasil seguem
# valendo AWC/NOAA. A chave nunca fica no config versionado: é lida de
# REDEMET_API_KEY, de config.local.json (ignorado pelo Git) ou, se o usuário
# insistir, da própria config carregada.
REDEMET_BASE = "https://api-redemet.decea.mil.br"
REDEMET_BRAZIL_PREFIXES = ("SB", "SD", "SI", "SJ", "SN", "SS", "SW", "SY")
REDEMET_LOCAL_CONFIG = "config.local.json"


def _local_secrets() -> dict:
    override = os.environ.get("SIMNAV_LOCAL_CONFIG")
    candidates = (
        [Path(override)] if override else
        [
            paths.data_path(REDEMET_LOCAL_CONFIG),
            paths.code_path(REDEMET_LOCAL_CONFIG),
        ]
    )
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            continue
        return data if isinstance(data, dict) else {}
    return {}


def _redemet_api_key(config: Optional[dict] = None) -> str:
    cfg = config or {}
    redemet = (cfg.get("weather") or {}).get("redemet") or {}
    local = (_local_secrets().get("weather") or {}).get("redemet") or {}
    return str(
        os.environ.get("REDEMET_API_KEY")
        or local.get("api_key")
        or redemet.get("api_key")
        or ""
    ).strip()


def _is_brazil_icao(icao: str) -> bool:
    code = str(icao or "").strip().upper()
    return len(code) == 4 and code.startswith(REDEMET_BRAZIL_PREFIXES)


def _first(payload):
    if isinstance(payload, list) and payload:
        return payload[0]
    if isinstance(payload, dict):
        return payload
    return None


_TIME_RE = re.compile(r"^(\d{2})(\d{2})(\d{2})Z$")
_WIND_RE = re.compile(
    r"^(?P<dir>\d{3}|VRB)(?P<spd>\d{2,3})(?:G(?P<gust>\d{2,3}))?(?P<unit>KT|MPS)$"
)
_VAR_WIND_RE = re.compile(r"^\d{3}V\d{3}$")
_CLOUD_RE = re.compile(r"^(FEW|SCT|BKN|OVC|VV)(\d{3})(CB|TCU|///)?$")
_TEMP_RE = re.compile(r"^(M?\d{2})/(M?\d{2}|//)$")
_QNH_RE = re.compile(r"^(Q|A)(\d{4})$")
_SM_RE = re.compile(r"\b(M)?(?:(\d+)\s+)?(?:(\d+)/(\d+))?(\d+)?SM\b")


def _signed_temp(token: str) -> Optional[int]:
    if not token or token == "//":
        return None
    negative = token.startswith("M")
    try:
        value = int(token[1:] if negative else token)
    except ValueError:
        return None
    return -value if negative else value


def _parse_obs_time(raw: str, reference: Optional[datetime] = None) -> Optional[str]:
    match = re.search(r"\b(\d{2})(\d{2})(\d{2})Z\b", raw or "")
    if not match:
        return None
    day, hour, minute = (int(part) for part in match.groups())
    if not (1 <= day <= 31 and hour < 24 and minute < 60):
        return None
    ref = reference or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    # Day-of-month rolls over at the end of the month; pick the month offset
    # that puts the observation closest to the reference time.
    best = None
    for offset in (-1, 0, 1):
        month_index = ref.year * 12 + (ref.month - 1) + offset
        year, month0 = divmod(month_index, 12)
        try:
            candidate = ref.replace(
                year=year, month=month0 + 1, day=day,
                hour=hour, minute=minute, second=0, microsecond=0,
            )
        except ValueError:
            continue
        distance = abs((candidate - ref).total_seconds())
        if best is None or distance < best[0]:
            best = (distance, candidate)
    if best is None:
        return None
    return best[1].isoformat().replace("+00:00", "Z")


def _flight_category(ceiling_ft, visibility_m, cavok=False) -> str:
    if cavok:
        return "VFR"
    if (ceiling_ft is not None and ceiling_ft < 500) or (
        visibility_m is not None and visibility_m < 1609
    ):
        return "LIFR"
    if (ceiling_ft is not None and ceiling_ft < 1000) or (
        visibility_m is not None and visibility_m < 4827
    ):
        return "IFR"
    if (ceiling_ft is not None and ceiling_ft <= 3000) or (
        visibility_m is not None and visibility_m <= 8047
    ):
        return "MVFR"
    return "VFR"


def parse_metar_raw(raw: str, reference: Optional[datetime] = None) -> Optional[dict]:
    """Decode the fields the UI needs from a raw METAR/SPECI string.

    The NOAA station file only publishes the raw text, so the same decoded
    fields exposed by aviationweather.gov (wind, visibility, clouds, QNH and
    flight category) are rebuilt here. Clouds use feet, matching the AWC JSON.
    """
    text = " ".join(str(raw or "").split())
    if not text:
        return None
    ref = reference or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)

    wind_dir = None
    wind_kt = None
    gust_kt = None
    temp_c = None
    dewpoint_c = None
    qnh_hpa = None
    clouds = []
    cavok = False
    visibility = None

    for token in text.split():
        token = token.rstrip("=")
        if token == "RMK":
            break
        if token in ("METAR", "SPECI", "AUTO", "COR", "NIL", "="):
            continue
        if _TIME_RE.match(token):
            continue
        if _VAR_WIND_RE.match(token):
            continue
        wind = _WIND_RE.match(token)
        if wind:
            direction = wind.group("dir")
            wind_dir = direction if direction == "VRB" else int(direction)
            speed = float(wind.group("spd"))
            gust = float(wind.group("gust")) if wind.group("gust") else None
            if wind.group("unit") == "MPS":
                speed *= 1.94384
                if gust is not None:
                    gust *= 1.94384
            wind_kt = int(round(speed))
            gust_kt = int(round(gust)) if gust is not None else None
            continue
        if token == "CAVOK":
            cavok = True
            visibility = 9999.0
            continue
        if token in ("NSC", "NCD", "CLR", "SKC"):
            clouds.append({"cover": token, "base": None})
            continue
        cloud = _CLOUD_RE.match(token)
        if cloud:
            clouds.append({
                "cover": cloud.group(1),
                "base": int(cloud.group(2)) * 100,
            })
            continue
        temp = _TEMP_RE.match(token)
        if temp:
            temp_c = _signed_temp(temp.group(1))
            dewpoint_c = _signed_temp(temp.group(2))
            continue
        qnh = _QNH_RE.match(token)
        if qnh:
            value = int(qnh.group(2))
            qnh_hpa = (
                round((value / 100.0) * 33.8639, 1)
                if qnh.group(1) == "A" else float(value)
            )
            continue
        if re.fullmatch(r"\d{4}", token):
            value = int(token)
            if 0 <= value <= 9999:
                visibility = float(value) if visibility is None else min(visibility, float(value))

    # Statute-mile visibility (North America): "10SM", "1/2SM", "1 1/2SM".
    sm_values = []
    for match in _SM_RE.finditer(text):
        value = 0.0
        if match.group(2):
            value += float(match.group(2))
        if match.group(3) and match.group(4):
            value += float(match.group(3)) / float(match.group(4))
        if match.group(5) and not match.group(3):
            value += float(match.group(5))
        if match.group(1) == "M":
            value = max(0.0, value - 0.01)
        sm_values.append(value * 1609.344)
    if sm_values:
        meters = min(sm_values)
        visibility = meters if visibility is None else min(visibility, meters)

    ceiling = None
    for layer in clouds:
        if layer["cover"] in ("BKN", "OVC", "VV") and layer["base"] is not None:
            if ceiling is None or layer["base"] < ceiling:
                ceiling = layer["base"]

    return {
        "raw": text,
        "obs_time": _parse_obs_time(text, ref),
        "wind_dir": wind_dir,
        "wind_kt": wind_kt,
        "gust_kt": gust_kt,
        "visibility": None if visibility is None else round(visibility, 1),
        "temp_c": temp_c,
        "dewpoint_c": dewpoint_c,
        "qnh_hpa": qnh_hpa,
        "flight_category": _flight_category(ceiling, visibility, cavok),
        "clouds": clouds,
        "name": None,
        "source": "noaa",
    }


def _noaa_metar(text: str, icao: str) -> Optional[dict]:
    """Parse the NOAA station file, keeping only the observation for ``icao``."""
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    if not lines:
        return None
    reference = None
    header = re.match(r"^(\d{4})/(\d{2})/(\d{2})\s+(\d{2}):(\d{2})", lines[0])
    if header:
        try:
            reference = datetime(
                int(header.group(1)), int(header.group(2)), int(header.group(3)),
                int(header.group(4)), int(header.group(5)), tzinfo=timezone.utc,
            )
        except ValueError:
            reference = None
    raw = None
    for line in lines:
        if not re.search(r"\b\d{6}Z\b", line):
            continue
        match = re.match(r"^(?:METAR|SPECI)?\s*([A-Z0-9]{4})\s+", line)
        if match and icao and match.group(1) != icao.upper():
            continue
        raw = line
        break
    return parse_metar_raw(raw, reference=reference) if raw else None


def _obs_epoch(metar: Optional[dict]) -> float:
    value = (metar or {}).get("obs_time")
    if not value:
        return 0.0
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _metar_age_seconds(metar: Optional[dict], now: Optional[float] = None) -> Optional[float]:
    """Age of the observation, or ``None`` when the timestamp is unknown."""
    when = _obs_epoch(metar)
    if when <= 0:
        return None
    current = time.time() if now is None else float(now)
    return max(0.0, current - when)


def _metar_is_fresh(
    metar: Optional[dict],
    now: Optional[float] = None,
    max_age_seconds: float = MAX_METAR_AGE_SECONDS,
) -> bool:
    """Whether ``metar`` can be shown as current weather.

    Observations without a timestamp are accepted because the source itself
    did not provide an age; they are not silently dropped. Timestamped reports
    older than ``max_age_seconds`` are rejected.
    """
    if not metar:
        return False
    age = _metar_age_seconds(metar, now)
    return age is None or age <= max_age_seconds


def _distance_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in nautical miles."""
    radius_nm = 3440.065
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * radius_nm * math.asin(min(1.0, math.sqrt(a)))


def _latest_metar(payload) -> Optional[dict]:
    items = payload if isinstance(payload, list) else ([payload] if isinstance(payload, dict) else [])
    best = None
    best_time = -1.0
    for item in items:
        metar = _metar_dict(item)
        when = _obs_epoch(metar)
        if metar is not None and (best is None or when > best_time):
            best, best_time = metar, when
    return best


def _newest_metar(*metars: Optional[dict]) -> Optional[dict]:
    """Return the newest observation; ties keep the earlier (decoded) source."""
    best = None
    best_time = -1.0
    for metar in metars:
        if not metar:
            continue
        when = _obs_epoch(metar)
        if best is None or when > best_time:
            best, best_time = metar, when
    return best


def _task_response(task):
    try:
        value = task.result()
    except Exception:
        return None
    return value if isinstance(value, httpx.Response) else None


async def _metar_sources(client, icao: str, grace: float = 0.35):
    """Fetch AWC and NOAA in parallel, waiting only briefly for the slower one.

    NOAA normally answers first and is the fresher feed; AWC adds decoded fields
    and covers stations the NOAA file does not have. A short grace period keeps
    the newest-of-two comparison without paying the full latency of both.
    """
    awc_task = asyncio.create_task(
        client.get(METAR_URL, params={"ids": icao, "format": "json", "hours": 6})
    )
    noaa_task = asyncio.create_task(
        client.get(
            NOAA_METAR_URL.format(icao=icao),
            headers={**HEADERS, "Accept": "text/plain, */*"},
        )
    )
    names = {awc_task: "awc", noaa_task: "noaa"}
    responses = {}
    pending = set(names)
    try:
        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            for task in done:
                responses[names[task]] = _task_response(task)
            if any(
                response is not None and _ok(response)
                for response in responses.values()
            ):
                if pending:
                    done, pending = await asyncio.wait(pending, timeout=grace)
                    for task in done:
                        responses[names[task]] = _task_response(task)
                break
    finally:
        for task in pending:
            task.cancel()
    return responses.get("awc"), responses.get("noaa")


async def _redemet_get(client, base: str, path: str, icao: str, key: str, timeout: float):
    if not key:
        return None
    url = f"{str(base).rstrip('/')}{path.format(icao=icao)}"
    try:
        response = await client.get(
            url, headers={**HEADERS, "X-Api-Key": key}, timeout=timeout
        )
    except Exception:
        return None
    return response if _ok(response) else None


async def _redemet_metar(client, base: str, icao: str, key: str, timeout: float):
    response = await _redemet_get(
        client, base, "/mensagens/metar/{icao}", icao, key, timeout
    )
    if response is None:
        return None
    try:
        payload = response.json()
    except Exception:
        return None
    return _redemet_metar_dict(_redemet_latest(payload))


async def _redemet_taf(client, base: str, icao: str, key: str, timeout: float):
    response = await _redemet_get(
        client, base, "/mensagens/taf/{icao}", icao, key, timeout
    )
    if response is None:
        return None
    try:
        payload = response.json()
    except Exception:
        return None
    return _redemet_taf_dict(_redemet_latest(payload))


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
        "source": "aviationweather",
    }


def _taf_dict(item) -> Optional[dict]:
    if not item:
        return None
    return {
        "raw": item.get("rawTAF"),
        "issue_time": item.get("issueTime"),
        "name": item.get("name"),
        "forecasts": item.get("fcsts") or [],
        "source": "aviationweather",
    }


def _redemet_datetime(value):
    if not value:
        return None
    text = str(value).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def _redemet_iso(value):
    stamp = _redemet_datetime(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else (str(value) if value else None)


def _redemet_items(payload):
    if not isinstance(payload, dict) or payload.get("status") is False:
        return []
    data = payload.get("data")
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        return [item for item in data["data"] if isinstance(item, dict)]
    return []


def _redemet_latest(items):
    best = None
    best_at = -1.0
    for item in _redemet_items(items):
        stamp = _redemet_datetime(item.get("validade_inicial"))
        if stamp is None:
            stamp = _redemet_datetime(item.get("recebimento"))
        when = stamp.timestamp() if stamp else 0.0
        if best is None or when > best_at:
            best, best_at = item, when
    return best


def _redemet_metar_dict(item) -> Optional[dict]:
    raw = str((item or {}).get("mens") or "").strip()
    if not raw:
        return None
    reference = _redemet_datetime(item.get("validade_inicial")) or _redemet_datetime(item.get("recebimento"))
    metar = parse_metar_raw(raw, reference=reference) or {}
    metar["source"] = "redemet"
    metar["obs_time"] = _redemet_iso(item.get("validade_inicial")) or metar.get("obs_time")
    metar["name"] = item.get("id_localidade") or metar.get("name")
    return metar


def _redemet_taf_dict(item) -> Optional[dict]:
    raw = str((item or {}).get("mens") or "").strip()
    if not raw:
        return None
    return {
        "raw": raw,
        "issue_time": _redemet_iso(item.get("recebimento")) or _redemet_iso(item.get("validade_inicial")),
        "name": item.get("id_localidade"),
        "forecasts": [],
        "source": "redemet",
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
        # METAR is hourly and SPECI can arrive at any time, so the observation
        # cache is deliberately short. TAF is a forecast and changes less often.
        self.metar_cache_seconds = float(
            config.get("metar_cache_seconds", min(self.cache_seconds, 120))
        )
        self.taf_cache_seconds = float(
            config.get("taf_cache_seconds", max(self.cache_seconds, 600))
        )
        self.timeout = float(config.get("timeout_s", 12))
        redemet = config.get("redemet") or {}
        self.redemet_enabled = bool(redemet.get("enabled", True))
        self.redemet_base = str(redemet.get("base") or REDEMET_BASE)
        self.redemet_timeout = float(redemet.get("timeout_s", self.timeout))
        self.redemet_key = _redemet_api_key(config)
        self._metar_cache: dict = {}
        self._taf_cache: dict = {}
        self._client: Optional[httpx.AsyncClient] = None

    def _http(self) -> httpx.AsyncClient:
        # Reaproveita conexões TLS entre buscas. Sem isso, cada consulta paga
        # handshake com AWC/NOAA e o primeiro preenchimento do card demora.
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers=HEADERS,
                limits=httpx.Limits(
                    max_connections=20,
                    max_keepalive_connections=10,
                    keepalive_expiry=60,
                ),
            )
        return self._client

    async def aclose(self):
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @staticmethod
    def _cached_entry(cache: dict, icao: str, ttl: float):
        entry = cache.get(icao)
        if entry and (time.time() - entry[0]) < ttl:
            return entry[1]
        return None

    @staticmethod
    def _store(cache: dict, icao: str, result: dict) -> dict:
        cache[icao] = (time.time(), result)
        return result

    def _use_redemet(self, icao: str) -> bool:
        return bool(
            self.redemet_enabled and self.redemet_key and _is_brazil_icao(icao)
        )

    async def fetch_metar(self, icao: str, force: bool = False) -> dict:
        icao = (icao or "").strip().upper()
        result = {
            "icao": icao, "available": False, "metar": None, "error": None,
            "source": "AWC/NOAA",
        }
        if not self.enabled:
            result["error"] = "disabled"
            return result
        if len(icao) < 3:
            result["error"] = "invalid-icao"
            return result
        cached = None if force else self._cached_entry(
            self._metar_cache, icao, self.metar_cache_seconds
        )
        if cached is not None:
            return cached
        previous = self._metar_cache.get(icao)
        if self._use_redemet(icao):
            metar = await _redemet_metar(
                self._http(), self.redemet_base, icao,
                self.redemet_key, self.redemet_timeout,
            )
            if metar and _metar_is_fresh(metar):
                result["metar"] = metar
                result["available"] = True
                result["source"] = "REDMET"
                return self._store(self._metar_cache, icao, result)
        try:
            metar_resp, noaa_resp = await _metar_sources(self._http(), icao)
        except Exception as exc:
            result["error"] = str(exc)
            if previous and _metar_is_fresh(previous[1].get("metar")):
                return previous[1]
            return result

        # aviationweather.gov is decoded but can lag for international stations;
        # NOAA publishes the same raw observation sooner. Keep whichever is newer.
        awc_metar = _latest_metar(_json(metar_resp)) if _ok(metar_resp) else None
        noaa_metar = _noaa_metar(noaa_resp.text, icao) if _ok(noaa_resp) else None
        metar = _newest_metar(awc_metar, noaa_metar)
        if metar and not metar.get("name") and awc_metar:
            metar["name"] = awc_metar.get("name")
        # NOAA keeps the last observation forever. A station that stopped
        # reporting years ago (PAML) must not return that file as today's METAR.
        if metar and not _metar_is_fresh(metar):
            result["error"] = "stale-observation"
            result["stale_metar"] = metar
            if previous and _metar_is_fresh(previous[1].get("metar")):
                return previous[1]
            return self._store(self._metar_cache, icao, result)
        result["metar"] = metar
        result["available"] = bool(metar)
        if not metar:
            result["error"] = "no-observation"
            if previous and _metar_is_fresh(previous[1].get("metar")):
                return previous[1]
        return self._store(self._metar_cache, icao, result)

    async def fetch_nearest_metar(
        self, lat, lon, radius_nm: float = 100.0, exclude=()
    ) -> Optional[dict]:
        """Closest fresh METAR around a point, used when the field has none.

        The nearest-station fallback mirrors what reference sites show for
        airports like PAML: the field itself does not report, so display the
        closest reporting station and label the distance instead of a fossil
        observation from the station file.
        """
        try:
            lat = float(lat)
            lon = float(lon)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(lat) or not math.isfinite(lon):
            return None
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return None
        radius_nm = max(10.0, min(float(radius_nm or 100.0), 300.0))
        cache_key = f"@{lat:.2f},{lon:.2f},{radius_nm:.0f}"
        cached = self._cached_entry(
            self._metar_cache, cache_key, min(self.metar_cache_seconds, 120)
        )
        if cached is not None:
            return cached
        dlat = radius_nm / 60.0
        dlon = radius_nm / (60.0 * max(0.15, math.cos(math.radians(lat))))
        bbox = (
            f"{lat - dlat:.4f},{lon - dlon:.4f},"
            f"{lat + dlat:.4f},{lon + dlon:.4f}"
        )
        hours = max(3, int(math.ceil(MAX_METAR_AGE_SECONDS / 3600.0)))
        try:
            response = await self._http().get(
                METAR_URL,
                params={"bbox": bbox, "format": "json", "hours": hours},
            )
        except Exception:
            return None
        payload = _json(response) if _ok(response) else None
        items = payload if isinstance(payload, list) else []
        excluded = {str(code).strip().upper() for code in (exclude or ()) if code}
        best = None
        best_distance = None
        best_code = None
        best_name = None
        for item in items:
            metar = _metar_dict(item)
            if not metar or not _metar_is_fresh(metar):
                continue
            code = str(item.get("icaoId") or "").strip().upper()
            if not code or code in excluded:
                continue
            try:
                item_lat = float(item.get("lat"))
                item_lon = float(item.get("lon"))
            except (TypeError, ValueError):
                continue
            distance = _distance_nm(lat, lon, item_lat, item_lon)
            if best is None or distance < best_distance:
                best = metar
                best_distance = distance
                best_code = code
                best_name = item.get("name")
        if best is None:
            return None
        best["station_icao"] = best_code
        best["station_name"] = best_name
        best["station_distance_km"] = round(float(best_distance) * 1.852, 1)
        self._metar_cache[cache_key] = (time.time(), best)
        return best

    async def fetch_taf(self, icao: str, force: bool = False) -> dict:
        icao = (icao or "").strip().upper()
        result = {
            "icao": icao, "available": False, "taf": None, "error": None,
            "source": "AWC/NOAA",
        }
        if not self.enabled:
            result["error"] = "disabled"
            return result
        if len(icao) < 3:
            result["error"] = "invalid-icao"
            return result
        cached = None if force else self._cached_entry(
            self._taf_cache, icao, self.taf_cache_seconds
        )
        if cached is not None:
            return cached
        previous = self._taf_cache.get(icao)
        if self._use_redemet(icao):
            taf = await _redemet_taf(
                self._http(), self.redemet_base, icao,
                self.redemet_key, self.redemet_timeout,
            )
            if taf:
                result["taf"] = taf
                result["available"] = True
                result["source"] = "REDMET"
                return self._store(self._taf_cache, icao, result)
        try:
            taf_resp = await self._http().get(
                TAF_URL, params={"ids": icao, "format": "json"}
            )
        except httpx.HTTPError as exc:
            result["error"] = str(exc)
            if previous:
                return previous[1]
            return result

        taf = _taf_dict(_first(_json(taf_resp))) if _ok(taf_resp) else None
        result["taf"] = taf
        result["available"] = bool(taf)
        if not taf:
            result["error"] = "no-forecast"
            if previous:
                return previous[1]
        return self._store(self._taf_cache, icao, result)

    async def fetch(self, icao: str, force: bool = False, include_taf: bool = True) -> dict:
        icao = (icao or "").strip().upper()
        jobs = [self.fetch_metar(icao, force=force)]
        if include_taf:
            jobs.append(self.fetch_taf(icao, force=force))
        fetched = await asyncio.gather(*jobs)
        metar_data = fetched[0]
        taf_data = fetched[1] if include_taf else {"taf": None, "error": None}
        result = {
            "icao": metar_data.get("icao") or icao,
            "available": bool(metar_data.get("metar") or taf_data.get("taf")),
            "metar": metar_data.get("metar"),
            "taf": taf_data.get("taf"),
            "source": metar_data.get("source") or taf_data.get("source") or "AWC/NOAA",
            "error": None,
        }
        if metar_data.get("stale_metar"):
            result["stale_metar"] = metar_data.get("stale_metar")
        if not result["available"]:
            result["error"] = (
                metar_data.get("error") or taf_data.get("error") or "no-observation"
            )
        return result


def _ok(response) -> bool:
    return getattr(response, "status_code", None) == 200


def _json(response):
    try:
        return response.json()
    except Exception:
        return None
