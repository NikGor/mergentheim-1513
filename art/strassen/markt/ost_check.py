"""Стыки по обоим слоям, пороги и маршруты на экспортированных моделях."""

import json
import os
from pathlib import Path
import numpy as np
import shapely as geo
from platz import HERE, Model, WORK, ost, river
from clearance import pose

project = WORK / "proj"
folder = project / "assets/city"
output = Path(os.getenv("MARKT_OUTPUT", HERE))
rows = json.loads((output / "city.json").read_text()) + [
    ost.BURG,
    json.loads((HERE.parent / "hader/city.json").read_text())[0],
]
areas = [geo.Polygon(row["cut"]) for row in rows]
models = [Model(folder / (r["id"] + ".glb")) for r in rows]
for prefix, suffix in [("SM_", "_LOD0"), ("COL_", "")]:
    layers = [m.floor(prefix + r["asset"] + suffix, walkable_only=True) for r, m in zip(rows, models)]
    for i, j in [(0, 1), (1, 2), (0, 2), (0, 3)]:
        seam = areas[i].boundary.intersection(areas[j].boundary)
        points = geo.get_coordinates(geo.segmentize(seam, 0.04))
        delta = max(abs(layers[i].height(q, 0.001) - layers[j].height(q, 0.001)) for q in points)
        print(
            prefix, rows[i]["id"], rows[j]["id"], round(seam.length, 3), len(points), "max mm", 1000 * delta
        )
        assert delta < 0.001
    for name, p, top, expected in ost.steps():
        heights = np.array([layers[int(p[0, 0] > 17)].height(q) for q in p])
        rise = 1000 * (top - heights)
        print(prefix, name, "step mm", min(rise), max(rise), "diff", max(abs(expected - rise)))
        assert min(rise) > 15 and max(rise) < 90 and max(abs(rise - expected)) < 3
    x, z, h = ost.INN["origin"]
    assert abs(layers[0].height([x, z]) - h) < 0.001
    for _, z, d in ost.CROSSINGS:
        # Середина каждой плахи. Между плахами есть открытые щели до дна ручья.
        count = round(d / 0.216)
        spans = []
        for t in z + ((np.arange(count) + 0.5) / count - 0.5) * d:
            line = np.c_[river(1, t) + np.linspace(-0.46, 0.46, 21), np.full(21, t)]
            spans.append(np.ptp([layers[0].height(q) for q in line]))
        print(prefix, "crossing", z, "boards", count, "max mm", 1000 * max(spans))
        assert max(spans) < 0.035

paths = [
    ["Draper", [13, 6.1], [18.2, 6.1], [22, 5.63], [25.18, 5.76]],
    ["Cart", [10, 23.58], [14, 24.3], [17.31, 24.94]],
    ["Skillet", [10.1, 28.46], [13.46, 28.46], [16.47, 28.75]],
    ["Krone", [6, 40.08], [10.76, 40.6], [13.72, 40.86]],
    ["Gast", [8.44, 40.35], [11.99, 40.74], [13.73, 42.57]],
    ["Rein", [6.7, 40.25], [11.41, 40.76], [11.67, 43.53], [10.96, 47.73], [12.52, 49.94]],
    ["Stall", [4.8, 52], [9.4, 52], [12.5, 50]],
    ["Burg", [20, 1], [20, 5.37], [19.1, 12], [17.42, 19.5], [16.22, 23]],
]
trips = []
# Выезд задней оси от ворот на запад. Дышло вперёд, без разворота в воротах.
for a, b in [
    ([13.14, 40.81], [4.4, 39.96]),
    ([11.46, 51.58], [3.3, 52.46]),
    ([16.64, 24.82], [8.65, 23.2]),
]:
    yaw = np.arctan2(*(np.subtract(b, a)[::-1]))
    trip = []
    for p in np.linspace(a, b, 1 + int(np.ceil(np.linalg.norm(np.subtract(b, a)) / 0.05))):
        boxes, wheels = pose(p, yaw, 0)
        for box in boxes[:2]:
            d = (box[3] - box[0]) * 0.5
            e = d * (1.2 / np.linalg.norm(d) - 1)
            box[:] = np.array(box) + [-e, -e, e, e]
        for x, z in wheels:
            if abs(x - river(1, z)) < 0.43:
                assert any(abs(z - mid) < width / 2 for _, mid, width in [*ost.CROSSINGS, (1, 52, 3.2)])
        trip.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
    trips.append(trip)
(project / "travel.json").write_text(json.dumps(dict(district="east", paths=paths, wagon=trips)))
shots = []


def shot(name, x, z, u, v, h=1.5, fov=56):
    shots.append([name, [x, z], [u, h, v], fov, layers[0].height([x, z]) + 1.65])


shop = next(r for r in ost.HOMES if r["asset"] == "Draper")
a = shop["origin"][:2] + ost.face(shop) @ [18.9, 5.51]
b = shop["origin"][:2] + ost.face(shop) @ [6.11, -4.99]
shot("corner", *a, *b, 4.76, 47)
shot("east", 5.5, 33.5, 16.3, 39.4, 2.7, 63)
shot("north", 11.6, 20.7, 15.95, 32, 1.67)
shot("south", 7.36, 44.1, 15.4, 30.5, 2.32, 61)
shot("bend", 7.05, 36.9, 14.4, 42, 1.75, 62)
shot("row", 3.3, 25.54, 16.3, 31.12, 2.78, 62)
shot("gate", 8.13, 39.96, 14.7, 41.8, 1.23)
shot("cook", 14.75, 28.49, 16.2, 30.04, 0.29)
shot("drip", 11.39, 46.6, 12.67, 50.4, 0.42)
shot("cloth", 15.49, 5.79, 25.77, 6.54, 1.95)
shot("side", 9.44, 22.07, 17.1, 28.81, 1.43)
movie = [[x, layers[0].height([x, z]) + 1.65, z] for x, z in np.linspace([6, 39.96], [13.84, 40.84], 96)]
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
