"""Мощение, переправы и следы торга на одной постели Marktplatz."""

import json
import os
from pathlib import Path
import ost

import numpy as np
import shapely as geo
from platz import (
    AREA,
    BRIDGES,
    CROSS,
    DOORS,
    HERE,
    HOUSES,
    TRADE,
    WELL,
    WORK,
    Mesh,
    ground,
    river,
    sample,
    water,
)

rng = np.random.default_rng(13821513)
rand = rng.uniform
mesh = Mesh()
skin = ground(mesh, rand)
stones = []
margin = AREA.buffer(-0.018)
geo.prepare(margin)


def valid(q):
    return (
        geo.contains_xy(margin, *q.T).all()
        and np.min(np.linalg.norm(q - CROSS, axis=1)) > 1.515
        and np.min(np.linalg.norm(q - WELL, axis=1)) > 0.91
    )


def stone(p, dx, dz, theta, bank=False, fallen=False):
    """Широкая забитая в суглинок юбка и четыре вершины затёртой макушки."""
    x, z = p
    dist = min(abs(x - river(i, z)) for i in [0, 1])
    if not bank and dist < 0.59:
        return
    if any(abs(z - b) < d / 2 + 0.11 and abs(x - river(i, b)) < 0.75 for i, b, d in BRIDGES):
        return
    v = np.array([np.cos(theta), np.sin(theta)])
    frame = np.array([v, [-v[1], v[0]]]) * np.array([[dx], [dz]]) * 0.5
    rim = np.array(
        [[-1, -0.61], [-0.65, -1], [0.67, -1], [1, -0.56], [1, 0.67], [0.6, 1], [-0.62, 1], [-1, 0.61]]
    )
    rim = rim * rand(0.89, 1.08, rim.shape)
    core = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * rand(0.55, 0.74, (4, 2))
    if bank:
        core[:, 1] *= 1.05
    xy = [x, z] + np.vstack([rim, core]) @ frame
    if not valid(xy):
        return
    if any(
        np.linalg.norm(p - np.array(r["origin"][:2])) < 0.32 or np.linalg.norm(q - p) < 0.24
        for r, (q, h, mat) in zip(HOUSES, DOORS)
    ):
        return
    floor = sample(skin, xy)
    wet = 0.28 + rand(-0.16, 0.22)
    if bank:
        # Внутреннее ребро спускается в русло, тыльное погружено в берег.
        wet = 0.91
        level = water(int(x > 0), xy[:, 1])
        floor[:8] = np.minimum(floor[:8], level[:8] + 0.067)
        # Длинные лежни осели сильнее коротких клиньев.
        floor[8:] = level[8:] + (0.072 - 0.018 * (dz > 0.56) - 0.023 * (np.sin(z * 1.76 + x) > 0.75))
        if fallen:
            floor[8:] = level[8:] - 0.022 + 0.05 * (xy[8:, 1] - z)
            floor[:8] = level[:8] - 0.046
    lift = rand(0.013, 0.026)
    heights = floor + np.r_[rand(-0.016, -0.002, 8), lift + rand(-0.0025, 0.0025, 4)]
    pos = np.c_[xy, heights]
    wear = np.clip(
        np.array([rand(0.32, 0.68), rand(0.24, 0.48) + (0.17 if bank else 0), wet, rand(0.26, 0.65)])
        + np.outer(np.r_[np.ones(8), np.zeros(4)], [0.28, 0.05, 0.22, 0.11]),
        0,
        1,
    )
    tone = (rand(0.69, 0.87), rand(2, 2.95))
    uv = (xy - p) + rand(0, 2, 2)
    # Отбор после расхода случайных чисел сохраняет рисунок принятой западной стороны.
    if bank and x > 0 and any(abs(z - b) < d / 2 + dz * 0.46 for _, b, d in ost.CROSSINGS):
        return
    for k in range(4):
        a, b, c = 2 * k, 2 * k + 1, (2 * k + 2) % 8
        u, w = 8 + k, 8 + (k + 1) % 4
        for ix in [[a, b, u], [b, c, w, u]]:
            mesh.add("Limestone", pos[ix], "Paving", wear[ix], uv[ix], tone)
    mesh.add("Limestone", pos[8:], "Paving", wear[8:], uv[8:], tone)
    stones.append([x, z, lift, bank])


