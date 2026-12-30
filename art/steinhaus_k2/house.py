"""Двор иоаннитов. Чертёж в метрах от северного щипца. Опорная точка экспорта — порог к погосту."""

import math, json, sys
from pathlib import Path
from random import Random
import numpy as np
from shapely import Polygon, box, LineString, union_all, get_parts, MultiPoint, delaunay_triangles
import route

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "buergerhaeuser/konstruktor"),
    str(HERE.parent / "steinhaus_k4"),
    str(HERE.parents[1] / "tools"),
]
import houses
from frame import TILE, GLASS, Mesh, Plane, OAK, BOARD, IRON, STONE, LIME, X, Y, Z, unit
from houses import Plot, Wall, Joists
from joinery import door, shutter
from stone import cover
from stadtaufbau.geometry import Model

eave, peak, thick, deck = 8.00, 13.80, 0.81, 3.54
houses.EAVE = eave


def ridge(y):
    # Западный скат 51° по нормали к стене, восточный принимает разницу ширины.
    return base.r + base.k[1] * y - west_run


def apex(p):
    return (ridge(p.o[1]) - p.o[0]) / (p.u[0] - base.k[1] * p.u[1])


class Rectory(Plot):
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
            y = points[:, 1]
            run = self.r + (self.k[1] - self.k[-1]) * y / 2
            # Переносим конёк пропорционально высоте, не отрывая черепицу от карниза.
            points[:, 0] += (ridge(y) - self.m * y) * (points[:, 2] - eave) / (self.pitch * run)


class Bond(Wall):
    def point(self, x, z, d):
        if d < 0:
            for a, k in zip(self.limits, self.slopes):
                if abs(a - x) < 1e-7:
                    x += d * k
        return super().point(x, z, d)


outline = route.foot[[9, 0, 1, 2]]
base = Rectory(
    dict(
        trade="rope",
        width=np.linalg.norm(outline[1] - outline[0]),
        depth=np.linalg.norm(outline[2] - outline[1]),
    ),
    outline,
)
base.pitch, base.jet = math.tan(math.radians(51)), 0
west_run = (peak - eave) / base.pitch * math.hypot(1, base.k[1])
xy = base.xy
axis = unit(np.roll(xy, -1, axis=0) - xy)
length = np.linalg.norm(np.roll(xy, -1, axis=0) - xy, axis=1)
depth = np.cross(Z, np.c_[axis, np.zeros(4)])


def local(q):
    return (np.array(q) - base.origin) @ base.axes


def plane(name, a, b, height=0, up=Z):
    return Plane(mesh, name, np.r_[local(a), height], np.r_[unit(local(b) - local(a)), 0.0], up)


# Лист 27. Оси по проекции LAD 1191076, от северного угла фасада.
west_axes = (2.27, 4.31, 6.16, 8.18, 10.28, 12.72, 15.05, 17.13, 19.43, 21.93)
entrance = 12.89
threshold = outline[1] + entrance * unit(outline[2] - outline[1])
mesh = Mesh(0, "house_johanniter")
mesh.clean_cut = True
rng = Random(1497)
CUT, CARVED = "Limestone", "Ashlar"
traces = json.loads((HERE / "traces.json").read_text())
# Отверстия в свету. У бывшего входа заделка до порога. Скат бочек уходит ниже земли.
cellar_x = base.r + local(route.cellar)[0]
lights = [
    [
        ("cellar", cellar_x, 1.39, -1.59, 0.41),
        ("slit", 7.03, 0.29, 1.85, 2.52),
        ("cell", 3.16, 0.41, 5.02, 6.17),
        ("cell", 5.51, 0.39, 4.96, 6.11),
        ("slit", 4.24, 0.32, 8.52, 9.37),
        ("slit", 4.13, 0.205, 10.48, 11.02),
    ],
    [
        ("chute", 2.62, 1.85, -0.69, 0.67),
        ("door", entrance, 1.25, 0.085, 2.23),
        ("former", 6.39, 1.09, 0.042, 1.92),
        *[("slit", west_axes[i], 0.26, 2.04, 2.75) for i in (3, 7, 9)],
        # Три глухих оси 3, 6 и 9. Два средника и пять светов келий на остальных.
        *[("cell", west_axes[i], 0.30, 6.02, 7.16) for i in (0, 3, 4, 7, 9)],
        *[("pair", west_axes[i], 1.34, 5.75, 7.39) for i in (1, 6)],
    ],
    [
        ("slit", 1.45, 0.29, 1.71, 2.47),
        ("shutter", 5.76, 0.70, 1.54, 2.51),
        ("cell", 3.35, 0.33, 6.08, 7.20),
        ("cell", 6.52, 0.32, 6.08, 7.20),
        ("slit", 3.71, 0.28, 9.45, 10.29),
        ("slit", 5.74, 0.26, 9.29, 10.13),
        ("slit", 4.64, 0.22, 11.88, 12.52),
    ],
    [
        ("slit", 2.78, 0.26, 1.59, 2.33),
        ("shutter", 6.55, 0.61, 1.62, 2.72),
        *[("cell", x, 0.33, 5.02, 6.23) for x in (1.65, 4.05, 7.27)],
        ("slit", 22.86, 0.24, 5.27, 6.06),
    ],
]


