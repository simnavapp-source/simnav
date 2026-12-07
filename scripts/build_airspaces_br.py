"""Gera o snapshot local dos espaços aéreos brasileiros do DECEA GeoAISWEB.

Fonte oficial:
    https://geoaisweb.decea.mil.br/geoserver/ows
    layer WFS: ICA:airspace

O arquivo gerado é uma simplificação para desenho no mapa. Ele não substitui o
AIP-Brasil, as cartas ENRC/ARC ou os NOTAM. A base pública do GeoAISWEB não
publica a classe ICAO A-G (`codeclass` vem nulo em todas as feições); por isso o
campo não é inventado aqui.

Uso:
    python scripts/build_airspaces_br.py
    python scripts/build_airspaces_br.py --input caminho/airspace.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

WFS_URL = "https://geoaisweb.decea.mil.br/geoserver/ows"
TYPE_NAME = "ICA:airspace"
OUT_PATH = Path(__file__).resolve().parents[1] / "simnav" / "static" / "data" / "airspaces-br.json"

TYPE_LABELS = {
    "FIR": "Região de Informação de Voo",
    "UIR": "Região de Informação de Voo Superior",
    "UTA": "Área de Controle Superior",
    "CTA": "Área de Controle",
    "CTA_P": "Área de Controle (parte)",
    "TMA": "Área de Controle Terminal",
    "CTR": "Zona de Controle",
    "ATZ": "Zona de Tráfego de Aeródromo",
    "P": "Área Proibida",
    "R": "Área Restrita",
    "D": "Área Perigosa",
    "ADIZ": "Zona de Identificação de Defesa Aérea",
    "SECTOR": "Setor ATC",
    "AMA": "Área Mínima de Área",
    "OTHER": "Outros",
    "PART": "Parte de espaço aéreo",
}

MIL_LABELS = {
    "CIVIL": "Civil",
    "MIL": "Militar",
    "JOINT": "Civil/militar",
}

LEVEL_LABELS = {
    "LOWER": "Inferior",
    "UPPER": "Superior",
    "BOTH": "Todo o espaço",
}


def _text(value) -> str:
    if value is None:
        return ""
    return str(value).replace("\u0000", "").strip()


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _limit_text(value, unit, reference, upper=False) -> str:
    number = _number(value)
    unit = _text(unit).upper()
    reference = _text(reference).upper()

    if number is None:
        if reference == "SFC":
            return "SFC"
        return "—"
    if unit == "UNL" or (upper and number >= 999 and unit in ("FL", "")):
        return "UNL"
    if unit == "FL":
        return "FL%03d" % int(round(number))
    if reference == "SFC" and number <= 0:
        return "SFC"

    feet = int(round(number))
    label = "{:,}".format(feet).replace(",", ".")
    if reference == "MSL":
        return "%s ft MSL" % label
    if reference in ("SFC", "AGL"):
        return "%s ft AGL" % label
    # Em limites baixos o GeoAISWEB marca STD mesmo quando a carta publica o
    # valor em pés; o sufixo "STD" só confundiria. O valor numérico é mantido.
    return "%s ft" % label


def _lower_text(props: dict) -> str:
    return _limit_text(
        props.get("lowerlimi1"),
        props.get("lowerlimit"),
        props.get("codedistv1"),
    )


def _upper_text(props: dict) -> str:
    reference = props.get("codedistv2") or props.get("codedistv3")
    return _limit_text(
        props.get("upperlimit"),
        props.get("uplimituni") or props.get("uomdistve1"),
        reference,
        upper=True,
    )


def _fetch_geojson() -> bytes:
    params = {
        "service": "WFS",
        "version": "1.1.0",
        "request": "GetFeature",
        "typeName": TYPE_NAME,
        "outputFormat": "application/json",
    }
    url = WFS_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "SimNav/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read()


def _perpendicular_distance(point, start, end) -> float:
    px, py = point
    ax, ay = start
    bx, by = end
    dx = bx - ax
    dy = by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    return abs(dy * px - dx * py + bx * ay - by * ax) / math.hypot(dx, dy)


def _simplify_line(points, tolerance: float):
    """Douglas-Peucker iterativo; devolve os pontos que formam a linha."""
    if len(points) <= 2:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        if last <= first + 1:
            continue
        a, b = points[first], points[last]
        best_index = -1
        best_distance = tolerance
        for index in range(first + 1, last):
            distance = _perpendicular_distance(points[index], a, b)
            if distance > best_distance:
                best_distance = distance
                best_index = index
        if best_index >= 0:
            keep[best_index] = True
            stack.append((first, best_index))
            stack.append((best_index, last))
    return [point for point, selected in zip(points, keep) if selected]


def _clean_ring(ring, tolerance: float):
    points = []
    for raw in ring or []:
        if not isinstance(raw, (list, tuple)) or len(raw) < 2:
            continue
        lon, lat = _number(raw[0]), _number(raw[1])
        if lon is None or lat is None:
            continue
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        point = (round(lon, 4), round(lat, 4))
        if not points or point != points[-1]:
            points.append(point)
    if len(points) < 3:
        return []
    closed = points[0] == points[-1]
    line = points[:-1] if closed else points
    if len(line) < 3:
        return []
    line = _simplify_line(line, tolerance)
    if len(line) < 3:
        return []
    line.append(line[0])
    # Remove duplicatas que o arredondamento possa ter criado.
    cleaned = [line[0]]
    for point in line[1:]:
        if point != cleaned[-1]:
            cleaned.append(point)
    if len(cleaned) < 4 or cleaned[0] != cleaned[-1]:
        return []
    return [[lon, lat] for lon, lat in cleaned]


def _simplify_polygon(coordinates, tolerance: float):
    rings = []
    for index, ring in enumerate(coordinates or []):
        cleaned = _clean_ring(ring, tolerance)
        if index == 0:
            if not cleaned:
                return None
            rings.append(cleaned)
        elif cleaned:
            rings.append(cleaned)
    return rings or None


def _bbox_of(rings):
    xs = [point[0] for ring in rings for point in ring]
    ys = [point[1] for ring in rings for point in ring]
    if not xs or not ys:
        return None
    return [round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)]


def _normalize_feature(feature: dict, tolerance: float):
    geometry = feature.get("geometry") or {}
    if geometry.get("type") != "Polygon":
        return None
    rings = _simplify_polygon(geometry.get("coordinates"), tolerance)
    if not rings:
        return None
    bbox = _bbox_of(rings)
    if not bbox:
        return None

    props = feature.get("properties") or {}
    type_code = _text(props.get("typ")).upper()
    if type_code == "CTA_P":
        type_code = "CTA"
    if type_code not in TYPE_LABELS:
        type_code = "OTHER"

    lower = _lower_text(props)
    upper = _upper_text(props)
    if lower == "—" and upper == "—":
        return None

    properties = {
        "p": type_code,
        "id": _text(props.get("ident")),
        "n": _text(props.get("nam")),
        "lo": lower,
        "hi": upper,
        "fir": _text(props.get("relatedfir")),
        "mil": MIL_LABELS.get(_text(props.get("codemil")).upper(), _text(props.get("codemil"))),
        "lv": LEVEL_LABELS.get(_text(props.get("levl")).upper(), _text(props.get("levl"))),
        "e": _text(props.get("effectived")) or _text(props.get("emenda")),
        "b": bbox,
    }
    remark = _text(props.get("txtrmk"))
    if remark:
        properties["rmk"] = remark[:280]
        m = re.search(r"\b(\d{2,3}\.\d{1,3})\s*(?:MHZ|MHz|mhz)?\b", remark)
        if m:
            properties["fq"] = m.group(1)

    return {
        "type": "Feature",
        "properties": properties,
        "geometry": {"type": "Polygon", "coordinates": rings},
    }


def build(raw: bytes, tolerance: float, output: Path) -> dict:
    payload = json.loads(raw)
    features = payload.get("features") or []
    result = []
    counts = {}
    for feature in features:
        normalized = _normalize_feature(feature, tolerance)
        if not normalized:
            continue
        result.append(normalized)
        code = normalized["properties"]["p"]
        counts[code] = counts.get(code, 0) + 1

    result.sort(key=lambda item: (item["properties"]["p"], item["properties"]["id"]))
    document = {
        "type": "FeatureCollection",
        "name": "espacos-aereos-brasil",
        "source": "DECEA GeoAISWEB",
        "source_url": WFS_URL,
        "layer": TYPE_NAME,
        "generated": date.today().isoformat(),
        "tolerance_deg": tolerance,
        "counts": dict(sorted(counts.items())),
        "disclaimer": (
            "Geometria simplificada para visualização. Não substitui o AIP-Brasil, "
            "as cartas ENRC/ARC ou os NOTAM. A classe ICAO A-G não é publicada "
            "nesta camada do GeoAISWEB."
        ),
        "features": result,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(document, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="JSON bruto do WFS já salvo localmente")
    parser.add_argument("--output", type=Path, default=OUT_PATH)
    parser.add_argument("--tolerance", type=float, default=0.0012,
                        help="Tolerância Douglas-Peucker em graus (padrão: 0.0012)")
    args = parser.parse_args()

    raw = args.input.read_bytes() if args.input else _fetch_geojson()
    document = build(raw, args.tolerance, args.output)
    size_mb = args.output.stat().st_size / (1024 * 1024)
    print("gerado:", args.output)
    print("feições:", len(document["features"]))
    print("tipos:", document["counts"])
    print("tamanho: %.2f MB" % size_mb)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
