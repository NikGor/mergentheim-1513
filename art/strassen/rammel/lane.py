"""Дождевой желоб. Профиль дна привязан к двум краям, обе стороны утоптаны."""

import json
import numpy as np
import shapely as geo
from route import AREA, BASE, ROAD, OUT, WORK, DOORS, BURG, STEPS
from road import Mesh, border, sample, Surface

guide = ROAD.along(np.arange(0, ROAD.length, 0.05))


def ditch(z):
    return np.interp(z, guide[:, 1], guide[:, 0]) + 0.071 * np.sin(0.85 * z) + 0.043 * np.cos(1.7 * z)


def grade(z):
    return np.interp(
        z,
        [2.90, 9, 14, 19, 23, 26, 32, 39, 45, 51, 54.64],
        [0.384, 0.393, 0.407, 0.453, 0.523, 0.577, 0.704, 0.823, 0.942, 1.049, 1.153],
    )


def grid(rng):
    edge = np.array(border(BASE, geo.segmentize(AREA, 0.36)))[:, :2]
    cloud = [line for line, _ in STEPS.values()]
    for a, b, h in DOORS:
        n = (b - a) / np.linalg.norm(b - a)
        u = np.array([-n[1], n[0]])
        cloud.extend([np.linspace(a + v * u, b + v * u, 9) for v in [-0.64, -0.42, 0, 0.42, 0.64]])
    # Непрерывная ломаная дна с общими вершинами. Никаких стыков поперёк стока.
    z = np.arange(3, 54.64, 0.148)
    cloud.append(np.c_[ditch(z), z])
    for side in (-1, 1):
        for d in [0.084, 0.159, 0.248, 0.42, 0.7, 1.03, 1.48, 2.1]:
            zz = z + rng.uniform(-0.041, 0.041, len(z))
            cloud.append(np.c_[ditch(zz) + side * d * rng.uniform(0.89, 1.10, len(z)), zz])
    q = rng.uniform(AREA.bounds[:2], AREA.bounds[2:], (9600, 2))
    cloud.append(q[abs(q[:, 0] - ditch(q[:, 1])) > 0.24])
    p = np.vstack(cloud)
    p = p[geo.contains_xy(AREA.buffer(-0.048), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.035)
    return np.vstack([edge, np.delete(p, np.unique(j[i < j]), axis=0)])


def build():
    rng = np.random.default_rng(152623)
    mesh = Mesh()
    p = grid(rng)
    x, z = p.T
    raw = sample(BASE, p)
    d = np.abs(x - ditch(z)) / np.hypot(
        1, np.gradient(guide[:, 0], guide[:, 1])[np.searchsorted(guide[:, 1], z).clip(0, len(guide) - 1)]
    )
    noisy = (
        0.41 * np.sin(1.48 * x + 0.97 * z)
        + 0.29 * np.cos(2.31 * z - x)
        + 0.30 * np.cos(2.85 * x - 0.92 * z)
    )
    fine = np.cos(6.7 * x - 4.1 * z) * np.sin(5.1 * x + 6 * z)
    margin = geo.distance(geo.points(p), AREA.boundary)
    depth = 0.047 + 0.01 * noisy + 0.006 * np.sin(0.49 * z)
    wet = np.exp(-((d / (0.183 + 0.029 * noisy)) ** 2))
    foot = np.exp(-(((d - 0.93 - 0.23 * noisy) / 0.36) ** 2))
    h = raw + 0.016 + 0.019 * noisy + 0.008 * fine - 0.018 * foot
    bed = grade(z) + (depth + 0.004 * fine) * (1 - wet) + 0.006 * d
    h += (bed - h) * np.clip((1.37 - d) / 1.01, 0, 1)
    for a, b, y in DOORS:
        dist = geo.distance(geo.points(p), geo.LineString([a, b]))
        h += (y - h) * np.clip((1.10 - dist) / 0.32, 0, 1)
    # Отметки паспортов на ширину ступени. К наружному краю подхода
    # плавно выходим на согласованную с мастером высоту.
    for line, heights in STEPS.values():
        u = (line[-1] - line[0]) / 0.64
        target = np.interp((p - line[0]) @ u, np.linspace(0, 0.64, 17), heights)
        h += (target - h) * np.clip((0.55 - geo.distance(geo.points(p), geo.LineString(line))) / 0.42, 0, 1)
    h = raw + (h - raw) * np.clip(margin / 0.88, 0, 1)
    outside = AREA.boundary.difference(geo.Polygon(BURG[0]["cut"]).buffer(0.03))
    fade = 1 - np.clip(geo.distance(geo.points(p), outside) / (1.46 + 0.47 * noisy), 0, 1)
    wear = np.clip(
        np.c_[
            0.24 + 0.12 * noisy,
            0.06 + 0.05 * fine,
            0.13
            + 0.14 * noisy
            + 0.09 * fine
            + (0.23 + 0.07 * np.sin(1.7 * z)) * wet * np.clip(margin / 1.53, 0, 1)
            - 0.08 * foot,
            0.31 + 0.66 * fade,
        ],
        0,
        1,
    )
    tone = np.c_[
        np.clip(1.02 - 0.18 * noisy - 0.09 * fine - 0.097 * wet + 0.08 * foot, 0.69, 1.23),
        np.full(len(x), 2.0),
    ]
    idx = triangulate(p)
    pos = np.c_[p, h]
    for ix in idx:
        mesh.add("COL", pos[ix], "Earth")
    skin = Surface(pos[idx][:, :, [0, 2, 1]])
    shapes, xyz, tones = detail(rng)
    # Камни и следы вписаны в одну ходовую сетку. Ось стока остаётся свободной.
    tree = geo.STRtree(shapes)
    i, j = tree.query(geo.points(p), predicate="dwithin", distance=0.008)
    keep = np.ones(len(p), bool)
    keep[i] = False
    keep[abs(x - ditch(z)) < 0.001] = True
    extra = np.vstack(xyz)
    near = skin.tree.query(geo.points(extra[:, :2]), predicate="intersects")
    vertices = idx[near[1], 0]
    ids = np.zeros(len(extra), int)
    ids[near[0]] = vertices
    extra[:, 2] += sample(skin, extra[:, :2])
    pos = np.vstack([pos[keep], extra])
    wear = np.vstack([wear[keep], wear[ids]])
    tone = np.vstack([tone[keep], tone[ids]])
    idx = triangulate(pos[:, :2])
    material = np.full(len(idx), -1)
    i, j = tree.query(geo.points(pos[idx, :2].mean(axis=1)), predicate="within")
    material[i] = j
    for ix, k in zip(idx, material):
        if k < 0:
            mesh.add("Earth", pos[ix], "Earth", wear=wear[ix], piece=tone[ix])
        elif tones[k][1] == 2:
            mesh.add("Earth", pos[ix], "Earth", (0.32, 0.08, 0.24, 0.31), piece=tones[k])
        else:
            mesh.add("Limestone", pos[ix], "Paving", (0.54, 0.19, 0.54, 0.4), piece=tones[k])
    straw(mesh, Surface(pos[idx][:, :, [0, 2, 1]]), rng)
    print("area", AREA.area, "triangles", dict(mesh.counts), flush=True)
    assert sum(mesh.counts.values()) - mesh.counts["COL"] < 60000
    np.savez(
        WORK / "Rammelgasse.npz",
        **{k: np.array([t for t, _ in data], np.float32) for k, data in mesh.data.items()},
    )
    row = dict(
        id="rammelgasse",
        asset="Rammelgasse",
        kind="street",
        status="accepted",
        blend="art/strassen/rammel/Rammelgasse.blend",
        cut=list(AREA.exterior.coords),
        sills=[[*q, h] for a, b, h in DOORS for q in (a, b)],
        probes=[[61, 6], [65, 16], [74, 28], [79, 38], [83, 51]],
    )
    (OUT / "city.json").write_text(json.dumps([row], indent=2) + "\n")


def triangulate(p):
    triangles = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    triangles = triangles[geo.contains(AREA, geo.centroid(triangles)) & (geo.area(triangles) > 1e-8)]
    assert abs(sum(geo.area(triangles)) - AREA.area) < 1e-5
    lookup = {tuple(q): i for i, q in enumerate(p)}
    idx = np.array([lookup[tuple(q)] for q in geo.get_coordinates(triangles)]).reshape(-1, 4)[:, :3]
    return idx


def detail(rng):
    shapes, xyz, tones = [], [], []
    clear = geo.union_all([geo.LineString([a, b]).buffer(0.69) for a, b, _ in DOORS])

    def insert(xy, lift, tone):
        shape = geo.Polygon(xy[:8])
        if (
            not AREA.contains(shape)
            or clear.intersects(shape)
            or min(abs(xy[:, 0] - ditch(xy[:, 1]))) < 0.033
        ):
            return
        if shapes and np.any(geo.distance(shape, shapes) < 0.006):
            return
        shapes.append(shape)
        xyz.append(np.c_[xy, lift])
        tones.append(tone)

    rand = rng.uniform

    def stone(q, u, a, b):
        theta = rand(-0.4, 0.4)
        v = np.array([-u[1], u[0]])
        frame = np.array([[np.cos(theta), np.sin(theta)], [-np.sin(theta), np.cos(theta)]]) @ np.array(
            [u, v]
        )
        rim = np.array(
            [[-1, -0.60], [-0.60, -1], [0.65, -1], [1, -0.6], [1, 0.59], [0.5, 1], [-0.64, 1], [-1, 0.55]]
        )
        core = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * rand(0.52, 0.81, (4, 2))
        xy = q + np.vstack([rim * rand(0.87, 1.10, (8, 2)), core]) * [a / 2, b / 2] @ frame
        lift = np.r_[rand(-0.004, 0, 8), rand(0.009, 0.024) + rand(-0.003, 0.003, 4)]
        insert(xy, lift, (rand(0.69, 0.94), rand(2.01, 2.95)))

    for sign in (-1, 1):
        z = 3.36
        while z < 54.12:
            length = rand(0.14, 0.37)
            side = (ditch(z + 0.1) - ditch(z - 0.1)) / 0.2
            u = np.array([side, 1]) / np.hypot(side, 1)
            if rng.random() < 0.61 + 0.40 * np.cos(z * 1.1 + sign) + 0.26 * np.sin(2.84 * z):
                q = np.array([ditch(z) + sign * rand(0.147, 0.264) / u[1], z])
                stone(q, u, length, rand(0.098, 0.24))
                if rng.random() < 0.54:
                    for _ in range(rng.integers(1, 5)):
                        off = u * rand(-0.16, 0.16) + np.array([u[1], -u[0]]) * sign * rand(0.10, 0.24)
                        stone(q + off, u, rand(0.06, 0.18), rand(0.056, 0.136))
            z += length * u[1] * rand(0.88, 1.2)
    for p, b, _ in DOORS:
        n = (b - p) / np.linalg.norm(b - p)
        u = np.array([-n[1], n[0]])
        for i in range(4):
            for j in range(-3, 4):
                if rng.random() > 0.97 - 0.13 * i or abs(j) + i > 5:
                    continue
                q = p + n * (0.28 + 0.245 * i) + u * (0.29 * j + 0.08 * (i % 2)) + rand(-0.044, 0.044, 2)
                stone(q, u, rand(0.21, 0.36), rand(0.16, 0.29))
    # Полусмытые носок и пятка. Каждая часть следует рельефу.
    for sign in [-1, 1]:
        for start in [3.8, 13.2, 21.5, 32.8, 43.7, 48.5]:
            for i in range(rng.integers(4, 10)):
                z = start + 0.61 * i + rand(-0.046, 0.046)
                if z > 54 or rng.random() < 0.23:
                    continue
                q = np.array([ditch(z) + sign * (0.88 + 0.12 * (-1) ** i + 0.23 * np.sin(z * 0.79)), z])
                theta = np.arctan((ditch(z + 0.37) - ditch(z - 0.37)) / 0.74) + rand(-0.16, 0.16)
                u = sign * np.array([np.sin(theta), np.cos(theta)])
                v = np.array([-u[1], u[0]])
                for c, length, width in [(0.05, 0.074, 0.047), (-0.068, 0.036, 0.031)]:
                    a = np.arange(8) * np.pi / 4
                    xy = q + c * u + np.outer(np.cos(a) * length, u) + np.outer(np.sin(a) * width, v)
                    insert(np.vstack([xy, q + c * u]), np.r_[np.zeros(8), -0.007], (rand(0.69, 0.89), 2.0))
    print("insets", len(shapes), "half prints", sum(t[1] == 2 for t in tones))
    return shapes, xyz, tones


def straw(mesh, skin, rng):
    rand = rng.uniform
    for z in rand(3.6, 53.8, 180):
        q = np.array([ditch(z) + rng.choice([-1, 1]) * rand(1.05, 3.8), z])
        for k in range(rng.integers(2, 8)):
            point = q + rng.normal(0, 0.27, 2)
            a = rand(0, 6.28)
            u = np.array([np.cos(a), np.sin(a)])
            v = np.array([-u[1], u[0]]) * rand(0.002, 0.006)
            u *= rand(0.02, 0.103)
            xy = point + np.array([-u, u - v, 0.78 * u + v, -0.68 * u + v])
            if not len(skin.tree.query(geo.Polygon(xy), predicate="within")):
                continue
            mesh.add(
                "Straw",
                np.c_[xy, sample(skin, xy) + 0.003],
                "Earth",
                (0.43, 0.025, 0.21, 0.23),
                piece=(rand(0.69, 0.98), 2.18),
            )


if __name__ == "__main__":
    build()