def arch(p, kind, x, w, l, h):
    r = w / 2
    a, b = x - r, x + r
    size = {"chute": 0.275, "door": 0.204, "cellar": 0.19, "former": 0.194}[kind]
    rise = {"chute": 0.334, "door": 0.389, "cellar": 0.272, "former": 0.749}[kind]
    active = kind in ("door", "cellar")
    front = -0.069 if active else -0.034
    mesh.part = "Surround"
    for j in (a - size, b):
        aa = np.linspace(l, h, round((h - l) / 0.39) + 1)
        for k in range(1, len(aa) - 1):
            aa[k] += rng.uniform(-0.086, 0.086)
        for u, v in zip(aa, aa[1:]):
            p.block(
                kind,
                CUT,
                j,
                j + size,
                u,
                v,
                front + rng.uniform(-0.008, 0.014),
                thick,
                tone=rng.uniform(0.74, 0.97),
                bevel=0.014,
            )
    p.block(
        "threshold",
        CUT,
        a - size,
        b + size,
        l - size,
        l,
        -0.225 if active else -0.074,
        thick,
        bevel=0.018,
        tone=0.846,
    )

    def ring(t):
        # Центры двух дуг прежней двери смещены от середины в противоположные стороны.
        if kind == "former":
            k = (rise**2 - r**2) / (2 * r)
            al = math.acos(k / (k + r))
            return [
                (
                    x + sign * ((k + r) * math.cos(i * al / 6) * (r + t) / r - k * (r + t) / r),
                    h + (k + r + t) * math.sin(i * al / 6),
                )
                for sign in (-1, 1)
                for i in (range(7) if sign < 0 else range(5, -1, -1))
            ]
        radius = (r * r + rise**2) / (2 * rise)
        al = math.asin(r / radius)
        return [
            (
                x + (r + t) * math.sin(i) / math.sin(al),
                h + ((radius + t) * math.cos(i) - (radius + t) * math.cos(al)),
            )
            for i in np.linspace(-al, al, 15)
        ]

    inner, outer = ring(0), ring(size)
    for i in range(len(inner) - 1):
        block = Polygon([inner[i], inner[i + 1], outer[i + 1], outer[i]])
        p.solid(
            kind,
            CUT,
            block,
            front + rng.uniform(-0.019, 0.008),
            thick,
            tone=rng.uniform(0.71, 0.93),
            bevel=0.012,
        )
    area = Polygon([(a, l), *inner, (b, l)])
    if active:
        mesh.part = "Leaves"
        # Косяки задают ось. Wall.point на торце сдвинул бы полотно вдоль скоса угла.
        q = Plane(mesh, kind, p.o + p.v * l + p.depth * 0.123, p.u)
        door(q, kind, a, b, 0, h - l)
        p.solid("head", OAK, Polygon(inner), 0.171, 0.244, grain=(0, 1), tone=0.907)
        p.block("rail", OAK, a, b, h - 0.042, h + 0.003, 0.148, 0.17, tone=0.79)
    else:
        mesh.part = "Plug" + kind
        p.solid(kind, STONE, area, 0.069 if kind == "chute" else 0.102, thick)
    return Polygon([(a - size, l - size), *outer, (b + size, l - size)])


def light(p, kind, x, w, l, h):
    a, b = x - w / 2, x + w / 2
    pair = kind == "pair"
    t = 0.14 if pair else 0.095
    mesh.part = "Lights"
    m = CARVED if pair else CUT
    for j in (a - t, b):
        for lo, hi in [(l, l + 0.473), (l + 0.473, h)]:
            p.block(
                "jamb",
                m,
                j,
                j + t,
                lo,
                hi,
                -0.064 if pair else -0.042,
                thick,
                bevel=0.013,
                tone=rng.uniform(0.78, 0.94),
            )
    p.block("sill", m, a - t, b + t, l - t, l, -0.166 if pair else -0.083, thick, bevel=0.015, tone=0.86)
    p.block("head", m, a - t, b + t, h, h + t, -0.077 if pair else -0.045, thick, bevel=0.013, tone=0.89)
    cut = box(a - t, l - t, b + t, h + t)
    mesh.part = "Shadow"
    p.block("back", BOARD, a, b, l, h, 0.62, None)
    if pair:
        mesh.part = "Windows"
        p.block(
            "mullion", m, x - 0.062, x + 0.062, l, h, -0.064, 0.275, grain=(0, 1), bevel=0.018, tone=0.82
        )
        p.block(
            "lip",
            m,
            a - t - 0.023,
            b + t + 0.023,
            l - t - 0.044,
            l - t,
            -0.109,
            0.011,
            bevel=0.01,
            tone=0.767,
        )
        for u, v in [(a, x - 0.062), (x + 0.062, b)]:
            pane = box(u, l, v, h)
            p.solid("light", GLASS, pane, 0.194, None)
            for sign in (-1, 1):
                for dz in np.arange(-0.76, 2.49, 0.227):
                    bar = (
                        LineString([(u, l + dz), (v, l + dz + sign * 0.748)])
                        .buffer(0.0081, cap_style="flat")
                        .intersection(pane)
                    )
                    if bar.area > 1e-5:
                        p.solid("lead", IRON, bar, 0.179 + sign * 0.002, None)
            for edge in (u, v - 0.037):
                p.block("post", OAK, edge, edge + 0.037, l, h, 0.143, 0.187, grain=(0, 1))
        if x < 6:
            # Остаток левой половины светового проёма 1379. Правая стойка срублена при расширении.
            mesh.part = "OldLight"
            j = a - t
            p.block("jamb", CUT, j - 0.247, j - 0.163, 6.02, 7.16, -0.031, thick, tone=0.703, bevel=0.009)
            for z in [5.936, 7.16]:
                p.block("end", CUT, j - 0.247, j, z, z + 0.084, -0.051, thick, bevel=0.007, tone=0.74)
            p.block("plug", STONE, j - 0.163, j, 6.02, 7.16, 0.072, thick)
            cut = cut.union(box(j - 0.247, 5.936, j, 7.244))
    elif kind == "shutter":
        mesh.part = "Leaves"
        shutter(
            Plane(mesh, "leaf", p.o + p.depth * 0.142, p.u),
            "board",
            a,
            l + 0.014,
            h - 0.014,
            w - 0.008,
            1,
            0,
        )
    else:
        mesh.part = "Lights"
        p.block("iron", IRON, x - 0.011, x + 0.011, l, h, 0.188, 0.211, grain=(0, 1))
        if kind == "cell":
            p.block("glass", GLASS, a, b, l, h, 0.306, None)
            p.block("iron", IRON, a, b, h - 0.36, h - 0.34, 0.205, 0.228)
    return cut


