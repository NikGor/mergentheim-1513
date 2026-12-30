"""K6. Местный X идёт с юга на север, Y от лавки к заднему щипцу."""

import sys, json
from pathlib import Path
from shapely import LineString, get_parts, get_coordinates, MultiPoint, delaunay_triangles
from random import Random
import numpy as np
from shapely import Polygon, box, union_all

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "buergerhaeuser/konstruktor"), str(HERE.parent / "steinhaus_k4")]
import houses
from frame import TILE, GLASS, Mesh, Plane, OAK, BOARD, IRON, STONE, X, Y, Z, unit
from houses import Plot, Wall, Joists
from joinery import door, shutter
from stone import cover

ID = "house_1438_-612"
row = next(
    r for r in json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"] if r["id"] == ID
)
years = json.loads((HERE / "city.json").read_text())["years"]
assert years == row["years"], "Годы в строке сборщика расходятся с паспортом K6"
outline = np.array(row["outline"])[[1, 0, 3, 2]]
eave, peak, thick, deck = 6.50, 11.80, 0.81, 3.26
houses.EAVE = eave


class TenantPlot(Plot):
    def roof(self, target):
        # Черепица на растворе. Оставить над щипцом 6 см выпуска.
        start = len(target.faces)
        super().roof(target)
        target.faces[start:] = [f for f in target.faces[start:] if f[1] != BOARD]
        for face in target.faces[start:]:
            points = face[2]
            dy = 0.166 * (1 - 2 * (points[:, 1] + 0.226) / (self.xy[2:, 1].mean() + 0.452))
            points[:, 1] += dy
            points[:, 0] += self.m * dy


base = TenantPlot(dict(row, depth=np.linalg.norm(outline[2] - outline[1])), outline)
base.pitch, base.jet, base.rope = 1.32, 0, True
xy = base.xy
camera = (np.array([154.5, -41.5]) - base.origin) @ base.axes
edges = np.roll(xy, -1, axis=0) - xy
length = np.linalg.norm(edges, axis=1)
origin = np.c_[xy + edges / 2, np.zeros(4)]
axes = np.c_[unit(edges), np.zeros(4)]
normals = np.cross(Z, axes)
mesh = Mesh(0, ID)
mesh.clean_cut = True
rng = Random(row["seed"])
CUT = "Limestone"
CARVED = "Ashlar"
# Отметки в свету до деревянного притвора, от порога восточного щипца.
openings = [
    [
        ("A", "fill", 0.83, 1.01, 3.26, 5.25, "1341 → 1364", "верхний вход"),
        ("B", "door", 0, 1.004, 0, 2.139, "1364", "вход в лавку"),
        ("C", "shop", -1.765, 1.513, 1.0, 2.235, "1364 / 1476", "прилавок"),
        ("D", "slit", -0.136, 0.26, 7.37, 8.195, "1476", "продух"),
    ],
    [
        ("E", "slit", 2.55, 0.215, 1.65, 2.38, "1341", "свет склада"),
        ("F", "shutter", 0.23, 0.626, 4.51, 5.57, "1364", "свет лестницы"),
    ],
    [
        ("G", "slit", 1.56, 0.252, 1.49, 2.28, "1341", "свет склада"),
        ("H", "shutter", -0.76, 0.715, 4.37, 5.49, "1364", "камора"),
        ("I", "slit", 0.23, 0.262, 7.61, 8.2, "1476", "продух"),
    ],
    [
        ("J", "fill", 2.48, 0.21, 4.535, 5.46, "1341 → 1476", "щель в стене"),
        ("K", "cross", 0.57, 1.495, 4.061, 5.808, "1476", "окно горницы"),
        ("L", "slit", -2.93, 0.243, 1.58, 2.28, "1341", "свет склада"),
    ],
]
seam = -1.396


def profile(i):
    ends = [(-length[i] / 2, eave), (length[i] / 2, eave)]
    if not i % 2:
        x, y, _ = origin[i]
        dx, dy, _ = axes[i]
        ends.insert(1, ((base.m * y - x) / (dx - base.m * dy), peak))
    return ends