def paving():
    for j, (p, hh, mat) in enumerate(DOORS):
        for k in range(10):
            t = [-7.5, -2.62, -1.86][j] + rand(-0.13, 0.09)
            while t < [7.5, 8.85, 7.85][j]:
                width = rand(0.255, 0.471)
                d = k * 0.242 + rand(-0.055, 0.019) + 0.036 * np.sin(t * 3.4 + k * 0.7)
                xy = p + mat @ [t + width / 2, d]
                if d < 1.92 + 0.19 * np.cos(1.4 * t) + rand(-0.22, 0.64) and rand() > 0.012 + 0.17 * max(
                    0, k - 5
                ):
                    stone(
                        xy,
                        width * 1.07,
                        rand(0.258, 0.319),
                        np.arctan2(mat[1, 0], mat[0, 0]) + rand(-0.17, 0.17),
                    )
                t += width
    for i in [0, 1]:
        for side in (-1, 1):
            z = -28.91
            while z < 68.91:
                dz = rand(0.18, 0.37) if rand() < 0.39 else rand(0.41, 0.89)
                if rand() < 0.115:
                    z += dz
                    continue
                t = z + dz / 2
                mid = river(i, t)
                slope = (river(i, z + dz) - river(i, z)) / dz
                stone(
                    [mid + side * rand(0.348, 0.375), t],
                    rand(0.171, 0.303),
                    dz * 1.106,
                    -np.arctan(slope) + rand(-0.066, 0.066),
                    True,
                )
                z += dz
    for i, t in [(0, -11.8), (1, -5.27)]:
        stone([river(i, t) + 0.087, t], 0.203, 0.35, 0.76, True, True)
    # Разбитые языки перед ткацким домом доходят до воды.
    for t in np.arange(-16.9, -6.8, 0.29):
        for side in (-1, 1):
            if rand() < (0.34 if side > 0 else 0.86):
                stone(
                    [river(0, t) + side * rand(0.647, 0.827), t],
                    rand(0.23, 0.41),
                    rand(0.21, 0.32),
                    rand(-0.44, 0.44),
                )
    for r in np.arange(1.73, 3.83, 0.285):
        for angle in np.arange(0, 6.28, 0.39 / r):
            if rand() < 1.25 - (r - 1.6) * 0.51:
                stone(
                    CROSS + (r + rand(-0.088, 0.088)) * np.array([np.cos(angle), np.sin(angle)]),
                    rand(0.23, 0.328),
                    rand(0.298, 0.445),
                    angle + rand(-0.39, 0.39),
                )


def bridges(rows):
    for i, b, d in rows:
        count = round(d / 0.216)
        for j in range(count):
            z = b + ((j + 0.5) / count - 0.5) * d
            mid = river(i, z)
            xy = [mid, z] + np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [
                rand(0.588, 0.636),
                d / count * 0.49,
            ]
            if not valid(xy):
                raise ValueError((b, xy))
            y = water(i, xy[:, 1]) + 0.094 + rand(-0.002, 0.002, 4)
            top = np.c_[xy, y]
            bot = np.c_[xy, y - 0.075]
            tone = (rand(0.83, 1.18), rand(2, 2.99))
            wear = (0.34, 0.04, 0.32, 0.58)
            mesh.add("Oak_Old", top, "Board", wear, uv=xy + rand(0, 1, 2), piece=tone)
            for k in range(4):
                wall = np.array([bot[k], bot[k - 1], top[k - 1], top[k]])
                mesh.add("Oak_Old", wall, "Board", wear, uv=wall[:, [k % 2, 2]], piece=tone)
        for side in (-1, 1):
            for k in range(6):
                z = b - d * 0.5 - 0.19
                while z < b + d * 0.5 + 0.19:
                    dz = rand(0.238, 0.437)
                    if rand() < 0.99 - 0.173 * k:
                        stone(
                            [river(i, z) + side * (0.775 + k * 0.328 + rand(-0.058, 0.064)), z],
                            rand(0.28, 0.387),
                            dz,
                            rand(-0.27, 0.27),
                        )
                    z += dz