def surf(p, name, m, area, d, samples):
    # Мелкая сеть нужна только по краю воды. Разбивка поля не меняет фазу материала.
    left, lo, right, hi = area.bounds
    corners = [(left, lo), (right, lo), (right, hi), (left, hi)]
    for cell in get_parts(delaunay_triangles(MultiPoint([*corners, *samples]))):
        for part in get_parts(area.intersection(cell)):
            if part.area > 1e-6 and part.geom_type == "Polygon":
                p.solid(name, m, part, d, None)


COAT = "Lime_Rubble"

# Север от востока, запад от севера, южный щипец от запада, восток от юга.
# Расстояние вдоль стены и высота обнажения над порогом в метрах (F).
# У северного угла сыро. На западе под правым концом подоконника 4,31 м летит вода.
loss = (
    [(0, 2.52), (1.6, 1.98), (2.77, 1.47), (4.36, 2.32), (5.92, 2.08), (7.7, 3.55), (length[0], 3.64)],
    [
        (0, 3.64),
        (1.01, 3.39),
        (2.8, 2.06),
        (4.08, 2.53),
        (4.91, 3.96),
        (5.37, 3.68),
        (6.32, 2.73),
        (8.5, 2.95),
        (9.11, 1.74),
        (10.76, 1.25),
        (11.64, 1.71),
        (13.37, 0.78),
        (15.5, 1.54),
        (17.91, 1.03),
        (18.7, 1.38),
        (19.65, 0.42),
        (20.29, 0.89),
        (21.02, 1.82),
        (22.55, 1.36),
        (length[1], 0.71),
    ],
    [
        (0, 0.71),
        (1.34, 0.88),
        (2.42, -0.57),
        (3.8, -0.52),
        (5.32, 0.93),
        (6.12, 1.31),
        (7.29, -0.48),
        (8.08, -0.43),
        (length[2], 0.54),
    ],
    [
        (0, 0.54),
        (1.3, 1.17),
        (3.36, 0.62),
        (6.03, 1.59),
        (9.86, 1.1),
        (14.13, 2.23),
        (16, 0.77),
        (20, 1.64),
        (length[3], 2.52),
    ],
)


def edge_profile(i, size):
    profile = np.array(traces["edge"])
    if i != 1:
        profile = np.roll(profile, 73 * i + 114)[::3]
        if i == 0:
            profile = profile[::-1]
    curve = np.convolve(np.pad(profile, 7, mode="edge"), np.hanning(15) / 7, mode="valid")
    x = np.linspace(0, size, len(profile))
    uneven = (469 - curve) / 107 + (curve - profile) / 235
    h = np.interp(x, *zip(*loss[i])) + uneven * np.minimum(1, 3 * np.minimum(x, size - x))
    return x, h


def coating(p, i, wall, size):
    # Вблизи сгущаем сетку у границы утраты. Профиль один на всех уровнях.
    p.mesh.part = f"Coat{i}"
    step = (0.25, 0.55, 3.2)[p.lod]
    xx, hh = edge_profile(i, size)
    sample = []
    for x in np.linspace(0, size, 1 + math.ceil(size / step)):
        h = np.interp(x, xx, hh)
        for offset in (
            (-0.62, -0.28, 0, 0.28, 0.62)
            if p.lod == 0
            else (-0.65, 0, 0.65)
            if p.lod == 1
            else (-0.65, 0.65)
        ):
            sample.append((x, h + offset))
        if p.lod < 2:
            sample.extend((x, z) for z in (0.12, 0.68, 1.14))
    if i == 1 and p.lod == 0:
        sample.extend((x, z) for x in np.linspace(3.29, 5.33, 26) for z in np.linspace(4.31, 5.58, 20))
    surf(p, "coat", COAT, wall, 0, sample)


