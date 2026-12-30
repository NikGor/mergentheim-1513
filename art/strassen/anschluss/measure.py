"""Замеры выпущенного GLB, проезд к башне и пеший путь через рукав."""

import json
import numpy as np
from ground import BASE, WORK, CENTER, U, V, AREA, WALL, SILLS, axis, sample, channel, drift
from road import Model, geo
from clearance import pose, wagon, STEER

project = WORK / "proj"
folder = project / "assets/city"
ground = Model(folder / "ochsen_west.glb")
road = ground.floor("COL_OchsenWest")
skin = ground.floor("SM_OchsenWest_LOD0")
old = Model(folder / "ochsengasse.glb").floor("COL_Ochsengasse")
deck = Model(folder / "johanniter_steg.glb").floor("COL_JohanniterSteg")


def height(q):
    if AREA.covers(geo.Point(q)):
        return road.height(q)
    if -150 <= q[0] < -135:
        return old.height(q)
    return BASE.height(q)


print(
    "area m2",
    AREA.area,
    "door mm",
    [(key, round((h - height([x, z])) * 1000, 2)) for key, x, z, h in SILLS],
)
s = np.arange(-204.3, -150.19, 0.224)[22:-6]
bed = sample(road, np.c_[s, channel(s, axis)])
visible_bed = sample(skin, np.c_[s, channel(s, axis)])
assert np.max(np.diff(bed)) < 0 and np.max(np.diff(visible_bed)) < 0
print("gutter", len(s), "drop", bed[0] - bed[-1], "back mm", 1000 * np.max(np.diff(bed)))
for d in (-0.79, 0.79):
    z = axis(s) + drift(s) + d
    l, m, r = [sample(skin, np.c_[s, z + a]) for a in [-0.17, 0, 0.17]]
    print("rut mm", np.percentile((l + r - 2 * m) * 500, [10, 50, 90]))
# Сглаживание углов привязки L65 трёхметровым окном по ходу движения.
x = np.arange(-145.0, -198.5, -0.05)
z = np.mean([axis(x + dx) for dx in np.linspace(-1.6, 1.6, 65)], axis=0)
theta = np.unwrap(np.arctan2(np.gradient(z), np.gradient(x)))
a = np.arctan(wagon.BASE * np.gradient(theta) / np.hypot(0.05, np.gradient(z)))
print("steer", np.rad2deg(max(abs(a))))
assert max(abs(a)) < STEER
poses = []
for p, t, b in zip(np.c_[x, z], theta, a):
    boxes, wheels = pose(p, t, b)
    for box in boxes[:2]:
        d = (box[3] - box[0]) / 2
        e = d * (1.2 / np.linalg.norm(d) - 1)
        box[:] = np.array(box) + [-e, -e, e, e]
    poses.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
paths = [
    ["Ochsen", *np.c_[x, z][::15].tolist(), [-202.0, 45.55], [-205.4, 44.1], [-207.18, 43.57]],
    ["Mauer", *WALL.tolist()],
    ["Steg", [17.90, -86.85], [20.58, -86.85], [21.37, CENTER[1]], CENTER.tolist(), [29.75, CENTER[1]]],
]
for side in [-0.25, 0.25]:
    paths.append([str(side), *[list(CENTER + U * t + side * V) for t in [-2.0, 2.0]]])
(project / "travel.json").write_text(json.dumps(dict(paths=paths, wagon=[poses], district="west")))
shots = [
    ["turm", [-184.676, 44.069], [-208.0, 3.8, 44.0], 51.0],
    ["west", [-149.0, 49.9], [-165.0, 1.97, 45.4], 55.0],
    ["mauer", [-201.3, 48.2], [-208.0, 3.23, 43.8], 58.0],
    ["steg", [21.66, CENTER[1]], [25.69, 0.13, CENTER[1]], 60.0],
    ["ufer", [22.9, -82.44], [24.919, -0.30, CENTER[1]], 56.0],
    ["kirche", [27.58, CENTER[1]], [22.0, 0.22, CENTER[1]], 57.0],
]
for item in shots:
    item.append(height(item[1]) + 1.65)
movie = [[float(q), height([q, axis(q)]) + 1.65, float(axis(q))] for q in np.linspace(-175.0, -202.0, 96)]
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
print("deck width", np.ptp(deck.triangles[:, :, [0, 2]] @ V))
