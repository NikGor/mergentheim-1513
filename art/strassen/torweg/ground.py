"""Земля южного рынка и слой мелких предметов с независимой дальностью."""

import json
import numpy as np
import shapely as geo
from plan_roads import BASE, HERE, WORK, ROUTE, river, water, sway
from road import Mesh, border, sample, Surface
from kies import flake
import aprons
from paving import passage

FILE = "art/strassen/torweg/Torweg.blend"
# Два ряда у лавок и переходы по продолжению поперечных улиц.
ORIGINAL_CROSSINGS = [
    (0, 70.28, 2.38),
    (1, 70.28, 2.38),
    (0, 91, 1.31),
    (1, 96, 1.32),
    (0, 109, 1.24),
    (1, 114, 1.48),
    (0, 129.85, 3.8),
    (1, 129.85, 2.6),
    (1, 149, 1.32),
    (0, 166, 1.35),
    (1, 164, 1.26),
]
# Вторая переправа в створе прилавка. Шесть досок у двери остаются на месте.
POTTERY = (1, 147.23, 0.52)
CROSSINGS = [*ORIGINAL_CROSSINGS, POTTERY]
TRADE = [
    (-22.8, 81.4),
    (-24.6, 91.3),
    (-23.7, 99.1),
    (-26.1, 110.8),
    (-25.5, 124.5),
    (9.05, 84.34),
    (6.62, 104.1),
    (6.69, 113.0),
    (6.9, 122.4),
    (-13.5, 86.0),
    (-15.6, 108.0),
    (1.7, 124.0),
]


