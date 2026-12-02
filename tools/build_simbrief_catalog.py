#!/usr/bin/env python3
"""Gera o catálogo público reduzido do SimBrief usado pelo cadastro de perfis.

A base completa em ``https://www.simbrief.com/api/inputs.airframes.json`` traz
airframes de terceiros. Aqui só entram os dados públicos do *tipo* e da airframe
padrão (``airframe_id: false``). Matrícula, FIN, SELCAL, hex e dados de usuário
são deliberadamente descartados.
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://www.simbrief.com/api/inputs.airframes.json"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "simnav" / "static" / "simbrief_airframes_public.json"
LB_TO_KG = 0.45359237
# Campos da airframe padrão que podem entrar no cadastro. Nada de reg/fin/selcal.
SAFE_OPTION_KEYS = (
    "equip", "transponder", "pbn", "cat", "per", "wgtunits",
    "oew", "mzfw", "mtow", "mlw", "maxfuel", "maxcargo", "paxwgt", "bagwgt",
    "ceiling", "maxpax",
)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "SimNav-public-catalog/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def num(value):
    if value in (None, False, True, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace(",", ""))
    return float(match.group(0)) if match else None


def speed_parts(raw: str):
    text = str(raw or "").strip()
    if not text:
        return None, None, text
    match = re.match(r"^Mach\s+([0-9.]+)$", text, re.I)
    if match:
        return "Mach", float(match.group(1)), text
    match = re.match(r"^([0-9.]+)\s*(KIAS|KTAS|KTS|MPH|KM/H|KMH)$", text, re.I)
    if match:
        return match.group(2).upper().replace("KMH", "KM/H"), float(match.group(1)), text
    return "OUTRO", None, text


def kg_value(value, unit: str):
    n = num(value)
    if n is None:
        return None
    return round(n * (LB_TO_KG if unit == "LBS" else 1), 3)


def reduce_catalog(raw: dict, fetched_at: str) -> dict:
    out = {}
    for code, item in sorted(raw.items()):
        key = re.sub(r"[^A-Z0-9]", "", str(code).upper())[:4]
        if not key:
            continue
        frames = item.get("airframes") or []
        default = next(
            (f for f in frames if f and f.get("airframe_id") is False),
            frames[0] if frames else {},
        ) or {}
        opt = {k: default.get("airframe_options", {}).get(k) for k in SAFE_OPTION_KEYS}
        unit = str(opt.get("wgtunits") or "").upper()
        kind, speed, speed_raw = speed_parts(item.get("aircraft_speed"))
        flow_kgs = num(item.get("aircraft_fuelflow_kgs"))
        if flow_kgs is None:
            flow_lbs = num(item.get("aircraft_fuelflow_lbs"))
            flow_kgs = flow_lbs * LB_TO_KG if flow_lbs is not None else None
        out[key] = {
            "icao": key,
            "name": str(item.get("aircraft_name") or opt.get("name") or "").strip(),
            "engines": str(item.get("aircraft_engines") or opt.get("engines") or "").strip(),
            "speedKind": kind,
            "speedValue": speed,
            "speedRaw": speed_raw,
            "ceilingFt": num(item.get("aircraft_ceiling")),
            "takeoffFt": num(item.get("aircraft_takeoff")),
            "landingFt": num(item.get("aircraft_landing")),
            "passengers": num(item.get("aircraft_passengers")),
            "mtowKg": num(item.get("aircraft_mtow_kgs")),
            "fuelFlowKgH": round(flow_kgs, 3) if flow_kgs is not None else None,
            "diversionNm": num(item.get("aircraft_diversion_distance")),
            "updated": str(item.get("stats_updated") or "").strip(),
            "equip": str(opt.get("equip") or "").strip(),
            "transponder": str(opt.get("transponder") or "").strip(),
            "pbn": str(opt.get("pbn") or "").strip(),
            "cat": str(opt.get("cat") or "").strip(),
            "per": str(opt.get("per") or "").strip(),
            "oewKg": kg_value(opt.get("oew"), unit),
            "mzfwKg": kg_value(opt.get("mzfw"), unit),
            "mtowOptKg": kg_value(opt.get("mtow"), unit),
            "mlwKg": kg_value(opt.get("mlw"), unit),
            "maxFuelKg": kg_value(opt.get("maxfuel"), unit),
            "maxCargoKg": kg_value(opt.get("maxcargo"), unit),
            "paxWgtKg": kg_value(opt.get("paxwgt"), unit),
            "bagWgtKg": kg_value(opt.get("bagwgt"), unit),
            "profiles": {
                "climb": list(item.get("aircraft_profiles_climb") or []),
                "cruise": list(item.get("aircraft_profiles_cruise") or []),
                "descent": list(item.get("aircraft_profiles_descent") or []),
                "defaultCruise": str(item.get("aircraft_default_cruise") or "").strip(),
            },
        }
    return {
        "source": URL,
        "fetched_at": fetched_at,
        "count": len(out),
        "byCode": out,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, help="JSON bruto baixado anteriormente")
    ap.add_argument("--output", type=Path, default=OUT)
    args = ap.parse_args()
    raw_bytes = args.input.read_bytes() if args.input else fetch(URL)
    raw = json.loads(raw_bytes)
    fetched_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    catalog = reduce_catalog(raw, fetched_at)
    args.output.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"tipos: {catalog['count']} · bytes: {args.output.stat().st_size}")


if __name__ == "__main__":
    main()