class Bond(Wall):
    def point(self, x, z, d):
        if d < 0:
            for a, k in zip(self.limits, self.slopes):
                if abs(a - x) < 1e-7:
                    x += d * k
        return super().point(x, z, d)


def stall(p, a, b, l, h):
    # Поднятая верхняя ставня упирается в две распорки, нижняя лежит на консолях.
    p.block("counter", OAK, a - 0.09, b + 0.09, l - 0.081, l + 0.005, -0.55, 0.36)
    q = Plane(mesh, "awning", p.point(0, h, -0.135), p.u, unit(-p.depth - 0.287 * Z))
    for j in range(8):
        u = a - 0.05 + (b - a + 0.1) * j / 8
        q.block(
            "board",
            BOARD,
            u + 0.002,
            u + (b - a + 0.1) / 8 - 0.002,
            0,
            0.931,
            -0.022,
            0.022,
            grain=(0, 1),
        )
    q.block("edge", OAK, a - 0.069, b + 0.069, 0.844, 0.925, -0.054, -0.02)
    p.block("hinge", OAK, a - 0.092, b + 0.092, h - 0.024, h + 0.057, -0.176, 0.059)
    for x in (a + 0.058, b - 0.058):
        q.block("strap", IRON, x - 0.03, x + 0.03, 0, 0.642, 0.022, 0.038, grain=(0, 1))
        side = Plane(mesh, "brace", p.point(x, 0, 0), -p.depth)
        side.solid(
            "bracket",
            CARVED,
            Polygon(
                [
                    (-0.06, 0.921),
                    (0.459, 0.921),
                    (0.435, 0.85),
                    (0.3, 0.829),
                    (0.23, 0.71),
                    (0.178, 0.623),
                    (-0.06, 0.61),
                ]
            ),
            -0.079,
            0.079,
        )
        side.solid(
            "strut",
            OAK,
            Polygon([(-0.061, 1.142), (0.744, 1.97), (0.668, 2.018), (-0.061, 1.26)]),
            -0.031,
            0.031,
            grain=(1, 1),
        )
        p.block("post", OAK, x - 0.054, x + 0.054, l, h, 0.027, 0.175, grain=(0, 1))
    p.block("shelf", BOARD, a, b, l + 0.385, l + 0.43, 0.436, thick)
    # Внутренние полки имеют тёмный задник. Наполнение определит задача лавок.


def stone_cross(p, x, a, b, l, h):
    t = l + 1.062
    p.block(
        "mullion", CARVED, x - 0.07, x + 0.07, l, h, -0.054, 0.256, grain=(0, 1), bevel=0.021, tone=0.79
    )
    # Под капельником и под поперечиной оставлен узкий уступ.
    p.block(
        "apron",
        CARVED,
        a - 0.148,
        b + 0.148,
        l - 0.243,
        l - 0.186,
        -0.094,
        0.018,
        bevel=0.014,
        tone=0.739,
    )
    for u in (a - 0.166, b + 0.022):
        p.block(
            "foot", CARVED, u, u + 0.144, l + 0.034, l + 0.178, -0.104, -0.052, bevel=0.018, tone=0.711
        )
    for j, (u, v) in enumerate([(a, x - 0.07), (x + 0.07, b)]):
        p.block("step", CARVED, u, v, t - 0.078, t - 0.015, -0.087, -0.049, bevel=0.012, tone=0.753)
        p.block("transom", CARVED, u, v, t - 0.065, t + 0.065, -0.059, 0.248, bevel=0.019, tone=0.805)
        # Малые ромбы свинцового переплёта за каменной четвертью.
        sill = t + 0.065
        pane = box(u, sill, v, h)
        p.solid("glass", GLASS, pane, 0.166, None)
        for side in (-1, 1):
            for d in np.arange(-0.535, 1.21, 0.198):
                bar = (
                    LineString([(u, sill + d), (v, sill + d + side * 0.79)])
                    .buffer(0.006, cap_style="flat")
                    .intersection(pane)
                )
                if bar.area > 1e-5:
                    p.solid("lead", IRON, bar, 0.153 - 0.002 * side, None)
        for edge in (u, v - 0.036):
            p.block("post", OAK, edge, edge + 0.036, l, h, 0.123, 0.158, grain=(0, 1))
        q = Plane(mesh, "light", p.point(0, 0, 0.152 if j == 0 else -0.039), p.u)
        shutter(
            q,
            "leaf",
            u if not j else v,
            l + 0.013,
            t - 0.082,
            v - u - 0.006,
            1 if not j else -1,
            0 if not j else 118,
        )
        if j:
            for pos in (u + 0.2, v - 0.2):
                p.block("bar", IRON, pos, pos + 0.02, l, t - 0.065, 0.188, 0.207, grain=(0, 1))


