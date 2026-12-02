"""Gerador simples de rota IFR com os fixes do AIRAC carregado.

O objetivo não é substituir um Route Finder completo: o autoroute do SimNav
apenas escolhe uma sequência de fixes próximos da grande circunferência entre
origem e destino e devolve uma rota ``DCT``. Isso atende ao voo instrumental
fora de aerovias, usando somente o ciclo AIRAC já instalado no X-Plane.
"""

from typing import Iterable, Optional

from ..flight.geo import cross_track_and_distance, haversine_nm


def _coord(point):
    if isinstance(point, dict):
        lat = point.get("lat")
        lon = point.get("lon")
    else:
        lat = getattr(point, "lat", None)
        lon = getattr(point, "lon", None)
    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    return lat, lon


def _ident(point, index):
    ident = getattr(point, "ident", None)
    if ident is None and isinstance(point, dict):
        ident = point.get("ident")
    ident = str(ident or "").strip().upper()
    return ident or f"FIX{index + 1}"


def _usable(point):
    kind = str(getattr(point, "type", "") or "").upper()
    if kind and kind not in {"VOR", "VORTAC", "VORDME", "NDB", "DME", "TACAN", "FIX"}:
        return False
    return True


def build_autoroute(
    dep,
    arr,
    points: Iterable,
    *,
    spacing_nm: float = 120.0,
    corridor_nm: float = 55.0,
    max_fixes: int = 8,
    dep_ident: Optional[str] = None,
    arr_ident: Optional[str] = None,
):
    """Devolve ``(route_text, fixos_escolhidos)`` para a rota automática.

    ``points`` pode conter ``Fix``/``Navaid`` do AIRAC ou dicionários com
    ``ident``/``lat``/``lon``.Fixes repetidos e pontos muito próximos das
    pontas são descartados para não poluir a rota.
    """

    dep_coord = _coord(dep)
    arr_coord = _coord(arr)
    if dep_coord is None or arr_coord is None:
        raise ValueError("Origem ou destino sem coordenadas válidas")

    dep_name = str(dep_ident or _ident(dep, 0) or "DEP").upper()
    arr_name = str(arr_ident or _ident(arr, 1) or "ARR").upper()
    total = haversine_nm(*dep_coord, *arr_coord)
    if total <= 1.0:
        raise ValueError("Origem e destino são o mesmo ponto")

    candidates = []
    seen = set()
    for index, point in enumerate(points or []):
        if not _usable(point):
            continue
        coord = _coord(point)
        if coord is None:
            continue
        ident = _ident(point, index)
        if ident in seen or ident in {dep_name, arr_name}:
            continue
        xtk, along = cross_track_and_distance(
            coord[0], coord[1], dep_coord[0], dep_coord[1], arr_coord[0], arr_coord[1]
        )
        if abs(xtk) > corridor_nm:
            continue
        if along < 25.0 or along > total - 25.0:
            continue
        seen.add(ident)
        candidates.append(
            {
                "ident": ident,
                "lat": coord[0],
                "lon": coord[1],
                "xtk": xtk,
                "along": along,
            }
        )

    if not candidates:
        return f"{dep_name} DCT {arr_name}", []

    target_count = max(1, min(max_fixes, int(total / max(spacing_nm, 1.0))))
    chosen = []
    last_along = 0.0
    min_gap = max(35.0, spacing_nm * 0.45)
    for step in range(1, target_count + 1):
        target = total * step / (target_count + 1)
        available = [c for c in candidates if c["along"] >= last_along + min_gap]
        if not available:
            break
        best = min(
            available,
            key=lambda c: (abs(c["along"] - target) * 0.8 + abs(c["xtk"]), c["ident"]),
        )
        chosen.append(best)
        last_along = best["along"]

    chosen.sort(key=lambda c: c["along"])
    tokens = [dep_name]
    for fix in chosen:
        tokens.extend(["DCT", fix["ident"]])
    tokens.extend(["DCT", arr_name])
    return " ".join(tokens), chosen
