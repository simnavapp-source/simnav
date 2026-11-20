"""Leitura de procedimentos ARINC 424 do diretorio CIFP do X-Plane.

Os arquivos ``<ICAO>.dat`` do CIFP usam registros como::

    SID:010,5,AMSA1W,RW25,DG259,ED,P,C,E   , ,   ,DF,...
    RWY:RW07 ,+0031,      ,00156, ,IMOE,1,   ;N52075347,E007401218,0000;

Apos o prefixo ``KIND:SEQ`` os campos usados sao: 2=ident do procedimento,
3=transicao, 4=fix da perna e 5=regiao. As pernas sao agrupadas por
(kind, ident, transicao) e ordenadas pelo SEQ.
"""

import math
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

KINDS = ("SID", "STAR", "APPCH")

RWY_TOKEN_RE = re.compile(r"^(?:RW\s*)?(\d{1,2}[A-Z]?)$", re.IGNORECASE)
IDENT_RUNWAY_RE = re.compile(r"^[A-Z]{1,3}(\d{1,2}[LRC]?)(?:[-_/].*)?$")
SEQ_RE = re.compile(r"^(\d+)$")


@dataclass
class ProcedureFix:
    ident: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    region: str = ""

    def to_dict(self):
        return {"ident": self.ident, "lat": self.lat, "lon": self.lon}


@dataclass
class ProcedureLeg:
    """Uma perna ARINC 424 (path terminator) com seus dados schematics."""

    seq: int
    ident: str
    type: str
    region: str = ""
    course: Optional[float] = None
    altitude: Optional[int] = None
    altitude_sign: str = ""
    speed: Optional[int] = None
    speed_sign: str = ""
    level_off: Optional[int] = None
    center_fix: str = ""
    radius_nm: Optional[float] = None

    @staticmethod
    def _constraint_text(sign, value, unit):
        if value is None or not isFiniteNumber(value):
            return ""
        relation = "min" if sign == "+" else "max" if sign == "-" else ""
        parts = [relation, f"{int(value):05d} {unit}" if unit == "ft" else f"{int(value)} {unit}"]
        return " ".join(p for p in parts if p)

    def constraints(self):
        out = []
        text = self._constraint_text(self.altitude_sign, self.altitude, "ft")
        if text:
            out.append(text)
        text = self._constraint_text(self.speed_sign, self.speed, "kt")
        if text:
            out.append(text)
        if self.level_off and isFiniteNumber(self.level_off):
            out.append(f"nível {int(self.level_off):05d} ft")
        if self.course is not None and self.type in COURSE_ONLY_TYPES:
            out.append(f"rumo {self.course:05.1f}°".replace(".", ","))
        return out

    def to_dict(self):
        return {
            "seq": self.seq,
            "fix": self.ident,
            "type": self.type,
            "course": self.course,
            "altitude": self.altitude,
            "altitude_sign": self.altitude_sign,
            "speed": self.speed,
            "speed_sign": self.speed_sign,
            "level_off": self.level_off,
            "center_fix": self.center_fix,
            "radius_nm": self.radius_nm,
            "constraints": self.constraints(),
        }