def masonry(i, floor_y):
    n = length[i]
    p = Bond(mesh, "wall" + str(i), np.r_[xy[i], 0], np.r_[axis[i], 0]).bind(
        0, n, [depth[i - 1], depth[(i + 1) % 4]], thick, [thick] * 2
    )
    top = [(n, eave), (0, eave)]
    if i % 2 == 0:
        u = apex(p)
        top.insert(1, (u, peak))
        # У обоих щипцов плитняк несёт известковую постель под последним рядом черепицы.
        mesh.part = "Verge"
        q = Plane(mesh, "verge", p.o, p.u)
        for corner in [0, n]:
            slope = (peak - eave) / (u - corner)
            start = corner - math.copysign(0.14, slope)

            def strip(x, y, z, h):
                a = eave + slope * (x - corner)
                b = eave + slope * (y - corner)
                return Polygon([(x, a + z), (y, b + z), (y, b + h), (x, a + h)])

            q.solid("bed", LIME, strip(start, u, -0.077, 0.018), -0.057, 0.102)
            pieces = np.linspace(start, u, 15)
            for x1, x2 in zip(pieces, pieces[1:]):
                q.solid(
                    "edge", CUT, strip(x1, x2, -0.188, -0.066), -0.061, 0.159, bevel=0.007, tone=0.857
                )
    face = Polygon([(0, -1.92), (n, -1.92), *top])
    voids = []
    for op in lights[i]:
        make = arch if op[0] in ("door", "cellar", "chute", "former") else light
        voids.append(make(p, *op))
    cut = union_all(voids)
    assert face.covers(cut) and abs(cut.area - sum(h.area for h in voids)) < 1e-6
    wall = face.difference(cut)
    mesh.part = "Masonry"
    # Единственное лицо на нулевой отметке. Сохраняем откосы и тыл стены.
    start = len(mesh.faces)
    p.solid("core", STONE, wall, 0, thick)
    mesh.faces[start:] = [f for f in mesh.faces[start:] if np.max((f[2] - p.o) @ p.depth) > 0.001]
    coating(p, i, wall, n)
    if i == 1:
        # Школьный колокол висит на готовом крюке из общего слоя предметов.
        mesh.part = "Bracket"
        hook = next(
            pt
            for item in json.loads((HERE.parent / "geraete/placement.json").read_text())["items"]
            if item["id"] == "gear_hook"
            for pt in item["points"]
            if pt["place"] == "place.commandery_john"
        )
        a, b, h = hook["at"]
        pos = np.dot(local([a, b]) - p.o[:2], p.u[:2])
        z = h + 0.271 - floor_y
        p.block(
            "beam",
            OAK,
            pos - 0.065,
            pos + 0.065,
            z - 0.034,
            z + 0.096,
            -0.418,
            0.272,
            end=True,
            bevel=0.014,
            tone=0.734,
        )
        p.block(
            "plate",
            OAK,
            pos - 0.104,
            pos + 0.104,
            z - 0.298,
            z + 0.151,
            -0.087,
            0.041,
            grain=(0, 1),
            bevel=0.011,
            tone=0.785,
        )
        p.block(
            "strap", IRON, pos - 0.071, pos + 0.071, z - 0.039, z + 0.103, -0.369, -0.329, bevel=0.004
        )
        bracket = Plane(mesh, "bracket", p.point(pos, 0, 0), p.depth)
        bracket.solid(
            "knee",
            OAK,
            Polygon([(-0.077, z - 0.221), (-0.077, z - 0.127), (-0.142, z - 0.034), (-0.214, z - 0.034)]),
            -0.045,
            0.045,
            grain=(-1, 1),
        )

    # Отдельные угловые камни в перевязку только внизу.
    mesh.part = "Corners"
    for j in (0, 1):
        # У юго-западного угла побелка перекрывает верх перевязки.
        # Границы рядов на обеих сторонах угла совпадают.
        southwest = (i + j) % 4 == 2
        levels = (
            (-0.15, 0.082, 0.393, 0.617, 0.952, 1.228, 1.54, 1.725, 2.067, 2.325)
            if southwest
            else np.linspace(-0.15, 2.325, 10)
        )
        for level, (sill, head) in enumerate(zip(levels, levels[1:])):
            if southwest and level >= 4:
                continue
            width = rng.uniform(0.24, 0.38) + 0.18 * ((level + i) % 2)
            if southwest:
                width = ([0.41, 0.335, 0.518, 0.21] if j else [0.309, 0.612, 0.247, 0.435])[level]
            lo, hi = (n - width, n) if j else (0, width)
            if cut.intersects(box(lo, sill, hi, head)):
                continue
            inward, corner = (lo, hi) if j else (hi, lo)
            pts = [
                (corner, sill),
                (inward, sill + 0.018),
                (inward + rng.uniform(-0.041, 0.039), head - 0.025),
                (corner, head - 0.001),
            ]
            p.solid("bond", CUT, Polygon(pts), -0.026, 0.145, tone=rng.uniform(0.75, 0.974), bevel=0.012)


def frame():
    mesh.part = "Floor"
    floor = Plane(mesh, "floor", right=X, up=Y)
    room = Polygon(xy).buffer(-0.798, join_style=2)
    floor.solid("deck", BOARD, room.difference(box(-3.30, 5.2, -2.14, 9.43)), -deck, -deck + 0.044)
    mesh.part = "Loft"
    floor.solid("loft", BOARD, room.difference(box(-1.68, 5.2, -0.53, 9.43)), -eave - 0.04, -eave)
    for a, b, lo, hi in [(-3.30, -2.14, 0, deck - 0.044), (-1.68, -0.53, deck, eave)]:
        mesh.part = "Floor" if lo == 0 else "Loft"
        q = Plane(mesh, "stairs")
        for side in [a - 0.145, b]:
            q.block("header", OAK, side, side + 0.145, hi - 0.22, hi, 4.963, 9.78)
        for j in range(19):
            u = 5.2 + 4.23 * j / 19
            z = lo + (hi - lo) * (j + 1) / 19
            q.block("step", BOARD, a, b, z - 0.052, z, u, u + 4.23 / 19)
        support = Plane(mesh, "stair", right=Y)
        for side in [a, b - 0.087]:
            support.solid(
                "string",
                OAK,
                Polygon([(5.2, lo), (5.2, lo + 0.18), (9.43, hi), (9.43, hi - 0.18)]),
                -side - 0.087,
                -side,
                grain=(1, 1),
            )
    pairs = np.linspace(0.96, 22.58, 28)
    mesh.part = "Truss"
    joist = Joists(mesh, base)
    for s in (-1, 1):
        axis = unit(np.array([base.k[s], 1.0, 0.0]))
        plane = Plane(mesh, "plate", np.array([s * (base.r - 0.41), 0.0, 0.0]), axis)
        plane.block("beam", OAK, 0.816, 22.87, eave - 0.43, eave - 0.21, -0.111, 0.111)
    for i, y in enumerate(pairs):
        mesh.part = "Floor"
        r = base.r
        if 5.1 < y < 9.53:
            # Две продольные обвязки принимают укороченные балки по сторонам проёма.
            for x1, x2 in [(-r + 0.31, -3.22), (-1.986, r - 0.31)]:
                joist.block(
                    "header", OAK, x1, x2, deck - 0.264, deck - 0.044, y - 0.095, y + 0.095, end=True
                )
        else:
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
        if 5.1 < y < 9.53:
            for x1, x2 in [(-r + 0.08, -1.64), (-0.397, r - 0.08)]:
                joist.block("short_tie", OAK, x1, x2, eave - 0.21, eave, y - 0.09, y + 0.09, end=True)
        else:
            joist.block(
                "tie" + str(i), OAK, -r + 0.08, r - 0.08, eave - 0.21, eave, y - 0.09, y + 0.09, end=True
            )
        mid = ridge(y)
        q = Plane(mesh, "pair" + str(i))
        for s in [-1, 1]:
            x = s * base.r + y * base.k[s]
            slope = (peak - eave) / abs(x - mid)
            shape = Polygon([(x, eave), (mid, peak), (mid, peak - 0.23), (x - s * 0.23 / slope, eave)])
            q.solid("rafter", OAK, shape, y - 0.068, y + 0.068, grain=(-s, slope))

        def collar(s, h):
            return mid + (s * base.r + y * base.k[s] - mid) * (peak - 0.23 - h) / (peak - eave)

        q.solid(
            "collar",
            OAK,
            Polygon([(collar(s, h), h) for s, h in [(-1, 10.43), (1, 10.43), (1, 10.61), (-1, 10.61)]]),
            y - 0.066,
            y + 0.066,
        )


