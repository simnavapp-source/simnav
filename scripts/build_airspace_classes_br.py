"""Gera a tabela de classes de espaço aéreo (A-G) a partir da AIP-Brasil.

A geometria dos espaços aéreos vem do GeoAISWEB (`ICA:airspace`), mas o campo
`codeclass` não é publicado nessa camada. As classes oficiais ficam na AIP:

* ENR 2.1: FIR, UIR, UTA, CTA e TMA;
* AD 2.17: CTR dos aeródromos.

Este script baixa as páginas da eAIP, extrai as faixas de classe e grava
`simnav/static/data/airspace-classes-br.json`, casando cada entrada com o `id`
e o tipo (`p`) das feições do snapshot local. Nada é inventado: quando a AIP
não publica a classe para uma área, ela simplesmente fica fora da tabela.

Uso:
    python scripts/build_airspace_classes_br.py
    python scripts/build_airspace_classes_br.py --aip-base "https://.../eAIP/"
"""

from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

DEFAULT_AIP_BASE = (
    "https://aisweb.decea.mil.br/eaip/A%2021-2026_2026_10_29/eAIP/"
)
DEFAULT_AIRAC = "2026-10-29"
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "simnav" / "static" / "data" / "airspaces-br.json"
OUT_PATH = ROOT / "simnav" / "static" / "data" / "airspace-classes-br.json"
CACHE_DIR = ROOT / "cache" / "aip-classes"


def _fetch(base: str, name: str, cache_dir: Path, encoding: str) -> str:
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = re.sub(r"[^A-Za-z0-9._-]+", "_", urllib.parse.unquote(name))
    path = cache_dir / f"{key}.html"
    if path.exists():
        return path.read_text(encoding="utf-8", errors="replace")
    url = base + name
    raw = urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "SimNav/1.0"}),
        timeout=90,
    ).read()
    text = raw.decode(encoding, "replace")
    path.write_text(text, encoding="utf-8")
    return text


def _clean(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value)
    text = html.unescape(text)
    text = text.replace("\u00c2\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _norm(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^A-Za-z0-9]+", " ", text).strip().upper()


def _alt_ft(value: str) -> int | None:
    raw = str(value or "").strip().upper()
    if not raw or raw in ("NIL", "NA", "UNL", "UNLIMITED"):
        return None
    if raw in ("GND", "SFC", "GROUND", "SURFACE"):
        return 0
    match = re.search(r"FL\s*(\d{1,3})", raw)
    if match:
        return int(match.group(1)) * 100
    match = re.search(r"(\d[\d.,]*)\s*(?:FT|FEET)?", raw)
    if not match:
        return None
    try:
        return int(round(float(match.group(1).replace(".", "").replace(",", ""))))
    except ValueError:
        return None


def _parse_class_text(value: str) -> list[dict]:
    text = _clean(value)
    text = re.sub(r"(?i)^CLASSE/CLASS:\s*", "", text).strip()
    if not text:
        return []
    parts = re.split(r"(?<![A-Za-z])([A-G])\s*:\s*", text)
    if len(parts) <= 1:
        match = re.search(r"\b([A-G])\b", text)
        return [{"c": match.group(1).upper(), "lo": None, "hi": None}] if match else []

    classes = []
    for index in range(1, len(parts), 2):
        code = parts[index].upper()
        body = _norm(parts[index + 1] if index + 1 < len(parts) else "")
        lo = hi = None
        values = [
            _alt_ft(token)
            for token in re.findall(r"FL\s*\d{1,3}|\d[\d.,]*\s*(?:FT|FEET)?", body)
        ]
        values = [value for value in values if value is not None]
        if "ACIMA DO" in body or "ABOVE" in body:
            lo = values[-1] if values else None
        elif "ABAIXO DO" in body or "BELOW" in body:
            hi = values[-1] if values else None
        elif "BTN" in body or "BETWEEN" in body:
            if len(values) >= 2:
                lo, hi = min(values[0], values[1]), max(values[0], values[1])
        classes.append({"c": code, "lo": lo, "hi": hi})
    # "Acima de FL065" seguido de "Acima de FL145" descreve duas faixas
    # empilhadas; sem fechar a primeira, as duas ficariam abertas para o
    # infinito. O mesmo vale para faixas "abaixo de".
    open_low = sorted(
        [band for band in classes if band["lo"] is not None and band["hi"] is None],
        key=lambda band: band["lo"],
    )
    for lower, upper in zip(open_low, open_low[1:]):
        lower["hi"] = upper["lo"]
    open_high = sorted(
        [band for band in classes if band["lo"] is None and band["hi"] is not None],
        key=lambda band: band["hi"],
    )
    for lower, upper in zip(open_high, open_high[1:]):
        upper["lo"] = lower["hi"]
    return classes


def _enr_entries(base: str, cache_dir: Path) -> dict[tuple[str, str], dict]:
    raw = _fetch(base, "ENR%202.1-pt-BR.html", cache_dir, "utf-8")
    strongs = []
    for match in re.finditer(r"<strong[^>]*>(.*?)</strong>", raw, re.S):
        text = _clean(match.group(1))
        if re.search(r"\b(FIR|UIR|UTA|CTA|TMA|CTR|ATZ)$", text, re.I):
            strongs.append((match.start(), match.end(), text))

    entries: dict[tuple[str, str], dict] = {}
    for block in re.finditer(r"CLASSE/CLASS:\s*(.*?)(?:</span>\s*</span>)", raw, re.S):
        candidates = [item for item in strongs if item[1] < block.start()]
        if not candidates:
            continue
        label = candidates[-1][2]
        type_code = label.split()[-1].upper()
        name = re.sub(r"\s+(FIR|UIR|UTA|CTA|TMA|CTR|ATZ)$", "", label, flags=re.I).strip()
        entries[(type_code, _norm(name))] = {
            "name": name,
            "type": type_code,
            "classes": _parse_class_text(block.group(1)),
            "source": "AIP ENR 2.1",
        }
    return entries


