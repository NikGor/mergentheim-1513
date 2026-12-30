"""Юго-восточный выезд. Две ветви канавы спускаются к одному выпуску над рвом."""

import json
import numpy as np
import shapely as geo
from east import HERE, ROUTE as r, BASE
from road import Mesh, border, sample, Surface
from ground import save
from kies import flake
from paving import passage

FILE = "art/strassen/weikersheim/Weikersheim.blend"
PUDDLE = np.array([160.55, -4.41])
WATER = 1.394
DRAIN = np.arange(20.0, 119.0, 0.25)
OUTLET = 38.0


def spill(t):
    return r.along(OUTLET)[0] + np.outer(offset(OUTLET) - t, r.normal(OUTLET)[0])


def offset(s):
    return -2.29 + 0.065 * np.sin(0.39 * s)


def sway(s):
    return 0.13 * np.sin(s * 0.37) + 0.067 * np.cos(s * 0.71)


def bed(mesh, rng):
    area = r.area
    edge = np.array(border(BASE, geo.segmentize(area, 0.41)))
    s = np.arange(10, r.stop + 10, 0.25)
    q, n = r.along(s), r.normal(s)
    cloud = []
    for d in [
        -3.1,
        -2.77,
        -2.59,
        -2.43,
        -2.29,
        -2.15,
        -1.99,
        -1.73,
        -1.45,
        -1.15,
        -0.96,
        -0.79,
        -0.62,
        -0.42,
        -0.19,
        0,
        0.19,
        0.42,
        0.62,
        0.79,
        0.96,
        1.15,
        1.63,
        2.1,
        2.93,
        4.2,
    ]:
        if -2.8 < d < -1.95:
            cloud.extend(q + n * (d + 2.29 + offset(s))[:, None])
        else:
            cloud.extend(q + n * (d + sway(s))[:, None] + rng.uniform(-0.02, 0.02, q.shape))
    for v in [-0.46, -0.24, 0, 0.24, 0.46]:
        t = OUTLET + v
        cloud.extend(r.along(t)[0] + np.outer(offset(t) - np.arange(0.1, 2.4, 0.1), r.normal(t)[0]))
    for x, z, h in r.doors:
        for a in [-0.45, -0.21, 0, 0.21, 0.45]:
            for b in [-0.49, -0.18, 0, 0.18, 0.49]:
                cloud.append([x + a, z + b])
    cloud.extend(PUDDLE + rng.uniform([-1.9, -1.15], [1.9, 1.15], (510, 2)))
    cloud.extend(rng.uniform(area.bounds[:2], area.bounds[2:], (20500, 2)))
    p = np.asarray(cloud)
    p = p[geo.contains_xy(area.buffer(-0.048), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.041)
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    x, z = p.T
    s, d = r.locate(p)
    # Уточнение проекции в скруглениях для монотонного дна лотка.
    for _ in range(5):
        n = r.normal(s)
        s += np.sum((p - r.along(s)) * np.c_[n[:, 1], -n[:, 0]], axis=1)
    d = np.sum((p - r.along(s)) * r.normal(s), axis=1)
    raw = sample(BASE, p)
    margin = np.clip(geo.distance(geo.points(p), area.boundary) / 0.52, 0, 1)
    noise = (
        0.46 * np.sin(1.93 * x - 0.79 * z)
        + 0.27 * np.cos(x * 0.94 + z * 2.7)
        + 0.27 * np.sin(0.87 * x + z * 0.51)
    )
    speck = rng.uniform(-1, 1, len(p))
    grade = np.interp(
        s,
        [14, 19, 25, 36, 45, 55, 66, 72, 78, 84, 96, 110, 117, 121.33, 128, 131.33],
        [
            1.29,
            1.327,
            1.334,
            1.266,
            1.237,
            1.359,
            1.505,
            1.566,
            1.799,
            1.979,
            2.089,
            2.258,
            2.364,
            2.456,
            2.607,
            2.69,
        ],
    )
    # Снять поперечный крен только на проезжей части. Бровка рва прежняя.
    crown = (
        np.clip((2.44 - abs(d)) / 0.94, 0, 1) * np.clip((s - 14) / 6, 0, 1) * np.clip((130 - s) / 4, 0, 1)
    )
    h = raw + crown * (grade + 0.018 * d - raw)
    openroad = np.clip((r.stop - s - 1.6) / 1.8, 0, 1)
    square = np.clip((1.22 - np.hypot((x - 155) / 11, (z + 10) / 8)) * 3 + 0.16 * noise, 0, 1)
    u = d - sway(s)
    trail = np.exp(-((u / (0.465 + 0.06 * noise)) ** 2)) * openroad
    rut = (
        np.exp(-(((abs(u) - 0.79) / 0.14) ** 2))
        * np.clip(0.77 + 0.21 * np.sin(0.52 * s) + 0.29 * noise, 0.22, 1)
        * openroad
    )
    h += openroad * (0.008 * noise + 0.003 * speck) - 0.017 * rut - 0.009 * trail
    # Вода к самому низкому месту у перелома откоса. Лоток переходит в откос.
    bottom = np.interp(
        s,
        [18, 26, 38, 46, 54, 67, 72, 78, 84, 99, 111, 121],
        [1.221, 1.098, 0.773, 0.878, 1.031, 1.157, 1.178, 1.539, 1.851, 1.982, 2.128, 2.315],
    )
    trench = (
        np.exp(-(((d - offset(s)) / 0.25) ** 2))
        * np.clip((s - 18) / 2, 0, 1)
        * np.clip((121 - s) / 2, 0, 1)
    )
    h += (bottom - h) * trench
    mouth = np.exp(-(((s - OUTLET) / 0.36) ** 2)) * np.clip((offset(s) - d) / 0.07, 0, 1)
    h += mouth * (0.773 + 0.031 * (d - offset(s)) - h)
    for a, b, y in r.doors:
        dist = np.hypot(x - a, z - b)
        h += (y - 0.004 - h) * np.clip((1.19 - dist) * 1.6, 0, 1)
    pool = (
        np.hypot((x - PUDDLE[0]) / 1.14, (z - PUDDLE[1] + 0.17 * (x - PUDDLE[0])) / 0.49)
        + 0.11 * speck
        + 0.21 * noise
    )
    h += (WATER + 0.054 * np.clip(pool - 1, -0.72, 0.75) - h) * np.clip((2.06 - pool) * 2, 0, 1)
    # У самой бровки сократить переход на исходную землю, сохраняя уклон.
    margin = np.maximum(margin, np.minimum(1, margin * 2.7) * mouth)
    h = raw + margin * (h - raw)
    top = h - 0.005 * rut * margin
    wetpool = np.clip(2 - pool, 0, 1)
    wet = 0.105 + 0.134 * noise + 0.08 * speck + 0.28 * rut + 0.69 * trench + 0.77 * wetpool - 0.12 * square
    tone = (
        1.0
        + 0.17 * noise
        + 0.09 * speck
        + 0.14 * square
        + 0.075 * trail
        - 0.14 * rut
        - 0.21 * trench
        - 0.22 * wetpool
    )
    wear = np.clip(
        np.c_[
            0.34 + 0.16 * noise - 0.14 * square + 0.17 * trail,
            0.035 + 0.03 * speck,
            wet,
            0.32 + 0.1 * trail,
        ],
        0,
        1,
    )
    piece = np.c_[np.clip(tone, 0.69, 1.23), np.full(len(x), 2.0)]
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.contains(area, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - area.area) < 1e-5, (sum(geo.area(tris)), area.area)
    ids = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, h]
    top = np.c_[p, top]
    for ix in ids:
        mesh.pair(pos[ix], "Earth", visible=top[ix], wear=wear[ix], piece=piece[ix])
    # Вода только в пределах чаши, без прямоугольной накладки на склон.
    for ix in ids[(pool[ids].min(axis=1) < 1.02) & (pool[ids].max(axis=1) < 1.99)]:
        mesh.add("Water", np.c_[p[ix], np.full(3, WATER)], "Bed")
    return Surface(top[ids][:, :, [0, 2, 1]])


