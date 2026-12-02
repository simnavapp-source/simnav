from dataclasses import asdict, dataclass, field
from typing import List


@dataclass
class Navaid:
    ident: str
    name: str
    type: str
    lat: float
    lon: float
    elevation_ft: float = 0.0
    frequency: float = 0.0
    frequency_display: str = ""
    range_nm: float = 0.0
    region: str = ""
    airport: str = ""
    runway: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class Fix:
    ident: str
    lat: float
    lon: float
    region: str = ""
    airport: str = ""
    name: str = ""
    type_code: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class Runway:
    ident: str
    lat: float
    lon: float
    heading_true: float = 0.0

    def to_dict(self):
        return asdict(self)


@dataclass
class AirwaySegment:
    airway: str
    fix1: str
    region1: str
    fix2: str
    region2: str
    min_fl: int = 0
    max_fl: int = 0
    # XP1100: "N" = sem restrição de sentido, "F" = somente fix1 -> fix2.
    direction: str = "two-way"
    lat1: float = 0.0
    lon1: float = 0.0
    lat2: float = 0.0
    lon2: float = 0.0

    @property
    def high(self):
        if self.airway[:1] in ("J", "U"):
            return True
        return self.min_fl >= 180

    def to_dict(self):
        return {
            "airway": self.airway,
            "fix1": self.fix1,
            "fix2": self.fix2,
            "min_fl": self.min_fl,
            "max_fl": self.max_fl,
            "high": self.high,
            # N/F/B conforme earth_awy.dat; compat: one-way/two-way.
            "direction": "one-way" if self.direction == "F" else ("two-way" if self.direction in ("N","B","two-way") else self.direction),
            "dir": self.direction,
            "lat1": self.lat1,
            "lon1": self.lon1,
            "lat2": self.lat2,
            "lon2": self.lon2,
        }


@dataclass
class Airport:
    icao: str
    name: str
    lat: float
    lon: float
    elevation_ft: float = 0.0
    type: str = "airport"
    runways: List[Runway] = field(default_factory=list)
    helipads: List[Runway] = field(default_factory=list)
    # Contadores de solo extraídos do apt.dat (estacionamento, taxiways, luzes).
    # Mantido como dict simples para serializar direto na API.
    ground: dict = field(default_factory=dict)

    def to_dict(self):
        data = asdict(self)
        data["runways"] = [r.to_dict() if hasattr(r, "to_dict") else r for r in self.runways]
        return data
