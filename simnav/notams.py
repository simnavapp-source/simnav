"""Briefing de NOTAMs.

Fontes suportadas:
- AISWEB (DECEA): API oficial, XML, cobre as localidades brasileiras.
- FAA NOTAM API: GeoJSON, cobre o restante do mundo.

O módulo só coleta, normaliza e filtra. A classificação é determinística (texto
e categoria) para que o briefing funcione sem IA e sem inventar informação.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from . import paths

AISWEB_SOURCE = "AISWEB"
FAA_SOURCE = "FAA"
DEFAULT_WINDOW_HOURS = 6
DEFAULT_CACHE_MINUTES = 20
DEFAULT_TIMEOUT_S = 20

CRITICAL_PATTERNS = [
    r"\bRWY\b[^.]{0,40}\b(CLSD|CLOSED|FECHAD[OA]?|INTERDITAD[OA]?)\b",
    r"\bPISTA\b[^.]{0,40}\b(FECHAD[OA]?|INTERDITAD[OA]?|CLSD|CLOSED)\b",
    r"\b(AD|AERODROMO|AERÓDROMO|AIRPORT)\b[^.]{0,30}\b(CLSD|CLOSED|FECHAD[OA]?|INTERDITAD[OA]?)\b",
    r"\b(GPS|GNSS)\b[^.]{0,40}\b(JAM|JAMMING|INTERF|INTERFERENCE|UNSERVICEABLE)\b",
    r"\b(PROIBID|PROHIBITED|TFR|NO-FLY|RESTRICTED AREA)\b",
]
WARNING_PATTERNS = [
    r"\b(U/S|UNSERVICEABLE|INOP|INOPERANTE|INDISPON[IÍ]VEL)\b",
    r"\b(FECHAD[OA]?|CLSD|CLOSED|INTERDITAD[OA]?)\b",
    r"\b(MAINT|MANUTEN|OBRA|WORK IN PROGRESS)\b",
    r"\b(OBST|OBSTACLE|GUINDASTE|CRANE|TORRE|ANTENA)\b",
    r"\b(RESTR|RESTRICT|LIMITA|PJE|PARACHUTE|PARAQUEDISMO|AEROBACIA)\b",
    r"\b(TAXIWAY|TWY)\b[^.]{0,40}\b(CLSD|CLOSED|FECHAD[OA]?)\b",
]

TAG_PATTERNS = {
    "runway": [r"\bRWY\b", r"\bPISTA\b", r"\bRUNWAY\b"],
    "navaid": [r"\b(VOR|VORDME|VORTAC|NDB|DME|TACAN|ILS|LOC|GP|GLIDE)\b"],
    "airspace": [r"\b(FIR|UIR|TMA|CTA|ATZ|AIRSPACE|ESPAÇO AÉREO|ESPACO AEREO)\b"],
    "obstacle": [r"\b(OBST|OBSTACLE|GUINDASTE|CRANE|TORRE|ANTENA)\b"],
    "gps": [r"\b(GPS|GNSS|RAIM)\b"],
    "airport": [r"\b(AD|AERODROMO|AERÓDROMO|AIRPORT|AEROPORTO)\b"],
}


class NotamError(RuntimeError):
    """Falha de configuração, rede ou formato em uma fonte de NOTAM."""


# ---------------------------------------------------------------- configuração

def _section(config: Optional[dict]) -> dict:
    return ((config or {}).get("notams") or {})


def _source_config(config: Optional[dict], name: str) -> dict:
    return (_section(config).get(name) or {})


def _aisweb_credentials(config: Optional[dict]) -> Tuple[str, str]:
    cfg = _source_config(config, "aisweb")
    return (
        str(cfg.get("api_key") or os.environ.get("SIMNAV_AISWEB_API_KEY") or "").strip(),
        str(cfg.get("api_pass") or os.environ.get("SIMNAV_AISWEB_API_PASS") or "").strip(),
    )


def _faa_credentials(config: Optional[dict]) -> Tuple[str, str]:
    cfg = _source_config(config, "faa")
    return (
        str(cfg.get("client_id") or os.environ.get("SIMNAV_FAA_CLIENT_ID") or "").strip(),
        str(cfg.get("client_secret") or os.environ.get("SIMNAV_FAA_CLIENT_SECRET") or "").strip(),
    )


def providers_status(config: Optional[dict]) -> dict:
    """Estado das fontes, sem expor as chaves."""
    ais_key, ais_pass = _aisweb_credentials(config)
    faa_id, faa_secret = _faa_credentials(config)
    return {
        "provider": str(_section(config).get("provider") or "auto").lower(),
        "aisweb": {"configured": bool(ais_key and ais_pass)},
        "faa": {"configured": bool(faa_id and faa_secret)},
    }


# ----------------------------------------------------------------------- cache

def cache_path() -> Path:
    return paths.data_path("cache", "notams.json")


def _load_cache() -> dict:
    path = cache_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_cache(data: dict) -> None:
    path = cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        cutoff = time.time() - 7 * 24 * 3600
        clean = {k: v for k, v in data.items()
                 if isinstance(v, dict) and float(v.get("ts") or 0) >= cutoff}
        path.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _cached(
    key: str,
    ttl_seconds: int,
    refresh: bool,
    fetch: Callable[[], List[dict]],
) -> Tuple[List[dict], bool]:
    cache = _load_cache()
    now = time.time()
    entry = cache.get(key)
    if not refresh and entry:
        try:
            if now - float(entry.get("ts") or 0) < ttl_seconds:
                items = entry.get("items")
                if isinstance(items, list):
                    return items, True
        except (TypeError, ValueError):
            pass
    items = fetch()
    cache[key] = {"ts": now, "items": items}
    _save_cache(cache)
    return items, False


# ------------------------------------------------------------------ utilidades

def _iso(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_aisweb_dt(value: Any) -> Optional[datetime]:
    text = str(value or "").strip().upper()
    if not text or text == "PERM":
        return None
    digits = re.sub(r"\D", "", text)
    if len(digits) < 10:
        return None
    try:
        return datetime.strptime(digits[:10], "%y%m%d%H%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _parse_iso_dt(value: Any) -> Optional[datetime]:
    text = str(value or "").strip()
    if not text or text.upper() in {"PERM", "PERMANENT"}:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _classify(text: str, category: str = "") -> Tuple[str, List[str]]:
    haystack = f"{category} {text}".upper()
    severity = "info"
    if any(re.search(pattern, haystack, re.IGNORECASE) for pattern in CRITICAL_PATTERNS):
        severity = "critical"
    elif any(re.search(pattern, haystack, re.IGNORECASE) for pattern in WARNING_PATTERNS):
        severity = "warning"
    tags = []
    for tag, patterns in TAG_PATTERNS.items():
        if any(re.search(pattern, haystack, re.IGNORECASE) for pattern in patterns):
            tags.append(tag)
    return severity, tags


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _normalize(
    *,
    source: str,
    cod: str,
    location: str,
    text: str,
    start: Optional[datetime],
    end: Optional[datetime],
    category: str = "",
    lower: str = "",
    upper: str = "",
    schedule: str = "",
    extra: Optional[dict] = None,
) -> dict:
    severity, tags = _classify(text, category)
    item = {
        "id": f"{source.lower()}:{cod}",
        "source": source,
        "cod": cod,
        "location": location.upper(),
        "text": text,
        "severity": severity,
        "tags": tags,
        "start": _iso(start),
        "end": _iso(end),
        "category": category,
        "lower": lower,
        "upper": upper,
        "schedule": schedule,
        "unknown_validity": start is None and end is None,
    }
    if extra:
        item.update(extra)
    return item


# --------------------------------------------------------------------- AISWEB

def _aisweb_items(raw: bytes) -> List[dict]:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise NotamError(f"AISWEB devolveu XML inválido: {exc}") from exc
    nodes = [node for node in root.iter()
             if str(node.tag).lower() == "item" and node.find("cod") is not None]
    if not nodes:
        nodes = [node for node in root.iter()
                 if str(node.tag).lower() == "notam" and node.find("cod") is not None]

    def text_of(node, tag: str) -> str:
        child = node.find(tag)
        return _clean_text(child.text if child is not None else "")

    items = []
    for node in nodes:
        cod = text_of(node, "cod")
        if not cod:
            continue
        location = text_of(node, "loc")
        body = text_of(node, "e")
        items.append(_normalize(
            source=AISWEB_SOURCE,
            cod=cod,
            location=location or text_of(node, "icao"),
            text=body,
            start=_parse_aisweb_dt(text_of(node, "b")),
            end=_parse_aisweb_dt(text_of(node, "c")),
            category=text_of(node, "cat"),
            lower=text_of(node, "f"),
            upper=text_of(node, "g"),
            schedule=text_of(node, "d"),
            extra={
                "type": text_of(node, "tp"),
                "nof": text_of(node, "nof"),
                "series": text_of(node, "s"),
                "airport_name": text_of(node, "aero"),
                "city": text_of(node, "cidade"),
                "state": text_of(node, "uf"),
                "reference": text_of(node, "ref"),
            },
        ))
    return items


def _fetch_aisweb_icao(icao: str, config: Optional[dict]) -> List[dict]:
    api_key, api_pass = _aisweb_credentials(config)
    if not api_key or not api_pass:
        raise NotamError("Credenciais da API AISWEB não configuradas.")
    cfg = _source_config(config, "aisweb")
    params = {
        "apiKey": api_key,
        "apiPass": api_pass,
        "area": "notam",
        "icaocode": icao,
        "all": "1",
        "minutes": str(cfg.get("minutes") or 10080),
        "dist": str(cfg.get("dist") or "I"),
    }
    base = str(cfg.get("base_url") or "https://api.decea.mil.br/aisweb/")
    url = base + ("&" if "?" in base else "?") + urllib.parse.urlencode(params)
    timeout = float(_section(config).get("timeout_s") or DEFAULT_TIMEOUT_S)
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/xml", "User-Agent": "SimNav/notam-briefing"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except Exception as exc:  # noqa: BLE001 - vira mensagem para a UI
        raise NotamError(f"AISWEB indisponível para {icao}: {exc}") from exc
    return _aisweb_items(raw)


def fetch_aisweb(
    icaos: Iterable[str],
    config: Optional[dict],
    *,
    refresh: bool = False,
) -> Tuple[List[dict], dict]:
    api_key, api_pass = _aisweb_credentials(config)
    if not api_key or not api_pass:
        raise NotamError("Credenciais da API AISWEB não configuradas.")
    ttl = int(_section(config).get("cache_minutes") or DEFAULT_CACHE_MINUTES) * 60
    items: List[dict] = []
    cached_hits = 0
    errors = []
    for icao in icaos:
        try:
            got, cached = _cached(
                f"aisweb:{icao}", ttl, refresh,
                lambda icao=icao: _fetch_aisweb_icao(icao, config),
            )
            items.extend(got)
            cached_hits += 1 if cached else 0
        except NotamError as exc:
            errors.append(str(exc))
    if errors and not items:
        raise NotamError("; ".join(errors))
    return items, {"cached_airports": cached_hits, "errors": errors}


# ------------------------------------------------------------------------- FAA

def _faa_items(payload: Any) -> List[dict]:
    if isinstance(payload, list):
        features = payload
    elif isinstance(payload, dict):
        features = payload.get("features") or payload.get("items") or payload.get("notams") or []
    else:
        features = []
    items = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties") if isinstance(feature.get("properties"), dict) else {}
        core = props.get("coreNOTAMData") if isinstance(props.get("coreNOTAMData"), dict) else {}
        notam = core.get("notam") if isinstance(core.get("notam"), dict) else {}
        if not notam:
            notam = props.get("notam") if isinstance(props.get("notam"), dict) else props
        cod = _clean_text(
            notam.get("notamNumber") or notam.get("number")
            or notam.get("id") or props.get("notamNumber") or props.get("id")
        )
        if not cod:
            continue
        location = _clean_text(
            notam.get("location") or notam.get("icaoLocation")
            or notam.get("icao") or props.get("location") or ""
        )
        text = _clean_text(
            notam.get("text") or notam.get("traditionalMessage")
            or notam.get("message") or props.get("text") or ""
        )
        start = _parse_iso_dt(
            notam.get("effectiveStart") or notam.get("startDate")
            or notam.get("start") or props.get("effectiveStart")
        )
        end = _parse_iso_dt(
            notam.get("effectiveEnd") or notam.get("endDate")
            or notam.get("end") or props.get("effectiveEnd")
        )
        items.append(_normalize(
            source=FAA_SOURCE,
            cod=cod,
            location=location,
            text=text,
            start=start,
            end=end,
            category=_clean_text(notam.get("classification") or notam.get("type") or ""),
            lower=_clean_text(notam.get("lowerLimit") or notam.get("lower") or ""),
            upper=_clean_text(notam.get("upperLimit") or notam.get("upper") or ""),
            extra={
                "type": _clean_text(notam.get("type") or ""),
                "airport_name": _clean_text(notam.get("airportName") or ""),
            },
        ))
    return items


def _fetch_faa_icaos(icaos: List[str], config: Optional[dict]) -> List[dict]:
    client_id, client_secret = _faa_credentials(config)
    if not client_id or not client_secret:
        raise NotamError("Credenciais da FAA NOTAM API não configuradas.")
    cfg = _source_config(config, "faa")
    base = str(cfg.get("base_url") or "https://external-api.faa.gov/notamapi/v1").rstrip("/")
    params = urllib.parse.urlencode({
        "icaoLocation": ",".join(icaos),
        "pageSize": "200",
        "pageNum": "1",
    })
    timeout = float(_section(config).get("timeout_s") or DEFAULT_TIMEOUT_S)
    request = urllib.request.Request(
        f"{base}/notams?{params}",
        headers={
            "Accept": "application/json",
            "client_id": client_id,
            "client_secret": client_secret,
            "User-Agent": "SimNav/notam-briefing",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except Exception as exc:  # noqa: BLE001 - vira mensagem para a UI
        raise NotamError(f"FAA NOTAM API indisponível: {exc}") from exc
    try:
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError as exc:
        raise NotamError(f"FAA NOTAM API devolveu JSON inválido: {exc}") from exc
    return _faa_items(payload)


def fetch_faa(
    icaos: Iterable[str],
    config: Optional[dict],
    *,
    refresh: bool = False,
) -> Tuple[List[dict], dict]:
    client_id, client_secret = _faa_credentials(config)
    if not client_id or not client_secret:
        raise NotamError("Credenciais da FAA NOTAM API não configuradas.")
    icaos = list(icaos)
    ttl = int(_section(config).get("cache_minutes") or DEFAULT_CACHE_MINUTES) * 60
    key = "faa:" + ",".join(sorted(icaos))
    items, cached = _cached(
        key, ttl, refresh,
        lambda: _fetch_faa_icaos(icaos, config),
    )
    return items, {"cached": cached}


# ------------------------------------------------------------------ agregação

def _dedupe(items: Iterable[dict]) -> List[dict]:
    seen = set()
    out = []
    for item in items:
        key = (item.get("source"), item.get("cod"), item.get("location"))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _active(item: dict, start: datetime, end: datetime) -> bool:
    item_start = _parse_iso_dt(item.get("start"))
    item_end = _parse_iso_dt(item.get("end"))
    if item_start and item_start > end:
        return False
    if item_end and item_end < start:
        return False
    return True


def _sort_key(item: dict) -> Tuple[int, str, str]:
    rank = {"critical": 0, "warning": 1, "info": 2}.get(item.get("severity"), 3)
    return rank, str(item.get("location") or ""), str(item.get("start") or "")


def briefing(
    icaos: Iterable[str],
    config: Optional[dict],
    *,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    refresh: bool = False,
) -> dict:
    """Monta o briefing de NOTAMs para os aeroportos informados."""
    airports = []
    for code in icaos:
        code = str(code or "").strip().upper()
        if code and code not in airports:
            airports.append(code)
    now = datetime.now(timezone.utc)
    window_start = start or (now - timedelta(minutes=30))
    window_end = end or (now + timedelta(hours=int(_section(config).get("window_hours") or DEFAULT_WINDOW_HOURS)))
    provider = str(_section(config).get("provider") or "auto").lower()
    status = providers_status(config)

    result = {
        "ok": False,
        "provider": provider,
        "configured": status,
        "generated_at": _iso(now),
        "window": {"from": _iso(window_start), "to": _iso(window_end)},
        "airports": airports,
        "sources": [],
        "errors": [],
        "notams": [],
    }
    if not airports:
        result["errors"].append({"source": "", "message": "Informe ao menos um aeroporto."})
        return result
    if provider == "off":
        result["ok"] = True
        result["errors"].append({"source": "", "message": "Briefing de NOTAMs desligado na configuração."})
        return result

    collected: List[dict] = []

    def run(name: str, targets: List[str]) -> bool:
        label = AISWEB_SOURCE if name == "aisweb" else FAA_SOURCE
        fetcher = fetch_aisweb if name == "aisweb" else fetch_faa
        try:
            items, meta = fetcher(targets, config, refresh=refresh)
        except NotamError as exc:
            result["errors"].append({"source": label, "message": str(exc)})
            return False
        except Exception as exc:  # noqa: BLE001 - nunca derruba o briefing
            result["errors"].append({"source": label, "message": f"Falha inesperada: {exc}"})
            return False
        collected.extend(items)
        entry = {"source": label, "ok": True, "count": len(items)}
        entry.update(meta or {})
        result["sources"].append(entry)
        return True

    if provider == "aisweb":
        run("aisweb", airports)
    elif provider == "faa":
        run("faa", airports)
    else:
        brazil = [code for code in airports if code.startswith("SB")]
        other = [code for code in airports if not code.startswith("SB")]
        if brazil:
            order = ["aisweb", "faa"] if status["aisweb"]["configured"] else ["faa", "aisweb"]
            for name in order:
                if not status[name]["configured"]:
                    continue
                if run(name, brazil):
                    break
            else:
                result["errors"].append({
                    "source": "AISWEB/FAA",
                    "message": "Nenhuma fonte configurada para os aeroportos brasileiros.",
                })
        if other:
            order = ["faa", "aisweb"] if status["faa"]["configured"] else ["aisweb", "faa"]
            for name in order:
                if not status[name]["configured"]:
                    continue
                if run(name, other):
                    break
            else:
                result["errors"].append({
                    "source": "FAA/AISWEB",
                    "message": "Nenhuma fonte configurada para os aeroportos internacionais.",
                })

    items = [item for item in _dedupe(collected) if _active(item, window_start, window_end)]
    items.sort(key=_sort_key)
    result["notams"] = items
    result["ok"] = any(source.get("ok") for source in result["sources"])
    return result
