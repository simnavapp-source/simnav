"""Declinação magnética offline com o World Magnetic Model (WMM-2025).

O OurAirports publica a proa *verdadeira* das cabeceiras. Para mostrar a proa
magnética usada na carta/ROTAER, o SimNav precisa somar a declinação local.
Este módulo implementa o WMM-2025 (válido de 2025.0 a 2030.0) sem dependência
externa, usando os coeficientes oficiais do NOAA/NCEI.

O cálculo é uma adaptação do algoritmo público do NOAA usado pelo projeto
``pygeomag`` (MIT, Copyright (c) 2023 Justin Myers). Os coeficientes WMM são
domínio público. A atribuição completa fica em ``NOTICE``/comentário abaixo.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

MODEL = "WMM-2025"
EPOCH = 2025.0
MAX_ORDER = 12
_SIZE = MAX_ORDER + 1

# Coeficientes WMM-2025: (n, m, g, h, dg, dh) em nT e nT/ano.
# Fonte: NOAA/NCEI, WMM.COF (epoch 2025.0, release 11/13/2024).
_COEFFICIENTS = (
    (1, 0, -29351.8, 0.0, 12.0, 0.0),
    (1, 1, -1410.8, 4545.4, 9.7, -21.5),
    (2, 0, -2556.6, 0.0, -11.6, 0.0),
    (2, 1, 2951.1, -3133.6, -5.2, -27.7),
    (2, 2, 1649.3, -815.1, -8.0, -12.1),
    (3, 0, 1361.0, 0.0, -1.3, 0.0),
    (3, 1, -2404.1, -56.6, -4.2, 4.0),
    (3, 2, 1243.8, 237.5, 0.4, -0.3),
    (3, 3, 453.6, -549.5, -15.6, -4.1),
    (4, 0, 895.0, 0.0, -1.6, 0.0),
    (4, 1, 799.5, 278.6, -2.4, -1.1),
    (4, 2, 55.7, -133.9, -6.0, 4.1),
    (4, 3, -281.1, 212.0, 5.6, 1.6),
    (4, 4, 12.1, -375.6, -7.0, -4.4),
    (5, 0, -233.2, 0.0, 0.6, 0.0),
    (5, 1, 368.9, 45.4, 1.4, -0.5),
    (5, 2, 187.2, 220.2, 0.0, 2.2),
    (5, 3, -138.7, -122.9, 0.6, 0.4),
    (5, 4, -142.0, 43.0, 2.2, 1.7),
    (5, 5, 20.9, 106.1, 0.9, 1.9),
    (6, 0, 64.4, 0.0, -0.2, 0.0),
    (6, 1, 63.8, -18.4, -0.4, 0.3),
    (6, 2, 76.9, 16.8, 0.9, -1.6),
    (6, 3, -115.7, 48.8, 1.2, -0.4),
    (6, 4, -40.9, -59.8, -0.9, 0.9),
    (6, 5, 14.9, 10.9, 0.3, 0.7),
    (6, 6, -60.7, 72.7, 0.9, 0.9),
    (7, 0, 79.5, 0.0, -0.0, 0.0),
    (7, 1, -77.0, -48.9, -0.1, 0.6),
    (7, 2, -8.8, -14.4, -0.1, 0.5),
    (7, 3, 59.3, -1.0, 0.5, -0.8),
    (7, 4, 15.8, 23.4, -0.1, 0.0),
    (7, 5, 2.5, -7.4, -0.8, -1.0),
    (7, 6, -11.1, -25.1, -0.8, 0.6),
    (7, 7, 14.2, -2.3, 0.8, -0.2),
    (8, 0, 23.2, 0.0, -0.1, 0.0),
    (8, 1, 10.8, 7.1, 0.2, -0.2),
    (8, 2, -17.5, -12.6, 0.0, 0.5),
    (8, 3, 2.0, 11.4, 0.5, -0.4),
    (8, 4, -21.7, -9.7, -0.1, 0.4),
    (8, 5, 16.9, 12.7, 0.3, -0.5),
    (8, 6, 15.0, 0.7, 0.2, -0.6),
    (8, 7, -16.8, -5.2, -0.0, 0.3),
    (8, 8, 0.9, 3.9, 0.2, 0.2),
    (9, 0, 4.6, 0.0, -0.0, 0.0),
    (9, 1, 7.8, -24.8, -0.1, -0.3),
    (9, 2, 3.0, 12.2, 0.1, 0.3),
    (9, 3, -0.2, 8.3, 0.3, -0.3),
    (9, 4, -2.5, -3.3, -0.3, 0.3),
    (9, 5, -13.1, -5.2, 0.0, 0.2),
    (9, 6, 2.4, 7.2, 0.3, -0.1),
    (9, 7, 8.6, -0.6, -0.1, -0.2),
    (9, 8, -8.7, 0.8, 0.1, 0.4),
    (9, 9, -12.9, 10.0, -0.1, 0.1),
    (10, 0, -1.3, 0.0, 0.1, 0.0),
    (10, 1, -6.4, 3.3, 0.0, 0.0),
    (10, 2, 0.2, 0.0, 0.1, -0.0),
    (10, 3, 2.0, 2.4, 0.1, -0.2),
    (10, 4, -1.0, 5.3, -0.0, 0.1),
    (10, 5, -0.6, -9.1, -0.3, -0.1),
    (10, 6, -0.9, 0.4, 0.0, 0.1),
    (10, 7, 1.5, -4.2, -0.1, 0.0),
    (10, 8, 0.9, -3.8, -0.1, -0.1),
    (10, 9, -2.7, 0.9, -0.0, 0.2),
    (10, 10, -3.9, -9.1, -0.0, -0.0),
    (11, 0, 2.9, 0.0, 0.0, 0.0),
    (11, 1, -1.5, 0.0, -0.0, -0.0),
    (11, 2, -2.5, 2.9, 0.0, 0.1),
    (11, 3, 2.4, -0.6, 0.0, -0.0),
    (11, 4, -0.6, 0.2, 0.0, 0.1),
    (11, 5, -0.1, 0.5, -0.1, -0.0),
    (11, 6, -0.6, -0.3, 0.0, -0.0),
    (11, 7, -0.1, -1.2, -0.0, 0.1),
    (11, 8, 1.1, -1.7, -0.1, -0.0),
    (11, 9, -1.0, -2.9, -0.1, 0.0),
    (11, 10, -0.2, -1.8, -0.1, 0.0),
    (11, 11, 2.6, -2.3, -0.1, 0.0),
    (12, 0, -2.0, 0.0, 0.0, 0.0),
    (12, 1, -0.2, -1.3, 0.0, -0.0),
    (12, 2, 0.3, 0.7, -0.0, 0.0),
    (12, 3, 1.2, 1.0, -0.0, -0.1),
    (12, 4, -1.3, -1.4, -0.0, 0.1),
    (12, 5, 0.6, -0.0, -0.0, -0.0),
    (12, 6, 0.6, 0.6, 0.1, -0.0),
    (12, 7, 0.5, -0.1, -0.0, -0.0),
    (12, 8, -0.1, 0.8, 0.0, 0.0),
    (12, 9, -0.4, 0.1, 0.0, -0.0),
    (12, 10, -0.2, -1.0, -0.1, -0.0),
    (12, 11, -1.3, 0.1, -0.0, 0.0),
    (12, 12, -0.7, 0.2, -0.1, -0.1),
)


def _matrix(rows: int, cols: int) -> list[list[float]]:
    return [[0.0 for _ in range(cols)] for _ in range(rows)]


def _create_model() -> tuple:
    c = _matrix(_SIZE, _SIZE)
    cd = _matrix(_SIZE, _SIZE)
    snorm = [0.0] * (_SIZE * _SIZE)
    fn = [0.0] * _SIZE
    fm = [0.0] * _SIZE
    k = _matrix(_SIZE, _SIZE)

    for n, m, gnm, hnm, dgnm, dhnm in _COEFFICIENTS:
        if m > MAX_ORDER:
            break
        if m > n or m < 0:
            raise ValueError("coeficiente WMM inválido")
        c[m][n] = gnm
        cd[m][n] = dgnm
        if m != 0:
            c[n][m - 1] = hnm
            cd[n][m - 1] = dhnm

    snorm[0] = 1.0
    fm[0] = 0.0
    for n in range(1, MAX_ORDER + 1):
        snorm[n] = snorm[n - 1] * float(2 * n - 1) / float(n)
        j = 2
        m = 0
        d1 = 1
        d2 = (n - m + d1) / d1
        while d2 > 0:
            k[m][n] = float(((n - 1) * (n - 1)) - (m * m)) / float(
                (2 * n - 1) * (2 * n - 3)
            )
            if m > 0:
                flnmj = float((n - m + 1) * j) / float(n + m)
                snorm[n + m * _SIZE] = snorm[n + (m - 1) * _SIZE] * math.sqrt(flnmj)
                j = 1
                c[n][m - 1] = snorm[n + m * _SIZE] * c[n][m - 1]
                cd[n][m - 1] = snorm[n + m * _SIZE] * cd[n][m - 1]
            c[m][n] = snorm[n + m * _SIZE] * c[m][n]
            cd[m][n] = snorm[n + m * _SIZE] * cd[m][n]
            d2 -= 1
            m += d1
        fn[n] = float(n + 1)
        fm[n] = float(n)
    k[1][1] = 0.0
    return c, cd, snorm, fn, fm, k


_C, _CD, _P0, _FN, _FM, _K = _create_model()


def decimal_year(moment: datetime | None = None) -> float:
    """Ano decimal (ex.: 2026.93) usado para interpolar os coeficientes."""
    moment = moment or datetime.now(timezone.utc)
    start = datetime(moment.year, 1, 1, tzinfo=timezone.utc)
    end = datetime(moment.year + 1, 1, 1, tzinfo=timezone.utc)
    return moment.year + (moment - start).total_seconds() / (end - start).total_seconds()


def declination(lat: float, lon: float, alt_m: float = 0.0, year: float | None = None) -> float:
    """Declinação magnética em graus (leste positivo) para uma posição.

    ``lat``/``lon`` em graus decimais, ``alt_m`` em metros MSL. Um valor
    negativo significa variação a oeste (ex.: -21,7 em Goiânia em 2026).
    """
    glat = float(lat)
    glon = float(lon)
    alt = float(alt_m or 0.0) / 1000.0
    time = float(year) if year is not None else decimal_year()

    tc = _matrix(_SIZE, _SIZE)
    dp = _matrix(_SIZE, _SIZE)
    sp = [0.0] * _SIZE
    cp = [0.0] * _SIZE
    pp = [0.0] * _SIZE
    p = list(_P0)

    sp[0] = 0.0
    cp[0] = pp[0] = 1.0
    dp[0][0] = 0.0
    a = 6378.137
    b = 6356.7523142
    re = 6371.2
    a2 = a * a
    b2 = b * b
    c2 = a2 - b2
    a4 = a2 * a2
    b4 = b2 * b2
    c4 = a4 - b4

    dt = time - EPOCH
    rlon = math.radians(glon)
    rlat = math.radians(glat)
    srlon = math.sin(rlon)
    srlat = math.sin(rlat)
    crlon = math.cos(rlon)
    crlat = math.cos(rlat)
    srlat2 = srlat * srlat
    crlat2 = crlat * crlat
    sp[1] = srlon
    cp[1] = crlon

    # Geodetic -> spherical.
    q = math.sqrt(a2 - c2 * srlat2)
    q1 = alt * q
    q2 = ((q1 + a2) / (q1 + b2)) * ((q1 + a2) / (q1 + b2))
    ct = srlat / math.sqrt(q2 * crlat2 + srlat2)
    st = math.sqrt(max(0.0, 1.0 - (ct * ct)))
    r2 = (alt * alt) + 2.0 * q1 + (a4 - c4 * srlat2) / (q * q)
    r = math.sqrt(r2)
    d = math.sqrt(a2 * crlat2 + b2 * srlat2)
    ca = (alt + d) / r
    sa = c2 * crlat * srlat / (r * d)

    for m in range(2, MAX_ORDER + 1):
        sp[m] = sp[1] * cp[m - 1] + cp[1] * sp[m - 1]
        cp[m] = cp[1] * cp[m - 1] - sp[1] * sp[m - 1]

    aor = re / r
    ar = aor * aor
    br = bt = bp = bpp = 0.0

    for n in range(1, MAX_ORDER + 1):
        ar = ar * aor
        m = 0
        d3 = 1
        d4 = (n + m + d3) / d3
        while d4 > 0:
            if n == m:
                p[n + m * _SIZE] = st * p[n - 1 + (m - 1) * _SIZE]
                dp[m][n] = st * dp[m - 1][n - 1] + ct * p[n - 1 + (m - 1) * _SIZE]
            elif n == 1 and m == 0:
                p[n + m * _SIZE] = ct * p[n - 1 + m * _SIZE]
                dp[m][n] = ct * dp[m][n - 1] - st * p[n - 1 + m * _SIZE]
            elif n > 1 and n != m:
                if m > n - 2:
                    p[n - 2 + m * _SIZE] = 0.0
                if m > n - 2:
                    dp[m][n - 2] = 0.0
                p[n + m * _SIZE] = (
                    ct * p[n - 1 + m * _SIZE] - _K[m][n] * p[n - 2 + m * _SIZE]
                )
                dp[m][n] = (
                    ct * dp[m][n - 1]
                    - st * p[n - 1 + m * _SIZE]
                    - _K[m][n] * dp[m][n - 2]
                )

            tc[m][n] = _C[m][n] + dt * _CD[m][n]
            if m != 0:
                tc[n][m - 1] = _C[n][m - 1] + dt * _CD[n][m - 1]

            par = ar * p[n + m * _SIZE]
            if m == 0:
                temp1 = tc[m][n] * cp[m]
                temp2 = tc[m][n] * sp[m]
            else:
                temp1 = tc[m][n] * cp[m] + tc[n][m - 1] * sp[m]
                temp2 = tc[m][n] * sp[m] - tc[n][m - 1] * cp[m]
            bt = bt - ar * temp1 * dp[m][n]
            bp += _FM[m] * temp2 * par
            br += _FN[n] * temp1 * par

            if st == 0.0 and m == 1:
                pp[n] = pp[n - 1] if n == 1 else ct * pp[n - 1] - _K[m][n] * pp[n - 2]
                bpp += _FM[m] * temp2 * ar * pp[n]

            d4 -= 1
            m += d3

    bp = bp if st != 0.0 else bpp
    if st != 0.0:
        bp /= st

    bx = -bt * ca - br * sa
    by = bp
    return math.degrees(math.atan2(by, bx))


def magnetic_heading(true_deg: float, lat: float, lon: float,
                     alt_m: float = 0.0, year: float | None = None) -> float:
    """Converte proa verdadeira em proa magnética (0-360)."""
    dec = declination(lat, lon, alt_m, year)
    return (float(true_deg) - dec) % 360.0


# ---------------------------------------------------------------------------
# Aviso de licença da adaptação (pygeomag, MIT):
#
# MIT License
#
# Copyright (c) 2023 Justin Myers
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
# ---------------------------------------------------------------------------