def aperture(p, op):
    k, kind, x, w, l, h, *_ = op
    a, b = x - w / 2, x + w / 2
    r = (
        0.192
        if kind in ("cross", "door") or k == "A"
        else 0.122
        if kind in ("shop", "shutter")
        else 0.094
    )
    m = CARVED if kind in ("cross", "shop", "door") else CUT
    deep = kind in ("cross", "door")
    face = -0.076 if deep else -0.025
    # Цельная четверть профилированных косяков. Швы дробят старую раму.
    for u in (a - r, b):
        n = 1 if deep or kind == "shop" else max(1, round((h - l) / 0.476))
        for t, z in zip(np.linspace(l, h, n + 1), np.linspace(l, h, n + 1)[1:]):
            p.block(
                "jamb",
                m,
                u,
                u + r,
                t,
                z,
                face if deep else rng.uniform(-0.041, -0.015),
                thick,
                bevel=0.024 if deep else 0,
                tone=rng.uniform(0.717, 0.835) if deep else 0.884,
            )
    p.block(
        "head",
        m,
        a - r,
        b + r,
        h,
        h + r,
        face - 0.027,
        thick,
        bevel=0.021 if deep else 0,
        tone=0.796 if deep else 0.96,
    )
    p.block(
        "sill",
        m,
        a - r,
        b + r,
        l - r,
        l,
        -0.192 if k in "ABK" else -0.087,
        thick,
        bevel=0.017 if deep else 0,
        tone=0.822,
    )
    if deep:
        p.block(
            "drip",
            m,
            a - r - 0.035,
            b + r + 0.035,
            h + r - 0.035,
            h + r + 0.011,
            face - 0.074,
            face - 0.012,
            bevel=0.008,
            tone=0.851,
        )
    if kind == "fill":
        mesh.part = "Plug" + k
        p.block(k, STONE, a, b, l, h, 0.058, thick, tone=1.09)
        if k == "A":
            for u in (a - 0.045, b - 0.032):
                p.block("socket", CUT, u, u + 0.092, l - 0.315, l - 0.18, -0.265, 0.036, tone=0.711)
    elif kind == "door":
        q = Plane(mesh, k, p.point(0, 0, 0.079), p.u)
        door(q, k, a, b, l, h)
        for u in (a, b - 0.032):
            p.block("stop", OAK, u, u + 0.032, l, h, 0.094, 0.121, grain=(0, 1))
        p.block("lip", OAK, a + 0.032, b - 0.032, h - 0.032, h, 0.094, 0.121)
    else:
        mesh.part = "Shadow"
        p.block("stop", BOARD, a, b, l, h, thick - 0.003, None, tone=0.69)
        mesh.part = "Opening" + k
        if kind == "shop":
            stall(p, a, b, l, h)
        if kind == "cross":
            stone_cross(p, x, a, b, l, h)
        if kind == "shutter":
            q = Plane(mesh, k, p.point(0, 0, 0.167), p.u)
            shutter(q, k, a, l + 0.01, h - 0.01, w - 0.005, 1, 0)
    return box(a - r, l - r, b + r, h + r)


traces = json.loads((HERE / "traces.json").read_text())
# Координаты трёх проб на наружном лице, в метрах.
patches = {0: ("smoke", -1.35, 0.45, 8.214, 11.102), 3: ("runoff", -1.005, 2.14, 2.471, 3.82)}


