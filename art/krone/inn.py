"""«Корона», один корпус 156. Метры от порога, X вправо с рынка, Y во двор, Z вверх."""

from pathlib import Path
import math
import sys
import json
from random import Random
import numpy as np
from shapely import box, Polygon, union_all, get_parts, MultiPoint, delaunay_triangles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [
    str(HERE.parent / "buergerhaeuser/relief"),
    str(HERE.parent / "buergerhaeuser/konstruktor"),
]
from section import Section, Plane, Frame, OAK, BOARD, STONE, TILE, IRON, X, Y, Z, d, peg, window, door
from finish import Timber
from house import cover, deck
from merchant import winch
from frame import unit

CITY = json.loads((HERE.parent / "haeuser/stadt.json").read_text())
HOUSE = next(h for h in CITY["buildings"] if h["id"] == "house_196_436")
ORIGIN = np.array(HOUSE["door"]["path"][0])
U = unit(np.subtract(*HOUSE["outline"][:2]))
V = np.array([U[1], -U[0]])
PLAN = (np.asarray(HOUSE["outline"]) - ORIGIN) @ np.column_stack((U, V))
R = PLAN[0, 0]
D = PLAN[2:, 1].mean()
FLOOR, MID, EAVE = 3.68, 6.31, 8.52
HIP, TOP = 1.88, EAVE + 6.24
GATE = -2.035
BORE = 3.18
L, H = GATE - BORE / 2, GATE + BORE / 2
ENTRY = (-0.15, 0.79)
CUT = "Limestone"
BASE = 0.2113
LABEL = "Krone156"
assert (
    np.allclose(ORIGIN, [14.65, 42.70])
    and abs(2 * R - HOUSE["width"]) < 0.01
    and abs(D - HOUSE["depth"]) < 0.02
)
assert HOUSE["years"] == {"base": 1337, "frame": 1394, "roof": 1477, "alteration": 1501}


def shape(x, y):
    # Каждый поперечник остаётся прямым от угла до угла. Вместе с ним
    # плавно поворачивают проезд, настил и колеи, к двору на 25 см к югу.
    t = y / D
    a, b = PLAN[2:]
    dx = ((a[0] + R) * (R - x) + (b[0] - R) * (R + x)) / (2 * R)
    return x + dx * t, y + ((b[1] - a[1]) * 0.5 / R) * x * t


