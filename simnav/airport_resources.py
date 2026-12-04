"""Recursos complementares do aeroporto na tela Pesquisar.

Três fontes são usadas, sempre com fallback explícito:

* AISWEB/DECEA (oficial do Brasil): NOTAMs e identificação do portal;
* NOTAM Briefer (dados abertos, derivados do feed FAA): NOTAMs internacionais
  e diagrama vetorial de pistas/taxiways/pátios a partir do OpenStreetMap;
* diretório AIS da EUROCONTROL: portal de países sem mapeamento específico.

O diagrama é apenas uma representação de orientação. Não é carta AIP nem
substitui a publicação oficial do Estado.
"""

from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any, Callable


AISWEB_API = "https://api.decea.mil.br/aisweb/v3/"
# Chave pública exibida no portal AISWEB. Usuários podem sobrescrever em
# config.json (charts.aisweb.apiKey/apiPass) ou pelas variáveis de ambiente.
AISWEB_PUBLIC_KEY = "1587263166"
AISWEB_PUBLIC_PASS = "3199249e-755b-1033-a49b-72567f175e3a"
AISWEB_KEY = os.environ.get("AISWEB_API_KEY") or AISWEB_PUBLIC_KEY
AISWEB_PASS = os.environ.get("AISWEB_API_PASS") or AISWEB_PUBLIC_PASS
NOTAM_BRIEF_API = "https://notam.amenai.net"

USER_AGENT = "SimNav/1.0 (airport resources; local flight planning)"


def configure(aisweb_cfg=None) -> None:
    """Aplica a configuração local de AISWEB antes das consultas."""
    global AISWEB_KEY, AISWEB_PASS
    cfg = aisweb_cfg or {}
    AISWEB_KEY = str(cfg.get("apiKey") or cfg.get("api_key") or os.environ.get("AISWEB_API_KEY") or AISWEB_PUBLIC_KEY)
    AISWEB_PASS = str(cfg.get("apiPass") or cfg.get("api_pass") or os.environ.get("AISWEB_API_PASS") or AISWEB_PUBLIC_PASS)


class AirportResourceError(RuntimeError):
    """Falha de consulta de um recurso externo."""


@dataclass(frozen=True)
class _CacheEntry:
    value: Any
    expires: float


class _Cache:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], _CacheEntry] = {}
        self._lock = threading.Lock()

    def get(self, namespace: str, key: str, ttl: float, loader: Callable[[], Any]) -> Any:
        now = time.monotonic()
        cache_key = (namespace, key)
        with self._lock:
            entry = self._data.get(cache_key)
            if entry and entry.expires > now:
                return entry.value
        value = loader()
        with self._lock:
            self._data[cache_key] = _CacheEntry(value, now + ttl)
        return value

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


_cache = _Cache()

TTL_NOTAM = 600
TTL_DIAGRAM = 6 * 3600
TTL_PORTAL = 24 * 3600


def _http_get(url: str, timeout: float = 12.0) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def norm_icao(value: Any) -> str:
    code = re.sub(r"[^A-Z0-9]", "", str(value or "").upper())
    return code if len(code) == 4 else ""


def _text(node: ET.Element | None) -> str:
    if node is None or node.text is None:
        return ""
    return re.sub(r"\s+", " ", node.text).strip()


def _notam_number(value: str) -> tuple[int, int, int]:
    """Chave de ordenação do número ICAO (A1234/26, F7310/26, 05/123)."""
    match = re.match(r"^([A-Z]?)\s*(\d+)\s*/\s*(\d{2,4})$", value.upper())
    if not match:
        return (0, 0, 0)
    series, number, year = match.groups()
    full_year = int(year) + 2000 if len(year) == 2 else int(year)
    letter = ord(series) if series else 0
    return (full_year, int(number), letter)