def service(mesh):
    make_arch, make_light = (simple, simple) if mesh.lod else (arch, light)
    # Северный выступ портика и длинное восточное крыло следуют поворотам L70.
    for porch in (False, True):
        points = local(route.foot[9:13] if porch else route.foot[3:10])

        def level(pt):
            return 3.94 + pt[1] * 0.70 if porch else 3.21 + 0.46 * (pt[0] + 9.92)

        for i, (a, b) in enumerate(zip(points, points[1:])):
            n = np.linalg.norm(b - a)
            p = Plane(mesh, "wing" + str(i), np.r_[a, 0], np.r_[unit(b - a), 0])
            wall = Polygon([(0, -0.96), (n, -0.96), (n, level(b)), (0, level(a))])
            if porch and i == 1:
                wall = wall.difference(make_arch(p, "door", n * 0.56, 1.01, 0.018, 2.104))
            if not porch and i == 5:
                wall = wall.difference(make_arch(p, "door", 1.64, 1.16, 0.024, 2.01))
                wall = wall.difference(make_light(p, "shutter", 3.65, 0.646, 1.25, 2.16))
            if not porch and i == 3:
                for x in [2.91, 7.44, 9.72]:
                    wall = wall.difference(make_light(p, "slit", x, 0.255, 1.55, 2.33))
            mesh.part = "Porch" if porch else "Wing"
            p.solid("wall", STONE, wall, 0, None if mesh.lod else 0.46)
            p.solid(
                "chalk",
                LIME,
                wall.intersection(box(0, 0.82 if porch else 1.64, n, 8)),
                -0.013,
                None if mesh.lod else 0.003,
            )
        outline = Polygon(points).buffer(0.114, join_style=2)
        if porch:
            roof = Plane(mesh, "porch", [0, 0, 3.94], X, unit(Y + 0.70 * Z))
        else:
            roof = Plane(mesh, "wing", [0, 0, level([0, 0])], -Y, unit(X + 0.46 * Z))
        poly = Polygon(
            [
                (
                    np.dot(np.r_[pt, level(pt)] - roof.o, roof.u),
                    np.dot(np.r_[pt, level(pt)] - roof.o, roof.v),
                )
                for pt in outline.exterior.coords
            ]
        )
        roof.solid("tiles", TILE, poly, -0.071, 0.003)
        if not mesh.lod:
            roof.solid("boards", BOARD, poly, 0.003, 0.055)


def stair():
    mesh.part = "Cellar"
    p = Plane(mesh, "cellar", [cellar_x - base.r, 0, 0])
    for i in range(9):
        z = -0.04 - (i + 1) * 1.55 / 9
        y = -2.02 + i * 2.02 / 9
        p.block("tread", CUT, -0.703, 0.703, z - 0.24, z, y, y + 2.02 / 9, bevel=0.014, tone=0.74)
    q = Plane(mesh, "cheek", p.o, Y)
    for x in (-0.90, 0.704):
        q.solid(
            "side", STONE, Polygon([(-2.02, -1.84), (0, -1.84), (0, 0.93), (-2.02, 0.087)]), x, x + 0.196
        )
    # Сходни под двумя закрытыми створками. Поворот крышек можно смотреть без земли в исходнике.
    mesh.part = "Hatch"
    ramp = Plane(mesh, "hatch", p.point(0, 0.087, -2.02), X, unit([0, 2.02, 0.843]))
    run = math.hypot(2.02, 0.843)
    for i in range(12):
        x = -0.895 + i * 0.149
        ramp.block("lid" + str(i), BOARD, x, x + 0.147, 0, run, -0.057, 0, grain=(0, 1), bevel=0.005)
    for x in (-0.9, 0.27):
        for z in (0.295, run - 0.29):
            ramp.block("strap", IRON, x, x + 0.63, z, z + 0.05, -0.069, -0.057)
    for x in (-0.124, 0.083):
        ramp.block("pull", IRON, x, x + 0.041, 0.735, 0.894, -0.105, -0.057, grain=(0, 1), bevel=0.006)