def corners(m, p):
    rng = Random("Krone/" + p.name)
    if m.lod:
        return
    m.part = p.name + "Bond"
    for side in (-1, 1):
        z = -0.12
        for i in range(10):
            t = rng.uniform(0.194, 0.34)
            l = R - rng.uniform(0.278, 0.455) - 0.122 * ((i + side // 2) % 2)
            a, b = sorted([side * l, side * R])
            g = Polygon([(a, z + 0.007), (b, z + 0.014), (b, z + t - 0.01), (a, z + t + 0.002)])
            p.solid("bond" + str(i), CUT, g, -rng.uniform(0.019, 0.049), 0.125, tone=rng.uniform(0.79, 1.08))
            z += t


def portal(p, mid, outer=0, n=15):
    # Непрерывный шов пяты. Трапеции идут радиально к центру одной дуги.
    r = BORE / 2
    rise = 0.66
    radius = (r * r + rise**2) / (2 * rise)
    a = math.asin(r / radius)
    return [
        (mid + (radius + outer) * math.sin(t), 3.0 - radius + (radius + outer) * math.cos(t))
        for t in np.linspace(a, -a, n + 1)
    ]


def arch(p, mid):
    m = p.mesh
    n = [15, 11, 7][m.lod]
    rim = portal(p, mid, 0, n)
    hole = Polygon([(mid - BORE / 2, -1.62), (mid + BORE / 2, -1.62), *rim])
    if m.lod == 2:
        return hole
    rng = Random(1394)
    for i, (l, r) in enumerate(
        [(mid - BORE / 2 - 0.224, mid - BORE / 2), (mid + BORE / 2, mid + BORE / 2 + 0.224)]
    ):
        heights = (
            [-0.14, 0.24, 0.61, 1.05, 1.37, 1.76, 2.035, 2.34]
            if i
            else [-0.14, 0.16, 0.53, 0.89, 1.22, 1.57, 1.987, 2.34]
        )
        if m.lod:
            heights = [-0.14, 2.34]
        for j, (a, b) in enumerate(zip(heights, heights[1:])):
            p.block(
                "pier" + str(j),
                CUT,
                l,
                r,
                a + 0.004,
                b - 0.004,
                -rng.uniform(0.062, 0.092),
                0.38,
                bevel=0.012 if not m.lod else 0,
            )
    out = portal(p, mid, 0.228, n)
    for i in range(n):
        a, b, c, e = rim[i], out[i], out[i + 1], rim[i + 1]
        g = Polygon([a, b, c, e]).buffer(-0.003, join_style=2)
        p.solid(
            "ring" + str(i),
            CUT,
            g,
            -rng.uniform(0.052, 0.085) - 0.022 * (i == n // 2),
            0.358,
            bevel=0 if m.lod else 0.008,
        )
    return hole


def blocked(p, a, b, lo, hi):
    m = p.mesh
    p.block("backfill", STONE, a, b, lo, hi, 0.108 if m.lod != 2 else 0, 0.218 if m.lod != 2 else None)
    if m.lod:
        return
    rng = Random(1501)
    p.block("oldlintel", CUT, a - 0.14, b + 0.12, hi, hi + 0.173, -0.042, 0.16)
    p.block("oldsill", CUT, a - 0.074, b + 0.089, lo - 0.11, lo, -0.067, 0.16)
    for x in (a - 0.087, b):
        p.block("cut", CUT, x, x + 0.087, lo, hi, -0.022, 0.15)
    for j in range(5):
        h = (hi - lo) / 5
        z = lo + j * h
        edges = [a, a + rng.uniform(0.18, 0.58), b]
        if j == 2:
            edges = [a, a + 0.288, a + 0.515, b]
        for l, r in zip(edges, edges[1:]):
            g = Polygon(
                [
                    (l + 0.008, z + 0.029),
                    (l + 0.055, z + 0.008),
                    (r - 0.046, z + 0.009),
                    (r - 0.009, z + 0.038),
                    (r - 0.01, z + h - 0.043),
                    (r - 0.052, z + h - 0.017),
                    (l + 0.015, z + h - 0.011),
                ]
            )
            p.solid(
                "patch" + str(j),
                CUT,
                g,
                rng.uniform(0.026, 0.068),
                0.113,
                bevel=0.008,
                tone=rng.uniform(0.75, 1.18),
            )


def low_wall(p, skin):
    m = p.mesh
    first = len(m.faces)
    p.solid("foundation", STONE, skin, 0, 0.44)
    # Внутренние откосы остаются бутовыми. На том же месте уличной грани
    # строим нерегулярную сетку под карту утрат общей библиотеки.
    m.faces[first:] = [face for face in m.faces[first:] if not np.all(abs((face[2] - p.o) @ p.depth) < 1e-6)]
    m.part = p.name + "Wash"
    step = [0.261, 0.443, 1.08][m.lod]
    rng = Random(p.name)
    samples = list(box(*skin.bounds).exterior.coords)
    for x in np.arange(-R, R, step):
        for z in np.arange(-0.33, 3.54, step):
            samples.append((x + rng.uniform(-0.31, 0.31) * step, z + rng.uniform(-0.29, 0.29) * step))
    for t in get_parts(delaunay_triangles(MultiPoint(samples))):
        for g in get_parts(skin.intersection(t)):
            if g.geom_type == "Polygon" and g.area > 1e-8:
                p.solid("coat", "Lime_Rubble", g, 0, None)


def ground_end(m, rear):
    s = -1 if rear else 1
    p = Plane(m, "Rear" if rear else "Market", (0, D if rear else 0, 0), s * X)
    m.part = p.name + "Arch"
    void = [arch(p, s * GATE)]
    m.part = p.name + "Door"
    a, b = (-0.96, -0.02) if rear else ENTRY
    void.append(box(a, -1.61, b, 2.33))
    door(p, a, b, 2.33, step=0.059 if not rear else 0.122)
    if m.lod != 2:
        m.part = p.name + "Jambs"
        for i, x in enumerate((a - 0.126, b)):
            p.block("jamb" + str(i), OAK, x, x + 0.126, 0.007, 2.33, d("jamb"), 0.221, grain=(0, 1))
        p.block("lintel", OAK, a - 0.146, b + 0.146, 2.33, 2.5, d("jamb"), 0.22)
    m.part = p.name + "Light"
    lights = [(-3.57, -2.61, 1.31, 2.19)] if rear else [(1.927, 2.545, 1.31, 2.245)]
    for i, (u, v, lo, hi) in enumerate(lights):
        void.append(box(u, lo, v, hi))
        window(p, str(i), u, v, lo, hi, None, 2, not rear)
        if m.lod != 2:
            p.block("head", CUT, u - 0.09, v + 0.12, hi, hi + 0.139, -0.043, 0.18)
            p.block("seat", CUT, u - 0.06, v + 0.04, lo - 0.087, lo, -0.114, 0.144)
    if not rear:
        m.part = "Sealed1501"
        void.append(box(3.056, 1.395, 3.825, 2.19))
        blocked(p, 3.056, 3.825, 1.395, 2.19)
    m.part = p.name + "Base"
    skin = box(-R, -1.56, R, 3.38).difference(union_all(void))
    low_wall(p, skin)
    corners(m, p)
    # Старые гнёзда по осям 156. У торца наружный уступ в 65 мм.
    m.part = p.name + "Deck"
    p.block("cap", OAK, -R, R, 3.38, 3.46, -0.006 if m.lod != 2 else 0, 0.251 if m.lod != 2 else None)
    deck(p, R, 3.57, 0.002 if m.lod != 2 else 0, np.linspace(-R + 0.165, R - 0.165, 13))


def braces(f, name, cell, a, b, cut=(), width=0.164):
    g = f.brace("lap_" + name, cell, a, b, width)
    for key in cut:
        if f.pieces[key][0].intersection(g).area > 1e-8:
            f.cross("lap_" + name, key)


def hatch(p, a, b, z, t):
    m = p.mesh
    p.block("hatch", BOARD, a, b, z, t, 0.142 if m.lod != 2 else 0, None, grain=(0, 1))
    if m.lod == 2:
        return
    n = 2 if m.lod else 8
    for i in range(n):
        u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        gap = 0.002 if m.lod else 0.004
        p.block(
            "plank" + str(i),
            BOARD,
            u + gap,
            v - gap,
            z + 0.009,
            t - 0.01,
            0.109,
            0.143,
            grain=(0, 1),
            bevel=0.002 if not m.lod else 0,
        )
    x = (a + b) / 2
    p.block("meeting", OAK, x - 0.038, x + 0.028, z, t, 0.075, 0.109, grain=(0, 1))
    if not m.lod:
        for i in (-1, 1):
            u = a if i == 1 else b
            for h in (z + 0.208, t - 0.23):
                p.solid(
                    "strap",
                    IRON,
                    Polygon(
                        [
                            (u - i * 0.06, h - 0.032),
                            (u + i * 0.421, h - 0.018),
                            (u + i * 0.507, h),
                            (u + i * 0.421, h + 0.018),
                            (u - i * 0.06, h + 0.032),
                        ]
                    ),
                    0.091,
                    0.109,
                )
                p.block("band", IRON, *sorted([u, u + i * 0.056]), h - 0.045, h + 0.045, -0.038, 0.106)
    winch(p, x, t + 0.044)


def room(f, p, key, u, v, lo, hi, angles=None, lights=2, glass=True, hoist=False):
    # Оконные стойки входят в нижнюю и верхнюю обвязку своей ячейки.
    if key == "Vent":
        sill, head = EAVE + 0.166, EAVE + 2.274 - 0.166
    elif lo < MID:
        sill, head = FLOOR + 0.204, MID - 0.085
    else:
        sill, head = MID + 0.085, EAVE - 0.208
    for j, x in enumerate((u - 0.114, v)):
        f.beam("stud_" + key + str(j), x, x + 0.114, sill, head, True)
    f.beam("rail_sill" + key, u, v, lo - 0.143, lo)
    f.beam("rail_head" + key, u, v, hi, hi + 0.147)
    f.beam("void" + key, u, v, lo, hi, mat=None)
    m = p.mesh
    carrier = m.part
    m.part = p.name + key + "Case"
    if hoist:
        hatch(p, u, v, lo, hi)
    else:
        start = len(m.faces)
        window(p, key, u, v, lo, hi, angles, lights, glass)
        if angles and not m.lod:
            for i in range(start, len(m.faces)):
                row = m.faces[i]
                x, z, t = (row[2].mean(0) - p.o) @ np.column_stack((p.u, p.v, p.depth))
                if t < -0.034 and z > lo + 0.09:
                    m.faces[i] = (p.name + key + ("Right" if x > (u + v) / 2 else "Left"), *row[1:])
    m.part = carrier


def frame(p, edges, front=False, side=False):
    m = p.mesh
    s0, s1 = edges[0] - 0.10, edges[-1] + 0.10
    q = Section(m, p.name + "Frame", p.o, p.u)
    f = Frame(q, box(s0, FLOOR, s1, EAVE))
    if m.lod == 1 and not front:
        f = Frame(p, f.shape)
    low, high = FLOOR + 0.204, EAVE - 0.208
    f.beam("plate_floor", s0, s1, FLOOR, low)
    f.beam("plate_top", s0, s1, high, EAVE)
    for i, x in enumerate(edges):
        f.beam("post_" + str(i), x - 0.10, x + 0.10, low, high, True)
    for i, (u, v) in enumerate(zip(edges, edges[1:])):
        a, b = u + 0.10, v - 0.10
        key = "rail_" + str(i)
        f.beam(key, a, b, MID - 0.085, MID + 0.085)
        cell = box(a, low, b, high)
        if front:
            if i == 0:
                room(f, p, "Hay", -2.91, -1.536, 4.105, 5.878, hoist=True)
                braces(f, "west", cell, (a + 0.233, low), (a + 1.41, high), [key])
            elif i == 1:
                braces(f, "heart", cell, (a, low + 0.29), (b, high - 0.21), [key], 0.198)
            else:
                room(f, p, "Stube", 2.032, 3.283, 4.746, 5.876, (126, 154), 3)
                room(f, p, "Loft", 2.206, 2.914, 6.99, 7.916, (None, 122), 2)
                braces(f, "south", cell, (3.685, low), (b, 6.55), [key], 0.155)
        elif side:
            if i in (0, 2, 4):
                x, y = (a + 0.14, b - 0.14) if i != 2 else (b - 0.17, a + 0.15)
                braces(f, str(i), cell, (x, low), (y, high), [key])
            else:
                c = (a + b) / 2
                room(f, p, str(i), c - 0.327, c + 0.327, 4.84, 5.68, glass=False)
        elif getattr(m, "guest_access", False) and i != 1:
            # Новые входы только между старыми сквозными стойками.
            center = (a + b) / 2 + (0.29 if i == 0 else -0.42)
            u, v = center - 0.434, center + 0.434
            for j, left in enumerate((u - 0.112, v)):
                f.beam(f"jamb_{i}_{j}", left, left + 0.112, low, MID - 0.085, True)
            f.beam(f"lintel_{i}", u, v, 5.914, 6.061)
            f.beam(f"void_{i}", u, v, low, 5.914, mat=None)
            p.block("leaf", BOARD, u, v, low, 5.914, 0.103, 0.15, grain=(0, 1))
            for z in [4.23, 5.62]:
                p.block("strap", IRON, u, u + 0.66, z, z + 0.048, 0.084, 0.103)
            braces(f, str(i), box(a, MID + 0.085, b, high), (a, MID + 0.15), (b, high - 0.1))
        elif i == 1:
            room(f, p, "Court", a + 0.36, a + 1.382, 4.714, 5.932, None, 2)
            room(f, p, "High", b - 1.026, b - 0.373, 6.931, 7.654, glass=False)
        else:
            x, y = (a + 0.14, b - 0.17) if not i else (b - 0.13, a + 0.16)
            braces(f, str(i), cell, (x, low), (y, high), [key])
    f.close()
    if front or not side:
        for x in edges:
            for z in [low + 0.089, MID, high - 0.083]:
                peg(p, x, z)
    if front:
        for x, z in [(-0.694, 4.391), (0.363, 6.076), (1.428, 7.847), (-4.18, 4.073), (4.39, 5.99)]:
            peg(p, x, z, -0.01)


def attic(p, rear):
    m = p.mesh
    m.part = p.name + "Gable"
    cap = TOP if rear else TOP - HIP * 1.53
    angle = (TOP - EAVE) / R
    extent = (TOP - cap) / angle
    points = [(-R, EAVE), (R, EAVE), (extent, cap)]
    if not rear:
        points.append((-extent, cap))
    f = Frame(p if m.lod else Section(m, p.name + "Gable", p.o, p.u), Polygon(points))
    # Края обвязки и стропильные ноги встречаются по общей линии.
    for sign in (-1, 1):
        nose = extent if not rear else 0
        face = [(R, EAVE), (nose, cap)]
        if rear:
            face.append((0, cap - 0.215 * angle))
        else:
            face.append((nose - 0.215, cap))
        face.append((R - 0.215, EAVE))
        f.add("post_rafter" + str(sign), Polygon([(sign * x, z) for x, z in face]), (-sign, angle))

    def half(z):
        return (TOP - z) / angle - 0.215

    rails = [EAVE + 0.166, EAVE + 2.274]
    if rear:
        rails.append(EAVE + 4.264)
    else:
        rails.append(cap)
    last = EAVE
    for i, z in enumerate(rails):
        a = z - 0.166
        x = half(a)
        y = half(z)
        f.add("plate_" + str(i), Polygon([(-x, a), (x, a), (y, z), (-y, z)]))
        if i:
            f.beam("post_center" + str(i), -0.095, 0.095, last, a, True)
            if i == 1:
                for s in (-1, 1):
                    l, r = sorted([s * 0.095, s * half(last)])
                    cell = Polygon(
                        [(s * 0.095, last), (s * half(last), last), (s * half(a), a), (s * 0.095, a)]
                    )
                    braces(
                        f,
                        "knee" + str(s),
                        cell,
                        (s * (half(last) - 0.33), last),
                        (s * 1.595, a),
                        width=0.135,
                    )
                room(f, p, "Vent", -0.976, -0.252, last + 0.511, last + 1.414, glass=False)
            elif not rear:
                for s in (-1, 1):
                    l, r = sorted([s * 0.095, s * half(last)])
                    braces(
                        f,
                        "hip" + str(s),
                        box(l, last, r, a),
                        (s * 0.51, last),
                        (s * 1.378, a),
                        width=0.127,
                    )
        last = z
    if rear:
        f.add(
            "post_top",
            Polygon(
                [
                    (-0.094, last),
                    (0.094, last),
                    (0.094, TOP - angle * 0.309),
                    (0, TOP - angle * 0.215),
                    (-0.094, TOP - angle * 0.309),
                ]
            ),
            (0, 1),
        )
    f.close()


def roofs(m):
    m.part = "HalfHip"
    start = len(m.faces)
    cover(m, R, D, EAVE, TOP, 0, HIP)
    turn = np.array([-1.0, -1.0, 1.0])
    for i in range(start, len(m.faces)):
        part, mat, pts, grain, *data, center = m.faces[i]
        m.faces[i] = (part, mat, pts * turn + D * Y, grain * turn, *data, center * turn + D * Y)
    if m.lod == 2:
        return
    # Узкая прикрытая щель под треугольником полувальмы.
    cap = TOP - HIP * 1.53
    half = R * (TOP - cap) / (TOP - EAVE)
    p = Plane(m, "Hip", (0, 0, 0), X)
    p.block("cheek", OAK, -half, half, cap - 0.052, cap + 0.077, -0.033, 0.132)
    if not m.lod:
        for i in range(9):
            x = (i - 4) * 0.482
            q = Plane(m, "hip", p.point(x, cap, 0), Y)
            q.solid(
                "end" + str(i),
                OAK,
                Polygon([(-0.218, -0.491), (0.19, 0.132), (0.19, 0.29), (-0.218, -0.334)]),
                -0.058,
                0.058,
                (1, 1.53),
            )


def whole(m):
    for rear in [False, True]:
        ground_end(m, rear)
        p = Plane(m, "back" if rear else "front", (0, D if rear else 0, 0), -X if rear else X)
        m.part = "RearTier" if rear else "Galleries"
        frame(
            p,
            [-R + 0.10, -0.975, 1.654, R - 0.10] if not rear else [-R + 0.10, -1.69, 0.975, R - 0.10],
            front=not rear,
        )
        attic(p, rear)
    for sign in (-1, 1):
        m.part = "South" if sign > 0 else "North"
        p = Plane(m, m.part, (R * sign, 0 if sign == 1 else D, 0), sign * Y)
        p.block(
            "wall",
            STONE,
            0.44 if m.lod < 2 else 0,
            D - 0.44 if m.lod < 2 else D,
            -1.56,
            3.38,
            0.0,
            0.44 if m.lod != 2 else None,
        )
        p.block("stretcher", OAK, 0, D, 3.38, FLOOR, 0.0, 0.2 if m.lod != 2 else None)
        # Угловые стойки одновременно принадлежат торцу и длинной стене.
        edges = np.linspace(0.30, D - 0.30, 6)
        if m.lod == 2:
            edges[0] = 0.10
            edges[-1] = D - 0.10
        frame(p, edges, side=True)
    roofs(m)


def board(m):
    if m.lod == 2:
        return
    m.part = "Crown"
    p = Plane(m, "beam", (1.19, 0, 3.454), Y)
    p.block("carrier", OAK, -1.402, 0.20, -0.074, 0.095, -0.087, 0.087, bevel=0.004 if not m.lod else 0)
    p.solid(
        "brace",
        OAK,
        Polygon([(-0.83, -0.074), (-0.017, -0.599), (-0.017, -0.433), (-0.589, -0.074)]),
        -0.053,
        0.053,
        (1, -0.64),
    )
    p.block("bed", OAK, -0.086, 0.092, -0.741, -0.071, -0.081, 0.081, grain=(0, 1))
    # Щит подвешен к прямому брусу. Отдельная окраска на обеих сторонах.
    u = unit(np.array([0.327, 0.945, 0]))
    centre = np.array([1.19, -0.961, 2.846])
    q = Plane(m, "board", centre, u)
    q.block(
        "ground",
        BOARD,
        -0.424,
        0.424,
        -0.368,
        0.368,
        -0.038,
        0.038,
        bevel=0.009 if not m.lod else 0,
        tone=0.787,
    )
    for s in (-1, 1):
        if not m.lod:
            for z in (-0.319, 0.319):
                q.block(
                    "border" + str(z),
                    OAK,
                    -0.427,
                    0.427,
                    z - 0.036,
                    z + 0.036,
                    *sorted([s * 0.038, s * 0.065]),
                )
        x = 0.244 * s
        q.block("hook", IRON, x - 0.014, x + 0.014, 0.32, 0.563, -0.016, 0.016)
        if not m.lod:
            p.block(
                "hoop",
                IRON,
                -0.961 + x * 0.945 - 0.021,
                -0.961 + x * 0.945 + 0.021,
                -0.082,
                0.101,
                -0.095,
                0.095,
            )
        axis = s * u
        paint = Plane(m, "paint", centre, axis)
        a = [(-0.342, -0.30), (0.342, -0.30), (0.342, 0.3), (-0.342, 0.3)]
        start = len(m.faces)
        m.face("crown", "Sign", [paint.point(x, z, -0.0405) for x, z in a], axis)
        uv = np.array([[0.515625, 0.515625], [0.984375, 0.515625], [0.984375, 0.984375], [0.515625, 0.984375]])
        m.paint[start] = uv[[0, 1, 2]]
        m.paint[start + 1] = uv[[0, 2, 3]]


def bollards(m):
    if m.lod == 2:
        return
    m.part = "WornGuards"
    for k, (x, y, r, h, lean) in enumerate(
        [(L - 0.101, -0.332, 0.218, 0.838, -0.054), (H + 0.074, -0.271, 0.165, 0.637, 0.043)]
    ):
        ring = None
        n = 8 if not m.lod else 5
        for z, scale in (
            [
                (-0.23, 1.06),
                (0.115, 1),
                (0.291, 0.877),
                (0.395, 0.721),
                (0.483, 0.79),
                (h - 0.102, 0.707),
                (h, 0.397),
            ]
            if not m.lod
            else [(-0.25, 1.048), (h - 0.102, 0.739), (h, 0.421)]
        ):
            edge = [
                np.array(
                    [
                        x + lean * z + r * scale * math.cos(i * math.tau / n),
                        y + r * scale * math.sin(i * math.tau / n),
                        z + 0.025 * math.sin(5.2 * i + k),
                    ]
                )
                for i in range(n)
            ]
            if ring:
                for j in range(n):
                    m.face("stone", CUT, [ring[j - 1], ring[j], edge[j], edge[j - 1]], Z)
            ring = edge
        m.face("top", CUT, edge, X)


def wings(m):
    # Полотна открыты внутрь за пятами. Просвет внутри, включая петли, 2,92 м.
    for i, s in enumerate((-1, 1)):
        m.part = "MarketWing" + str(i)
        p = Plane(m, "inside" + str(i), (GATE - s * 1.52, 0.453, 0), s * Y)
        a, b = sorted([s * 0.021, s * 1.577])
        p.block("leaf", BOARD, a, b, 0.057, 2.296, 0.014, 0.066, grain=(0, 1), tone=0.735)
        if m.lod:
            continue
        for j in range(8):
            x = a + j * (b - a) / 8.0
            p.block(
                "stave" + str(j),
                BOARD,
                x + 0.004,
                x + (b - a) / 8 - 0.004,
                0.071,
                2.286,
                -0.013,
                0.014,
                grain=(0, 1),
                bevel=0.003,
            )
        for z in [0.314, 1.24, 2.013]:
            p.block("strap", IRON, *sorted([s * 0.018, s * 1.109]), z, z + 0.059, -0.034, -0.012)
            p.block("hinge", IRON, -0.046, 0.049, z - 0.068, z + 0.101, -0.061, 0.086)
            for x in [0.235, 0.522, 0.98]:
                p.solid(
                    "head",
                    IRON,
                    Polygon(
                        [
                            (s * x + 0.013 * math.cos(t), z + 0.03 + 0.013 * math.sin(t))
                            for t in np.arange(6) * math.pi / 3
                        ]
                    ),
                    -0.046,
                    -0.034,
                    end=True,
                )
    # Две створки раскрыты к стенам, засовы со стороны двора убраны в скобы.
    for j, s in enumerate((-1, 1)):
        m.part = "YardWing" + str(j)
        p = Plane(m, "heel", (GATE + s * 1.578, D - 0.45, 0), s * Y)
        if m.lod:
            p.block("leaf", BOARD, *sorted([0, -s * 1.548]), 0.16, 2.482, 0, 0.065, grain=(0, 1))
            continue
        for k in range(8):
            a = k * 0.193
            h = 2.992 - 0.665 * ((8 - k) / 8) ** 2
            p.block(
                "stave",
                BOARD,
                *sorted([-s * a, -s * (a + 0.19)]),
                0.162,
                h,
                0,
                0.065,
                grain=(0, 1),
                bevel=0.004,
            )
        for h in (0.442, 1.251, 2.12):
            p.block("cross", OAK, *sorted([0, -s * 1.54]), h, h + 0.117, 0.065, 0.122)
            p.block("pintle", IRON, -0.041, 0.041, h - 0.06, h + 0.174, -0.042, 0.131)
            p.block("iron", IRON, *sorted([0, -s * 0.826]), h + 0.026, h + 0.081, 0.122, 0.138)
        p.block("bolt", IRON, *sorted([-s * 0.312, -s * 1.485]), 1.384, 1.44, 0.076, 0.124)
        for t in (0.462, 1.231):
            p.block("loop", IRON, -s * t - 0.029, -s * t + 0.029, 1.339, 1.483, 0.057, 0.14)
        p.block("stop", IRON, -s * 0.312 - 0.025, -s * 0.312 + 0.025, 1.327, 1.52, 0.11, 0.139)


def boards(m):
    m.part = "Roadbed"
    if m.lod == 2:
        m.face("bed", OAK, [(L, 0, 0.033), (H, 0, 0.033), (H, D, 0.124), (L, D, 0.124)], X)
        return
    # Две неглубокие колеи по вытесанному настилу, подъём 6 мм на метр.
    edges = np.array(
        [
            -1.59,
            -1.132,
            -0.921,
            -0.837,
            -0.744,
            -0.677,
            -0.288,
            0.081,
            0.68,
            0.744,
            0.837,
            0.921,
            1.132,
            1.59,
        ]
    )
    cuts = np.array([0, 0.001, 0, -0.013, -0.012, 0, 0, 0, 0, -0.014, -0.013, 0, 0.001, 0])
    rng = Random(1498)
    station = np.linspace(0.043, D - 0.444, 2 if m.lod else 50)
    for k in range(1, len(station) - 1):
        station[k] += rng.uniform(-0.041, 0.039)
    # Обе кромки дощатого стыка срезаны к общей нижней точке.
    for j, (a, b) in enumerate(zip(station, station[1:])):
        tone = rng.uniform(0.804, 1.112)
        seat = 0.003 * math.sin(1.9 * j)
        profile = (
            [(a, 0), (b, 0)] if m.lod else [(a, -0.006), (a + 0.004, seat), (b - 0.006, seat), (b, -0.006)]
        )
        for i in range(len(edges) - 1):

            def pt(k, at):
                y, rise = at
                return np.array([edges[k] + GATE, y, 0.034 + 0.0066 * y + cuts[k] + rise])

            for head, tail in zip(profile, profile[1:]):
                m.face(
                    "path" + str(j),
                    BOARD,
                    [pt(i, head), pt(i + 1, head), pt(i + 1, tail), pt(i, tail)],
                    X,
                    tone=tone,
                )
    p = Plane(m, "toe", (0, 0, 0), X, Y)
    p.block("step", CUT, L, H, -0.28, 0.043, -0.033, 0.193)
    if m.lod:
        return
    # У глухой стены верх яслей наклонён в выемку. Щёки выносим только на 11 см.
    m.part = "Rack"
    p = Plane(m, "rack", (H, 0, 0), Y)
    for z, off in [(1.13, 0.061), (2.18, 0.117)]:
        p.block("rail", OAK, 4.031, 6.937, z, z + 0.122, -0.042, off)
    for j in range(11):
        x = 4.128 + j * 0.267
        q = Plane(m, "upright", p.point(x, 0, 0), p.depth)
        q.solid(
            "spar",
            OAK,
            Polygon([(0.045, 1.252), (0.103, 2.18), (0.05, 2.18), (-0.008, 1.252)]),
            -0.031,
            0.031,
            (-0.058, 0.928),
        )


def passage(m):
    m.part = "Tunnel"
    for k, s in enumerate((-1, 1)):
        p = Plane(m, "pass" + str(s), (GATE + s * 1.59, 0, 0), -s * Y)
        p.block(
            "wall",
            STONE,
            *sorted([-s * 0.44, -s * (D - 0.44)]),
            -1.56,
            3.38,
            0,
            0.29 if m.lod < 2 else None,
        )
    if m.lod != 2:
        ceiling = Plane(m, "ceiling", (0, 0, 0), X, Y)
        ceiling.block("ceiling", BOARD, L, H, 0.44, D - 0.44, -3.38, -3.356)
        for y in np.linspace(0.59, D - 0.59, 16 if not m.lod else 5):
            p = Plane(m, "beam", (0, y, 0), X)
            p.block("tie", OAK, L - 0.112, H + 0.112, 3.121, 3.356, -0.087, 0.087)
    wings(m)
    boards(m)
    bollards(m)
    board(m)


def deform(p):
    p[:, :, 0], p[:, :, 1] = shape(p[:, :, 0], p[:, :, 1])


def collision(folder):
    pieces = []

    def prism(a, b, c, e, lo, hi, rise=0):
        points = np.array(
            [
                [x, y, z + (rise if y == e and z == hi else 0)]
                for z in [lo, hi]
                for x, y in [(a, c), (b, c), (b, e), (a, e)]
            ]
        )
        faces = [[4, 5, 6], [4, 6, 7], [0, 2, 1], [0, 3, 2]]
        for i in range(4):
            j = (i + 1) % 4
            faces.extend([[i, j, 4 + j], [i, 4 + j, 4 + i]])
        pieces.extend(points[faces])

    prism(-R, L + 0.14, 0, D, -1.56, EAVE)
    prism(H - 0.14, R, 0, D, -1.56, EAVE)
    prism(L + 0.14, H - 0.14, 0, D, 2.52, EAVE - 0.02)
    prism(-0.24, 0.88, -0.577, 0, -0.4, 0.059)
    prism(L, H, -0.28, 0.043, -0.42, 0.033)
    prism(L, H, 0.043, D - 0.44, -0.45, 0.034, 0.0066 * (D - 0.483))
    for x, y, r, h in [(L - 0.101, -0.332, 0.218, 0.838), (H + 0.074, -0.271, 0.165, 0.637)]:
        prism(x - r, x + r, y - r, y + r, -0.23, h)
    col = np.array(pieces)
    deform(col)
    np.save(folder / (LABEL + "_col.npy"), col)


def finish(data, lod):
    mat, part, piece, wear = (data[k] for k in ["mat", "part", "Piece", "Wear"])
    x, y, z = data["xyz"].transpose(2, 0, 1)
    stone = np.isin(mat, ["Lime_Rubble", STONE, CUT])
    wet = np.clip((0.65 + 0.21 * np.sin(2.4 * x - y) + 0.14 * np.cos(4 * x - 1.6 * y) - z) * 1.62, 0, 1)
    wear[stone, :, 2] = 0.87 * wet[stone]
    wear[stone, :, 0] = 0.067 + 0.59 * wet[stone]
    if lod:
        # На расстоянии голый бут тем же материалом, с нулевой долей извести.
        piece[mat == STONE] = [1.0, 2.0]
        mat[mat == STONE] = "Lime_Rubble"
    for side in ["MarketWash", "RearWash"]:
        sel = part == side
        u, v = x[sel], z[sel]
        phase = 1.4 if side == "MarketWash" else -0.2
        border = (
            1.12
            + 0.32 * np.sin(1.43 * u + phase)
            + 0.29 * np.cos(4.73 * u + phase)
            + 0.13 * np.cos(7.43 * u - v)
        )
        if side == "MarketWash":
            border += 1.84 * np.exp(-(((u - GATE) / 1.77) ** 2)) + 0.55 * np.exp(-(((u - 3.54) / 0.773) ** 2))
        else:
            border += 1.45
        remains = np.clip(
            0.5 + 0.57 * (v - border) + 0.092 * np.sin(6 * u - 2.8 * v) + 0.06 * np.cos(7.26 * v + 3 * u),
            0,
            1,
        )
        piece[sel, :, 0] = 1.0
        piece[sel, :, 1] = 2 + 0.98 * remains
    piece[mat == OAK, :, 0] *= 0.694
    piece[mat == BOARD, :, 0] *= 0.787
    guards = part == "WornGuards"
    piece[guards, :, 0] *= 0.92
    wheels = np.exp(-(((abs(x - GATE) - 0.79) / 0.122) ** 2))
    road = (part == "Roadbed") & (mat == BOARD)
    wear[road, :, 2] = 0.045 + 0.53 * wheels[road]
    piece[road, :, 0] *= 1.27 - 0.47 * wheels[road]
    piece[mat == TILE, :, 0] *= 0.91
    tint = piece[:, :, 0]
    tint[tint > 0] = np.clip(tint[tint > 0], 0.69, 1.23)


class Inn(Timber):
    def face(self, name, mat, points, grain, edge=None, tone=None):
        # На среднем плане есть восьмой слот под стекло. Сохраняем глубину и материал.
        if self.lod == 1 and mat == "Glass":
            return super(Timber, self).face(name, mat, points, grain, edge, tone)
        return super().face(name, mat, points, grain, edge, tone)


def build(folder):
    for lod in range(3):
        m = Inn(lod, "house_" + LABEL)
        m.joinery = 1.113
        m.guest_access = True
        m.broad = True
        m.clean_cut = True
        m.omit_hidden = lod == 1
        m.paint = {}
        m.rain = [(2.13, 4.77, 0.68, 0.18), (-1.41, 4.12, 0.61, 0.124), (4.39, 8.42, 1.56, 0.195)]
        m.lime_age = 0.5
        whole(m)
        passage(m)
        path = folder / (LABEL + ("_" + str(lod) if lod else "") + ".npz")
        m.save(path, m.weather)
        with np.load(path) as raw:
            data = dict(raw)
        pts = data["xyz"]
        mat = data["mat"]
        for i, uv in m.paint.items():
            data["Metres"][i] = uv
        stone = np.isin(mat, [STONE, CUT, "Lime_Rubble"])
        n = unit(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]))
        walls = stone & (abs(n[:, 2]) < 0.52)
        data["Metres"][walls, :, 0] = (pts[walls] * unit(np.cross(Z, n[walls]))[:, None]).sum(2)
        data["Metres"][walls, :, 1] = pts[walls, :, 2]
        data["Piece"][stone] = [0.95, 2.14]
        finish(data, lod)
        if lod > 0:
            mat[mat == IRON] = OAK
        deform(pts)
        np.savez(path, **data)
    collision(folder)


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
