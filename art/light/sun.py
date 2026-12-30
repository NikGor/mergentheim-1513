"""Geometric sun at local apparent time. Angles in degrees, east positive."""
import json
from datetime import date
from math import asin, atan2, cos, degrees, radians, sin, tan
from pathlib import Path
import sys

LAT = radians(49.49)
LON = 9.77
HOURS = (9, 11, 14, 16)
# Julian 1513-07-19 and proleptic Gregorian 1513-07-29, noon JD.
Y = 1513 + 4800
NOON = 19 + (153 * (7 - 3) + 2) // 5 + 365 * Y + Y // 4 - 32083
assert NOON == date(1513, 7, 29).toordinal() + 1721425


def ephemeris(jd):
    """Meeus ch. 25, low precision, and equation of time as in NOAA."""
    t = (jd - 2451545) / 36525
    mean = radians((280.46646 + t * (36000.76983 + .0003032 * t)) % 360)
    anomaly = radians(357.52911 + t * (35999.05029 - .0001537 * t))
    e = .016708634 - t * (.000042037 + .0000001267 * t)
    centre = ((1.914602 - t * (.004817 + .000014 * t)) * sin(anomaly)
              + (.019993 - .000101 * t) * sin(2 * anomaly) + .000289 * sin(3 * anomaly))
    node = radians(125.04 - 1934.136 * t)
    lon = mean + radians(centre - .00569 - .00478 * sin(node))
    arc = 21.448 - t * (46.815 + t * (.00059 - .001813 * t))
    tilt = radians(23 + (26 + arc / 60) / 60 + .00256 * cos(node))
    y = tan(.5 * tilt)**2
    eq = (y * sin(2 * mean) - 2 * e * sin(anomaly)
          + 4 * e * y * sin(anomaly) * cos(2 * mean)
          - .5 * y**2 * sin(4 * mean) - 1.25 * e**2 * sin(2 * anomaly))
    return asin(sin(tilt) * sin(lon)), 4 * degrees(eq)


def sun(hour):
    jd = NOON + (hour - 12) / 24
    for _ in range(3):
        decl, eq = ephemeris(jd)
        jd = NOON + ((hour - 12) * 60 - 4 * LON - eq) / 1440
    h = radians(15 * (hour - 12))
    east = -cos(decl) * sin(h)
    north = cos(LAT) * sin(decl) - sin(LAT) * cos(decl) * cos(h)
    up = sin(LAT) * sin(decl) + cos(LAT) * cos(decl) * cos(h)
    az = degrees(atan2(east, north)) % 360
    return dict(alt=degrees(asin(up)), az=az, dec=degrees(decl), eot=eq,
                direction=[east, up, -north])


if __name__ == "__main__":
    print(f"Julian day at noon UT {NOON}")
    for hour in range(5, 20):
        data = sun(hour)
        print(f"{hour:02d}:00  {data['alt']:5.2f}°  {data['az']:6.2f}°  "
              f"δ {data['dec']:6.3f}°  E {data['eot']:5.2f} min")
    late = sun(16+35/60)
    print(f"House 13  16:35  {late['alt']:.6f}°  {late['az']:.6f}°  (geographic north)")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps({h: sun(h) for h in HOURS}))
