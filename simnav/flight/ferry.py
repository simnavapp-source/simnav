"""Planejamento de traslado (ferry flight): sequência de escalas dentro da autonomia.

O gerador não cria um OFP. Ele apenas responde "por quais aeroportos parar" para
levar uma aeronave de A até B respeitando autonomia, margem, pista e países.

Toda a lógica é pura (sem rede, sem banco) para facilitar testes.
"""

import heapq
import math
from itertools import count
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

from .geo import haversine_nm

PAVED_SURFACES = {
    "ASPH", "CONC", "ASP", "PAVED", "ASPH/CONC", "CONC/ASPH",
    "ASPH-CONC", "CONC-ASPH", "ASPH CONC", "CONC ASPH",
    "BITUMEN", "BITUMINOUS", "MACADAM", "TAR", "CEMENT",
}
INTERNATIONAL_TYPES = {"LARGE_AIRPORT", "MEDIUM_AIRPORT"}
EXCLUDED_TYPES = {"CLOSED", "HELIPORT", "SEAPLANE_BASE"}

# Categorias usadas no cadastro da aeronave (mesmos IDs do editor de perfil).
SURFACE_KEYWORDS = {
    "paved": tuple(PAVED_SURFACES),
    "grass": ("GRASS", "TURF", "SOD"),
    "dirt": ("DIRT", "UNPAVED", "EARTH"),
    "gravel": ("GRAVEL", "CRUSHED"),
    "snow": ("SNOW", "ICE", "ICED", "FROZEN"),
    "sand": ("SAND",),
}

# A OurAirports e o apt.dat da X-Plane não trazem "jet/avgas" por aeroporto.
# O filtro usa estrutura observável como proxy e avisa o comandante no resultado.
FUEL_STRUCTURE_WARNING = (
    "Abastecimento: a base local não informa jet/avgas por aeroporto. As escalas foram "
    "selecionadas por estrutura ({fuel}); confirme o combustível disponível no briefing."
)


def _number(value: Any) -> Optional[float]:
    try:
        if value is None or value == "":
            return None
        result = float(value)
        return result if result == result and abs(result) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _ident(value: Any) -> str:
    return str(value or "").strip().upper()


def surface_allowed(surface: str, surfaces: Optional[Iterable[str]] = None,
                    paved_only: bool = False) -> bool:
    """Aceita a superfície quando ela atende às categorias do perfil da aeronave."""
    wanted = {_ident(s) for s in (surfaces or []) if _ident(s)}
    upper = str(surface or "").strip().upper()
    if wanted:
        for category in wanted:
            for keyword in SURFACE_KEYWORDS.get(category.lower(), ()):
                if keyword in upper:
                    return True
        return False
    return (not paved_only) or upper in PAVED_SURFACES