def chain(p, i, half):
    # Общая постель у двух лиц каждого угла. У прежней грани башни
    # две длинные связи перекрывают трещину со стороны поздней пристройки.
    for side in [-1, 1, 0] if i == 3 else [-1, 1]:
        stream = Random(1341 + ((i + (side > 0)) % 4 if side else 8))
        t = -0.123
        j = 0
        while t < eave - 0.001:
            z = min(eave, t + stream.uniform(0.32, 0.517))
            if eave - z < 0.18:
                z = eave
            long, short = stream.uniform(0.57, 0.766), stream.uniform(0.328, 0.476)
            w = long if j % 2 == (side > 0) else short
            d = stream.uniform(0.018, 0.049)
            c = stream.uniform(0.021, 0.071)
            chip = stream.uniform(0.021, 0.075) if 0.26 < t < 1.17 else 0
            tone = stream.uniform(0.69, 0.944)
            if side:
                edge = [
                    (0, t + 0.006),
                    (w - 0.041, t + 0.011),
                    (w, t + c),
                    (w - c, z - 0.011),
                    (0, z - 0.007),
                ]
                if chip and j == 2:
                    edge.extend([(chip, z - 0.102), (0.63 * chip, t + 0.092)])
                shape = Polygon([(side * (half - u), h) for u, h in edge])
            else:
                p.mesh.part = "OldCorner"
                tie = j in (3, 9)
                reach = stream.uniform(0.37, 0.48) if tie else stream.uniform(0.011, 0.096)
                shape = Polygon(
                    [
                        (seam + u, h)
                        for u, h in [
                            (-reach + c, t + 0.009),
                            (w - 0.032, t + 0.019),
                            (w, t + c + 0.021),
                            (w - c, z - 0.011),
                            (-reach + 0.029, z - 0.011),
                            (-reach, z - c - 0.032),
                        ]
                    ]
                )
                tone = 0.97 if tie else max(0.69, tone * 0.91)
                d += 0.018
            p.solid("quoin", CUT, shape, -d, None if p.mesh.lod else 0.012, tone=tone)
            t = z
            j += 1


def footing(p, i, half, skin):
    # Постели цоколя сходят на нет в угловых квадрах.
    mesh.part = "Foot" + str(i)
    for t, z in [(-0.094, 0.254), (0.254, 0.577)]:
        u = -half + 0.304
        while u < half - 0.333:
            v = min(half - 0.28, u + rng.uniform(0.36, 0.737))
            if half - 0.28 - v < 0.20:
                v = half - 0.28
            c = rng.uniform(0.014, 0.055)
            shape = Polygon(
                [
                    (u + 0.008, t + c),
                    (u + 0.048, t + 0.009),
                    (v - 0.017, t + 0.006),
                    (v - 0.006, z - c),
                    (v - 0.036, z - 0.008),
                    (u + c, z - 0.017),
                ]
            ).intersection(skin)
            for part in get_parts(shape):
                if part.area > 0.006:
                    p.solid(
                        "foot", CUT, part, -rng.uniform(0.007, 0.016), None, tone=rng.uniform(0.69, 0.94)
                    )
            u = v


