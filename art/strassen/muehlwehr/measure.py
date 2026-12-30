"""Путь от рынка, задняя ось до середины моста."""

import json
import numpy as np
from west import ROUTE, WORK, BASE, MARKET, OCHSEN, ROOT
from lane import GRATES, gutter, sway, invert, PUDDLE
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
aprons.verify([floor, skin], aprons.WEST)
print(asset, "area", r.area.area, "sills", len(r.doors))
for f in [floor, skin]:
    errors = [abs(f.height([x, z]) - y) for x, z, y in r.doors]
    print("sills worst mm", max(errors) * 1000)
    assert max(errors) < 0.01
for key, area, name in [("marktplatz", MARKET, "Marktplatz"), ("ochsen_west", OCHSEN, "OchsenWest")]:
    neighbor = Model(project / "assets/city" / (key + ".glb"))
    seam = r.area.boundary.intersection(area.boundary)
    points = geo.get_coordinates(geo.segmentize(seam, 0.04))
    for layer, node in [(floor, "COL_" + name), (skin, "SM_" + name + "_LOD0")]:
        other = neighbor.floor(node, walkable_only=True)
        delta = max(abs(layer.height(p) - other.height(p)) for p in points)
        print(
            key, "seam m", round(seam.length, 3), "samples", len(points), "max mm", round(1000 * delta, 6)
        )
        assert delta < 0.001
for row in json.loads((ROOT / "art/schoental/city.json").read_text()):
    x, z, y = row["origin"]
    point = row.get("sill", [x, z])
    delta = max(abs(f.height(point) - y) for f in [floor, skin])
    print(row["id"], "sill mm", round(1000 * delta, 3))
    assert delta < 0.01
for layer in [floor, skin]:
    assert abs(layer.height([-117.5, -41.37]) - 0.23782) < 0.001
t = np.arange(19, r.stop - 5, 0.17)
for sign in [-1, 1]:
    a, b, c = [
        sample(skin, r.along(t) + r.normal(t) * (sway(t) + sign * 0.79 + offset)[:, None])
        for offset in [-0.17, 0, 0.17]
    ]
    print("rut mm", np.percentile((a + c - 2 * b) * 500, [10, 50, 90]))
for f in [floor, skin]:
    for k in GRATES:
        t = np.arange(k - 7, k + 0.01, 0.2)
        h = sample(f, gutter(t))
        print("gutter", k, round(h[0] - h[-1], 4), "back mm", round(np.diff(h).max() * 1000, 3))
        assert np.diff(h).max() < 0 and h[-1] > invert(k)
    t = np.arange(15, 231, 0.5)
    assert np.all(np.diff(invert(t)) < 0) and np.all(invert(t) + 0.16 < sample(f, gutter(t)))
end = 0.5 * (r.knots[-2] + r.length)
s = np.r_[np.arange(1.0, end - 0.001, 0.05), end]
# Загруженный воз обходит угол суконного дома ближе к ручью.
rear = r.along(s) + r.normal(s) * (0.52 * np.clip((8 - s) / 7, 0, 1) ** 2)[:, None]
heading = np.gradient(rear, axis=0)
yaw = np.unwrap(np.arctan2(heading[:, 1], heading[:, 0]))
turn = np.arctan(wagon.BASE * (np.interp(s + 0.5, s, yaw) - np.interp(s - 0.5, s, yaw)))
print("rear m", end - 1, "turn deg", np.rad2deg(max(abs(turn))))
assert max(abs(turn)) < STEER


def envelope(p, angle, steer):
    boxes, wheels = pose(p, angle, steer)
    for box in boxes[:2]:
        d = (box[3] - box[0]) / 2
        e = d * (1.2 / np.linalg.norm(d) - 1)
        box[:] = np.array(box) + [-e, -e, e, e]
    return [np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()]


poses = [envelope(p, angle, steer) for p, angle, steer in zip(rear, yaw, turn)]
trips.append(poses)
paths.append([asset, *r.along(np.r_[s[:-1:16], end]).tolist()])


def y(p):
    return (floor if r.area.covers(geo.Point(p)) else BASE).height(p)


def shot(key, p, q, dy=0.37):
    shots.append([asset + key, list(p), [q[0], y(q) + dy, q[1]], 54.0, y(p) + 1.65])


for sill, frame, _ in aprons.profiles(aprons.WEST):
    paths.append(["porch", *[(sill + frame @ [0, d]).tolist() for d in [2.4, 0.69]]])
paths.extend(
    [
        ["Schöntal", [-117.5, -36.7], [-117.5, -53]],
        [
            "Mauergasse",
            [-223, -0.54],
            [-222.6, 2.1],
            [-221.4, 18.55],
            [-220.13, 22.75],
            [-217.21, 28.7],
            [-212.7, 34.65],
            [-210.45, 37.22],
            [-205.4, 44.1],
        ],
    ]
)
poses = []
for z in np.arange(-36.0, -53.01, -0.05):
    poses.append(envelope(np.array([-117.5, z]), -np.pi / 2, 0))
trips.append(poses)
shot("markt", r.along(3)[0], r.along(23)[0], 0.72)
shot("stroh", [-143.3, -39.8], [-142.24, -41.71], 0.04)
shot("bogen", [-112.6, -33.95], [-118.9, -41.89], 1.45)
shot("blick", r.along(206)[0], r.along(228)[0], 4.7)
shot("hof", [-116, -34.2], [-118, -42.9], 1.61)
shot("weg", [-110, -36.1], [-130, -38.8], 1.06)
shot("rand", r.along(213)[0], PUDDLE, 0.08)
shot("graben", r.along(218.5)[0], gutter(221)[0], 0.09)
shot("huf", r.along(209)[0], r.along(212)[0], 0.06)
shot("mehl", r.along(106)[0], r.along(109)[0] - 1.34 * r.normal(109)[0], 0.11)
for key, u, v, h in [
    ("tor", r.stop - 18, r.stop + 7, 2.1),
    ("stein", r.stop - 3.54, r.stop + 0.78, 0.21),
    ("steg", r.stop + 4.4, r.stop + 18, 1.3),
]:
    shot(key, r.along(u)[0], r.along(v)[0], h)
movie = [[x, y([x, z]) + 1.65, z] for x, z in r.along(np.linspace(r.stop - 16, end, 96))]
(project / "travel.json").write_text(
    json.dumps(
        dict(
            paths=paths,
            wagon=trips,
            district="mill",
        )
    )
)
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