def fence():
    mesh.part = "Enclosure"
    for j, line in enumerate(route.walls):
        for a, b in zip(line, line[1:]):
            p = plane("wall", a, b)
            n = np.linalg.norm(np.subtract(b, a))
            p.block("curb", STONE, 0, n, -0.49, 0.117, -0.114, 0.114)
            count = round(n / 0.198)
            for i in range(count):
                top = rng.uniform(1.48, 1.584) + 0.017 * math.sin(1.3 * i)
                u = i * n / count
                p.block(
                    f"pale{j}-{i}",
                    BOARD,
                    u,
                    u + n / count - 0.009,
                    0.113,
                    top,
                    -0.022,
                    0.025,
                    grain=(0, 1),
                    bevel=0.004,
                    tone=rng.uniform(0.799, 1.095),
                )
            for z in (0.291, 1.19):
                p.block("rail", OAK, 0, n, z, z + 0.102, 0.025, 0.102, tone=0.767)
            for x in np.linspace(0.075, n - 0.075, max(2, math.ceil(n / 2) + 1)):
                p.block(
                    "post",
                    OAK,
                    x - 0.071,
                    x + 0.071,
                    -0.34,
                    1.621,
                    -0.071,
                    0.072,
                    grain=(0, 1),
                    bevel=0.007,
                )
    for sign, pos, (a, b) in zip((1, -1), route.piers, route.leaves):
        p = plane("pier", pos, pos + route.u)
        # Отбойник с уклоном к опоре. Свет остаётся 2,60 м и на высоте ступицы.
        guard = Plane(mesh, "guard", p.o, p.u, p.depth)

        def block(name, z, hi, lift, tone):
            shape = Polygon(
                [
                    (sign * x, y)
                    for x, y in [
                        (-0.18, -0.18),
                        (0.18 - lift, -0.18),
                        (0.18 - lift, 0.102),
                        (0.092 - lift, 0.27),
                        (-0.176, 0.192),
                    ]
                ]
            )
            guard.solid(name, CUT, shape, -hi, -z, bevel=0.011, tone=tone)

        block("sill", -0.43, 0.335, 0, 0.796)
        block("scuff", 0.335, 0.401, 0.015, 1.116)
        block("upper", 0.401, 0.531, 0.005, 0.867)
        p.block("pillar", OAK, -0.157, 0.157, 0.531, 2.019, -0.153, 0.153, grain=(0, 1), bevel=0.017)
        p.block("cap", OAK, -0.179, 0.179, 2.019, 2.109, -0.179, 0.179, bevel=0.016)
        q = plane("gate", a, b)
        for i in range(7):
            x = i * 1.29 / 7
            q.block(
                "board" + str(i),
                BOARD,
                x,
                x + 1.29 / 7 - 0.007,
                -0.048,
                1.597,
                -0.022,
                0.022,
                grain=(0, 1),
                bevel=0.005,
            )
        for z in (0.163, 1.265):
            q.block("rail", OAK, 0, 1.29, z, z + 0.118, 0.022, 0.065)
            q.block("strap", IRON, -0.052, 0.81, z + 0.033, z + 0.081, -0.036, -0.022)
        q.solid(
            "strut",
            OAK,
            Polygon([(0, 0.281), (0.165, 0.281), (1.29, 1.265), (1.125, 1.265)]),
            0.022,
            0.065,
            grain=(1, 0.87),
        )


def fixtures():
    toilet, wood = [np.array(f["at"]) for f in route.court["fixtures"]]
    mesh.part = "Privy"
    p = plane("shed", toilet, toilet + route.street)
    end = Plane(mesh, "end", p.o, p.depth)
    for x in (-0.447, 0.403):
        end.solid(
            "end",
            BOARD,
            Polygon([(-0.45, -0.28), (0.45, -0.28), (0.45, 2.144), (-0.45, 1.921)]),
            x,
            x + 0.044,
            grain=(0, 1),
        )
    for d in (-0.448, 0.404):
        for i in range(5):
            x = -0.45 + 0.18 * i
            p.block(
                "panel" + str(i),
                BOARD,
                x,
                x + 0.175,
                -0.245,
                1.84 if d < 0 else 2.135,
                d,
                d + 0.042,
                grain=(0, 1),
                bevel=0.005,
            )
    p.block("rail", OAK, -0.45, 0.45, 1.616, 1.696, -0.498, -0.448)
    p.block("rail", OAK, -0.45, 0.45, 0.181, 0.261, -0.498, -0.448)
    q = Plane(mesh, "privy", p.point(0, 2.032, 0), p.u, unit(p.depth + 0.248 * Z))
    q.block("roof", BOARD, -0.526, 0.526, -0.537, 0.53, -0.075, 0.008)
    mesh.part = "Firewood"
    p = plane("stack", wood, wood + route.street)
    for k in range(8):
        for i in range(6 - (k == 7)):
            x = i * 0.14 - 0.418 + 0.051 * (k % 2)
            z = 0.116 * k - 0.031
            # Неровные торцы колотых поленьев.
            p.solid(
                "log" + str(i),
                OAK,
                Polygon(
                    [
                        (x, z),
                        (x + 0.133, z),
                        (x + 0.126, z + 0.074),
                        (x + 0.06, z + 0.112),
                        (x + 0.008, z + 0.094),
                    ]
                ),
                rng.uniform(-0.272, -0.211),
                0.237,
                end=True,
            )
    for x in (-0.50, 0.461):
        p.block("stake", OAK, x, x + 0.047, -0.2, 1.021, -0.08, 0.007, grain=(0, 1))


def landing(ground, height):
    mesh.part = "Path"
    # Несколько утопленных плит у порога и на берегу. Сам мосток в слое улиц.
    bank = np.array([25.789, threshold[1]])
    n = np.linalg.norm(threshold - bank)
    for i in range(12):
        origin = bank + (threshold - bank) * i / 12
        z = ground.height(origin) - height + 0.023
        p = plane("landing", origin, threshold, z)
        for j in range(3):
            y = (j - 1) * 0.39
            if 1 < i < 9 and j != 1 and rng.random() < 0.73:
                continue
            d = rng.uniform(0.010, 0.039)
            slab = Plane(mesh, "paver", p.point(0, rng.uniform(-0.009, 0.008), 0), p.u, p.depth)
            s = n / 12 - 0.014
            slab.solid(
                "flag",
                CUT,
                Polygon(
                    [
                        (d, y - 0.123),
                        (d + 0.041, y - 0.183),
                        (s - 0.027, y - 0.172),
                        (s, y - 0.147),
                        (s - 0.017, y + 0.138),
                        (s - 0.075, y + 0.177),
                        (d + 0.022, y + 0.163),
                    ]
                ),
                0,
                0.119,
                bevel=0.012,
                tone=rng.uniform(0.729, 0.91),
            )