def fields(p, i, skin, half):
    ranges = [(-half, half, i == 2)]
    if i % 2:
        join = -seam if i == 1 else seam
        ranges = [(-half, join, i == 3), (join, half, i == 1)]
    for left, right, annex in ranges:
        p.mesh.part = ("Annex" if annex else "Tower") + str(i)
        area = skin.intersection(box(left, -2, right, 12))
        if p.mesh.lod == 2:
            # Вдали сохраняем низ и закопчённый продух без подробной сетки.
            if i == 0:
                for patch in [box(-0.49, 8.31, 0.1, 9.43), box(-0.72, 9.43, -0.23, 10.06)]:
                    p.solid("smoke", STONE, area.intersection(patch), 0, None)
                    area = area.difference(patch)
            p.solid("base", STONE, area.intersection(box(-half, -2, half, 0.622)), 0, None)
            p.solid("body", STONE, area.intersection(box(-half, 0.622, half, 12)), 0, None)
            continue
        pts = list(get_coordinates(area))
        stride = 1.36 if p.mesh.lod else 0.742
        for u in np.arange(left + 0.14, right, stride):
            for z in np.arange(1.38, peak, stride * 1.25):
                if z < eave or not i % 2 and z < peak - abs(u) * 1.5:
                    pts.append((u, z))
        for u in np.arange(left + 0.051, right, 0.86 if p.mesh.lod else 0.314):
            for h in (0.06, 0.67) if p.mesh.lod else (0.08, 0.368, 0.604, 0.923):
                pts.append((u + rng.uniform(-0.041, 0.041), h + rng.uniform(-0.073, 0.089)))
        if i in patches and not annex:
            label, a, b, l, h = patches[i]
            rows, cols = np.shape(traces[label])
            n = 2 if p.mesh.lod else 1
            pts.extend((u, z) for z in np.linspace(l, h, rows)[::n] for u in np.linspace(a, b, cols)[::n])
        for tri in get_parts(delaunay_triangles(MultiPoint(pts))):
            for g in get_parts(area.intersection(tri)):
                if g.area > 1e-7:
                    p.solid("face", STONE, g, 0, None)


def masonry(i):
    half = length[i] / 2
    p = Bond(mesh, "face" + str(i), origin[i], axes[i]).bind(
        -half, half, [normals[i - 1], normals[(i + 1) % 4]], thick, (thick, thick)
    )
    face = Polygon([(-half, -1.56), (half, -1.56), *profile(i)[::-1]])
    holes = []
    for op in openings[i]:
        mesh.part = "Opening" + op[0]
        holes.append(aperture(p, op))
    if i == 0:
        for x, z, d in [(-2.623, 2.7, 0.133), (-0.832, 2.674, 0.041)]:
            hole = Polygon(
                [
                    (x + u, z + h)
                    for u, h in [
                        (-0.108, -0.075),
                        (0.083, -0.081),
                        (0.098, 0.034),
                        (0.064, 0.091),
                        (-0.094, 0.075),
                    ]
                ]
            )
            holes.append(hole)
            mesh.part = "Shaft"
            p.solid("peg", STONE, hole, d, thick)
    skin = face.difference(union_all(holes))
    assert np.isclose(face.area - skin.area, sum(g.area for g in holes))
    mesh.part = "Core" + str(i)
    p.solid("core", STONE, skin, 0.002, thick)
    fields(p, i, skin, half)
    footing(p, i, half, skin)
    mesh.part = "Quoins" + str(i)
    chain(p, i, half)
    if i in (0, 2):
        mesh.part = "Verge"
        # Узкая постель под кромкой черепицы, у обоих щипцов.
        line = profile(i)
        bed = Polygon([(u, z - 0.048) for u, z in line] + [(u, z + 0.011) for u, z in line[::-1]])
        p.solid("mortar", CUT, bed, -0.041, 0.014, tone=1.082)
    if i == 3:
        mesh.part = "Crack"
        path = [
            (seam - 0.077 + du / 395 + rng.uniform(-0.022, 0.022), z)
            for du, z in zip(traces["crack"], np.linspace(5.96, 0.513, len(traces["crack"])))
        ]
        for j, ((u, z), (v, t)) in enumerate(zip(path, path[1:])):
            if j in (6, 21, 34, 47, 63, 69):
                fork = LineString(
                    [(u, z), (u - 0.083, z + 0.008), (u - 0.112, z - 0.023), (u - 0.167, z - 0.019)]
                )
                p.solid(
                    "fork", STONE, fork.buffer(0.0022, cap_style="flat", join_style="bevel"), -0.004, None
                )
            a, b = [0.0015 + 0.0039 * (0.5 + 0.5 * np.cos(x * 1.73)) for x in (j, j + 1)]
            p.solid(
                "split", STONE, Polygon([(u - a, z), (v - b, t), (v + b, t), (u + a, z)]), -0.003, None
            )