def bed(r, mesh, rng):
    area = r.area
    edge = np.array(border(BASE, geo.segmentize(area, 0.43)))
    s = np.arange(4, r.stop + 11, 0.289)
    q, n = r.along(s), r.normal(s)
    cloud = []
    for d in [
        -5.2,
        -3.6,
        -2.62,
        -2.27,
        -2.13,
        -2.0,
        -1.82,
        -1.59,
        -1.22,
        -1.02,
        -0.94,
        -0.79,
        -0.64,
        -0.54,
        -0.22,
        0.13,
        0.54,
        0.64,
        0.79,
        0.94,
        1.02,
        1.26,
        1.72,
        2.31,
        3.4,
        4.7,
    ]:
        shift = d + (sway(s) if abs(d) < 1.4 else 0.11 * np.sin(0.34 * s))
        cloud.extend(q + n * shift[:, None] + rng.uniform(-0.016, 0.016, q.shape))
    for i in [0, 1]:
        for t in np.arange(69.15, 181.99, 0.39):
            for v in [-0.84, -0.465, -0.36, -0.304, -0.218, 0, 0.218, 0.304, 0.36, 0.465, 0.84]:
                cloud.append([river(i, t) + v, t])
    for i, t, w in ORIGINAL_CROSSINGS:
        for z in [t - w / 2 - 0.05, t - w / 2 + 0.011, t + w / 2 - 0.011, t + w / 2 + 0.05]:
            for d in [-0.62, -0.36, -0.24, 0, 0.24, 0.36, 0.62]:
                cloud.append([river(i, z) + d, z])
    for x, z, h in r.doors:
        for a in [-0.45, -0.21, 0, 0.21, 0.45]:
            for b in [-0.49, -0.18, 0, 0.18, 0.49]:
                cloud.append([x + a, z + b])
    cloud.extend(rng.uniform(area.bounds[:2], area.bounds[2:], (9800, 2)))
    p = np.asarray(cloud)
    p = p[geo.contains_xy(area.buffer(-0.067), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.044)
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    i, t, _ = POTTERY
    extra = [
        [river(i, z) + d, z]
        for z in [t - 0.31, t - 0.25, t, t + 0.25, t + 0.31]
        for d in [-0.76, -0.55, -0.33, 0, 0.33, 0.55, 0.76]
    ]
    p, speck = aprons.grid(p, rng, [aprons.BATH], extra)
    x, z = p.T
    s, d = r.locate(p)
    raw = sample(BASE, p)
    margin = np.clip(geo.distance(geo.points(p), area.boundary) / 0.74, 0, 1)
    noise = (
        0.46 * np.sin(1.93 * x - 0.79 * z)
        + 0.27 * np.cos(x * 0.94 + z * 2.7)
        + 0.27 * np.sin(0.87 * x + z * 0.51)
    )
    off = abs(d - sway(s)) - 0.79
    rut = np.exp(-((off / (0.118 + 0.021 * np.sin(s * 0.81))) ** 2))
    lip = np.exp(-(((abs(off) - 0.158) / 0.055) ** 2))
    # Боковой размыв обрывается у мест, где вода ушла в рукав.
    gutter = np.exp(-(((d + 2.13 - 0.11 * np.sin(s * 0.34)) / 0.263) ** 2)) * np.clip(
        0.36 + 0.25 * np.sin(0.39 * s) + 0.29 * noise, 0.07, 0.87
    )
    mud = np.exp(-(((s - r.stop + 7.6) / 6.7) ** 2)) * np.clip((4.3 - abs(d)) * 0.54, 0, 1)
    openroad = np.clip((r.stop - s - 2.9) * 0.54, 0, 1)
    road = np.clip((3.7 - abs(d)) * 0.43, 0, 1)
    sinking = (0.036 + 0.008 * noise + 0.007 * mud) * rut
    h = raw + 0.034 * road * openroad + 0.008 * noise + 0.004 * speck
    h += openroad * (0.007 * lip - sinking - 0.046 * gutter - 0.023 * mud)
    # Профиль под воротами возвращается к исходному поперечному уклону моста.
    h = raw + (h - raw) * np.clip((r.stop + 6 - s) / 4, 0, 1)
    for a, b, y in r.doors:
        dist = np.hypot(x - a, z - b)
        h += (y - 0.004 - h) * np.clip((1.19 - dist) * 1.6, 0, 1)
    wet = 0.1 + 0.19 * noise + 0.09 * speck + 0.42 * rut * openroad + 0.53 * gutter * openroad + 0.66 * mud
    dirt = 0.34 + 0.17 * noise + 0.24 * mud + 0.19 * lip * openroad
    tone = (
        1.02 + 0.18 * noise + 0.09 * speck - 0.22 * mud - 0.20 * rut * openroad - 0.18 * gutter * openroad
    )
    top = h.copy()
    for i in [0, 1]:
        distance = abs(x - river(i, z))
        w = water(i, z)
        zone = np.clip((1.16 - distance) / 0.73, 0, 1) * np.clip((181.32 - z) / 1.8, 0, 1)
        low = np.clip((0.359 - distance) / 0.114, 0, 1)
        ridge = w + 0.086 - 0.122 * low + 0.003 * noise
        h += (ridge - h) * zone
        top += (ridge - top) * zone
        wet += 0.51 * zone
        tone -= 0.13 * zone
        for k, t, width in CROSSINGS:
            if i != k:
                continue
            crossing = np.clip((width / 2 + 0.043 - abs(z - t)) / 0.052, 0, 1) * np.clip(
                (0.74 - distance) / 0.18, 0, 1
            )
            h += (w + 0.104 - h) * crossing
        # В замкнутом вырезе Wette остаётся её крышка водовода.
        for lo, hi in [(69, 139.96), (155.82, 180.7)] if i == 0 else [(69, 180.7)]:
            prev = None
            for t in np.linspace(lo, hi, int((hi - lo) / 0.44) + 2):
                row = [[river(i, t) + a, t, water(i, t)] for a in [-0.34, 0.34]]
                if prev:
                    tri = np.array([*prev, *row[::-1]])
                    mesh.add("Water", tri, "Bed", uv=tri[:, [1, 0]] * [-1, 1])
                prev = row
    visible = raw + margin * (top - raw + (0.012 * lip - 0.009 * rut) * openroad)
    h = raw + margin * (h - raw)
    aprons.shape(p, h, visible, [aprons.BATH])
    wear = np.clip(np.c_[dirt, 0.035 + 0.03 * speck, wet, 0.31 + 0.19 * mud], 0, 1)
    piece = np.c_[np.clip(tone, 0.69, 1.23), np.full(len(x), 2.0)]
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.contains(area, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - area.area) < 1e-5, (sum(geo.area(tris)), area.area)
    ids = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, h]
    top = np.c_[p, visible]
    for ix in ids:
        mesh.pair(pos[ix], "Earth", visible=top[ix], wear=wear[ix], piece=piece[ix])
    return Surface(top[ids][:, :, [0, 2, 1]])


def save(mesh, name, shift):
    data = {}
    for key, rows in mesh.data.items():
        a = np.array([t for t, _ in rows])
        a[:, :, :3] -= shift
        data[key] = a.astype("f")
    print(name, dict(mesh.counts), flush=True)
    assert sum(mesh.counts.values()) - mesh.counts["COL"] <= (60000 if "COL" in data else 15000)
    np.savez(WORK / (name + ".npz"), **data)