def simple(p, kind, x, w, l, h):
    far = p.lod == 2
    a, b = x - w * 0.5, x + w * 0.5
    rim = 0.14 if w > 0.8 else 0.087
    filled = kind in ("former", "chute")
    head = {"door": 0.39, "chute": 0.34, "cellar": 0.27, "former": 0.75}.get(kind, 0)
    if head:
        xs = np.linspace(-1, 1, 7)
        hole = Polygon(
            [
                (a, l),
                *[
                    (x + t * w * 0.5, h + head * (1 - abs(t) ** (1.37 if kind == "former" else 2.24)))
                    for t in xs
                ],
                (b, l),
            ]
        )
    else:
        hole = box(a, l, b, h)
    if not far:
        surround = hole.buffer(rim, join_style="mitre")
        p.mesh.part = "Rim"
        p.solid(kind + "Rim", CUT, surround.difference(hole), -0.044, 0.149, tone=0.82)
        if kind == "pair":
            p.block("mullion", CUT, x - 0.063, x + 0.063, l, h, -0.064, 0.135)
            p.block("drip", CUT, a - 0.14, b + 0.14, l - 0.14, l, -0.166, -0.044)
    p.mesh.part = "Plug" if filled else "Leaves" if kind in ("door", "cellar", "shutter") else "Shadow"
    p.solid(
        kind,
        STONE if filled else BOARD,
        hole,
        0 if far else (0.073 if filled else 0.135),
        None,
        grain=(1, 0) if filled else (0, 1),
    )
    return hole if far else surround


def distance(out, lod):
    target = Mesh(lod, "house_johanniter")
    target.clean_cut = True
    far = lod == 2
    for i, ops in enumerate(lights):
        n = length[i]
        p = Plane(target, "wall" + str(i), np.r_[xy[i], 0], np.r_[axis[i], 0])
        top = [(n, eave), (0, eave)]
        if i % 2 == 0:
            top.insert(1, (apex(p), peak))
        area = Polygon([(0, -1.92), (n, -1.92), *top])
        holes = union_all([simple(p, *op) for op in ops])
        area = area.difference(holes)
        coating(p, i, area, n)
    service(target)
    target.part = "Enclosure"

    def edge_plane(a, b):
        return Plane(target, "enclosure", np.r_[local(a), 0], np.r_[unit(local(b) - local(a)), 0])

    for seq in route.walls:
        for a, b in zip(seq, seq[1:]):
            p = edge_plane(a, b)
            n = np.linalg.norm(np.subtract(a, b))
            p.block("board", BOARD, 0, n, -0.24, 1.53, -0.031, 0.031, grain=(0, 1))
            if not far:
                p.block("curb", STONE, 0, n, -0.49, 0.117, -0.114, 0.114)
                for x in np.linspace(0.075, n - 0.075, max(2, math.ceil(n / 2) + 1)):
                    p.block(
                        "post", BOARD, x - 0.071, x + 0.071, -0.34, 1.621, -0.071, 0.072, grain=(0, 1)
                    )
    for pos, (a, b) in zip(route.piers, route.leaves):
        p = edge_plane(pos, pos + route.u)
        p.block("pier", BOARD, -0.164, 0.164, -0.28, 2.1, -0.156, 0.156, grain=(0, 1))
        edge_plane(a, b).block("gate", BOARD, 0, 1.29, -0.048, 1.597, -0.022, 0.022, grain=(0, 1))
    for f in route.court["fixtures"]:
        pos = np.array(f["at"])
        h = 2.11 if f["type"] == "privy" else 1.0
        edge_plane(pos, pos + route.street).block(
            "body", BOARD, -0.452, 0.452, -0.29, h, -0.417, 0.42, grain=(0, 1)
        )
    target.part = "Hatch"
    p = Plane(target, "hatch", [cellar_x - base.r, -2.02, 0.087], X, unit([0, 2.02, 0.843]))
    p.block("lid", BOARD, -0.893, 0.893, 0, 2.185, -0.057, 0.04, grain=(0, 1))
    save(out, target)