pairs = np.linspace(0.92, 8.49, 10)
stair_start = -1.328
stair_end = stair_start + 0.21 * 15
stair_cut = -0.58


def framing():
    mesh.part = "Floor"
    floor = Plane(mesh, "deck", right=X, up=Y)
    room = Polygon(xy).buffer(-thick, join_style=2)
    floor.solid("floor", BOARD, room, 0, 0.12)
    # Марш поперёк здания проходит между двумя балками на северной стороне.
    lo, hi = pairs[4] + 0.112, pairs[5] - 0.112
    floor.solid("deck", BOARD, room.difference(box(stair_cut, lo, stair_end, hi)), -deck, -deck + 0.044)
    treads = Plane(mesh, "stair")
    for j in range(15):
        u = stair_start + 0.21 * j
        z = (j + 1) * deck / 16
        treads.block("tread", OAK, u, u + 0.213, z - 0.049, z, lo + 0.021, hi - 0.021)
    for y in (lo, hi - 0.049):
        treads.solid(
            "string",
            OAK,
            Polygon(
                [
                    (-1.48, -0.093),
                    (stair_end + 0.022, deck - 0.22),
                    (stair_end + 0.022, deck - 0.044),
                    (-1.48, 0.06),
                ]
            ),
            y,
            y + 0.049,
            grain=(1, 0.97),
        )
    mesh.part = "Loft"
    l, h = pairs[7] + 0.115, pairs[8] - 0.115
    floor.solid("attic", BOARD, room.difference(box(-1.86, l, -0.78, h)), -eave - 0.044, -eave)
    for x in (-1.68, -1.05):
        treads.block(
            "rail", OAK, x - 0.036, x + 0.036, deck, eave + 0.42, l + 0.12, l + 0.207, grain=(0, 1)
        )
    for z in np.arange(deck + 0.31, eave, 0.299):
        treads.block("rung", OAK, -1.646, -1.084, z, z + 0.044, l + 0.13, l + 0.195)
    rim = Plane(mesh, "rim", right=Y)
    for x, a, b, z in [
        (stair_cut - 0.04, lo, hi, deck - 0.044),
        (stair_end + 0.04, lo, hi, deck - 0.044),
        (-1.9, l, h, eave),
        (-0.74, l, h, eave),
    ]:
        mesh.part = "Floor" if z < deck else "Loft"
        gap = 0.017 if z < deck else 0.025
        rim.block("side", OAK, a - gap, b + gap, z - 0.172, z, -x - 0.04, -x + 0.04)
    mesh.part = "Truss"
    joist = Joists(mesh, base)
    for s in (-1, 1):
        axis = unit(np.array([base.k[s], 1.0, 0.0]))
        plane = Plane(mesh, "plate", np.array([s * (base.r - 0.41), 0.0, 0.0]), axis)
        plane.block("beam", OAK, 0.816, 8.593, 6.12, 6.32, -0.111, 0.111)
    for i, y in enumerate(pairs):
        mesh.part = "Floor"
        r = base.r
        joist.block(
            "floor" + str(i),
            OAK,
            -r + 0.31,
            r - 0.31,
            deck - 0.264,
            deck - 0.044,
            y - 0.095,
            y + 0.095,
            end=True,
        )
        mesh.part = "Truss"
        joist.block("tie" + str(i), OAK, -r + 0.08, r - 0.08, 6.32, eave, y - 0.09, y + 0.09, end=True)
        mid = y * base.m
        half = base.r + y * (base.k[1] - base.k[-1]) / 2
        q = Plane(mesh, "pair" + str(i))
        for s in [-1, 1]:
            x = mid + s * half
            slope = (peak - eave) / half
            shape = Polygon([(x, eave), (mid, peak), (mid, peak - 0.23), (x - s * 0.23 / slope, eave)])
            q.solid("rafter", OAK, shape, y - 0.068, y + 0.068, grain=(-s, slope))
        a, b = [half * (peak - 0.23 - z) / (peak - eave) for z in [8.98, 9.16]]
        q.solid(
            "collar",
            OAK,
            Polygon([(mid - a, 8.98), (mid + a, 8.98), (mid + b, 9.16), (mid - b, 9.16)]),
            y - 0.066,
            y + 0.066,
        )


