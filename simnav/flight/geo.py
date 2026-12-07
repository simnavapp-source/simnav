import math

EARTH_RADIUS_NM = 3440.065
M_PER_FT = 0.3048
MPS_TO_KT = 1.943844
MPS_TO_FPM = 196.8504
KG_TO_LB = 2.2046226218


def _rad(deg):
    return deg * math.pi / 180.0


def _deg(rad):
    return rad * 180.0 / math.pi


def normalize_delta_lon_deg(delta):
    """Menor arco de longitude em graus, no intervalo [-180, 180)."""
    return ((delta + 540.0) % 360.0) - 180.0


def haversine_nm(lat1, lon1, lat2, lon2):
    phi1, phi2 = _rad(lat1), _rad(lat2)
    dphi = _rad(lat2 - lat1)
    # Normaliza o delta para o menor arco: sem isso um trecho que cruza o
    # antimeridiano (ex.: 178° -> -166°) vira 344° e a distância dá ~0 NM.
    dlambda = _rad(normalize_delta_lon_deg(lon2 - lon1))
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_NM * math.asin(min(1.0, math.sqrt(a)))


def initial_bearing_deg(lat1, lon1, lat2, lon2):
    phi1, phi2 = _rad(lat1), _rad(lat2)
    dlambda = _rad(normalize_delta_lon_deg(lon2 - lon1))
    x = math.sin(dlambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    return (_deg(math.atan2(x, y)) + 360.0) % 360.0


def destination_point(lat, lon, bearing_deg, distance_nm):
    ang = distance_nm / EARTH_RADIUS_NM
    brg = _rad(bearing_deg)
    phi1, lambda1 = _rad(lat), _rad(lon)
    sin_phi2 = math.sin(phi1) * math.cos(ang) + math.cos(phi1) * math.sin(ang) * math.cos(brg)
    phi2 = math.asin(min(1.0, max(-1.0, sin_phi2)))
    y = math.sin(brg) * math.sin(ang) * math.cos(phi1)
    x = math.cos(ang) - math.sin(phi1) * math.sin(phi2)
    lambda2 = lambda1 + math.atan2(y, x)
    return _deg(phi2), (_deg(lambda2) + 540.0) % 360.0 - 180.0


def cross_track_and_distance(lat, lon, lat1, lon1, lat2, lon2):
    d13 = haversine_nm(lat1, lon1, lat, lon)
    if d13 == 0:
        return 0.0, 0.0
    brg13 = _rad(initial_bearing_deg(lat1, lon1, lat, lon))
    brg12 = _rad(initial_bearing_deg(lat1, lon1, lat2, lon2))
    xtk = math.asin(math.sin(d13 / EARTH_RADIUS_NM) * math.sin(brg13 - brg12))
    atk = math.acos(
        max(-1.0, min(1.0, math.cos(d13 / EARTH_RADIUS_NM) / math.cos(xtk)))
    )
    along = atk * EARTH_RADIUS_NM
    if abs(brg13 - brg12) > math.pi / 2:
        along = -along
    return xtk * EARTH_RADIUS_NM, along


def compass_label(heading_deg):
    labels = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
              "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    idx = int((heading_deg % 360) / 22.5 + 0.5) % 16
    return labels[idx]


def wind_components(heading_deg, wind_dir_from_deg, wind_speed_kt):
    angle = _rad((wind_dir_from_deg - heading_deg) % 360)
    headwind = wind_speed_kt * math.cos(angle)
    crosswind = wind_speed_kt * math.sin(angle)
    return headwind, crosswind