def face_gap(skin, faces):
    """Точный диапазон зазоров на общей проекции треугольников верха и грунта."""
    polygons = geo.polygons(faces[:, :, :2])
    i, j = skin.tree.query(polygons, predicate="intersects")
    overlap = geo.intersection(polygons[i], skin.polygons[j])
    assert abs(geo.area(overlap).sum() - geo.area(polygons).sum()) < 1e-8
    points, index = geo.get_coordinates(overlap, return_index=True)

    def heights(tris):
        basis = tris[:, 1:] - tris[:, :1]
        delta = points - tris[:, 0, :2]
        weights = np.linalg.solve(basis[:, :, :2].transpose(0, 2, 1), delta[..., None])[..., 0]
        return tris[:, 0, 2] + (weights * basis[:, :, 2]).sum(axis=1)

    # На каждом пересечении разность высот линейна, её экстремумы в вершинах.
    gap = heights(faces[i[index]]) - heights(skin.triangles[j[index]][:, :, [0, 2, 1]])
    return gap.min(), gap.max()


def dress(r, skin, rng, rows):
    rand = rng.uniform
    inner = r.area.buffer(-0.17)

    def place(mesh, key, anchor):
        name = r.asset + key
        point = [*anchor, BASE.height(anchor)]
        save(mesh, name, point)
        rows.append(
            dict(
                id=r.asset.lower() + "_" + key.lower(),
                asset=name,
                scene=name,
                kind="prop",
                points=[point],
                collision=False,
                distance=165,
                blend=FILE,
                status="accepted",
            )
        )

    clearances = []

    def stone(mesh, p, u, v, a, b, side):
        # Оставляем тот же поток случайных чисел для настилов и мелочей торга.
        angles = np.arange(8) * (np.pi / 4) + rand(-0.085, 0.085, 8)
        radius = rand(0.94, 1.06, 8)
        ring = np.c_[np.cos(angles), np.sin(angles)] * radius[:, None] @ np.array([a * u, b * v]) * 0.5
        shoulder = ring * rand(0.74, 0.82, (8, 1))
        rise = rand(0.003, 0.0045, 8)
        tone = (rand(0.69, 0.79), rand(2, 2.96))
        # Сдвиг вдоль поперечника на пологую часть берега, если ребро
        # грунта рассекает камень. На узкой полке уменьшаем сам камень.
        for shift, scale in [
            (0, 1),
            (0.04, 1),
            (0.08, 1),
            (0.11, 0.88),
            (0.11, 0.65),
            (0.14, 0.65),
            (0.04, 0.55),
            (0, 0.45),
            (0.13, 0.45),
            (0.17, 0.45),
            (0, 0.3),
        ]:
            center = p + side * shift * v
            xy = center + scale * ring
            upper = center + scale * shoulder
            cap = np.c_[upper, sample(skin, upper) + rise]
            peak = np.r_[center, skin.height(center, eps=0) + 0.012]
            faces = np.stack([np.broadcast_to(peak, cap.shape), np.roll(cap, 1, axis=0), cap], axis=1)
            lo, hi = face_gap(skin, faces)
            if lo >= 0.002 and hi <= 0.01298:
                clearances.append((lo, hi))
                break
        else:
            raise ValueError(f"Нет опоры для камня {p}: {lo}, {hi}")

        low = np.c_[xy, sample(skin, xy) - 0.012]
        # На выпуклой макушке ил смыт, у самой земли остаётся мокрый ободок.
        crown = (0.42, 0.20, 0.47, 0.42)
        rim = (0.88, 0.40, 0.92, 0.55)
        for k, face in enumerate(faces):
            mesh.add("Limestone", face, "Paving", [crown, rim, rim], piece=tone)
            mesh.add(
                "Limestone",
                [low[k - 1], low[k], cap[k], cap[k - 1]],
                "Paving",
                rim,
                piece=tone,
            )

    def board(mesh, xy, y):
        cap = np.c_[xy, y]
        base = cap - [0, 0, 0.076]
        tone = (rand(0.72, 1.1), rand(2, 2.98))
        mesh.add("Oak_Old", cap, "Board", (0.34, 0.09, 0.55, 0.34), piece=tone)
        for k in range(4):
            q = [k - 1, k]
            side = np.vstack([base[q], cap[q[::-1]]])
            mesh.add("Oak_Old", side, "Board", (0.51, 0.08, 0.72, 0.47), side[:, [k % 2, 2]], tone)

    gate = Mesh()
    passage(gate, r, skin, -3.87, 7.44, split=True)
    for t in np.linspace(-4.33, 7.44, 53):
        s = r.stop + t
        xy = np.array(
            [
                r.along(s + u)[0] + v * r.normal(s + u)[0]
                for u, v in [(-0.109, -0.607), (-0.109, 0.607), (0.109, 0.607), (0.109, -0.607)]
            ]
        )
        if all(r.area.contains(geo.Point(q)) for q in xy):
            board(gate, xy, sample(skin, xy) + 0.018)
    place(gate, "Tor", r.point)
    dust = Mesh()
    for _ in range(163):
        t = rand(8, r.stop - 4.1)
        p = r.along(t)[0] + r.normal(t)[0] * rng.choice([-1, 1]) * rand(1.09, 3.8)
        for _ in range(rng.integers(4, 17)):
            q = p + rng.normal(0, 0.29, 2)
            if inner.contains(geo.Point(q)):
                flake(dust, skin, q, rand(0.028, 0.107), rng)
    place(dust, "Kies", r.along(r.stop * 0.5)[0])
    stream = Mesh()
    for i, t, w in CROSSINGS:
        div = np.linspace(t - w * 0.5, t + w * 0.5, round(w / 0.214) + 1)
        for a, b in zip(div, div[1:]):
            xy = np.array(
                [
                    [river(i, z) + d, z]
                    for d, z in [
                        (-0.64, a + 0.003),
                        (0.64, a + 0.003),
                        (0.64, b - 0.003),
                        (-0.64, b - 0.003),
                    ]
                ]
            )
            board(stream, xy, water(i, xy[:, 1]) + 0.104)
    for i in [0, 1]:
        for side in (-1, 1):
            t = 69.46
            while t < 178:
                a = rand(0.24, 0.59)
                z = t + 0.5 * a
                p = [river(i, z) + side * 0.417, z]
                t += a
                if any(i == k and abs(z - b) < w / 2 + 0.24 for k, b, w in CROSSINGS):
                    continue
                if not inner.contains(geo.Point(p)) or rand() < 0.51:
                    continue
                stone(
                    stream,
                    p,
                    np.array([river(i, z + 0.5) - river(i, z - 0.5), 1]),
                    np.array([1.0, 0.0]),
                    a,
                    rand(0.16, 0.27),
                    side,
                )
    print("Bach stones", len(clearances), "gap mm", 1000 * np.min(clearances), 1000 * np.max(clearances))
    place(stream, "Bach", [-7.0, 123.0])
    trade = Mesh()
    for base in TRADE:
        for j in range(111):
            p = base + rng.normal(0, [0.48, 0.76])
            if not inner.contains(geo.Point(p)):
                continue
            angle = rand(-np.pi, np.pi)
            u = np.array([np.cos(angle), np.sin(angle)])
            v = np.array([-u[1], u[0]])
            if j < 83:
                length = rand(0.041, 0.177)
                xy = p + np.array([-length * u, 0.004 * v + 0.016 * u, length * u, -0.004 * v + 0.012 * u])
                trade.add(
                    "Straw",
                    np.c_[xy, sample(skin, xy) + [-0.002, 0.007, 0.002, 0.006]],
                    "Gravel",
                    (0.18, 0.05, 0.22, 0.33),
                    piece=(rand(0.86, 1.22), rand(2, 2.94)),
                )
            else:
                radius = rand(0.039, 0.125)
                arc = np.linspace(-rand(0.25, 1.23), rand(0.29, 1.24), 5)
                rim = np.outer(np.sin(arc), u) + np.outer(np.cos(arc), v)
                out = p + radius * rim
                inside = p + radius * rim * rand(0.17, 0.8, (5, 1))
                high = np.c_[out, sample(skin, out) + rand(0.012, 0.029)]
                low = np.c_[inside, sample(skin, inside) + rand(-0.009, 0.008, 5)]
                tone = (rand(0.71, 1.19), rand(2, 2.95))
                for k in range(1, 5):
                    a, b = high[k - 1 : k + 1]
                    trade.add(
                        "Clay", [a, b, low[k], low[k - 1]], "Gravel", (0.25, 0.07, 0.17, 0.26), piece=tone
                    )
                    trade.add(
                        "Clay",
                        [a, b, b - [0, 0, 0.029], a - [0, 0, 0.029]],
                        "Gravel",
                        (0.4, 0.13, 0.27, 0.28),
                        piece=tone,
                    )
    place(trade, "Stand", [-8.0, 100.0])


def build():
    rows = []
    r = ROUTE
    rng = np.random.default_rng(1513)
    m = Mesh()
    skin = bed(r, m, rng)
    save(m, r.asset, [0, 0, 0])
    rows.append(
        dict(
            id=r.asset.lower(),
            asset=r.asset,
            scene=r.asset,
            kind="street",
            cut=list(r.area.exterior.coords),
            blend=FILE,
            status="accepted",
            sills=r.doors,
            probes=[r.point.tolist()],
        )
    )
    dress(r, skin, rng, rows)
    (HERE / "city.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    build()