def traces():
    # Сор ложится и на выступающие камни. Высоту считываем после мощения.
    from stadtaufbau.geometry import Surface

    pavement = Surface(
        np.array([t[:, :3] for key in ["Earth", "Limestone"] for t, _ in mesh.data[key]])[:, :, [0, 2, 1]]
    )
    # Мелкий нанос на повороте колеи и на обеих сторонах переходов.
    # Подковы расходятся веером от водопоя. Ячейка 15 общей карты вывесок.
    trace = np.random.default_rng(907)
    for heading in [-2.64, -1.89, -1.11, 2.50, 0.97]:
        v = np.array([np.cos(heading), np.sin(heading)])
        side = np.array([-v[1], v[0]])
        for i in range(7):
            p = WELL + (1.15 + 0.33 * i) * v + (0.14 * (-1) ** i + rand(-0.08, 0.08)) * side
            corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
            size = rand(0.081, 0.109)
            if trace.random() < 0.42:
                continue
            angle = heading + trace.uniform(-0.57, 0.57)
            a, b = np.cos(angle), np.sin(angle)
            xy = p + corners @ np.array([[-b, a], [a, b]]) * size
            if not valid(xy):
                continue
            uv = [0.7578125, 0.0078125] + 0.1171875 * (corners + 1.0)
            mesh.add(
                "Sign",
                np.c_[
                    xy,
                    [pavement.height(q) for q in xy]
                    + trace.uniform(-0.0016, 0.0006, 4)
                    + trace.uniform(0.0003, 0.0019),
                ],
                "Earth",
                (0, trace.uniform(0.41, 0.78), 0, 0.69),
                uv,
            )
    for center in TRADE + [
        (2.0, 8.0),
        (-2.0, 12.0),
        (-0.5, 26.0),
        (3.0, 39.0),
        (-2.0, 49.0),
        (12.1, -7.42),
        (10.7, -6.3),
        (-16.45, -11.92),
        (-14.55, 13.2),
        (-11.1, -15.1),
        (-12.9, -14.5),
        (-13.6, -12.1),
        (-12.2, -6.45),
        (-16.45, -11.3),
        (15.1, -9.0),
        (17.85, -6.75),
        (6.1, -16.3),
    ]:
        for j in range(139):
            p = rng.normal(center, [0.72, 0.89])
            x, z = p
            if min(abs(x - river(i, z)) for i in [0, 1]) < 0.63:
                continue
            angle = rand(0, 6.28)
            if j < 95:
                r = rand(0.007, 0.031)
                a = angle + np.arange(3) * 2.0944
                xy = p + r * np.c_[np.sin(a), np.cos(a)]
                if not valid(xy):
                    continue
                # Мелкая фракция читается в материале. Оставить объём у крупного гравия.
                if r < 0.0235:
                    rand(0.69, 0.84, 3)
                    continue
                h = pavement.height(p)
                rim = np.c_[xy, np.full(3, h - 0.003)]
                for k in range(3):
                    mesh.add(
                        "Limestone",
                        [rim[k - 1], rim[k], [*p, h + r * 0.48]],
                        "Gravel",
                        (0.66, 0.12, 0.19, 0.58),
                        piece=(rand(0.69, 0.84), 2.1),
                    )
            else:
                chip = j % 4 == 0
                axis = np.array([np.cos(angle), np.sin(angle)])
                u = axis * rand(0.058, 0.222)
                v = np.array([-axis[1], axis[0]]) * rand(0.005, 0.011) * (2.6 if chip else 1)
                xy = p + np.array([-0.45 * u, 0.55 * u, 0.49 * u + 0.49 * v, -0.37 * u + v])
                if not valid(xy):
                    continue
                y = np.array([pavement.height(q) for q in xy]) + 0.003
                if np.ptp(y) > 0.035:
                    continue
                mesh.add(
                    "Oak_Fresh" if chip else "Straw",
                    np.c_[xy, y],
                    "Earth",
                    (0.23, 0.01, 0.16, 0.24),
                    uv=xy,
                    piece=(rand(0.89, 1.21), 2.15),
                )


paving()
bridges(BRIDGES)
traces()
bridges(ost.CROSSINGS)
ost.kitchen(mesh, skin)
print(
    "triangles",
    dict(mesh.counts),
    "stone",
    len(stones),
    "doors",
    [(p, round((h - skin.height(p)) * 1000)) for p, h, _ in DOORS],
)
WORK.mkdir(parents=True, exist_ok=True)
np.savez(
    WORK / "markt.npz", **{k: np.array([t for t, _ in data], np.float32) for k, data in mesh.data.items()}
)
row = {
    "id": "marktplatz",
    "asset": "Marktplatz",
    "blend": "art/strassen/markt/Marktplatz.blend",
    "kind": "street",
    "status": "accepted",
    "cut": list(AREA.exterior.coords),
    "sills": [[*p, skin.height(p)] for p, h, mat in DOORS],
    "probes": [[0, 0], [4, 24], [-4, 64], [1, 62], [-8, -7]],
}
mesh, skin = ost.strip()
print("Ostufer", ost.EAST.area, dict(mesh.counts))
np.savez(
    WORK / "ost.npz", **{k: np.array([t for t, _ in data], np.float32) for k, data in mesh.data.items()}
)
shore = dict(
    id="markt_ost",
    asset="MarktOst",
    blend="art/strassen/markt/MarktOst.blend",
    kind="street",
    status="accepted",
    cut=list(ost.EAST.exterior.coords),
    sills=[
        [*p, skin.height(p)]
        for _, line, _, _ in ost.steps()
        for p in line[::8]
        if ost.EAST.contains(geo.Point(p))
    ],
    probes=[[19, 8], [18, 19], [21, 35], [21, 51]],
)
(Path(os.getenv("MARKT_OUTPUT", HERE)) / "city.json").write_text(json.dumps([row, shore], indent=2) + "\n")