def isFiniteNumber(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# Tipos sem fixo final: o desenho é uma seta curta na direção do rumo.
COURSE_ONLY_TYPES = {"VA", "VI", "VM", "CA", "FA", "FC", "FM", "FD", "CD", "VD", "CR", "CI"}
HOLD_TYPES = {"HM", "HA", "HF"}
ARC_TYPES = {"RF", "AF"}


@dataclass
class Procedure:
    ident: str
    kind: str
    transition: str
    runway: str
    fixes: List[ProcedureFix] = field(default_factory=list)
    path: List[str] = field(default_factory=list)
    legs: List[ProcedureLeg] = field(default_factory=list)
    approach_type: str = ""

    def __post_init__(self):
        if not self.approach_type and self.kind == "APPCH":
            self.approach_type = classify_approach_type(self.ident)

    def to_dict(self):
        data = {
            "ident": self.ident,
            "kind": self.kind,
            "transition": self.transition,
            "runway": self.runway,
            "fixes": [fix.to_dict() for fix in self.fixes],
            "path": list(self.path),
            "legs": [leg.to_dict() for leg in self.legs],
        }
        if self.kind == "APPCH":
            data["approach_type"] = self.approach_type
        return data


def normalize_runway(token) -> str:
    """Normaliza ``RW07`` / ``07`` / ``rw09l`` para ``07`` / ``09L``."""
    match = RWY_TOKEN_RE.match(str(token or "").strip().upper())
    return match.group(1) if match else ""


def _coordinate(token: str) -> Optional[float]:
    """Converte N/S + DDMMSScc ou E/W + DDDMMSScc em graus decimais."""
    value = str(token or "").strip().upper()
    if len(value) < 5 or value[0] not in "NSEW":
        return None
    digits = value[1:]
    width = 3 if value[0] in "EW" else 2  # DDD para longitude, DD para latitude
    if not digits.isdigit():
        return None
    seconds = digits[width + 2:width + 4]
    hundredths = digits[width + 4:width + 6]
    if len(digits) == width + 2:  # DDMM / DDDMM
        degrees, minutes = int(digits[:width]), int(digits[width:])
        seconds = hundredths = "0"
    elif len(digits) == width + 4:  # DDMMSS / DDDMMSS
        degrees = int(digits[:width])
        minutes = int(digits[width:width + 2])
        hundredths = "0"
    elif len(digits) == width + 6:  # DDMMSScc / DDDMMSScc
        degrees = int(digits[:width])
        minutes = int(digits[width:width + 2])
    else:
        return None
    degrees, minutes = int(degrees), int(minutes)
    seconds, hundredths = int(seconds), int(hundredths)
    if minutes > 59 or seconds > 59 or degrees > (180 if value[0] in "EW" else 90):
        return None
    decimal = degrees + minutes / 60.0 + seconds / 3600.0 + hundredths / 360000.0
    return -decimal if value[0] in "SW" else decimal


def _parse_rwy_line(line: str):
    """Retorna (ident, lat, lon) para um registro ``RWY:...;coord;``."""
    head, separator, tail = line.partition(";")
    if not separator:
        return None
    fields = head.split(",")
    if not fields or not fields[0].strip().upper().startswith("RWY:"):
        return None
    ident = normalize_runway(fields[0].split(":", 1)[1])
    coords = [item.strip() for item in tail.split(",")]
    if not ident or len(coords) < 2:
        return None
    lat = _coordinate(coords[0])
    lon = _coordinate(coords[1])
    if lat is None or lon is None:
        return None
    return ident, lat, lon


def _field(fields, index):
    return fields[index].strip() if index < len(fields) else ""


def _number(token):
    token = str(token or "").strip()
    return int(token) if token.isdigit() else None


def _parse_leg_line(line: str):
    fields = [item.strip() for item in line.split(",")]
    if len(fields) < 5:
        return None
    kind, separator, seq = fields[0].partition(":")
    kind = kind.strip().upper()
    if not separator or kind not in KINDS:
        return None
    ident = _field(fields, 2).upper()
    seq_match = SEQ_RE.match(seq.strip())
    leg_type = _field(fields, 11).upper()
    if not leg_type:
        # Linhas curtas (usadas em testes) trazem o terminador entre as
        # posições 7 e 10; procurar um código de 2 letras evita confundir com
        # campos de navegação como "C"/"P".
        for index in range(7, min(12, len(fields))):
            token = _field(fields, index).upper()
            if len(token) == 2 and token.isalpha():
                leg_type = token
                break
    if not leg_type:
        return None

    def constraint(sign_index, value_index):
        sign = _field(fields, sign_index)
        value = _number(_field(fields, value_index))
        if value is None:
            return "", None
        return ("+" if sign == "+" else "-" if sign == "-" else ""), value

    altitude_sign, altitude = constraint(22, 23)
    speed_sign, speed = constraint(26, 27)
    # Alguns conjuntos trazem altitude/speed invertidos de posição; o tamanho
    # do valor resolve sem inventar dado (4+ dígitos = ft, 3 dígitos = kt).
    if altitude and altitude < 1000 and not speed:
        speed, speed_sign = altitude, altitude_sign
        altitude, altitude_sign = None, ""
    if speed and speed >= 1000 and not altitude:
        altitude, altitude_sign = speed, speed_sign
        speed, speed_sign = None, ""

    course_raw = _field(fields, 20)
    course = int(course_raw) / 10.0 if course_raw.isdigit() and len(course_raw) >= 3 else None
    radius_raw = _field(fields, 17)
    radius = int(radius_raw) / 100.0 if radius_raw.isdigit() and len(radius_raw) >= 4 else None

    return {
        "kind": kind,
        "seq": int(seq_match.group(1)) if seq_match else 0,
        "ident": ident,
        "transition": _field(fields, 3).upper(),
        "fix": _field(fields, 4).upper(),
        "region": _field(fields, 5).upper(),
        "type": leg_type,
        "course": course,
        "altitude": altitude,
        "altitude_sign": altitude_sign,
        "speed": speed,
        "speed_sign": speed_sign,
        "level_off": _number(_field(fields, 25)),
        "center_fix": _field(fields, 30).upper(),
        "radius_nm": radius,
    }


def classify_approach_type(ident: str, title: str = "") -> str:
    """Classificacao conservadora pelo identificador ARINC / titulo.

    Categorias: ILS, LOC, RNAV, VOR, NDB. Sem sinal confiavel retorna
    ``UNKNOWN`` (nunca inventa um tipo de aproximacao).
    """
    text = f"{ident or ''} {title or ''}".strip().upper()
    if not text:
        return "UNKNOWN"
    if "ILS" in text or re.search(r"(?:^|[^A-Z])I\s*\d", text):
        return "ILS"
    if "LOC" in text or re.search(r"(?:^|[^A-Z])L\s*\d", text):
        return "LOC"
    if "RNAV" in text or "RNP" in text or "GNSS" in text or re.search(r"(?:^|[^A-Z])[RP]\s*\d", text):
        return "RNAV"
    if "VOR" in text or re.search(r"(?:^|[^A-Z])V\s*\d", text):
        return "VOR"
    if "NDB" in text or re.search(r"(?:^|[^A-Z])N\s*\d", text):
        return "NDB"
    return "UNKNOWN"


def geographic_bearing(lat1, lon1, lat2, lon2) -> float:
    """Bearing geografico inicial (0..360) entre duas coordenadas."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta = math.radians(lon2 - lon1)
    y = math.sin(delta) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta)
    return math.degrees(math.atan2(y, x)) % 360.0


def angle_difference(a: float, b: float) -> float:
    """Menor diferenca angular absoluta (0..180)."""
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def nominal_heading(ident: str) -> Optional[float]:
    """Heading nominal de uma cabeceira (07 -> 70, 09L -> 90)."""
    match = re.match(r"^(\d{1,2})[A-Z]?$", str(ident or "").strip().upper())
    return int(match.group(1)) * 10.0 if match else None


def runway_from_ident(ident: str, kind: str = "") -> str:
    """Extrai a pista do identificador da aproximacao (I07-Y -> 07)."""
    if kind and kind != "APPCH":
        return ""
    match = IDENT_RUNWAY_RE.match(str(ident or "").strip().upper())
    return match.group(1) if match else ""


def _runway_from_legs(transition: str, legs: List[dict]) -> str:
    for token in [transition] + [leg["fix"] for leg in legs]:
        runway = normalize_runway(token)
        if runway:
            return runway
    return ""


def parse_cifp_text(text: str) -> Tuple[Dict[str, ProcedureFix], List[Procedure]]:
    """Parseia um arquivo CIFP em (runways por ident, procedimentos)."""
    runways: Dict[str, ProcedureFix] = {}
    grouped: Dict[Tuple[str, str, str], List[dict]] = {}
    order: List[Tuple[str, str, str]] = []

    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parsed_runway = _parse_rwy_line(line)
        if parsed_runway is not None:
            ident, lat, lon = parsed_runway
            runways[ident] = ProcedureFix(ident=ident, lat=lat, lon=lon)
            continue
        leg = _parse_leg_line(line)
        if leg is None:
            continue
        key = (leg["kind"], leg["ident"], leg["transition"])
        if key not in grouped:
            grouped[key] = []
            order.append(key)
        grouped[key].append(leg)

    procedures = []
    for key in order:
        kind, ident, transition = key
        legs = sorted(grouped[key], key=lambda item: item["seq"])
        path = [leg["fix"] for leg in legs if leg["fix"]]
        procedures.append(
            Procedure(
                ident=ident,
                kind=kind,
                transition=transition,
                runway=_runway_from_legs(transition, legs) or runway_from_ident(ident, kind),
                fixes=[ProcedureFix(leg["fix"], region=leg["region"]) for leg in legs if leg["fix"]],
                path=path,
                legs=[
                    ProcedureLeg(
                        seq=leg["seq"], ident=leg["fix"], type=leg["type"],
                        region=leg["region"], course=leg["course"],
                        altitude=leg["altitude"], altitude_sign=leg["altitude_sign"],
                        speed=leg["speed"], speed_sign=leg["speed_sign"],
                        level_off=leg["level_off"], center_fix=leg["center_fix"],
                        radius_nm=leg["radius_nm"],
                    )
                    for leg in legs
                ],
            )
        )
    return runways, procedures


__all__ = [
    "Procedure",
    "ProcedureFix",
    "ProcedureLeg",
    "ARC_TYPES",
    "COURSE_ONLY_TYPES",
    "HOLD_TYPES",
    "angle_difference",
    "classify_approach_type",
    "geographic_bearing",
    "normalize_runway",
    "nominal_heading",
    "parse_cifp_text",
    "runway_from_ident",
]
