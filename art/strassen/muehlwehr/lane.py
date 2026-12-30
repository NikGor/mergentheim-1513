"""Мельничный выезд. Короткие лотки сбрасывают воду в закрытый западный сток."""

import json
import numpy as np
import shapely as geo
from west import HERE, ROUTE as r, BASE
from road import Mesh, border, sample, Surface
from ground import save
from kies import flake
import aprons
from paving import passage

FILE = "art/strassen/muehlwehr/Muehlwehr.blend"
PUDDLE = r.along(216)[0] - 1.71 * r.normal(216)[0]
WATER = BASE.height(PUDDLE) - 0.013
GRATES = [23, 45, 68, 93, 125, 148, 174, 197, 221]


def offset(s):
    return 2.15 + 0.065 * np.sin(0.39 * s)


def gutter(t):
    return r.along(t) + r.normal(t) * np.atleast_1d(offset(t))[:, None]


def invert(t):
    return -0.45 - 0.0015 * t


def bottom(t, end):
    return BASE.height(gutter(end - 7)[0]) - 0.031 - 0.005 * (t - end + 7)


def sway(s):
    return 0.13 * np.sin(s * 0.37) + 0.067 * np.cos(s * 0.71)


def bed(mesh, rng):
    area = r.area
    edge = np.array(border(BASE, geo.segmentize(area, 0.41)))
    s = np.arange(2, r.stop + 10, 0.34)
    q, n = r.along(s), r.normal(s)
    cloud = []
    for end in GRATES:
        t = np.arange(end - 8, end + 0.81, 0.2)
        for v in [-0.48, -0.29, -0.15, 0, 0.15, 0.29, 0.48]:
            cloud.extend(gutter(t) + r.normal(t) * v)
    for d in [
        -3.1,
        -2.36,
        -1.68,
        -1.15,
        -0.94,
        -0.79,
        -0.64,
        -0.42,
        -0.19,
        0,
        0.19,
        0.42,
        0.64,
        0.79,
        0.94,
        1.15,
        1.58,
        2.13,
        2.79,
    ]:
        cloud.extend(q + n * (d + sway(s))[:, None] + rng.uniform(-0.015, 0.015, q.shape))
    for x in [-1.23, -0.96, -0.79, -0.62, 0, 0.62, 0.79, 0.96, 1.23]:
        cloud.extend([[-117.5 + x, z] for z in np.arange(-45.94, -36, 0.19)])
    for x, z, h in r.doors:
        for a in [-0.45, -0.21, 0, 0.21, 0.45]:
            for b in [-0.49, -0.18, 0, 0.18, 0.49]:
                cloud.append([x + a, z + b])
    cloud.extend(PUDDLE + rng.uniform([-1.9, -1.15], [1.9, 1.15], (510, 2)))
    cloud.extend(rng.uniform(area.bounds[:2], area.bounds[2:], (23200, 2)))
    p = np.asarray(cloud)
    p = p[geo.contains_xy(area.buffer(-0.048), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.041)
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    p, speck = aprons.grid(p, rng, aprons.WEST)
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
    h = raw.copy()
    openroad = np.clip((r.stop - s - 1.6) / 1.8, 0, 1)
    # Сухие россыпи у мест разгрузки. В выбоинах перед воротами почти смыты.
    flour = np.zeros_like(s)
    for a, b in [
        (27, -1.66),
        (55, 1.21),
        (91, -1.86),
        (109, -1.34),
        (134, 1.34),
        (168, -1.74),
        (205, 1.39),
        (218, -0.48),
    ]:
        flour = np.maximum(
            flour,
            np.exp(-(((s - a) / 1.59) ** 2) - ((d - b + 0.31 * noise) / 0.62) ** 2)
            * np.clip(0.77 + 0.49 * speck + 0.42 * noise, 0, 1),
        )
    queue = np.exp(-(((s - 218) / 6) ** 2) - (d / 2.2) ** 4)
    u = d - sway(s)
    trail = np.exp(-((u / (0.465 + 0.06 * noise)) ** 2)) * openroad
    rut = (
        np.exp(-(((abs(u) - 0.79) / 0.123) ** 2))
        * np.clip(0.77 + 0.21 * np.sin(0.52 * s) + 0.29 * noise, 0.22, 1)
        * openroad
    )
    turn = np.clip((-z - 36.5) / 1.27, 0, 1) * np.clip((z + 46) / 0.65, 0, 1)
    rut = np.maximum(rut, turn * np.exp(-(((abs(x + 117.5) - 0.79) / 0.122) ** 2)))
    h += (
        openroad * (0.009 * noise + 0.004 * speck)
        - 0.034 * rut
        - 0.009 * trail
        + queue * (0.013 * noise + 0.011 * speck)
    )
    trench = np.zeros_like(s)
    for end in GRATES:
        shape = np.exp(-(((d - offset(s)) / 0.257) ** 2)) * np.clip(
            np.minimum(s - end + 8, (end + 0.79 - s) * 2.6), 0, 1
        )
        h += shape * (bottom(s, end) - h)
        trench += shape
    for a, b, y in r.doors:
        dist = np.hypot(x - a, z - b)
        h += (y - 0.004 - h) * np.clip((1.19 - dist) * 1.6, 0, 1)
    pool = (
        np.hypot((x - PUDDLE[0]) / 1.14, (z - PUDDLE[1] + 0.17 * (x - PUDDLE[0])) / 0.49)
        + 0.11 * speck
        + 0.21 * noise
    )
    h += (WATER + 0.054 * np.clip(pool - 1, -0.72, 0.75) - h) * np.clip((2.06 - pool) * 2, 0, 1)
    # Стык с собственной подсыпкой двора мастера K3 (+21 мм).
    apron = np.clip((1.57 - abs(x + 117.5)) * 5, 0, 1) * np.clip((-z - 40.64) / 0.73, 0, 1)
    h += (raw + 0.021 - 0.013 * rut - h) * apron
    h = raw + margin * (h - raw)
    top = h - 0.005 * rut * margin
    aprons.shape(p, h, top, aprons.WEST)
    wetpool = np.clip(2 - pool, 0, 1)
    wet = (
        0.245
        + 0.134 * noise
        + 0.08 * speck
        + 0.28 * rut
        + 0.69 * trench
        + 0.77 * wetpool
        + 0.29 * queue
        - 0.54 * flour
    )
    tone = (
        1.0
        + 0.17 * noise
        + 0.09 * speck
        + 0.63 * flour
        - 0.13 * queue
        + 0.075 * trail
        - 0.14 * rut
        - 0.21 * trench
        - 0.22 * wetpool
    )
    wear = np.clip(
        np.c_[
            0.34 + 0.16 * noise - 0.3 * flour + 0.17 * trail,
            0.035 + 0.03 * speck,
            wet,
            0.32 + 0.1 * trail + 0.68 * flour,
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


def drains(mesh, skin):
    # Накрытый жёлоб под улицей. Над каждым приёмником поперечные дубовые бруски.
    ts = np.arange(15, 231, 0.5)
    q = gutter(ts)
    n = r.normal(ts)
    prior = first = np.c_[q - 0.12 * n, invert(ts)]
    for a, b in [(0.12, 0.0), (0.12, 0.16), (-0.12, 0.16), (-0.12, 0.0)]:
        pts = first if b == 0 and a < 0 else np.c_[q + a * n, invert(ts) + b]
        for j in range(len(ts) - 1):
            mesh.add("Oak_Old", [prior[j], prior[j + 1], pts[j + 1], pts[j]], "Board")
        prior = pts
    for t in GRATES:
        c = gutter(t)[0]
        n = r.normal(t)[0]
        f = np.array([n[1], -n[0]])

        # Отметка боковых брусьев следует грунту по краям лотка.
        def rim(i, j):
            a = skin.height(c + f * i - n * 0.31)
            b = skin.height(c + f * i + n * 0.31)
            return a + (b - a) * (0.5 + j / 0.62) - 0.008

        def timber(i, j, l, w, depth):
            xy = c + np.outer(np.array([-l, l, l, -l]) + i, f) + np.outer(np.array([-w, -w, w, w]) + j, n)
            top = np.c_[xy, [rim((p - c) @ f, (p - c) @ n) - depth for p in xy]]
            foot = top - [0, 0, 0.098 if depth == 0 else 0.043]
            mesh.add("Oak_Old", top, "Board", (0.28, 0.11, 0.44, 0.37), piece=(1.04, 2.2))
            for k in range(4):
                face = np.array([foot[k - 1], foot[k], top[k], top[k - 1]])
                mesh.add("Oak_Old", face, "Board", (0.51, 0.08, 0.72, 0.47), face[:, [k % 2, 2]])

        for j in [-0.27, 0.27]:
            timber(0, j, 0.53, 0.052, 0)
        for i in [-0.482, 0.482]:
            timber(i, 0, 0.048, 0.218, 0)
        for i in np.linspace(-0.405, 0.405, 9):
            timber(i, 0, 0.026, 0.219, 0.006)


def build():
    rng = np.random.default_rng(1526)
    rand = rng.uniform
    floor = Mesh()
    skin = bed(floor, rng)
    save(floor, r.asset, [0, 0, 0])
    rows = [
        dict(
            id="muehlwehr",
            asset=r.asset,
            scene=r.asset,
            kind="street",
            cut=list(r.area.exterior.coords),
            blend=FILE,
            status="accepted",
            sills=r.doors,
            probes=[r.point.tolist(), [-117.5, -38], [-43, -29]],
        )
    ]
    gate = Mesh()
    passage(gate, r, skin, -2.24, 9.18)
    dust = Mesh()
    inner = r.area.buffer(-0.15)
    for _ in range(129):
        s = rand(11, 222)
        p = r.along(s)[0] + r.normal(s)[0] * rng.choice([-1, 1]) * rand(1.2, 2.77)
        for _ in range(rng.integers(3, 14)):
            q = p + rng.normal(0, [0.28, 0.32])
            if inner.contains(geo.Point(q)):
                flake(dust, skin, q, rand(0.023, 0.096), rng)
    # Отдельные группы следов на развилке, у лужи и вдоль торного хода.
    quad = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    for start in [18, 33, 57, 79, 87, 103, 114, 139, 153, 167, 182, 193, 205, 209, 211, 213, 215, 217]:
        shift = rand(-0.91, 0.91)
        for k in range(10):
            s = start + 1.7 * (k // 2) + 0.59 * (k % 2) + rand(-0.08, 0.08)
            n = r.normal(s)[0]
            p = r.along(s)[0] + n * (sway(s) + 0.128 * (-1) ** k + shift + rand(-0.078, 0.078))
            if s > 224 or not inner.contains(geo.Point(p)):
                continue
            a = rand(-0.44, 0.44)
            v = n * np.cos(a) + np.array([n[1], -n[0]]) * np.sin(a)
            xy = p + quad @ np.array([v, [v[1], -v[0]]]) * rand(0.081, 0.104)
            h = sample(skin, xy) + rand(-0.0004, 0.0021) + rand(-0.0012, 0.0007, 4)
            uv = [0.7578125, 0.0078125] + 0.1171875 * (quad + 1)
            dust.add("Sign", np.c_[xy, h], "Earth", (0, rand(0.39, 0.8), 0, 0.66), uv)
    litter = Mesh()
    for x, z, _ in r.doors[:-3]:
        if rand() < 0.36:
            continue
        a, b = r.locate(np.array([[x, z]]))
        center = r.along(a)[0] + r.normal(a)[0] * (b[0] - np.sign(b[0]) * 0.65)
        for _ in range(rng.integers(16, 54)):
            p = center + rng.normal(0, [0.57, 0.23])
            if not inner.contains(geo.Point(p)):
                continue
            angle = rand(-np.pi, np.pi)
            u = np.array([np.cos(angle), np.sin(angle)])
            v = np.array([-u[1], u[0]])
            length = rand(0.04, 0.152)
            xy = p + np.array([-length * u, 0.005 * v + 0.016 * u, length * u, -0.004 * v + 0.012 * u])
            litter.add(
                "Straw",
                np.c_[xy, sample(skin, xy) + [-0.002, 0.007, 0.002, 0.006]],
                "Gravel",
                (0.18, 0.05, 0.22, 0.33),
                piece=(rand(0.91, 1.23), rand(2, 2.94)),
            )
    drains(litter, skin)
    for m, key, p in [
        (litter, "Rinne", r.along(114)[0]),
        (gate, "Tor", r.point),
        (dust, "Kies", r.along(68)[0]),
    ]:
        name = r.asset + key
        anchor = [*p, BASE.height(p)]
        save(m, name, anchor)
        rows.append(
            dict(
                id="muehlwehr_" + key.lower(),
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