def _top_cells(row: str) -> list[str]:
    cells, depth, start = [], 0, None
    for match in re.finditer(r"</?td\b[^>]*>", row, re.I):
        if match.group(0).startswith("</"):
            if depth > 0:
                depth -= 1
            if depth == 0 and start is not None:
                cells.append(_clean(row[start : match.start()]))
                start = None
        else:
            if depth == 0:
                start = match.end()
            depth += 1
    return cells


def _ad_ctr_entries(base: str, cache_dir: Path, ident: str) -> list[dict]:
    try:
        raw = _fetch(base, f"AD%202%20{ident}-pt-BR.html", cache_dir, "utf-8")
    except Exception:
        return []
    start = raw.find('id="AD2_17_TABLE"')
    if start < 0:
        return []
    end = raw.find("AD2.18", start)
    segment = raw[start : end if end > 0 else start + 60000]
    rows = list(re.finditer(r'<tr[^>]*id="AD2_17_ROW1_[^"]*"[^>]*>', segment, re.I))
    entries = []
    for index, row in enumerate(rows):
        row_end = rows[index + 1].start() if index + 1 < len(rows) else len(segment)
        cells = _top_cells(segment[row.start() : row_end])
        if len(cells) < 3 or "CTR" not in cells[0].upper():
            continue
        name = re.split(r"\s+\d{6}[NS]", cells[0], maxsplit=1)[0]
        name = re.sub(r"\s+CTR\b.*$", "", name, flags=re.I).strip()
        classes = _parse_class_text(cells[2])
        if classes:
            entries.append({"name": name, "classes": classes, "source": "AIP AD 2.17"})
    return entries


def _fill_limits(entry: dict, properties: dict) -> None:
    for band in entry["classes"]:
        if band["lo"] is None and band["hi"] is None:
            band["lo"] = _alt_ft(properties.get("lo"))
            band["hi"] = _alt_ft(properties.get("hi"))


def build(aip_base: str, airac: str, out_path: Path, cache_dir: Path) -> dict:
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    features = snapshot.get("features") or []
    by_id = {feature["properties"]["id"]: feature["properties"] for feature in features}
    enr = _enr_entries(aip_base, cache_dir)
    result: dict[str, dict] = {}

    for feature in features:
        properties = feature.get("properties") or {}
        type_code = properties.get("p")
        if type_code not in ("FIR", "UIR", "UTA", "CTA", "TMA"):
            continue
        key = _norm(properties.get("n"))
        entry = enr.get((type_code, key))
        if not entry and type_code in ("TMA", "CTA", "UTA"):
            candidates = [
                value
                for (entry_type, entry_key), value in enr.items()
                if entry_type == type_code
                and (
                    entry_key == key
                    or entry_key.startswith(key + " ")
                    or key.startswith(entry_key + " ")
                )
            ]
            if candidates:
                candidates.sort(key=lambda value: _norm(value["name"]))
                entry = candidates[0]
        if entry:
            result[f"{type_code}|{properties['id']}"] = {
                "p": type_code,
                "id": properties["id"],
                "n": properties.get("n"),
                **entry,
            }

    ctrs: dict[str, list[dict]] = {}
    for feature in features:
        properties = feature.get("properties") or {}
        if properties.get("p") != "CTR":
            continue
        ident = re.sub(r"_\d+$", "", properties["id"])
        ctrs.setdefault(ident, []).append(properties)

    for ident, properties_list in sorted(ctrs.items()):
        rows = _ad_ctr_entries(aip_base, cache_dir, ident)
        if not rows:
            continue
        for properties in properties_list:
            hit = None
            for row in rows:
                row_name = _norm(row["name"])
                feature_name = _norm(properties.get("n"))
                if (
                    row_name == feature_name
                    or row_name.startswith(feature_name + " ")
                    or feature_name.startswith(row_name + " ")
                ):
                    hit = row
                    break
            if hit is None and len(rows) == 1:
                hit = rows[0]
            if hit:
                result[f"CTR|{properties['id']}"] = {
                    "p": "CTR",
                    "id": properties["id"],
                    "n": properties.get("n"),
                    **hit,
                }

    for key, entry in result.items():
        properties = by_id.get(entry["id"]) or {}
        _fill_limits(entry, properties)

    payload = {
        "source": "AIP-Brasil ENR 2.1 e AD 2.17 (DECEA/AISWEB)",
        "airac": airac,
        "generated": date.today().isoformat(),
        "note": (
            "Classes A-G publicadas na AIP. O GeoAISWEB nao publica codeclass; "
            "esta tabela e separada da geometria e nao substitui a AIP/NOTAM."
        ),
        "airspaces": result,
    }
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=1),
        encoding="utf-8",
        newline="\n",
    )
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aip-base", default=DEFAULT_AIP_BASE)
    parser.add_argument("--airac", default=DEFAULT_AIRAC)
    parser.add_argument("--out", type=Path, default=OUT_PATH)
    parser.add_argument("--cache-dir", type=Path, default=CACHE_DIR)
    args = parser.parse_args()
    payload = build(args.aip_base, args.airac, args.out, args.cache_dir)
    print(f"gravado {args.out} ({len(payload['airspaces'])} espaços com classe)")


if __name__ == "__main__":
    main()
