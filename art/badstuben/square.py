"""Стенд Wette с настоящей землёй улицы, кромкой пруда, мостками и корзиной."""

import json, sys
from pathlib import Path
from math import hypot, sin, cos, radians
import numpy as np
from layout import ROOT, UPPER as b, POND_WALK, WAGON

sys.path.insert(0, str(ROOT / "art/buergerhaeuser/relief"))
from approach import floor, at, assemble
from sun import sun
from shapely import Polygon, LineString, MultiPoint

here = Path(__file__).resolve().parent
city, out = map(Path, sys.argv[1:])
studio = out.parent / "studio"
rows = []


def read(f):
    return json.loads(Path(f).read_text())


def link(path, row):
    target = studio / (row["asset"] + ".glb")
    if target.is_symlink():
        target.unlink()
    target.symlink_to(path.resolve(strict=True))
    rows.append(row)


spec = read(out / "Oberbad.json")
pose = read(out / "placement.json")
link(out / "game/Oberbad.glb", pose)
base = assemble.Model(ROOT / "game/assets/stadt.glb")
earth = base.floor(assemble.GROUND)
local = out.parent / "road"
road = floor(local / "Hafner.glb")
for f in local.glob("Hafner*.glb"):
    link(f, dict(asset=f.stem, kind="terrain"))

foot = Polygon([b.world(x, y) for x in [-10.7, 10.7] for y in [0, b.depth]]).convex_hull
lane = LineString(POND_WALK).buffer(0.47, cap_style=2)
wagon = LineString(WAGON).buffer(3.65 / 2, cap_style=2)
print("CLEAR building", foot.distance(lane), foot.distance(wagon))
assert foot.distance(lane) > 0.90 and foot.distance(wagon) > 0.54
roadcut = Polygon(read(ROOT / "art/strassen/torweg/city.json")[0]["cut"])
lake = Polygon(read(ROOT / "art/strassen/wette.json")["cut"])
contour = roadcut.union(lake)
for r in read(city / "manifest.json")["items"]:
    if r["id"] in ("gate_south", "curtain_oberost", "curtain_oberwest"):
        link(city / (r["id"] + ".glb"), r)
    if r["id"] == "wette_bed":
        link(city / "wette_bed.glb", r)
    if r["id"] not in ("gear_schandkorb", "gruen_wetteedge", "gruen_wettepool"):
        continue
    pt = r["points"][0]
    x, z, y, angle, scale = pt
    assert scale == 1
    d = radians(angle)
    f = city / (r["id"] + ".glb")
    link(f, dict(r, origin=[x, z, y], front=[sin(d), cos(d)]))
    model = assemble.Model(f)
    for k in model.nodes:
        if not k.endswith("LOD0"):
            continue
        p = np.concatenate([v for v, _, _ in model.triangles(k)])[:, [0, 2]]
        pts = p @ np.array([[cos(d), -sin(d)], [sin(d), cos(d)]]) + [x, z]
        near = MultiPoint(pts).convex_hull
        print("CLEAR", k, round(near.distance(foot), 3), round(near.distance(lane), 3))
        assert not near.intersects(foot)
# Маска земли замыкается за кромкой пруда.
faces = []
for v, n, f in base.triangles(assemble.GROUND):
    v, n, f = assemble.trim_ground(v, n, f, contour, {})
    points = v[f]
    xy = points[:, :, [0, 2]]
    points = points[((xy.min(1) < [32, 204]) & (xy.max(1) > [-61, 113])).all(1)]
    points[:, :, 1] -= 0.004
    faces.extend(points[:, ::-1].reshape(-1, 3).round(5).tolist())
relief = ROOT / "art/buergerhaeuser/relief"
for row in read(relief / "plots.json"):
    if "origin" not in row:
        continue
    q = row["origin"]
    if row["status"] != "accepted" or hypot(q[0] + 17, q[1] - 162) > 37:
        continue
    front = assemble.unit(np.subtract(row["street"], q[:2]))
    link(relief / (row["asset"] + ".glb"), dict(row, front=front.tolist()))


def eye(p):
    return [p[0], at([road, earth], p) + 1.65, p[1]]


spots = dict(
    pond=(-5.6, 138.6),
    bend=(-7.4, 143.5),
    close=(-6.91, 150.46),
    court=(-3.44, 160.4),
    end=(-12.0, 139.5),
    far=(-4.0, 173.6),
    door=b.world(7.46, -3.96),
    fire=b.world(-4.77, -4.23),
    upper=b.world(3.62, -6.19),
    side=(-22.73, 154.65),
    corner=b.world(10.98, -3.14),
    wood=b.world(-7.13, -2.36),
)
(studio / "series.json").write_text(
    json.dumps(
        dict(
            rows=rows,
            boxes={"Boden_Stadt": faces},
            plots={b.key: spec},
            sun={h: sun(h)["direction"] for h in (11, 18)},
            spots={k: eye(p) for k, p in spots.items()},
        )
    )
)
