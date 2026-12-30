"""Путь от Burgstraße, задняя ось до середины моста."""

import json
import numpy as np
from east import ROUTE, WORK, BASE
from lane import DRAIN, offset, sway, spill, OUTLET
from road import Model, sample, geo
from clearance import pose, wagon, STEER

project = WORK / "proj"
paths = []
trips = []
shots = []
r = ROUTE
asset = r.asset
mesh = Model(project / "assets/city" / (asset.lower() + ".glb"))
floor = mesh.floor("COL_" + asset)
skin = mesh.floor("SM_" + asset + "_LOD0")
print(asset, "area", r.area.area, "sills", len(r.doors))
for f in [floor, skin]:
    errors = [abs(f.height([x, z]) - y) for x, z, y in r.doors]
    print("sills worst mm", max(errors) * 1000)
    assert max(errors) < 0.01
t = np.arange(19, r.stop - 5, 0.17)
for sign in [-1, 1]:
    a, b, c = [
        sample(skin, r.along(t) + r.normal(t) * (sway(t) + sign * 0.79 + offset)[:, None])
        for offset in [-0.17, 0, 0.17]
    ]
    print("rut mm", np.percentile((a + c - 2 * b) * 500, [10, 50, 90]))
castle = Model(project / "assets/city/burggraben.glb").floor("COL_SchlossCourt")
for f in [floor, skin]:
    q = r.along(DRAIN) + r.normal(DRAIN) * offset(DRAIN)[:, None]
    h = sample(f, q)
    k = np.argmin(h)
    print(
        "drain",
        DRAIN[k],
        h[0],
        h[k],
        h[-1],
        "back mm",
        1000 * max(np.diff(h[: k + 1]).max(), -np.diff(h[k:]).min()),
    )
    assert DRAIN[k] == OUTLET and np.all(np.diff(h[: k + 1]) < 0) and np.all(np.diff(h[k:]) > 0)
    discharge = np.array(
        [(f if r.area.covers(geo.Point(p)) else castle).height(p) for p in spill(np.arange(0, 3.21, 0.1))]
    )
    print("outlet", discharge.round(4), "max rise mm", np.diff(discharge).max() * 1000)
    assert np.all(np.diff(discharge) < 0)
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


shot("platz", [154.6, -8.22], [177.0, 2.8], 1.22)
shot("markt", [158.9, -8.6], [211.0, 38.0], 0.28)
shot("weg", [161.7, -8.9], [223.0, 51.0], 0.51)
shot("rand", [157.9, -6.9], [160.5, -4.41], 0.17)
shot("graben", r.along(35)[0], spill([0.3])[0], 0.28)
shot("huf", r.along(97)[0], r.along(100)[0], 0.06)
for key, u, v, h in [
    ("tor", r.stop - 18, r.stop + 7, 2.1),
    ("stein", r.stop - 3.54, r.stop + 0.78, 0.21),
    ("steg", r.stop + 4.4, r.stop + 18, 1.3),
]:
    shot(key, r.along(u)[0], r.along(v)[0], h)
movie = [[x, y([x, z]) + 1.65, z] for x, z in r.along(np.linspace(r.stop - 16, end, 96))]
(project / "travel.json").write_text(json.dumps(dict(paths=paths, wagon=trips, district="gates")))
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
