"""Путь от рынка, задняя ось до середины моста."""

import json
import numpy as np
from north import ROUTE, WORK, BASE, MARKET, BANK, CHANNELS
from lane import position, move, POND
from road import Model, sample, geo, Surface
from clearance import pose, wagon, STEER

project = WORK / "proj"
paths = []
trips = []
shots = []
r = ROUTE
asset = r.asset
mesh = Model(project / "assets/city" / (asset.lower() + ".glb"))
floor = mesh.floor("COL_" + asset)
skin = mesh.floor("SM_" + asset + "_LOD0", walkable_only=True)
print(asset, "area", r.area.area, "sills", len(r.doors))
for f in [floor, skin]:
    errors = [abs(f.height([x, z]) - y) for x, z, y in r.doors]
    print("sills worst mm", max(errors) * 1000)
    assert max(errors) < 0.01
for key, area, name in [("marktplatz", MARKET, "Marktplatz"), ("johanniter_ufer", BANK, "JohanniterUfer")]:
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
# Четвёртая сторона примыкания под плитами K2 повторяет исходный рельеф.
landing = Model(project / "assets/city/leder_ufer.glb")
bank = Model(project / "assets/city/johanniter_ufer.glb")
for prefix, suffix in [("COL_", ""), ("SM_", "_LOD0")]:
    apron = landing.floor(prefix + "LederUfer" + suffix)
    neighbor = bank.floor(prefix + "JohanniterUfer" + suffix, walkable_only=True)
    delta = max(
        abs(apron.height([25.749, z]) - neighbor.height([25.749, z])) for z in np.linspace(-88, -81.6, 161)
    )
    print("K2 east bank mm", delta * 1000)
    assert delta < 0.001
# Уклон проверять на треугольниках отражающей поверхности, в том числе под крышками.
node = "SM_" + asset + "_LOD0"
water = Surface(
    np.concatenate(
        [
            v[f]
            for batch, (v, _, f) in zip(mesh.batches(node), mesh.triangles(node))
            if mesh.data["materials"][batch["material"]]["name"] == "MAT_Water"
        ]
    )
)
for key, line in CHANNELS.items():
    p = position(line, np.arange(0, line.length, 0.1))
    p = p[geo.contains_xy(r.area.buffer(-0.02), *p.T)]
    h = sample(water, p)
    print(key, "water samples", len(h), "start/end", h[0], h[-1], "min drop mm", -np.diff(h).max() * 1000)
    assert np.all(np.diff(h) < 0)
for label, t in [("Gänsmarkt", np.arange(141, 165, 0.18)), ("Hadergasse", np.arange(177, 240, 0.18))]:
    for sign in [-1, 1]:
        a, b, c = [
            sample(skin, r.along(t) + r.normal(t) * (move(t) + sign * 0.79 + offset)[:, None])
            for offset in [-0.2, 0, 0.2]
        ]
        print(label, "rut mm", np.percentile((a + c - 2 * b) * 500, [10, 50, 90]))
end = 0.5 * (r.knots[-2] + r.length)
s = np.r_[np.arange(1.0, end - 0.001, 0.05), end]
# В длинном повороте у Spital задняя ось выходит ближе к ручью.
rear = r.along(s) + r.normal(s) * np.exp(-(((s - 104) / 7) ** 2))[:, None] * 0.96
# За колодцем SM_well_01 вернуться от ручья на ось скотопрогона.
rear -= r.normal(s) * np.exp(-(((s - 153) / 8) ** 2))[:, None] * 1.07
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


paths.append(["Johanniter", [22.1, -81.9], [21.87, -84.594244], [24.919, -84.594244], [29.75, -84.594244]])
shot("markt", r.along(7)[0], r.along(28)[0], 1.28)
shot("leder", r.along(51)[0], r.along(66)[0], 1.62)
shot("stegk2", [21.5, -82.4], [27.5, -85.35], 0.65)
shot("hof", [22, -78], [26.8, -87], 2.65)
shot("gans", [-14.3, -158.3], [-21.5, -148.3], 0.1)
shot("feder", [-22, -155.8], POND, 0.08)
shot("platz", [-15.6, -148], [-20.5, -155], 0.05)
shot("spital", [-18, -150], [-9, -132], 1.0)
shot("trieb", r.along(187)[0], r.along(195)[0], 0.09)
shot("paar", r.along(229)[0], r.along(230.3)[0], 0.02)
shot("torweg", r.along(225)[0], r.along(256)[0], 6.1)
shot("marktgans", [-23.5, -154.8], [-17, -148], 0.04)
shot("huf", r.along(214)[0], r.along(216.5)[0], 0.04)
shot("rind", r.along(227)[0], r.along(230)[0], 0.04)
shot("blick", r.along(233)[0], r.along(256)[0], 3.15)
shot("rost", [-221.7, -1.02], [-223.87, -2.49], 0.07)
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
            district="north",
        )
    )
)
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