def build():
    rng = np.random.default_rng(1526)
    rand = rng.uniform
    floor = Mesh()
    skin = bed(floor, rng)
    save(floor, r.asset, [0, 0, 0])
    rows = [
        dict(
            id="kapuziner",
            asset=r.asset,
            scene=r.asset,
            kind="street",
            cut=list(r.area.exterior.coords),
            blend=FILE,
            status="accepted",
            sills=r.doors,
            probes=[r.point.tolist(), [160, -8], [203, 29]],
        )
    ]
    gate = Mesh()
    passage(gate, r, skin, -2.24, 9.79)
    dust = Mesh()
    inner = r.area.buffer(-0.15)
    for _ in range(129):
        s = rand(17, 119)
        p = r.along(s)[0] + r.normal(s)[0] * rng.choice([-1, 1]) * rand(1.2, 2.77)
        for _ in range(rng.integers(3, 14)):
            q = p + rng.normal(0, [0.28, 0.32])
            if inner.contains(geo.Point(q)):
                flake(dust, skin, q, rand(0.023, 0.096), rng)
    # Отдельные группы следов на развилке, у лужи и вдоль торного хода.
    quad = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    for start in [17, 20, 24, 27, 34, 41, 57, 65, 68, 77, 85, 96, 99, 108, 111, 114]:
        shift = rand(-0.58, 0.65)
        for k in range(10):
            s = start + 0.42 * k + rand(-0.051, 0.051)
            n = r.normal(s)[0]
            p = r.along(s)[0] + n * (sway(s) + 0.128 * (-1) ** k + shift + rand(-0.078, 0.078))
            if rand() < 0.24 or not inner.contains(geo.Point(p)):
                continue
            a = rand(-0.44, 0.44)
            v = n * np.cos(a) + np.array([n[1], -n[0]]) * np.sin(a)
            xy = p + quad @ np.array([v, [v[1], -v[0]]]) * rand(0.081, 0.104)
            h = sample(skin, xy) + rand(-0.0004, 0.0021) + rand(-0.0012, 0.0007, 4)
            uv = [0.7578125, 0.0078125] + 0.1171875 * (quad + 1)
            dust.add("Sign", np.c_[xy, h], "Earth", (0, rand(0.39, 0.8), 0, 0.66), uv)
    for m, key, p in [(gate, "Tor", r.point), (dust, "Kies", r.along(68)[0])]:
        name = r.asset + key
        anchor = [*p, BASE.height(p)]
        save(m, name, anchor)
        rows.append(
            dict(
                id="kapuziner_" + key.lower(),
                asset=name,
                scene=name,
                kind="prop",
                points=[anchor],
                collision=False,
                distance=165,
                blend=FILE,
                status="accepted",
            )
        )
    (HERE / "city.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    build()
