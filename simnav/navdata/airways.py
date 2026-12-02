"""Expansão de aerovias para rotas digitadas manualmente.

O SimBrief já fornece o navlog com todos os fixos intermediários. A rota manual,
por outro lado, traz apenas os fixos que aparecem antes e depois do indicativo
da aerovia (ex.: ``ESBOD UZ31 UTLOT``). Esta função caminha pelos segmentos do
AIRAC carregado para reconstruir a cadeia de fixos entre as duas pontas.
"""

from collections import defaultdict, deque


def expand_airway(segments, airway, start, end):
    """Fixos intermediários de ``start`` até ``end`` numa aerovia.

    Retorna uma lista de ``{"ident", "lat", "lon"}`` (sem as pontas) quando
    existe um caminho; ``[]`` quando as pontas são ligadas diretamente; e
    ``None`` quando a aerovia não liga os dois fixos. Respeita a restrição de
    sentido do XP1100 (``F`` = somente fix1 -> fix2).
    """
    if not airway or not start or not end:
        return None
    airway = str(airway).upper()
    start = str(start).upper()
    end = str(end).upper()
    if start == end:
        return []

    edges = defaultdict(list)
    coords = {}
    for seg in segments:
        if str(getattr(seg, "airway", "")).upper() != airway:
            continue
        a = str(getattr(seg, "fix1", "")).upper()
        b = str(getattr(seg, "fix2", "")).upper()
        if not a or not b:
            continue
        coords.setdefault(a, (seg.lat1, seg.lon1))
        coords.setdefault(b, (seg.lat2, seg.lon2))
        d = str(getattr(seg, "direction", "N") or "N").upper()
        # N/two-way = both; F/one-way = fix1->fix2; B = fix2->fix1
        if d in ("N", "TWO-WAY"):
            edges[a].append(b); edges[b].append(a)
        elif d in ("F", "ONE-WAY"):
            edges[a].append(b)
        elif d == "B":
            edges[b].append(a)
        else:
            edges[a].append(b); edges[b].append(a)

    if start not in coords or end not in coords:
        return None

    previous = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if current == end:
            break
        for nxt in edges.get(current, ()):
            if nxt not in previous:
                previous[nxt] = current
                queue.append(nxt)

    if end not in previous:
        return None

    path = []
    node = previous[end]
    while node is not None and node != start:
        lat, lon = coords[node]
        path.append({"ident": node, "lat": lat, "lon": lon})
        node = previous[node]
    path.reverse()
    return path
