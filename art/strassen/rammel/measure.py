"""Сопряжения, чистые подходы к дверям, уклон желоба и проезд."""

import json
import numpy as np
import shapely as geo
from route import ROAD, AREA, ADJOIN, WORK, DOORS, BASE, drive, STEPS
from lane import ditch
from road import Model, sample

project = WORK / "proj"
folder = project / "assets/city"
model = Model(folder / "rammelgasse.glb")
for a, b in [("SM_", "_LOD0"), ("COL_", "")]:
    layer = model.floor(a + "Rammelgasse" + b, walkable_only=True)
    for row in ADJOIN:
        seam = AREA.boundary.intersection(geo.Polygon(row["cut"]).boundary)
        if seam.length < 0.05:
            # При дробном конце общей кромки GEOS иногда возвращает только точку.
            seam = AREA.boundary.intersection(geo.Polygon(row["cut"]).boundary.buffer(0.000001))
        assert seam.length > 6
        points = geo.get_coordinates(geo.segmentize(seam, 0.04))
        other = Model(folder / (row["id"] + ".glb")).floor(a + row["asset"] + b, walkable_only=True)
        delta = max(abs(layer.height(p) - other.height(p)) for p in points)
        print(a, row["id"], "seam m", seam.length, len(points), "mm", 1000 * delta)
        assert delta < 0.001
    for p, q, y in DOORS:
        n = (q - p) / np.linalg.norm(q - p)
        pts = np.vstack(
            [np.linspace(p, q, 21) + np.array([-n[1], n[0]]) * v for v in np.linspace(-0.60, 0.60, 13)]
        )
        heights = sample(layer, pts)
        assert np.ptp(heights) < 0.018
        assert max(abs(layer.height(m) - y) for m in [p, q]) < 0.001
        if tuple(p) in STEPS:
            line, expected = STEPS[tuple(p)]
            diff = max(abs(sample(layer, line) - expected))
            print(a, p, "h", y, "step line error mm", 1000 * diff)
            assert diff < 0.0005
floor = layer
z = np.arange(3, 54.64, 0.148)
track = np.c_[ditch(z), z]
bed = sample(floor, track)
print(
    "bed",
    bed[[0, -1]],
    "worst uphill mm",
    -np.diff(bed).min() * 1000,
    "indices",
    np.where(np.diff(bed) < 0)[0][:16],
)
assert np.all(np.diff(bed) > 0)
for sign in [-1, 1]:
    bank = sample(floor, track + [0.34 * sign, 0])
    print("bank mm", 1000 * np.percentile((bank - bed)[7:-8], [0, 10, 50, 90]))
    assert np.min((bank - bed)[7:-8]) > 0.01
path = ROAD.along(np.linspace(0, ROAD.length, 141))
paths = [["Rammel", *path.tolist()]]
for a, b, h in DOORS:
    s = ROAD.locate(b[None, :])[0][0]
    paths.append(["sill", ROAD.along(s)[0].tolist(), b.tolist(), (0.37 * a + 0.63 * b).tolist()])
(project / "travel.json").write_text(json.dumps(dict(district="rammel", paths=paths, wagon=[drive()])))
views = []


def height(p):
    return (floor if geo.contains_xy(AREA, *p) else BASE).height(p)


def shot(key, x, z, u, v, dy=0.6, fov=57):
    views.append(["rammel-" + key, [x, z], [u, height([u, v]) + dy, v], fov, height([x, z]) + 1.65])


shot("tailor", 56.86, -6.39, 64.18, 1.27, 2.88, 61)
shot("north", 58.07, -5.34, 63.26, 2.74, 2.01, 62)
shot("fromsouth", 83.32, 55.66, 81.29, 47.55, 0.17, 54)
shot("cross", 82.1, 57.02, 82.04, 49.19, 0.05, 51)
shot("return", 83.67, 53.42, 81.79, 46.6, 0.19, 57)
shot("orchard", 81.03, 42.6, 77.01, 33.2, 0.36, 52)
shot("pear", 74.2, 25.9, 68.52, 20.18, 1.3, 67)
shot("market", 56.1, -5.58, 64.22, 1.23, 2.4, 61)
shot("film", 54.8, -6.14, 64, 0, 2.52, 66)
shot("gate", 57.75, -4.41, 62.9, 2.8, 1.42, 61)
shot("entry", 59.31, -2.36, 62.82, 5.3, 1.01, 62)
shot("corner", 60.22, 0.01, 62.07, 6.1, 0.78, 64)
shot("channel", 60.60, 3.98, 62.12, 8.52, 0.04, 57)
shot("feet", 61.22, 7.36, 61.78, 9.28, 0.16)
shot("bend", 62.58, 13.43, 68.56, 20.23, 0.56)
shot("doors", 67.43, 19.5, 73.75, 26.06, 0.64)
shot("arch", 76.86, 31.9, 81.1, 42.4, 0.51)
shot("south", 81.58, 61.05, 83.8, 52.67, 0.76, 63)
shot("back", 84.12, 59.86, 81.36, 51.57, 0.96, 60)
shot("end", 83.36, 56.82, 81.55, 48.9, 0.26, 58)
movie = [[x, height([x, z]) + 1.65, z] for x, z in ROAD.along(np.linspace(3, 72, 232))]
(project / "shots.json").write_text(json.dumps(dict(shots=views, movie=movie)))