def distance(out, lod):
    target = Mesh(lod, ID)
    target.clean_cut = True
    far = lod == 2
    for i, ops in enumerate(openings):
        half = length[i] / 2
        p = Plane(target, "side" + str(i), origin[i], axes[i])
        face = Polygon([(-half, -1.56), (half, -1.56), *profile(i)[::-1]])
        holes = []
        for k, kind, x, w, l, h, *_ in ops:
            a, b = x - w / 2, x + w / 2
            r = (
                0.192
                if kind in ("cross", "door") or k == "A"
                else 0.122
                if kind in ("shop", "shutter")
                else 0.094
            )
            hole = box(a, l, b, h)
            frame = box(a - r, l - r, b + r, h + r)
            if not far:
                target.part = "Rim"
                p.solid(k + "frame", CUT, frame.difference(hole), -0.035, 0.12, tone=0.81)
            holes.append(hole if far else frame)
            if kind == "fill":
                target.part = "Plug" + k
                p.solid(k, STONE, hole, 0 if far else 0.058, None)
                continue
            target.part = "Shadow" if kind in ("slit", "shop", "cross") else "Leaf"
            p.solid(k, BOARD, hole, 0 if far else 0.098, None, grain=(0, 1))
            if kind == "cross" and not far:
                target.part = "Rim"
                p.block("cross", CUT, x - 0.07, x + 0.07, l, h, -0.051, 0.1)
                p.block("arm", CUT, a, b, l + 0.978, l + 1.11, -0.063, 0.1)
                p.block("sill", CUT, a - r, b + r, l - r, l, -0.192, 0.001)
            if kind == "shop":
                if not far:
                    for u in (a + 0.058, b - 0.058):
                        q = Plane(target, "brace", p.point(u, 0, 0), -p.depth)
                        q.solid(
                            "strut",
                            BOARD,
                            Polygon([(-0.061, 1.142), (0.744, 1.97), (0.668, 2.018), (-0.061, 1.26)]),
                            -0.038,
                            0.038,
                            grain=(1, 1),
                        )
                target.part = "Shop"
                p.block("counter", BOARD, a - 0.09, b + 0.09, l - 0.081, l + 0.005, -0.55, 0.01)
                q = Plane(target, "awning", p.point(0, h, -0.135), p.u, unit(-p.depth - 0.287 * Z))
                q.block("canopy", BOARD, a - 0.05, b + 0.05, 0, 0.931, -0.022, 0.022, grain=(0, 1))
        fields(p, i, face.difference(union_all(holes)), half)
        if not far:
            target.part = "Quoins" + str(i)
            chain(p, i, half)
        elif i == 3:
            target.part = "OldCorner"
            p.solid("old", STONE, box(seam - 0.05, 0, seam + 0.47, eave), -0.042, None)
            target.part = "Rim"
            p.solid("cross", STONE, box(0.50, 4.061, 0.64, 5.808), -0.05, None)
            p.solid("arm", STONE, box(-0.17, 5.058, 1.31, 5.188), -0.061, None)
    save(target, out / f"K6_{lod}.npz")


def stains(data):
    xyz, wear, part = data["xyz"], data["Wear"], data["part"]
    for i, (label, a, b, l, h) in patches.items():
        select = part == "Tower" + str(i)
        u = (xyz[select] - origin[i]) @ axes[i]
        z = xyz[select, :, 2]
        grid = np.asarray(traces[label]) / 255.0
        rows, cols = grid.shape
        ix = np.rint((u - a) * (cols - 1) / (b - a)).astype(int)
        iy = np.rint((h - z) * (rows - 1) / (h - l)).astype(int)
        mask = grid[iy.clip(0, rows - 1), ix.clip(0, cols - 1)]
        mask[(u < a - 0.001) | (u > b + 0.001) | (z < l - 0.001) | (z > h + 0.001)] = 0
        if label == "smoke":
            wear[select, :, 1] = 0.974 * mask
        else:
            wear[select, :, 2] += mask * 0.92
            wear[select, :, 0] += mask * 0.54
            wear[select, :, 1] += mask * 0.2


