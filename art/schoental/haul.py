"""Две отдельные подачи воза из Mülwergasse. Шарнир и размеры упряжи общие с K2."""

import math
import sys
import numpy as np
from shapely import LineString, Point, box, distance
from hof import HERE, site, court, yard, drive, pressure, bay

sys.path.append(str(HERE.parent / "steinhaus_k2"))
from route import envelope, side, unit

axis = drive["path"][0][0]
width = drive["width"]
# Площадка перед западной дверью погреба. Склон и щёки не должны попасть под колесо.
apron = box(-106.0, -60.25, -103.8, -56.52)
press_gate = LineString([(-124.56, -66.00), (-124.56, -62.6)])
wall = site.difference(box(axis - width / 2, -55, axis + width / 2, -37)).union(
    bay.difference(press_gate.buffer(0.9, cap_style="flat"))
)
blocks = dict(
    wall=wall,
    cellar=apron,
    fence=court.boundary.difference(site.buffer(0.47)),
    press=Point(pressure["at"]).buffer(pressure["radius"]),
)
for f in yard["fixtures"]:
    if f["type"] != "press":
        blocks[f["type"]] = Point(f["at"]).buffer(f["radius"])


def path(direction, start, radius, angle=90.0):
    """Поворот по следу задней оси, 3,5 см между соседними отсчётами. X/Z."""
    north = np.array([0.0, -1.0])
    for z in np.linspace(-36, start, math.ceil((-36 - start) / 0.035) + 1):
        yield (axis, z), north, north
    a = np.array([axis, start])
    for k in np.linspace(0, 2.08 / radius, 32):
        yield a, north, unit(north + direction * k * side(north))
    end = math.radians(angle)
    for t in np.linspace(0, end, math.ceil(radius * end / 0.035) + 1):
        h = np.array([direction * math.sin(t), -math.cos(t)])
        rear = a + radius * np.array([direction * (1 - math.cos(t)), -math.sin(t)])
        yield rear, h, unit(h + direction * 2.08 / radius * side(h))
    for k in np.linspace(2.08 / radius, 0, 32):
        yield rear, h, unit(h + direction * k * side(h))


def test(args):
    sweep = envelope(path(*args))
    print("rear", list(path(*args))[-1][0])
    for name, p in sweep.items():
        d, what = min((distance(p, g).min(), key) for key, g in blocks.items())
        print(name, len(p), round(float(d), 3), what, "end", p[-1].centroid)
        assert d >= 0.099


if __name__ == "__main__":
    test((1, -53.0, 5.5))
    test((-1, -55.975, 5.5, 40))