def _latest_notam(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not items:
        return None

    def key(item: dict[str, Any]) -> tuple[int, int, int, int, int, int]:
        issued = item.get("issued") or ""
        stamp = 0
        if issued:
            try:
                stamp = int(time.mktime(time.strptime(issued[:19], "%Y-%m-%d %H:%M:%S")))
            except (ValueError, TypeError):
                stamp = 0
        year, number, series = _notam_number(str(item.get("number") or ""))
        return (1 if stamp else 0, stamp, year, number, series, 0)

    return max(items, key=key)


def _aisweb_notams(icao: str) -> dict[str, Any]:
    query = urllib.parse.urlencode({
        "apiKey": AISWEB_KEY,
        "apiPass": AISWEB_PASS,
        "area": "notam",
        "icaocode": icao,
        "dist": "N",
    })
    xml_text = _http_get(f"{AISWEB_API}?{query}")
    root = ET.fromstring(xml_text)
    items: list[dict[str, Any]] = []
    for item in root.findall(".//item"):
        fields = {child.tag: _text(child) for child in item}
        if not fields.get("e"):
            continue
        items.append({
            "number": fields.get("n", ""),
            "type": fields.get("tp", "").replace("NOTAM", "") or "N",
            "issued": fields.get("dt", ""),
            "valid_from": fields.get("b", ""),
            "valid_to": fields.get("c", ""),
            "schedule": fields.get("d", ""),
            "text": fields["e"],
            "plain_text": fields["e"],
            "category": fields.get("cod", ""),
            "location": fields.get("loc", icao),
            "source": "AISWEB/DECEA",
            "source_url": f"https://aisweb.decea.mil.br/?codigo={icao}&i=notam",
            "detail_url": f"https://aisweb.decea.mil.br/?i=notam&notam_id={fields.get('id', '')}",
        })
    return {
        "items": items,
        "total": len(items),
        "source": "AISWEB/DECEA",
        "source_url": f"https://aisweb.decea.mil.br/?codigo={icao}&i=notam",
    }


def _amenai_notams(icao: str) -> dict[str, Any]:
    raw = json.loads(_http_get(f"{NOTAM_BRIEF_API}/notam/singleAirfield/{icao}"))
    data = (raw or {}).get("data") or {}
    items: list[dict[str, Any]] = []
    for item in data.get("notams") or []:
        if not isinstance(item, dict):
            continue
        number = str(item.get("number") or "").strip()
        text = str(item.get("description") or "").strip()
        if not number or not text:
            continue
        items.append({
            "number": number,
            "type": str(item.get("type") or "N"),
            "issued": "",
            "validity": str(item.get("validity") or ""),
            "text": text,
            "plain_text": str(item.get("simple_description") or text),
            "category": str(item.get("qLineSubject") or ""),
            "location": str(item.get("location") or icao),
            "source": "NOTAM Briefer (feed FAA)",
            "source_url": f"https://notam.amenai.net/docs",
        })
    return {
        "items": items,
        "total": int((data.get("summary") or {}).get("total_notams") or len(items)),
        "source": "NOTAM Briefer (feed FAA)",
        "source_url": "https://notam.amenai.net/docs",
    }


def fetch_notams(icao: str, country: str = "") -> dict[str, Any]:
    """NOTAMs vigentes de um aeródromo, com a mais recente em destaque."""
    code = norm_icao(icao)
    if not code:
        raise AirportResourceError("ICAO inválido")
    brasil = str(country or "").upper() in {"BR", "BRA"} or code[:2] in {"SB", "SD", "SS", "SJ", "SN", "SI", "SW"}

    def load() -> dict[str, Any]:
        if brasil:
            try:
                return _aisweb_notams(code)
            except Exception:
                pass
        return _amenai_notams(code)

    result = _cache.get("notam", code, TTL_NOTAM, load)
    latest = _latest_notam(result["items"])
    return {
        "icao": code,
        "total": result["total"],
        "source": result["source"],
        "source_url": result["source_url"],
        "latest": latest,
        "items": result["items"][:8],
        "official": brasil,
    }


def _simplify(coords: list[list[float]], tolerance: float = 0.00002) -> list[list[float]]:
    """Reduz o tamanho da geometria sem alterar visivelmente o layout."""
    if len(coords) <= 2:
        return coords

    def distance(point: list[float], start: list[float], end: list[float]) -> float:
        dx, dy = end[0] - start[0], end[1] - start[1]
        if abs(dx) < 1e-12 and abs(dy) < 1e-12:
            return math.hypot(point[0] - start[0], point[1] - start[1])
        t = max(0.0, min(1.0, ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / (dx * dx + dy * dy)))
        return math.hypot(point[0] - (start[0] + t * dx), point[1] - (start[1] + t * dy))

    def rdp(points: list[list[float]]) -> list[list[float]]:
        if len(points) <= 2:
            return points
        dmax, index = 0.0, 0
        for i in range(1, len(points) - 1):
            distance_to_line = distance(points[i], points[0], points[-1])
            if distance_to_line > dmax:
                dmax, index = distance_to_line, i
        if dmax <= tolerance:
            return [points[0], points[-1]]
        return rdp(points[:index + 1])[:-1] + rdp(points[index:])

    return rdp(coords)


def fetch_diagram(icao: str) -> dict[str, Any]:
    """Layout vetorial (pistas, taxiways e pátios) do OpenStreetMap."""
    code = norm_icao(icao)
    if not code:
        raise AirportResourceError("ICAO inválido")

    def load() -> dict[str, Any]:
        raw = json.loads(_http_get(f"{NOTAM_BRIEF_API}/api/airport-diagram/{code}"))
        features: list[dict[str, Any]] = []
        for feature in raw.get("features") or []:
            props = feature.get("properties") or {}
            kind = str(props.get("aeroway") or "")
            if kind not in {"runway", "taxiway", "apron"}:
                continue
            geometry = feature.get("geometry") or {}
            geom_type = geometry.get("type")
            coordinates = geometry.get("coordinates")
            if geom_type == "LineString" and isinstance(coordinates, list):
                coordinates = _simplify(coordinates)
            elif geom_type == "Polygon" and isinstance(coordinates, list):
                coordinates = [_simplify(ring) for ring in coordinates[:1]]
            else:
                continue
            features.append({
                "type": "Feature",
                "properties": {
                    "aeroway": kind,
                    "ref": str(props.get("ref") or ""),
                    "name": str(props.get("name") or ""),
                    "surface": str(props.get("surface") or ""),
                    "length": str(props.get("length") or ""),
                },
                "geometry": {"type": geom_type, "coordinates": coordinates},
            })
        return {
            "features": features[:1200],
            "source": "OpenStreetMap via NOTAM Briefer",
            "source_url": f"{NOTAM_BRIEF_API}/api/airport-diagram/{code}",
            "attribution": "© OpenStreetMap contributors",
        }

    result = _cache.get("diagram", code, TTL_DIAGRAM, load)
    return {"icao": code, **result, "count": len(result["features"])}


# Portais oficiais por país (ISO 3166-1 alpha-2). URLs com {icao} são
# preenchidas com o indicador consultado quando o portal aceita filtro.
AIS_PORTALS: dict[str, dict[str, str]] = {
    "BR": {"name": "AISWEB · DECEA", "url": "https://aisweb.decea.mil.br/?codigo={icao}&i=aerodromos"},
    "GB": {"name": "NATS UK AIS", "url": "https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/AIP"},
    "US": {"name": "FAA AIS", "url": "https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/"},
    "PT": {"name": "NAV Portugal AIS", "url": "https://www.nav.pt/en/ais/eaip"},
    "FR": {"name": "SIA France", "url": "https://www.sia.aviation-civile.gouv.fr/"},
    "DE": {"name": "DFS AIS Germany", "url": "https://www.dfs.de/dfs_homepage/en/Products/Services/Aeronautical%20Information%20Service/"},
    "ES": {"name": "ENAIRE AIP", "url": "https://aip.enaire.es/AIP/"},
    "IT": {"name": "ENAV AIS Italy", "url": "https://www.enav.it/en/what-we-do/we-create-solutions-for-international-markets/aeronautical-information"},
    "CA": {"name": "Nav Canada AIP", "url": "https://www.navcanada.ca/en/flight-planning/canadian-aeronautical-information-publication.aspx"},
    "AU": {"name": "Airservices Australia AIP", "url": "https://www.airservicesaustralia.com/aip/aip.asp"},
    "NZ": {"name": "Airways New Zealand AIP", "url": "https://www.aip.net.nz/"},
    "AR": {"name": "ANAC Argentina AIS", "url": "https://www.anac.gov.ar/anac/web/index.php/servicios/aeronautical-information-service"},
    "CL": {"name": "AIP Chile", "url": "https://aipchile.dgac.gob.cl/"},
    "CO": {"name": "Aerocivil Colombia AIM", "url": "https://www.aerocivil.gov.co/servicios-a-la-aviacion/aim"},
    "MX": {"name": "AFAC México AIP", "url": "https://www.gob.mx/afac/acciones-y-programas/aip-mexico"},
    "ZA": {"name": "ATNS South Africa AIP", "url": "https://www.atns.com/aeronautical-information-service"},
    "IN": {"name": "AIM India", "url": "https://aim-india.aai.aero/"},
    "JP": {"name": "AIS Japan", "url": "https://www.mlit.go.jp/koku/koku_fr10_00004.html"},
    "CN": {"name": "CAAC AIS China", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "IE": {"name": "IAA AIP Ireland", "url": "https://www.iaa.ie/aeronautical-information-management/aip"},
    "NL": {"name": "LVNL AIP Netherlands", "url": "https://www.lvnl.nl/informatie-voor-luchtvarenden/publicaties-voor-luchtvarenden"},
    "BE": {"name": "skeyes eAIP", "url": "https://www.skeyes.be/html/belgocontrol_static/eaip/eAIP_Main/html/index-en-GB.html"},
    "CH": {"name": "Switzerland AIM", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "SE": {"name": "Luftfartsverket AIP", "url": "https://aro.lfv.se/Editorial/View/IAIP"},
    "NO": {"name": "Avinor AIP Norway", "url": "https://avinor.no/en/ais/aipnorway/"},
    "DK": {"name": "AIM Denmark", "url": "https://aim.naviair.dk/en/"},
    "FI": {"name": "AIS Finland", "url": "https://ais.fi/ais/aip/en/"},
    "PL": {"name": "PANSA AIP Poland", "url": "https://ais.pansa.pl/publikacje/aip-ifr/"},
    "GR": {"name": "HCAA AIP Greece", "url": "https://www.ypa.gr/aip/"},
    "TR": {"name": "DHMI AIP Turkey", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "AE": {"name": "GCAA AIP UAE", "url": "https://www.gcaa.gov.ae/en/epublication/pages/ais.aspx"},
    "SA": {"name": "Saudi AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "SG": {"name": "CAAS AIP Singapore", "url": "https://www.ais.gov.sg/"},
    "HK": {"name": "CAD AIP Hong Kong", "url": "https://www.ais.gov.hk/"},
    "KR": {"name": "Korea AIS", "url": "https://ais.casa.go.kr/"},
    "TH": {"name": "CAAT AIP Thailand", "url": "https://ais.caat.or.th/"},
    "MY": {"name": "CAAM AIP Malaysia", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "ID": {"name": "Indonesia AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "PH": {"name": "CAAP AIP Philippines", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "VN": {"name": "VATM AIP Vietnam", "url": "https://aim.vatm.vn/"},
    "EG": {"name": "Egypt AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "NG": {"name": "Nigeria AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "KE": {"name": "Kenya AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "PE": {"name": "AIP Peru", "url": "https://aipchile.dgac.gob.cl/"},
    "UY": {"name": "DINACIA Uruguay AIS", "url": "https://www.dinacia.gub.uy/"},
    "PY": {"name": "DINAC Paraguay AIS", "url": "https://www.dinac.gov.py/"},
    "VE": {"name": "INAC Venezuela AIP", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "EC": {"name": "AEC Ecuador AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
    "BO": {"name": "NAABOL Bolivia AIS", "url": "https://www.eurocontrol.int/articles/ais-online"},
}

FALLBACK_PORTAL = {
    "name": "EUROCONTROL · AIS por país",
    "url": "https://www.eurocontrol.int/articles/ais-online",
}

COUNTRY_NAMES: dict[str, str] = {
    "BR": "Brasil", "GB": "Reino Unido", "US": "Estados Unidos", "PT": "Portugal",
    "FR": "França", "DE": "Alemanha", "ES": "Espanha", "IT": "Itália",
    "CA": "Canadá", "AU": "Austrália", "NZ": "Nova Zelândia", "AR": "Argentina",
    "CL": "Chile", "CO": "Colômbia", "MX": "México", "ZA": "África do Sul",
    "IN": "Índia", "JP": "Japão", "CN": "China", "IE": "Irlanda",
    "NL": "Países Baixos", "BE": "Bélgica", "CH": "Suíça", "SE": "Suécia",
    "NO": "Noruega", "DK": "Dinamarca", "FI": "Finlândia", "PL": "Polônia",
    "GR": "Grécia", "TR": "Turquia", "AE": "Emirados Árabes Unidos",
    "SA": "Arábia Saudita", "SG": "Singapura", "HK": "Hong Kong",
    "KR": "Coreia do Sul", "TH": "Tailândia", "MY": "Malásia",
    "ID": "Indonésia", "PH": "Filipinas", "VN": "Vietnã", "EG": "Egito",
    "NG": "Nigéria", "KE": "Quênia", "PE": "Peru", "UY": "Uruguai",
    "PY": "Paraguai", "VE": "Venezuela", "EC": "Equador", "BO": "Bolívia",
}

# Fallbacks usados quando o índice local não traz iso_country. EG cobre a
# Grã-Bretanha (Heathrow); HE é o Egito e não entra neste mapa.
ICAO_PREFIX_COUNTRY: dict[str, str] = {
    "SB": "BR", "SD": "BR", "SS": "BR", "SJ": "BR", "SN": "BR", "SI": "BR", "SW": "BR",
    "EG": "GB", "K": "US", "CY": "CA", "SP": "PE", "SA": "CL", "SK": "CO",
    "MM": "MX", "FA": "ZA", "VT": "TH", "WM": "MY", "WIII": "ID", "RP": "PH",
    "VV": "VN", "HE": "EG", "DN": "NG", "HK": "KE", "SL": "BO", "SE": "SE",
    "LP": "PT", "LF": "FR", "ED": "DE", "LE": "ES", "LI": "IT", "EH": "NL",
    "EB": "BE", "LS": "CH", "ES": "SE", "EN": "NO", "EK": "DK", "EF": "FI",
    "EP": "PL", "LG": "GR", "LT": "TR", "OM": "AE", "OE": "SA", "WSSS": "SG",
}


def _iso_for(code: str, country: str) -> str:
    iso = str(country or "").upper()
    if len(iso) == 2:
        return iso
    iso = {"BRA": "BR", "USA": "US", "GBR": "GB"}.get(iso, "")
    if iso:
        return iso
    for prefix in sorted(ICAO_PREFIX_COUNTRY, key=len, reverse=True):
        if code.startswith(prefix):
            return ICAO_PREFIX_COUNTRY[prefix]
    return ""


def portal_for(country: str = "", icao: str = "") -> dict[str, Any]:
    code = norm_icao(icao)
    iso = _iso_for(code, country)
    country_name = COUNTRY_NAMES.get(iso, iso or "internacional")

    def load() -> dict[str, Any]:
        chosen = AIS_PORTALS.get(iso)
        if not chosen:
            return {**FALLBACK_PORTAL, "country": country_name, "iso_country": iso, "fallback": True}
        return {**chosen, "country": country_name, "iso_country": iso, "fallback": False}

    result = _cache.get("portal", f"{iso}:{code}", TTL_PORTAL, load)
    return {**result, "url": result["url"].replace("{icao}", code), "icao": code}


def get_airport_resources(icao: str, country: str = "", include: str = "all") -> dict[str, Any]:
    """Entrada única usada pelo endpoint HTTP."""
    code = norm_icao(icao)
    if not code:
        raise AirportResourceError("ICAO inválido")
    wanted = {"notam", "diagram", "portal"} if include not in {"notam", "diagram", "portal"} else {include}
    result: dict[str, Any] = {"icao": code, "country": str(country or "").upper()}
    if "notam" in wanted:
        try:
            result["notam"] = fetch_notams(code, country)
        except Exception as exc:  # a tela deve continuar utilizável se uma fonte falhar
            result["notam"] = {"error": str(exc), "icao": code, "total": 0, "items": [], "latest": None}
    if "diagram" in wanted:
        try:
            result["diagram"] = fetch_diagram(code)
        except Exception as exc:
            result["diagram"] = {"error": str(exc), "icao": code, "features": [], "count": 0}
    if "portal" in wanted:
        result["portal"] = portal_for(country, code)
    return result


def clear_cache() -> None:
    _cache.clear()
