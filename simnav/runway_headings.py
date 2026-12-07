"""Proa magnética das cabeceiras de pista.

A base OurAirports informa a proa verdadeira (``le_heading_degT`` /
``he_heading_degT``) e as coordenadas das cabeceiras. A proa magnética é
derivada com o WMM-2025; quando as coordenadas existem, elas mandam, porque a
proa publicada costuma vir arredondada. Se não houver proa nem coordenadas, o
campo fica ausente — nunca inventamos um valor.
"""

from __future__ import annotations

import math
from typing import Any, Iterable

from .magnetic import MODEL, declination


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Rumo inicial (verdadeiro) do ponto 1 para o ponto 2."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    y = math.sin(dlon) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlon)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def _endpoint(runway: dict, end: str) -> tuple[float, float] | None:
    lat = _number(runway.get(f"{end}_latitude_deg"))
    lon = _number(runway.get(f"{end}_longitude_deg"))
    if lat is None or lon is None:
        return None
    return lat, lon


def _runway_center(runway: dict) -> tuple[float, float] | None:
    le = _endpoint(runway, "le")
    he = _endpoint(runway, "he")
    if le and he:
        return (le[0] + he[0]) / 2.0, (le[1] + he[1]) / 2.0
    return le or he


def _true_heading(runway: dict, end: str) -> tuple[float | None, str | None]:
    other = "he" if end == "le" else "le"
    here = _endpoint(runway, end)
    there = _endpoint(runway, other)
    published = _number(runway.get(f"{end}_heading_degT"))

    # A proa publicada é a referência (o OurAirports a arredonda para grau
    # inteiro). As coordenadas entram só quando ela falta; assim a proa
    # magnética não muda por causa de uma coordenada de cabeceira deslocada.
    if published is not None and published != 0:
        return published, "publicada"

    if here and there:
        return _bearing(here[0], here[1], there[0], there[1]), "coordenadas"
    return None, None


def enrich_runways(
    runways: Iterable[dict] | None,
    lat: float | None = None,
    lon: float | None = None,
    elevation_ft: float | None = None,
    year: float | None = None,
) -> list[dict]:
    """Acrescenta ``le_heading_degM``/``he_heading_degM`` às pistas.

    Não altera os dicionários recebidos; devolve cópias prontas para o JSON da
    API. O aeródromo (``lat``/``lon``/``elevation_ft``) é o fallback quando a
    pista não tem coordenadas próprias.
    """
    result: list[dict] = []
    for runway in runways or []:
        item = dict(runway)
        center = _runway_center(item)
        if center is None and lat is not None and lon is not None:
            center = (float(lat), float(lon))
        if center is None:
            result.append(item)
            continue

        alt_ft = _number(item.get("elevation_ft"))
        if alt_ft is None:
            alt_ft = _number(elevation_ft)
        alt_m = (alt_ft or 0.0) * 0.3048
        variation = declination(center[0], center[1], alt_m, year)
        item["magnetic_variation_deg"] = round(variation, 2)
        item["magnetic_model"] = MODEL

        for end in ("le", "he"):
            true_deg, source = _true_heading(item, end)
            if true_deg is None:
                continue
            item[f"{end}_heading_degM"] = round((true_deg - variation) % 360.0, 2)
            item[f"{end}_heading_source"] = source
            # Completa a proa verdadeira só quando o OurAirports não a trouxe.
            if _number(item.get(f"{end}_heading_degT")) in (None, 0) and source == "coordenadas":
                item[f"{end}_heading_degT"] = round(true_deg, 2)

        result.append(item)
    return result