def bounds(out):
    # Замкнутые объёмы. Ни основания ворот, ни створки не сужают проезд.
    from shapely import LineString, constrained_delaunay_triangles
    from shapely.geometry.polygon import orient

    shapes = []

    def prism(shape, lo, hi):
        shape = orient(shape)

        def put(p, z):
            return [*(local(p) - local(threshold)), z(p) if callable(z) else z]

        for cap in get_parts(constrained_delaunay_triangles(shape)):
            a, b, c, _ = orient(cap).exterior.coords
            shapes.extend([[put(a, lo), put(c, lo), put(b, lo)], [put(a, hi), put(b, hi), put(c, hi)]])
        for a, b in zip(shape.exterior.coords, shape.exterior.coords[1:]):
            shapes.extend([[put(a, lo), put(b, lo), put(a, hi)], [put(b, lo), put(b, hi), put(a, hi)]])

    prism(Polygon(route.foot), -1.92, lambda p: 3.30 if local(p)[0] < -5 else eave)
    for wall in route.walls:
        prism(LineString(wall).buffer(0.114, cap_style="flat", join_style="mitre"), -0.5, 1.55)
    ob = route.fixed()
    for i in [0, 1]:
        prism(ob["post" + str(i)], -0.49, 2.11)
        prism(ob["leaf" + str(i)], -0.05, 1.60)
    for f in route.court["fixtures"]:
        a = np.array(f["at"])
        privy = f["type"] == "privy"
        prism(
            Polygon(
                [
                    a
                    + i * 0.45 * route.street
                    + j * (0.45 if privy else 0.253) * route.side(route.street)
                    for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
            ),
            -0.26,
            2.1 if privy else 0.97,
        )
    prism(route.hatch, -0.42, lambda p: 1 + 0.41733 * local(p)[1])
    # Преобразование из X,Z плана в X,Y Blender меняет ориентацию.
    np.save(out / "collision.npy", np.array(shapes)[:, ::-1])
    np.save(out / "align.npy", np.column_stack([axis[1], depth[1, :2]]))


def save(out, mesh):
    uv = cover(mesh, base, eave, peak, np.eye(3), np.zeros(3))
    path = out / ("K2.npz" if mesh.lod == 0 else f"K2_{mesh.lod}.npz")
    mesh.save(path)
    with np.load(path) as arrays:
        data = dict(arrays)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    for i, rec in enumerate(mesh.faces):
        if rec[1] in (CUT, CARVED):
            data["Piece"][i] = [rec[4], 2 + rec[5]]
            data["Metres"][i] += rec[7:9]
    x, y, z = data["xyz"].transpose(2, 0, 1)
    mat, part, wear = data["mat"], data["part"], data["Wear"]
    wet = np.clip((0.694 + 0.11 * np.sin(x * 3 + y * 2) + 0.087 * np.cos(y * 4.3 - x) - z) * 1.57, 0, 1)
    stone = np.isin(mat, [CUT, STONE, CARVED])
    wear[stone, :, 0] = wet[stone] * 0.731
    wear[stone, :, 2] = wet[stone] * 0.69
    wear[stone, :, 3] = 0.53
    wear[part == "Shadow"] = [0.81, 0.95, 0.435, 0.952]
    rubble = data["Metres"].copy()
    data["Piece"][(mat == IRON) & (part == "Windows")] = [1.212, 2.565]
    data["Piece"][mat == GLASS] = [1.207, 2.32]
    wear[mat == GLASS] = [0.03, 0, 0.01, 0.247]
    wear[(mat == IRON) & (part == "Windows")] = [0.04, 0, 0, 0.264]
    for mask, tone, sx, sy, du, dv in [
        (mat == STONE, 0.97, 1.49, 1.48, 0.21, 0.08),
        (np.char.startswith(part, "Plug"), 1.152, 1.63, 1.62, 0.76, 0.19),
        ((part == "Wing") & (mat == STONE), 0.906, 1.16, 1.09, -0.34, 0.116),
    ]:
        data["Metres"][mask] = rubble[mask] * [sx, sy] + [du, dv]
        data["Piece"][mask] = [tone, 2.147]
    data["Piece"][mat == LIME] = [0.905, 2.12]
    wear[mat == LIME, :, 3] = 0.506
    # Известковая постель у щипца и побелка пристройки остаются целыми.
    # На самом дальнем уровне объединяем их с основной стеной в одном слоте.
    if mesh.lod == 2:
        data["Piece"][mat == LIME] = [1.0, 2.98]
        mat[mat == LIME] = COAT
    data["Piece"][mat == COAT, :, 0] = 1.0
    for i, size in enumerate(length):
        sel = part == f"Coat{i}"
        if not np.any(sel):
            continue
        u = (data["xyz"][sel, :, :2] - xy[i]) @ axis[i]
        v = z[sel]
        data["Metres"][sel] = np.stack([u, v], axis=-1)
        mask = np.clip(0.5 + 0.82 * (v - np.interp(u, *edge_profile(i, size))), 0, 1)
        data["Piece"][sel, :, 1] = 2 + 0.98 * mask
        wear[sel, :, 2] = 0.69 * wet[sel]
    # Единственный промытый подоконник. Привязка сетки потёка к проекции западной стены.
    west = (part == "Coat1")[:, None] & (x > 3.9) & (y > 3.26) & (y < 5.36) & (z > 4.28) & (z < 5.60)
    cols = np.clip(np.rint((y[west] - 3.29) * 25 / 2.04).astype(int), 0, 25)
    rows = np.clip(np.rint((5.58 - z[west]) * 19 / 1.27).astype(int), 0, 19)
    water = np.array(traces["water"])[rows, cols] / 255.0
    wear[west] += water[:, None] * [0.63, 0.18, 0.52, 0.176]
    # Налёт и потемнение кровли задаёт house_age общей библиотеки.
    wear[mat == TILE] = [0, 0, 0, 0.16]
    wear[:] = wear.clip(0, 1)
    # Общий завал не меняет ни порог, ни проезд.
    house = ~np.isin(part, ["Path", "Enclosure", "Privy", "Firewood"])
    x[house] += 0.004 * z[house]
    y[house] += 0.002 * z[house]
    data["xyz"][:, :, :2] -= local(threshold)
    check = np.cross(data["xyz"][:, 1] - data["xyz"][:, 0], data["xyz"][:, 2] - data["xyz"][:, 0])
    assert np.linalg.norm(check, axis=1).min() > 1e-9
    visible = ~np.isin(part, ["Floor", "Loft", "Truss"])
    assert visible.sum() <= 45000 and len(np.unique(mat)) <= 12
    print("Exterior", visible.sum(), "materials", len(np.unique(mat)))
    np.savez(path, **data)


def build(out):
    route.check()
    ground = Model(HERE.parents[1] / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
    height = ground.height(threshold)
    for i in range(4):
        masonry(i, height)
    frame()
    service(mesh)
    stair()
    fence()
    fixtures()
    landing(ground, height)
    save(out, mesh)
    bounds(out)
    for lod in (1, 2):
        distance(out, lod)
    spec = json.loads((HERE / "city.json").read_text())
    assert np.allclose(spec["origin"], [*threshold, height])
    assert spec["house_age"]["years"] == dict(
        next(item["years"] for item in route.data["fixed_dates"] if item["id"] == "johanniter"), lime=1507
    )
    assert np.allclose(unit(np.array(spec["street"]) - threshold), -depth[1, :2] @ base.axes.T)


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