def runway_info(runways: Sequence[dict], paved_only: bool = False, min_length_ft: float = 0.0,
                surfaces: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """Resume as pistas utilizáveis de um aeroporto."""
    usable: List[dict] = []
    for rw in runways or []:
        length = _number(rw.get("length_ft"))
        if length is None or length <= 0:
            continue
        surface = str(rw.get("surface") or "").strip().upper()
        paved = surface in PAVED_SURFACES
        lighted = str(rw.get("lighted") or "").strip() in ("1", "true", "TRUE", "yes", "YES")
        if not surface_allowed(surface, surfaces=surfaces, paved_only=paved_only):
            continue
        if length + 0.5 < min_length_ft:
            continue
        usable.append({"length_ft": length, "surface": surface, "paved": paved, "lighted": lighted})
    if not usable:
        return {"ok": False, "max_length_ft": None, "surface": "", "paved": False, "lighted": False}
    best = max(usable, key=lambda r: r["length_ft"])
    return {
        "ok": True,
        "max_length_ft": best["length_ft"],
        "surface": best["surface"],
        "paved": any(r["paved"] for r in usable),
        "lighted": any(r["lighted"] for r in usable),
    }


def is_international(airport: dict) -> bool:
    """Proxy de 'aeroporto internacional' com os campos disponíveis na OurAirports."""
    return (
        _ident(airport.get("type")) in INTERNATIONAL_TYPES
        and str(airport.get("scheduled_service") or "").strip().lower() == "yes"
    )


NM_PER_RAD = 3440.065494


def prepare_geo(point: dict) -> dict:
    """Pré-computa trigonometria para a busca (evita milhões de conversões)."""
    lat, lon = _number(point.get("lat")), _number(point.get("lon"))
    if lat is not None and lon is not None:
        lat_rad = math.radians(lat)
        point["_lat_rad"] = lat_rad
        point["_lon_rad"] = math.radians(lon)
        point["_cos_lat"] = math.cos(lat_rad)
    return point


def fast_nm(a: dict, b: dict) -> float:
    """Haversine com valores pré-computados; ignora pontos sem coordenadas."""
    if "_lat_rad" not in a or "_lat_rad" not in b:
        pos_a, pos_b = _position(a), _position(b)
        if pos_a is None or pos_b is None:
            return float("inf")
        return haversine_nm(pos_a[0], pos_a[1], pos_b[0], pos_b[1])
    dlat = b["_lat_rad"] - a["_lat_rad"]
    dlon = b["_lon_rad"] - a["_lon_rad"]
    # Menor arco (a rota pode cruzar o antimeridiano).
    dlon = (dlon + math.pi) % (2.0 * math.pi) - math.pi
    h = (math.sin(dlat / 2.0) ** 2 +
         a["_cos_lat"] * b["_cos_lat"] * math.sin(dlon / 2.0) ** 2)
    return NM_PER_RAD * 2.0 * math.asin(min(1.0, math.sqrt(h)))


def normalize_fuel_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    return "avgas" if text in ("avgas", "avgás", "avgas ", "gasolina") else "jet"


def is_structured(airport: dict, runway: dict, fuel_type: str = "jet") -> bool:
    """Proxy de 'aeroporto estruturado' com os campos disponíveis na base local.

    Jet exige porte/operacão programada (proxy de jet A) ou pista iluminada em
    aeroporto médio/grande. Avgás aceita também aeroportos pequenos, desde que
    tenham pista utilizável iluminada. Pistas de fazenda (small + sem balizamento)
    ficam de fora nos dois casos.
    """
    fuel = normalize_fuel_type(fuel_type)
    airport_type = _ident(airport.get("type"))
    international = is_international(airport)
    lighted = bool(runway.get("lighted"))
    if fuel == "avgas":
        return lighted and (international or airport_type in INTERNATIONAL_TYPES or
                            airport_type == "SMALL_AIRPORT")
    return international or (lighted and airport_type in INTERNATIONAL_TYPES)


def _position(airport: Optional[dict]) -> Optional[tuple]:
    if not airport:
        return None
    lat, lon = _number(airport.get("lat")), _number(airport.get("lon"))
    if lat is None or lon is None:
        return None
    return lat, lon


def build_candidates(
    airports_db: Any,
    paved_only: bool = True,
    min_runway_ft: float = 0.0,
    international_only: bool = True,
    avoid_countries: Iterable[str] = (),
    always_include: Iterable[str] = (),
    surfaces: Optional[Iterable[str]] = None,
    fuel_type: str = "jet",
    structured_only: bool = True,
) -> List[dict]:
    """Monta a lista de aeroportos elegíveis para escala."""
    avoided: Set[str] = {_ident(c) for c in avoid_countries if _ident(c)}
    forced: Set[str] = {_ident(c) for c in always_include if _ident(c)}
    result: List[dict] = []
    for airport in getattr(airports_db, "airports", []) or []:
        ident = _ident(airport.get("ident"))
        if not ident:
            continue
        if _ident(airport.get("type")) in EXCLUDED_TYPES:
            continue
        if _position(airport) is None:
            continue
        country = _ident(airport.get("iso_country"))
        if country in avoided and ident not in forced:
            continue
        international = is_international(airport)
        if international_only and not international and ident not in forced:
            continue
        info = runway_info(
            (getattr(airports_db, "runways", {}) or {}).get(ident, []),
            paved_only=paved_only,
            min_length_ft=min_runway_ft if ident not in forced else 0.0,
            surfaces=surfaces,
        )
        if not info["ok"] and ident not in forced:
            continue
        structured = is_structured(airport, info, fuel_type)
        if structured_only and not structured and ident not in forced:
            continue
        result.append({
            "ident": ident,
            "icao": _ident(airport.get("icao")) or ident,
            "iata": _ident(airport.get("iata")),
            "name": str(airport.get("name") or "").strip(),
            "city": str(airport.get("city") or "").strip(),
            "country": country,
            "type": _ident(airport.get("type")),
            "international": international,
            "lat": _number(airport.get("lat")),
            "lon": _number(airport.get("lon")),
            "runway_ft": info["max_length_ft"],
            "surface": info["surface"],
            "paved": info["paved"],
            "lighted": info["lighted"],
            "structured": structured,
            "fuel_type": normalize_fuel_type(fuel_type),
            "runway_ok": info["ok"],
        })
    return result


def nearest_alternate(candidates: Sequence[dict], target_ident: str,
                      excluded: Iterable[str], max_nm: float = 600.0) -> Optional[dict]:
    """Escolhe o aeroporto elegível mais próximo do destino de uma perna."""
    target = next((c for c in candidates if c.get("ident") == _ident(target_ident)), None)
    target_pos = _position(target)
    if target_pos is None:
        return None
    forbidden = {_ident(x) for x in excluded if _ident(x)}
    options: List[dict] = []
    for candidate in candidates:
        ident = candidate.get("ident")
        pos = _position(candidate)
        if ident in forbidden or pos is None:
            continue
        distance = haversine_nm(target_pos[0], target_pos[1], pos[0], pos[1])
        if distance > max_nm:
            continue
        options.append({
            "ident": ident,
            "name": candidate.get("name", ""),
            "city": candidate.get("city", ""),
            "country": candidate.get("country", ""),
            "lat": candidate.get("lat"),
            "lon": candidate.get("lon"),
            "distance_nm": round(distance, 1),
            "runway_ft": candidate.get("runway_ft"),
            "surface": candidate.get("surface", ""),
            "international": bool(candidate.get("international")),
        })
    if not options:
        return None
    return min(options, key=lambda item: item["distance_nm"])


GRID_CELL_DEG = 10.0


def _grid_key(lat: float, lon: float, cell: float = GRID_CELL_DEG) -> tuple:
    return int(math.floor(lat / cell)), int(math.floor(lon / cell))


def build_candidate_grid(candidates: Sequence[dict], cell: float = GRID_CELL_DEG) -> Dict[tuple, List[int]]:
    """Índice espacial simples: evita varrer milhares de aeroportos por visita."""
    grid: Dict[tuple, List[int]] = {}
    for index, candidate in enumerate(candidates):
        lat, lon = _position(candidate)
        if lat is None or lon is None:
            continue
        grid.setdefault(_grid_key(lat, lon, cell), []).append(index)
    return grid


def nearby_candidates(candidates: Sequence[dict], grid: Dict[tuple, List[int]],
                      lat: float, lon: float, radius_nm: float,
                      cell: float = GRID_CELL_DEG) -> Iterable[dict]:
    """Candidatos das células que podem conter pontos dentro do raio."""
    lat_span = radius_nm / 60.0 + 1.5
    cos_lat = max(0.15, abs(math.cos(math.radians(lat))))
    lon_span = min(180.0, lat_span / cos_lat)
    for g_lat in range(_grid_key(lat - lat_span, lon, cell)[0], _grid_key(lat + lat_span, lon, cell)[0] + 1):
        for g_lon in range(_grid_key(lat, lon - lon_span, cell)[1], _grid_key(lat, lon + lon_span, cell)[1] + 1):
            for index in grid.get((g_lat, g_lon), ()):
                yield candidates[index]


def _plan_ferry_attempt(
    airports_db: Any,
    dep: str,
    arr: str,
    autonomy_nm: float,
    margin_pct: float = 10.0,
    paved_only: bool = True,
    min_runway_ft: float = 0.0,
    international_only: bool = True,
    avoid_countries: Iterable[str] = (),
    tas_kt: Optional[float] = None,
    max_legs: int = 40,
    surfaces: Optional[Iterable[str]] = None,
    fuel_type: str = "jet",
    structured_only: bool = True,
) -> dict:
    """Calcula a malha de escalas. Não gera plano de voo nem rotas de fixos."""
    dep, arr = _ident(dep), _ident(arr)
    autonomy = _number(autonomy_nm)
    if not dep or not arr:
        return {"ok": False, "error": "Informe origem e destino."}
    if dep == arr:
        return {"ok": False, "error": "Origem e destino são iguais."}
    if autonomy is None or autonomy <= 0:
        return {"ok": False, "error": "Informe uma autonomia válida em NM."}
    margin = _number(margin_pct)
    if margin is None or margin < 0 or margin >= 100:
        margin = 10.0
    usable = autonomy * (1.0 - margin / 100.0)
    if usable <= 0:
        return {"ok": False, "error": "A margem de segurança anulou a autonomia."}

    origin = airports_db.get(dep) if hasattr(airports_db, "get") else None
    target = airports_db.get(arr) if hasattr(airports_db, "get") else None
    if _position(origin) is None or _position(target) is None:
        return {"ok": False, "error": "Aeroporto de origem ou destino não encontrado na base."}

    candidates = build_candidates(
        airports_db,
        paved_only=paved_only,
        min_runway_ft=min_runway_ft,
        international_only=international_only,
        avoid_countries=avoid_countries,
        always_include=(dep, arr),
        surfaces=surfaces,
        fuel_type=fuel_type,
        structured_only=structured_only,
    )
    by_ident = {c["ident"]: c for c in candidates}
    by_ident.setdefault(dep, {
        "ident": dep, "name": str(origin.get("name") or ""), "city": str(origin.get("city") or ""),
        "country": _ident(origin.get("iso_country")), "type": _ident(origin.get("type")),
        "international": is_international(origin), "lat": _position(origin)[0], "lon": _position(origin)[1],
        "runway_ft": None, "surface": "", "paved": False, "runway_ok": True,
    })
    by_ident.setdefault(arr, {
        "ident": arr, "name": str(target.get("name") or ""), "city": str(target.get("city") or ""),
        "country": _ident(target.get("iso_country")), "type": _ident(target.get("type")),
        "international": is_international(target), "lat": _position(target)[0], "lon": _position(target)[1],
        "runway_ft": None, "surface": "", "paved": False, "runway_ok": True,
    })

    for candidate in candidates:
        prepare_geo(candidate)
    for item in by_ident.values():
        prepare_geo(item)
    candidate_grid = build_candidate_grid(candidates)

    def coords(ident: str) -> tuple:
        info = by_ident.get(ident) or {}
        return info.get("lat"), info.get("lon")

    speed = _number(tas_kt)
    fuel = normalize_fuel_type(fuel_type)
    warnings: List[str] = [
        FUEL_STRUCTURE_WARNING.format(
            fuel="jet A1" if fuel == "jet" else "avgás + pista balizada"
        )
    ]
    dead_end: Dict[str, Any] = {}
    # Dijkstra com custo = distância restante depois de cada perna. A primeira
    # passagem só aceita escalas que aproximam do destino; se não fechar (foi o
    # caso de LFBO→SBGR, travada em GVNP), a segunda admite recuos curtos.
    MAX_EXPANSIONS = 20000
    limit_hit = False

    def make_leg(current: str, nxt: dict, previous: Set[str], distance: float) -> dict:
        from_lat, from_lon = coords(current)
        to_lat, to_lon = coords(nxt["ident"])
        return {
            "from": current,
            "to": nxt["ident"],
            "from_lat": from_lat, "from_lon": from_lon,
            "to_lat": to_lat, "to_lon": to_lon,
            "from_name": by_ident[current].get("name", ""),
            "to_name": nxt.get("name", ""),
            "to_city": nxt.get("city", ""),
            "country": nxt.get("country", ""),
            "international": bool(nxt.get("international")),
            "distance_nm": round(distance, 1),
            "ete_min": round(distance / speed * 60.0, 1) if speed and speed > 0 else None,
            "runway_ft": nxt.get("runway_ft"),
            "surface": nxt.get("surface", ""),
            "paved": bool(nxt.get("paved")),
        }

    def run_search(require_progress: bool) -> tuple:
        # Um mesmo aeroporto só precisa da melhor chegada. Manter um estado por
        # (aeroporto, nº de pernas) explodiu para milhares de estados no
        # Atlântico e deixava a resposta em ~20 s; com a melhor chegada por
        # aeroporto a malha fecha em cerca de 1 s.
        best: Dict[str, float] = {dep: 0.0}
        parent: Dict[str, tuple] = {}
        queue: List[tuple] = []
        sequence = count()
        heapq.heappush(queue, (0.0, next(sequence), dep, 0))

        def rebuild(ident: str) -> List[dict]:
            found: List[dict] = []
            while ident != dep:
                ident, step, _ = parent[ident]
                found.append(step)
            found.reverse()
            return found

        def already_visited(ident: str, target: str) -> bool:
            while True:
                if ident == target:
                    return True
                if ident == dep:
                    return False
                ident, _, _ = parent[ident]

        found_legs: Optional[List[dict]] = None
        expanded = 0
        hit_limit = False
        while queue:
            spent, _, current, leg_count = heapq.heappop(queue)
            if spent > best.get(current, float("inf")) + 1e-9:
                continue
            expanded += 1
            if expanded > MAX_EXPANSIONS:
                hit_limit = True
                break
            remaining = fast_nm(by_ident[current], by_ident[arr])
            if remaining < dead_end.get("remaining_nm", float("inf")):
                dead_end.clear()
                dead_end.update({"ident": current, "remaining_nm": round(remaining, 1)})
            if current == arr:
                found_legs = rebuild(current)
                break
            if leg_count >= max_legs:
                continue
            cur_pos = _position(by_ident[current])
            for candidate in nearby_candidates(candidates, candidate_grid,
                                               cur_pos[0], cur_pos[1], usable):
                nxt = candidate["ident"]
                if already_visited(current, nxt):
                    continue
                leg_nm = fast_nm(by_ident[current], candidate)
                if leg_nm > usable + 0.01:
                    continue
                after = fast_nm(candidate, by_ident[arr])
                if require_progress and remaining - after <= 1.0:
                    continue
                next_legs = leg_count + 1
                # Custo de escala: distância ainda restante depois da perna.
                # Menor custo = maior progresso; sem a primeira passagem, um
                # recuo curto também é aceito quando a malha não fecha sem ele.
                total = spent + after
                if total + 1e-9 >= best.get(nxt, float("inf")):
                    continue
                best[nxt] = total
                parent[nxt] = (current, make_leg(current, candidate, set(), leg_nm), next_legs)
                heapq.heappush(queue, (total, next(sequence), nxt, next_legs))
        return found_legs, hit_limit

    legs, limit_hit = run_search(True)
    used_setback = False
    if legs is None:
        legs, limit_hit = run_search(False)
        used_setback = legs is not None
    if legs is not None:
        if used_setback:
            warnings.insert(0, (
                "Malha fechada com um recuo temporário em relação ao destino; "
                "confira a sequência de escalas e o combustível no briefing."
            ))
        # Alternativa só nos aeroportos da malha final — calcular dentro da busca
        # custava uma varredura completa por ramificação explorada.
        excluded: Set[str] = set()
        for leg in legs:
            excluded.update((leg["from"], leg["to"]))
            leg["alternate"] = nearest_alternate(candidates, leg["to"], excluded)
    if legs is None:
        from_pos = _position(by_ident[dep])
        to_pos = _position(by_ident[arr])
        total_nm = haversine_nm(from_pos[0], from_pos[1], to_pos[0], to_pos[1])
        detail = ""
        if dead_end.get("remaining_nm") is not None:
            detail = (f" A busca chegou mais perto em {dead_end['ident']}, ainda a "
                      f"{dead_end['remaining_nm']:.0f} NM do destino.")
        if limit_hit:
            detail += " Limite de expansões da malha atingido antes de esgotar os candidatos."
        return {
            "ok": False,
            "reason": "no_route",
            "error": (
                f"Não encontrei uma sequência de escalas de {dep} para {arr} com os filtros atuais: "
                f"{total_nm:.0f} NM de rota, {usable:.0f} NM utilizáveis por perna, "
                f"{len(candidates)} aeroportos elegíveis.{detail} "
                "Aumente a autonomia, reduza a margem ou desmarque “somente aeroportos internacionais” "
                "e flexibilize os filtros de pista/país."
            ),
            "legs": [],
            "remaining_nm": round(total_nm, 1),
            "usable_nm": round(usable, 1),
        }

    if international_only:
        warnings.append("Escalas filtradas por aeroporto internacional (proxy: large/medium + voo programado). A imigração deve ser confirmada pelo comandante.")
    if surfaces:
        labels = {"paved": "pavimentada", "grass": "grama", "dirt": "terra",
                  "gravel": "cascalho", "snow": "neve/gelo", "sand": "areia"}
        nomes = ", ".join(labels.get(str(s), str(s)) for s in surfaces)
        warnings.append("Escalas filtradas pelas superfícies do perfil: " + nomes +
                        ". Confirme a superfície e o comprimento reais antes de operar.")
    elif paved_only:
        warnings.append("Escalas filtradas por pista pavimentada. Confirme a superfície e o comprimento reais antes de operar.")

    return {
        "ok": True,
        "dep": dep,
        "arr": arr,
        "autonomy_nm": autonomy,
        "margin_pct": margin,
        "international_only": international_only,
        "usable_nm": round(usable, 1),
        "candidate_count": len(candidates),
        "surfaces": list(surfaces or []),
        "total_distance_nm": round(sum(leg["distance_nm"] for leg in legs), 1),
        "total_ete_min": round(sum(leg["ete_min"] or 0 for leg in legs), 1) if speed and speed > 0 else None,
        "legs": legs,
        "warnings": warnings,
    }


def plan_ferry(
    airports_db: Any,
    dep: str,
    arr: str,
    autonomy_nm: float,
    margin_pct: float = 10.0,
    paved_only: bool = True,
    min_runway_ft: float = 0.0,
    international_only: bool = True,
    avoid_countries: Iterable[str] = (),
    tas_kt: Optional[float] = None,
    max_legs: int = 40,
    surfaces: Optional[Iterable[str]] = None,
    fuel_type: str = "jet",
    structured_only: bool = True,
) -> dict:
    """Monta a malha com os filtros do perfil; se não fechar, flexibiliza o mínimo e avisa."""
    base = {
        "airports_db": airports_db,
        "dep": dep,
        "arr": arr,
        "autonomy_nm": autonomy_nm,
        "margin_pct": margin_pct,
        "paved_only": paved_only,
        "min_runway_ft": min_runway_ft,
        "international_only": international_only,
        "avoid_countries": list(avoid_countries or ()),
        "tas_kt": tas_kt,
        "max_legs": max_legs,
        "surfaces": list(surfaces or []),
        "fuel_type": fuel_type,
        "structured_only": structured_only,
    }
    result = _plan_ferry_attempt(**base)
    if result.get("ok") or result.get("reason") != "no_route":
        return result

    original_margin = _number(margin_pct)
    if original_margin is None:
        original_margin = 10.0
    attempts: List[tuple] = []
    if international_only:
        attempts.append(("international", {"international_only": False}))
    if original_margin > 5:
        attempts.append(("margin", {"margin_pct": 5.0}))
    if international_only and original_margin > 5:
        attempts.append(("both", {"international_only": False, "margin_pct": 5.0}))

    for label, changes in attempts:
        trial = _plan_ferry_attempt(**{**base, **changes})
        if not trial.get("ok"):
            continue
        warnings = list(trial.get("warnings") or [])
        if label in ("international", "both"):
            warnings.insert(0, "Malha fechada sem o filtro de aeroporto internacional: confirme imigração e adesão em cada escala.")
        if label in ("margin", "both"):
            warnings.insert(0, (
                f"Malha fechada com margem reduzida de {original_margin:.0f}% para "
                f"{trial['margin_pct']:.0f}%. Confirme o combustível final com o comandante."
            ))
        trial["warnings"] = warnings
        trial["adjusted"] = {
            "margin_pct": trial["margin_pct"],
            "international_only": trial["international_only"],
        }
        return trial
    return result
