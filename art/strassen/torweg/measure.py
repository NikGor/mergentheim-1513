"""Путь от рынка, задняя ось до середины моста."""

import json
import numpy as np
from plan_roads import ROUTE, WORK, BASE, sway
from ground import CROSSINGS, river, water
from road import Model, sample, geo
from clearance import pose, wagon, STEER
import aprons

project = WORK / "proj"
paths = []
trips = []
shots = []
r = ROUTE
asset = r.asset
mesh = Model(project / "assets/city" / (asset.lower() + ".glb"))
floor = mesh.floor("COL_" + asset)
skin = mesh.floor("SM_" + asset + "_LOD0")
aprons.verify([floor, skin], [aprons.BATH])
print(asset, "area", r.area.area, "sills", len(r.doors))
for f in [floor, skin]:
    errors = [abs(f.height([x, z]) - y) for x, z, y in r.doors]
    print("sills worst mm", max(errors) * 1000)
    assert max(errors) < 0.01
t = np.arange(11, r.stop - 5, 0.17)
for sign in [-1, 1]:
    a, b, c = [
        sample(skin, r.along(t) + r.normal(t) * (sway(t) + sign * 0.79 + offset)[:, None])
        for offset in [-0.17, 0, 0.17]
    ]
    print("rut mm", np.percentile((a + c - 2 * b) * 500, [10, 50, 90]))
end = 0.5 * (r.knots[-2] + r.length)
s = np.r_[np.arange(1.0, end - 0.001, 0.05), end]
n = r.normal(s)
yaw = np.unwrap(np.arctan2(-n[:, 0], n[:, 1]))
turn = np.arctan(wagon.BASE * (np.interp(s + 0.5, s, yaw) - np.interp(s - 0.5, s, yaw)))
print("rear m", end - 1, "turn deg", np.rad2deg(max(abs(turn))))
assert max(abs(turn)) < STEER
poses = []
for p, angle, steer in zip(r.along(s), yaw, turn):
    boxes, wheels = pose(p, angle, steer)
    for box in boxes[:2]:
        d = (box[3] - box[0]) / 2
        e = d * (1.2 / np.linalg.norm(d) - 1)
        box[:] = np.array(box) + [-e, -e, e, e]
    poses.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
trips.append(poses)
paths.append([asset, *r.along(np.r_[s[:-1:16], end]).tolist()])


def y(p):
    return (floor if r.area.covers(geo.Point(p)) else BASE).height(p)


def shot(key, p, q, dy=0.37):
    shots.append([asset + key, list(p), [q[0], y(q) + dy, q[1]], 54.0, y(p) + 1.65])


for key, u, v, h in [
    ("weg", 26, 34, 0.5),
    ("tor", r.stop - 13, r.stop + 4, 2.4),
    ("stein", r.stop - 5, r.stop - 0.9, 0.2),
    ("steg", r.stop + 6, r.stop + 18, 1.0),
]:
    shot(key, r.along(u)[0], r.along(v)[0], h)
for i, z, width in CROSSINGS:
    x = river(i, z)
    paths.append([f"cross-{i}-{z}", [x - 1.22, z], [x + 1.22, z]])
    assert abs(floor.height([x, z]) - water(i, z) - 0.104) < 0.008
# От площади поперёк обоих мостков до прилавка и входа.
# Старт с площади в обоих направлениях. У прилавка сверху навес.
frame = aprons.ost.face(aprons.POTTER)
loop = [(-1.648, 7.3), (-1.648, 0.68), (0, 0.68), (0, 7.3)]
paths.append(["potter", *[(aprons.POTTER["origin"][:2] + frame @ [u, d]).tolist() for u, d in loop]])
for sill, frame, _ in aprons.profiles([aprons.BATH]):
    paths.append(["bath", *[(sill + frame @ [0, d]).tolist() for d in [1.95, 0.68]]])
shot("potter", [-7.60, 143.40], [0.5, 148.5], 1.22)
shot("market", [-8.23, 153.4], [-1.3, 143.5], 1.28)
shot("counter", [-6.78, 148.14], [0.5, 147.85], 0.90)
shot("bath", [-9.95, 166], [-16.35, 166.78], 1.60)
shot("scherben", [-22.4, 90.88], [-24.6, 91.3], 0.09)
shot("bach", [-16.1, 88.6], [-17.9, 92.9], 0.19)
shot("platz", [-3.0, 68.4], [-8.0, 98.0], 1.2)
movie = [[x, y([x, z]) + 1.65, z] for x, z in np.linspace([-6.45, 147.08], [-0.10, 147.51], 96)]
(project / "travel.json").write_text(json.dumps(dict(paths=paths, wagon=trips, district="gates")))
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
