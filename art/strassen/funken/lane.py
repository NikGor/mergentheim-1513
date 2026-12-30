"""Два следа одного воза, дернина, замкнутая выбоина и переход к исходному грунту."""

import json
import numpy as np
import shapely as geo
from route import ROAD, AREA, BASE, OUT, WORK, DOORS, FRONTS, STEP, HEIGHTS
from road import Mesh, border, sample, Surface
from kies import flake

POND = np.array([21.8, 68.82])
LEVEL = BASE.height(POND) - 0.019


def offset(s):
    return 0.104 * np.sin(0.394 * s) + 0.058 * np.sin(0.86 * s + 0.73)


def patch(p):
    x, z = p.T
    return (
        0.5 * np.sin(1.38 * x + 0.83 * z) + 0.29 * np.cos(2.31 * z - x) + 0.21 * np.cos(2.85 * x - 0.92 * z)
    )


def grid(rng):
    edge = np.array(border(BASE, geo.segmentize(AREA, 0.44)))[:, :2]
    cloud = [
        STEP,
        rng.uniform(AREA.bounds[:2], AREA.bounds[2:], (7220, 2)),
        rng.uniform(POND - [2.4, 1.3], POND + [2.4, 1.3], (815, 2)),
    ]
    t = np.arange(11.9, ROAD.length + 0.1, 0.262)
    a, n = ROAD.along(t), ROAD.normal(t)
    for sign in (-1, 1):
        for d in [-0.46, -0.267, -0.135, 0, 0.135, 0.267, 0.51, 1.23]:
            cloud.append(
                a
                + n * (offset(t) + sign * (0.785 + d + 0.037 * np.sin(0.78 * t + sign)))[:, None]
                + rng.uniform(-0.031, 0.031, a.shape)
            )
    for (a, b), p in FRONTS:
        v = (b - a) / np.linalg.norm(b - a)
        n = np.array([-v[1], v[0]])
        line = np.linspace(a, b, int(np.linalg.norm(b - a) * 2.65))
        for d in [-0.68, -0.3, 0, 0.3, 0.68]:
            cloud.append(line + n * d + rng.uniform(-0.045, 0.045, line.shape))
    for x, z, h in DOORS:
        cloud.extend([np.array([[x, z]]), [x, z] + rng.uniform(-1.3, 1.3, (41, 2))])
    p = np.vstack(cloud)
    p = p[geo.contains_xy(AREA.buffer(-0.061), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.038)
    return np.vstack([edge, np.delete(p, np.unique(j[i < j]), axis=0)])


def build():
    rng = np.random.default_rng(152625)
    mesh = Mesh()
    p = grid(rng)
    x, z = p.T
    noisy = patch(p)
    fine = np.cos(6.7 * x - 4.1 * z) * np.sin(5.1 * x + 6 * z)
    s, d = ROAD.locate(p)
    d -= offset(s)
    r = abs(d) - 0.785 - 0.037 * np.sin(0.78 * s + np.sign(d))
    rut = np.exp(-((r / (0.149 + 0.029 * noisy)) ** 2))
    lip = np.exp(-(((abs(r) - 0.222) / 0.093) ** 2))
    raw = sample(BASE, p)
    road = np.clip((2.44 - abs(d)) / 0.95, 0, 1)
    margin = np.clip(geo.distance(geo.points(p), AREA.boundary) * 1.48, 0, 1)
    worn = np.clip(0.8 + 0.24 * noisy + 0.17 * np.sin(0.61 * s), 0.35, 1)
    h = raw + 0.017 * road + 0.012 * noisy + 0.005 * fine + 0.009 * lip - 0.043 * rut * worn
    walls = geo.distance(geo.points(p), geo.MultiLineString([q.tolist() for q, _ in FRONTS]))
    drip = np.exp(-(((walls - 0.65 - 0.07 * noisy) / 0.22) ** 2))
    h -= 0.011 * drip
    for a, b, y in DOORS:
        radius = np.hypot(x - a, z - b)
        h += (y - 0.004 - h) * np.clip((1.97 - radius) / 1.45, 0, 1)
    u = STEP[-1] - STEP[0]
    h += (np.interp((p - STEP[0]) @ u / 0.64, np.linspace(0, 0.64, 17), HEIGHTS) - h) * np.clip(
        (0.91 - geo.distance(geo.points(p), geo.LineString(STEP))) / 0.61, 0, 1
    )
    pool = (
        np.hypot((x - POND[0] - 0.135 * noisy) / 1.22, (z - POND[1] - 0.11 * noisy) / 0.407)
        + 0.115 * noisy
        + 0.091 * fine
    )
    h += (LEVEL + 0.044 * np.clip(pool - 1, -0.77, 1.0) - h) * np.clip((1.99 - pool) * 2.7, 0, 1)
    h = raw + (h - raw) * margin
    wet = (
        0.105 + 0.142 * noisy + 0.096 * fine + 0.28 * rut + 0.29 * drip + 0.73 * np.clip(1.88 - pool, 0, 1)
    )
    # A задаёт силу перехода к материалу макета только на внешнем краю.
    boundary = geo.LineString([q for q in AREA.exterior.coords])
    from route import ADJOIN

    outside = boundary.difference(geo.union_all([geo.Polygon(r["cut"]) for r in ADJOIN]).buffer(0.035))
    fade = 1 - np.clip(
        geo.distance(geo.points(p), outside) / (1.46 + 0.47 * noisy + 5.25 * np.clip((x - 103) / 10, 0, 1)),
        0,
        1,
    )
    # Дёрн между колёсами разбит на островки, под ними земля сохраняет зелёный оттенок.
    turf = np.exp(-((d / 0.365) ** 2)) * np.clip(
        0.71 + 0.33 * np.cos(0.66 * s) + 0.18 * np.sin(1.24 * s) + 0.16 * fine, 0, 1
    )
    wear = np.clip(
        np.c_[
            0.25 + 0.12 * noisy + 0.10 * lip + 0.65 * turf, 0.023 + 0.057 * noisy, wet, 0.31 + 0.66 * fade
        ],
        0,
        1,
    )
    tone = np.c_[
        np.clip(1.035 - 0.19 * noisy - 0.091 * fine - 0.18 * rut - 0.11 * drip, 0.69, 1.23),
        np.full(len(x), 2.0),
    ]
    triangles = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    triangles = triangles[geo.contains(AREA, geo.centroid(triangles)) & (geo.area(triangles) > 1e-8)]
    assert abs(sum(geo.area(triangles)) - AREA.area) < 1e-5
    lookup = {tuple(q): i for i, q in enumerate(p)}
    idx = np.array([lookup[tuple(q)] for q in geo.get_coordinates(triangles)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, h]
    for ix in idx:
        mesh.pair(pos[ix], "Earth", wear=wear[ix], piece=tone[ix])
    for ix in idx[(pool[idx].min(axis=1) < 1.02) & (pool[idx].max(axis=1) < 1.89)]:
        mesh.add("Water", np.c_[p[ix], np.full(3, LEVEL)], "Bed")
    skin = Surface(pos[idx][:, :, [0, 2, 1]])
    scatter(mesh, skin, rng)
    print("area", AREA.area, "triangles", dict(mesh.counts), flush=True)
    assert sum(mesh.counts.values()) - mesh.counts["COL"] < 60000
    np.savez(
        WORK / "Funkengasse.npz",
        **{k: np.array([t for t, _ in data], np.float32) for k, data in mesh.data.items()},
    )
    row = dict(
        id="funkengasse",
        asset="Funkengasse",
        kind="street",
        status="accepted",
        blend="art/strassen/funken/Funkengasse.blend",
        cut=list(AREA.exterior.coords),
        sills=[*DOORS, *[[*p, y] for p, y in zip(STEP[::8], HEIGHTS[::8])]],
        probes=[[20, 69.5], [39, 64], [62, 66], [84, 59.7], [112, 54]],
    )
    (OUT / "city.json").write_text(json.dumps([row], indent=2) + "\n")


def scatter(mesh, skin, rng):
    # Ячейки той же карты, что на откосах рва. V переворачивается при экспорте.
    margin = AREA.buffer(-0.48)
    geo.prepare(margin)

    blades = np.random.default_rng(625)

    def grass(q, y, h, angle):
        # Узкие объёмные пучки. Цвет из непрозрачной середины листа, ячейка 14.
        uv = np.array([[0.607, 0.081], [0.643, 0.081], [0.622, 0.171]])
        for i in range(9):
            a = angle + i * 2.4
            v = np.array([np.cos(a), np.sin(a)])
            toe = q + v * blades.uniform(0.002, 0.047)
            w = np.array([v[1], -v[0]]) * blades.uniform(0.004, 0.012)
            tip = toe + v * h * blades.uniform(0.19, 0.79)
            top = y + h * blades.uniform(0.46, 1.08)
            pts = np.array([[*(toe - w), y - 0.012], [*(toe + w), y - 0.012], [*tip, top]])
            mesh.add(
                "Foliage",
                pts,
                "Earth",
                wear=np.array([[0.66, 0, 0.26, 0.33], [0.66, 0, 0.26, 0.33], [0, 0, 0.04, 0.65]]),
                uv=uv,
                piece=(blades.uniform(0.71, 1.19), blades.uniform(4.27, 4.91)),
            )

    def tuft(q, cell, h):
        if not geo.contains_xy(margin, *q):
            return
        angle = rng.uniform(0, np.pi)
        y = skin.height(q)
        if cell in [7, 12, 13]:
            # Два тона и две степени выгорания оставшихся крестообразных карт у стен.
            rng.uniform(0, 1, 4)
            grass(q, y, h, angle)
            return
        width = h * (0.225 if cell == 15 else 0.295)
        u = 1
        uv = np.array([[u, 1], [64 - u, 1], [64 - u, 63], [u, 63]]) / 256 + [
            0.25 * (cell % 4),
            0.75 - 0.25 * (cell // 4),
        ]
        for a in [angle, angle + 1.43]:
            r = np.array([np.sin(a), -np.cos(a)]) * width
            tip = q + 0.23 * h * np.array([np.cos(a), np.sin(a)])
            pts = np.c_[[q - r, q + r, tip + r, tip - r], y + np.array([-0.18, -0.18, 0.88, 1]) * h]
            mesh.add(
                "Foliage", pts, "Earth", uv=uv, piece=(rng.uniform(0.74, 1.14), rng.uniform(4.21, 4.92))
            )

    for t in np.arange(12.23, ROAD.length - 3, 0.093):
        if rng.random() > 0.68 + 0.37 * np.cos(0.66 * t) + 0.21 * np.sin(1.24 * t):
            continue
        side = ROAD.normal(t)[0]
        q = ROAD.along(t)[0] + side * offset(t)
        for k in range(rng.integers(1, 5)):
            p = q + side * rng.uniform(-0.31, 0.31) + rng.normal(0, 0.052, 2)
            tuft(p, rng.choice([12, 13, 7]), rng.uniform(0.058, 0.178))
    from route import CITY

    gates = [geo.LineString(r["drive"]["path"]) for r in CITY["buildings"] if r.get("drive")]
    clear = geo.union_all([geo.Point(p).buffer(1.38) for _, p in FRONTS] + [g.buffer(1.83) for g in gates])
    geo.prepare(clear)
    for (a, b), door in FRONTS:
        axis = (b - a) / np.linalg.norm(b - a)
        n = np.array([-axis[1], axis[0]])
        if np.dot(ROAD.along(geo.line_locate_point(ROAD.path, geo.Point(door)))[0] - door, n) < 0:
            n = -n
        length = np.linalg.norm(b - a)
        # На обоих концах амбара сыро, у жилых домов чаще только с одного края.
        barn = np.linalg.norm(door - [91.5, 71.1]) < 0.2
        ends = [rng.uniform(0.26, 0.86), length - rng.uniform(0.25, 1.06)]
        if not barn and rng.random() < 0.76:
            ends.pop(rng.integers(2))
        if length > 10:
            ends.append(length * rng.choice([0.24, 0.74]))
        for t in ends:
            q = a + axis * t + n * rng.uniform(0.21, 0.43)
            if not geo.contains_xy(margin.buffer(-0.45), *q) or clear.distance(geo.Point(q)) < 0.48:
                continue
            for k in range(rng.integers(5 if barn else 3, 8)):
                p = q + axis * rng.uniform(-0.36, 0.36) + n * rng.uniform(-0.12, 0.19)
                tuft(p, rng.choice([8, 15, 15]), rng.uniform(0.12, 0.52))
        for t in np.arange(0.16, length, 0.128):
            q = a + axis * t
            if np.linalg.norm(q - door) < 1.16 or rng.random() > 0.7 + 0.35 * np.sin(t * 1.63):
                continue
            for j in range(rng.integers(1, 4)):
                p = q + n * rng.uniform(0.4, 1.47) + rng.uniform(-0.14, 0.14, 2)
                if not geo.contains_xy(margin, *p):
                    continue
                if rng.random() < 0.043:
                    size = rng.uniform(0.023, 0.055)
                    if len(skin.tree.query(geo.Point(p).buffer(size * 1.6), predicate="within")):
                        flake(mesh, skin, p, size, rng)
                    continue
                u = rng.normal(size=2)
                u /= np.linalg.norm(u)
                v = np.array([-u[1], u[0]]) * rng.uniform(0.002, 0.012)
                u *= rng.uniform(0.022, 0.115)
                xy = p + np.array([-u, u - v, 0.78 * u + v, -0.68 * u + v])
                # Одна щепка опирается на одну грань, без провисания над переломом склона.
                if not len(skin.tree.query(geo.Polygon(xy), predicate="within")):
                    continue
                mesh.add(
                    "Oak_Fresh" if j == 2 else "Straw",
                    np.c_[xy, sample(skin, xy) + 0.003],
                    "Earth",
                    (0.43, 0.025, 0.21, 0.23),
                    piece=(rng.uniform(0.72, 1.04), 2.18),
                )


if __name__ == "__main__":
    build()
