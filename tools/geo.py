"""Перевод WGS84 в ETRS89 / UTM 32N (EPSG:25832) и локальные координаты блокинга.

Только стандартная библиотека. Точность ряда Крюгера здесь порядка миллиметров,
для документов и блокинга этого достаточно.
"""

import math

# Условное начало координат блокинга, см. docs/history/city.md, шаг 4.
# Sog. Milchling-Brunnen на рынке, LAD 1191264, координаты из списка Kulturdenkmale.
ORIGIN_ID = "1191264"
ORIGIN_LAT = 49.490840
ORIGIN_LON = 9.773131


def ll_to_utm32(lat: float, lon: float) -> tuple[float, float]:
    """Возвращает (easting, northing) в метрах для зоны 32N на эллипсоиде GRS80."""
    a = 6378137.0
    f = 1 / 298.257222101
    k0 = 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lon0 = math.radians(9.0)
    phi = math.radians(lat)
    lam = math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    aa = math.cos(phi) * (lam - lon0)
    m = a * (
        (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * phi
        - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * phi)
        + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * phi)
        - (35 * e2**3 / 3072) * math.sin(6 * phi)
    )
    x = k0 * n * (aa + (1 - t + c) * aa**3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * aa**5 / 120)
    y = k0 * (
        m
        + n
        * math.tan(phi)
        * (aa * aa / 2 + (5 - t + 9 * c + 4 * c * c) * aa**4 / 24 + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * aa**6 / 720)
    )
    return x + 500000.0, y


ORIGIN_E, ORIGIN_N = ll_to_utm32(ORIGIN_LAT, ORIGIN_LON)


def ll_to_local(lat: float, lon: float) -> tuple[float, float]:
    """Локальные координаты блокинга (X, Z): восток +X, север -Z, метры от начала."""
    e, n = ll_to_utm32(lat, lon)
    return e - ORIGIN_E, -(n - ORIGIN_N)