def save(target, path):
    uv = cover(target, base, eave, peak, np.eye(3), np.zeros(3))
    target.save(path)
    with np.load(path) as arrays:
        data = dict(arrays)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    for i, rec in enumerate(target.faces):
        if rec[1] in (CUT, CARVED):
            data["Piece"][i] = [rec[4], 2 + rec[5]]
            data["Metres"][i] += rec[7:9]
    x, y, z = data["xyz"].transpose(2, 0, 1)
    mat, part, wear = data["mat"], data["part"], data["Wear"]
    stone = np.isin(mat, [CUT, CARVED, STONE])
    wet = np.clip(
        (0.695 + 0.137 * np.sin(2.07 * x + 1.81 * y) + 0.099 * np.cos(5.4 * x - 4.1 * y) - z) * 1.41, 0, 1
    )
    wear[stone, :, 0] = wet[stone] * 0.84
    wear[stone, :, 2] = wet[stone] * 0.76
    wear[stone, :, 3] = 0.429
    wear[part == "OldCorner", :, 3] = 0.891
    wear[part == "OldCorner", :, 0] += 0.22
    wear[mat == CARVED, :, 3] = 0.614
    wear[part == "Shadow"] = [0.81, 0.95, 0.435, 0.952]
    wear[part == "Shaft"] = [0.63, 0.69, 0.34, 0.854]
    wear[part == "Crack"] = [0.63, 0.76, 0.35, 0.78]
    data["Piece"][mat == STONE] = [0.912, 2.1]
    data["Piece"][part == "Crack"] = [0.69, 2.1]
    for phase, gain, sx, sy, du, dv, age in [
        ("Tower", 0.948, 1.22, 0.993, 0.12, 0.721, 0.74),
        ("Annex", 1.14, 1.56, 1.31, 1.83, -0.608, 0.476),
        ("Plug", 1.206, 1.75, 1.48, 0.93, -0.33, 0.532),
    ]:
        select = np.char.startswith(part, phase)
        data["Piece"][select] = [gain, 2.1]
        wear[select, :, 3] = age
        u, v = data["Metres"][select].transpose(2, 0, 1)
        data["Metres"][select] = np.stack(
            [
                u * sx + du + 0.052 * np.sin(v * 3.1 + u * 1.14),
                v * sy + dv + 0.041 * np.sin(1.71 * u + v * 0.63) + 0.022 * np.sin(u * 3.8 - v * 1.9),
            ],
            axis=2,
        )
    # У прилавка нижний камень вытерт рукавами и корзинами.
    wipe = stone[:, None] & (abs(y) < 0.13) & (abs(x + 1.765) < 0.96) & (z < 1.12) & (z > 0.23)
    wear[wipe] *= [0.21, 1, 0.17, 0.41]
    stains(data)
    # Наклонный скат к северу сохнет дольше. Конёк у обоих сухой.
    roof = mat == TILE
    lip = np.clip((7.83 - z[roof]) / 1.54, 0, 1)
    north = (x[roof] > 0) * np.clip((10.4 - z[roof]) / 2.68, 0, 1)
    wear[roof, :, 2] = 0.749 * lip + 0.238 * north
    # Проба K6 откалибрована на 37 лет после покрытия.
    exposure = (1513 - years["roof"]) / 37.0
    wear[roof, :, 3] = exposure * (0.093 + 0.682 * lip + 0.162 * north)
    wear[:] = wear.clip(0, 1)
    # Все узлы, включая проёмы и несущие части, следуют завалу стен.
    x += 0.004 * z
    y += 0.002 * z
    np.savez(path, **data)
    print("Exterior", np.count_nonzero(~np.isin(part, ["Floor", "Loft", "Truss"])))


def build(out):
    for i in range(4):
        masonry(i)
    framing()
    save(mesh, out / "K6.npz")
    np.save(out / "xy.npy", xy)
    for lod in (1, 2):
        distance(out, lod)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
