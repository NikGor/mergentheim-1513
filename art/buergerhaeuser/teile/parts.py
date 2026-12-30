"""Детали в локальных метрах. Наружу +Y, вверх +Z."""

from pathlib import Path
import sys, json
from math import sin, cos, tau, pi
from random import Random
import numpy as np

HERE = Path(__file__).resolve().parent
K = HERE.parent / "konstruktor"
sys.path.insert(0, str(K))
from frame import Mesh, X, Y, Z, unit, BOARD, OAK, IRON, LIME, TILE, STONE
import houses, joinery

catalog = {}


def begin(name, opening=None, big=False):
    global key, rng, start
    key = name
    rng = Random(name)
    m.part = name
    start = len(m.faces)
    catalog.setdefault(name, dict(opening=opening, limit=900 if big else 300, triangles=[0] * 3))


def face(p, g=X, mat=BOARD, tone=None):
    m.face(str(start), mat, p, g, tone=tone)


def beam(a, b, w, h=None, mat=BOARD, cut=0, tone=None):
    global start
    start += 1
    a, b = np.array(a), np.array(b)
    g = unit(b - a)
    u = unit(np.cross(Z if abs(g[2]) < 0.95 else Y, g))
    v = np.cross(g, u)
    # У вертикальной доски ширина вдоль X.
    x, y = w / 2, (h or w) / 2
    c = cut if not lod else 0
    shape = (
        [
            (-x + c, -y),
            (x - c, -y),
            (x, -y + c),
            (x, y - c),
            (x - c, y),
            (-x + c, y),
            (-x, y - c),
            (-x, -y + c),
        ]
        if c
        else [(-x, -y), (x, -y), (x, y), (-x, y)]
    )
    rings = [[p + i * u + j * v for i, j in shape] for p in (a, b)]
    sleeve(*rings, g, mat, tone)


def sleeve(a, b, g, mat, tone=None):
    global start
    start += 1
    face(a[::-1], g, mat, tone)
    face(b, g, mat, tone)
    for i in range(len(a)):
        face([a[i - 1], a[i], b[i], b[i - 1]], g, mat, tone)


def rail(x, y, z, length, w, h, mat=BOARD, **kwargs):
    beam((x - length / 2, y, z), (x + length / 2, y, z), w, h, mat, **kwargs)


def spans(w, n):
    ends = np.linspace(-w / 2, w / 2, n + 1)
    for j in range(1, n):
        ends[j] += rng.uniform(-0.02, 0.02)
    return zip(ends, ends[1:])


def stall(legs):
    width = 1.606 if legs else 1.499
    z = 0.958 if legs else 1.15
    begin("TableLeg" if legs else "TableStay", [width, 1.309 if legs else 1.18], True)
    if lod == 2:
        return
    n = 1 if lod else 4
    for i in range(n):
        rail(
            0,
            0.01 + 0.58 * (i + 0.5) / n,
            z - 0.023,
            width + 0.095 + rng.uniform(-0.015, 0.015),
            0.58 / n - 0.002,
            0.046,
            cut=0.004,
        )
    for s in (-1, 1):
        x = s * (width / 2 - 0.078)
        beam((x, -0.018, z - 0.079), (x, 0.55, z - 0.079), 0.078, 0.068, OAK, 0.004)
        if not legs and not lod:
            beam((x, -0.01, z - 0.632), (x, -0.01, z - 0.078), 0.091, 0.084, OAK, 0.004)
        if legs:
            beam((x + s * 0.031, 0.484, -0.07), (x, 0.45, z - 0.112), 0.066, 0.072, OAK, 0.006)
        else:
            beam((x, -0.016, z - 0.59), (x, 0.49, z - 0.103), 0.068, 0.067, OAK, 0.005)
        if not lod and legs:
            beam((x, -0.015, z - 0.12), (x, -0.015, z + 0.004), 0.114, 0.07, IRON)
            beam((x, 0.008, z + 0.001), (x, 0.29, z + 0.001), 0.04, 0.008, IRON)


def awning(long):
    w = 3.09 if long else 1.94
    begin("RoofThree" if long else "RoofOne", [2.74 if long else 1.606, 1.309], True)
    if lod == 2:
        for sign in [-1, 1]:
            face(
                [(-w / 2, 0, 0.85), (w / 2, 0, 0.85), (w / 2, 0.97, 0.6), (-w / 2, 0.97, 0.6)][::sign],
                Y,
                OAK,
            )
        return
    rail(0, 0.05, 0.798, w - 0.05, 0.111, 0.106, OAK, cut=0.007)
    for l, r in spans(w, 1 if lod else (15 if long else 10)):
        x = (l + r) / 2
        y = 0.966 + rng.uniform(-0.014, 0.016)
        beam(
            (x, 0.016, 0.868),
            (x, y, 0.872 - 0.269 * y),
            r - l - 0.002,
            0.042,
            "Oak_Fresh" if not lod and not long else BOARD,
            cut=0.004,
            tone=rng.uniform(0.74, 1.12),
        )
    rail(0, 0.829, 0.583, w - 0.077, 0.088, 0.088, OAK, cut=0.006)
    for x in [-0.832, 1.427] if long else [-0.803, 0.803]:
        beam((x, 0.042, 0), (x, 0.042, 0.76), 0.082, 0.091, OAK, 0.005)
        beam((x, 0.058, 0.068), (x, 0.831, 0.558), 0.057, 0.059, OAK, 0.004)
        if not lod:
            for y, z in [(0.09, 0.089), (0.843, 0.566)]:
                rail(x, y, z, 0.092, 0.026, 0.026, IRON)
            beam((x, 0.019, 0.89), (x, 0.203, 0.844), 0.044, 0.011, IRON)


def door(style):
    begin(style, [0.94, 2.15], True)
    if lod == 2:
        return
    arch = style == "Arch"
    split = style == "Dutch"
    if arch:
        for s in (-1, 1):
            n = 1 if lod else 5
            for i in range(n):
                beam(
                    (s * 0.537, 0.008, i * 1.68 / n),
                    (s * 0.537, 0.008, (i + 1) * 1.68 / n - 0.002),
                    0.155,
                    0.176,
                    "Ashlar",
                    0.007,
                )
        n = 6 if lod else 13
        for i in range(n):
            a, b = i * pi / n + 0.002, (i + 1) * pi / n - 0.002

            def stones(y):
                return [
                    (r * cos(t), y, 1.68 + r * sin(t))
                    for r, t in ((0.458, a), (0.458, b), (0.62, b), (0.62, a))
                ]

            sleeve(stones(-0.084), stones(0.10 + rng.uniform(-0.009, 0.009)), X, "Ashlar")

    def top(x):
        return 1.68 + (0.47**2 - x * x) ** 0.5 if arch else (1.01 if split else 2.15)

    if split and not lod:
        rail(0, -0.391, 1.075, 0.947, 0.05, 2.15, OAK, tone=0.69)
        for x in [-0.439, 0.439]:
            beam((x, -0.058, 1.577), (x, -0.39, 1.577), 0.072, 1.15, OAK)
        for z in [1.01, 2.11]:
            rail(0, -0.212, z, 0.94, 0.363, 0.085, OAK)
    else:
        rail(0, -0.105, 1.075, 0.947, 0.05, 2.15, OAK, tone=0.69)
    for l, r in spans(0.94, 2 if lod else 8):
        if abs(l) < 0.03:
            l = 0
        if abs(r) < 0.03:
            r = 0
        a, b = l + 0.004, r - 0.004

        def planks(y):
            return [(a, y, 0.003), (a, y, top(a)), (b, y, top(b)), (b, y, 0.003)]

        sleeve(
            planks(-0.083), planks(-0.029 + rng.uniform(-0.005, 0.004)), Z, OAK, rng.uniform(0.85, 1.32)
        )
    if split:
        rail(0, -0.017, 1.018, 0.947, 0.094, 0.049, cut=0.005)
        if not lod:
            for x in (-0.43, 0.43):
                beam((x, -0.045, 1.03), (x, -0.045, 2.15), 0.067, 0.088, OAK, 0.004)
            rail(0, -0.042, 2.11, 0.94, 0.085, 0.081, OAK, cut=0.006)

    if lod:
        return
    for s in [-1, 1]:
        for z in [0.21, 0.805 if split else 1.58]:
            rail(s * 0.299, -0.016, z, 0.364, 0.04, 0.049, IRON)
            beam((s * 0.46, 0.005, z - 0.065), (s * 0.46, 0.005, z + 0.066), 0.041, 0.051, IRON)
            for x in [0.144, 0.248, 0.412]:
                beam((s * x, 0, z), (s * x, 0.013, z), 0.023, 0.023, IRON)
    rail(0, -0.003, 0.864, 0.29, 0.067, 0.036, IRON, cut=0.005)
    loop(-0.078, 0.024, 0.794, 0.057, 0.068, 0.011, n=12)


def drain():
    begin("Spout")
    if lod == 0:
        for x in [-0.119, 0.119]:
            beam((x, -0.15, 0.86), (x, 1.334, 0.786), 0.036, 0.169, cut=0.004)
        beam((0, -0.146, 0.76), (0, 1.319, 0.687), 0.27, 0.043, cut=0.004)
        rail(0, 0.008, 0.734, 0.406, 0.209, 0.118, OAK, cut=0.006)
        for y in (0.22, 0.994):
            rail(0, y, 0.732 - 0.05 * y, 0.291, 0.045, 0.02, IRON)
            for x in [-0.144, 0.144]:
                beam((x, y, 0.725 - 0.05 * y), (x, y, 0.91 - 0.05 * y), 0.015, 0.045, IRON)
    elif lod == 1:
        beam((0, 0, 0.84), (0, 1.33, 0.77), 0.28, 0.19)
    for i in range(4):
        begin("Rain" + str(i + 1))
        if lod:
            continue
        for x in [-0.067, 0.002, 0.078]:
            w = rng.uniform(0.017, 0.030)
            h = rng.uniform(0.32, 0.82)
            for j in range(5):

                def edge(k):
                    t = k / 5
                    return [
                        (x + sin(k * 2 + x * 140) * 0.004 + d * w * (1 - 0.98 * t), 0.001, 1 - h * t)
                        for d in (-1, 0, 1)
                    ]

                a, b = edge(j), edge(j + 1)
                for k in (0, 1):
                    face([a[k], a[k + 1], b[k + 1], b[k]], X, LIME)


def loop(x, y, z, rx, rz, r, mat=IRON, n=12, side=False):
    # Замкнутый прут с треугольным сечением.
    def point(i, j):
        t, a = tau * i / n, tau * j / 3
        u = (rx + r * cos(a)) * cos(t)
        v = r * sin(a)
        return np.array([x + (v if side else u), y + (u if side else v), z + (rz + r * cos(a)) * sin(t)])

    for i in range(n):
        for j in range(3):
            p = [point(i, j), point(i, j + 1), point(i + 1, j + 1), point(i + 1, j)]
            if side:
                p.reverse()
            face(p, unit(p[3] - p[0]), mat)


def furnishings():
    for long in (False, True):
        begin("Trestle" if long else "Stool")
        length = 1.54 if long else 1.074
        if lod == 2:
            continue
        if lod:
            rail(0, 0.224, 0.437, length, 0.357, 0.066, OAK)
            for s in (-1, 1):
                beam(
                    (s * length * 0.37, 0.224, -0.06), (s * length * 0.34, 0.224, 0.41), 0.085, 0.282, OAK
                )
            continue
        for j in range(2):
            rail(
                0,
                0.128 + j * 0.188,
                0.437,
                length + rng.uniform(-0.02, 0.02),
                0.185,
                0.069,
                OAK,
                cut=0.009,
            )
        for s in (-1, 1):
            x = s * length * 0.353
            beam((x, 0.052, 0.372), (x, 0.392, 0.372), 0.094, 0.069, OAK, 0.006)
            for y in [0.114, 0.326]:
                beam(
                    (x + 0.036 * s, y + (y - 0.22) * 0.39, -0.07), (x, y, 0.354), 0.083, 0.084, OAK, 0.008
                )
        if long:
            rail(0, 0.222, 0.327, length * 0.81, 0.065, 0.09, cut=0.005)
            for x in [-0.54, 0.54]:
                beam((x, 0.221, 0.245), (x, 0.221, 0.38), 0.048, 0.052, OAK)
    for wood in (True, False):
        begin("SillWood" if wood else "SillStone", [0.94, 2.15])
        if lod == 2:
            continue
        stone = STONE if wood or lod else "Ashlar"
        if lod:
            rail(0, 0.236, 0.02, 1.18, 0.49, 0.204, STONE)
            continue
        rail(0, 0.105, 0.034, 1.056, 0.225, 0.241, OAK if wood else stone, cut=0.013)
        for l, r in spans(1.216, 3):
            rail(
                (l + r) / 2,
                0.37,
                0.002,
                r - l - 0.003,
                rng.uniform(0.31, 0.329),
                rng.uniform(0.147, 0.161),
                STONE,
                cut=0.013,
            )
    begin("Hitch")
    if not lod:
        beam((0, -0.041, 0.19), (0, 0.105, 0.19), 0.05, 0.05, IRON, 0.008)
        rail(0, 0.013, 0.19, 0.09, 0.04, 0.14, IRON, cut=0.01)
        loop(0, 0.076, 0.106, 0.085, 0.092, 0.012, n=16)
    begin("AlarmHook")
    if not lod:
        rail(0, 0.026, 0.484, 0.085, 0.081, 0.261, IRON, cut=0.01)
        beam((0, -0.038, 0.589), (0, 0.514, 0.603), 0.029, 0.032, IRON, 0.004)
        beam((0, 0.015, 0.39), (0, 0.36, 0.60), 0.023, 0.024, IRON, 0.003)
        beam((0, 0.50, 0.599), (0, 0.535, 0.668), 0.027, 0.023, IRON, 0.004)
        for z in [0.4, 0.56]:
            beam((0, 0.055, z), (0, 0.087, z), 0.033, 0.028, IRON, 0.005)


def windows():
    for width, title in [(1.07, "CageNarrow"), (1.456, "CageWide")]:
        begin(title, [width, 1.106])
        if lod:
            continue
        for x in np.linspace(-width / 2, width / 2, 7 if width < 1.1 else 9):
            beam((x, 0.023, 0.014), (x, 0.023, 1.098), 0.019, 0.022, IRON)
        for z in [0.07, 0.334, 0.607, 0.846, 1.053]:
            rail(0, 0.043, z, width + 0.046, 0.021, 0.022, IRON)
            for x in [-width / 2, width / 2]:
                beam((x, -0.028, z), (x, 0.051, z), 0.023, 0.022, IRON)
    for i, angle in enumerate([0.02, 1.21, 2.65]):
        begin(["Closed", "Ajar", "Open"][i], [1.257, 1.106])
        if lod == 2:
            continue
        u = X * cos(angle) + Y * sin(angle)
        d = Y * cos(angle) - X * sin(angle)

        def p(x, y, z):
            return X * (-0.626) + Y * 0.053 + x * u + y * d + Z * z

        for l, r in spans(0.617, 1 if lod else 4):
            x = 0.309 + (l + r) / 2
            # Толщина поперёк полотна, кромка в плоскости петли.
            a = [
                p(x + dx, dy, 0.006)
                for dx, dy in [
                    (-(r - l) / 2 + 0.002, -0.018),
                    ((r - l) / 2 - 0.002, -0.018),
                    ((r - l) / 2 - 0.002, 0.018),
                    (-(r - l) / 2 + 0.002, 0.018),
                ]
            ]
            sleeve(a, [q + Z * 1.075 for q in a], Z, BOARD)
        for z in [0.184, 0.917]:
            if lod:
                continue
            beam(p(0.002, 0.032, z), p(0.604, 0.032, z), 0.031, 0.085, BOARD, 0.004)
            beam(p(-0.01, 0.052, z), p(0.46, 0.052, z), 0.012, 0.033, IRON)
            beam((-0.626, -0.021, z), (-0.626, 0.091, z), 0.034, 0.046, IRON)
            beam(p(0, 0, z - 0.07), p(0, 0, z + 0.063), 0.04, 0.04, IRON, 0.005)


def goods():
    begin("Jugs")
    if not lod:
        for i, s in enumerate([0.84, 1, 0.69]):
            x = 0.218 * (i - 1)
            profile = [
                (0.056, 0),
                (0.09, 0.082),
                (0.083, 0.138),
                (0.038, 0.203),
                (0.042, 0.267),
                (0.029, 0.273),
            ]

            def q(j, k):
                r, z = profile[k]
                return (x + s * r * cos(j * tau / 7), 0.106 + s * r * sin(j * tau / 7), z * s)

            for k in range(5):
                for j in range(7):
                    face([q(j, k), q(j + 1, k), q(j + 1, k + 1), q(j, k + 1)], Z, LIME)
            loop(x - 0.067 * s, 0.106, 0.177 * s, 0.045 * s, 0.058 * s, 0.012 * s, LIME, n=5)
    begin("Rings")
    if not lod:
        rail(0, 0.054, 0.336, 1.15, 0.122, 0.079, OAK, cut=0.006)
        for x in [-0.394, 0, 0.394]:
            beam((x, 0.093, 0.194), (x, 0.093, 0.347), 0.023, 0.033, IRON)
            loop(x, 0.093, 0.112, 0.105, 0.093, 0.014, n=12)
    begin("Shields")
    if not lod:
        for i, (x, z) in enumerate(
            [(-0.365, 0.424), (0, 0.421), (0.37, 0.431), (-0.203, 0.221), (0.174, 0.216)]
        ):

            def outline(y):
                return [
                    (x + dx, y, z + dz)
                    for dx, dz in [
                        (-0.123, 0.067),
                        (-0.10, -0.062),
                        (0, -0.16),
                        (0.103, -0.057),
                        (0.117, 0.067),
                        (0, 0.087),
                    ]
                ]

            sleeve(outline(0.04), outline(-0.016), Z, "Oak_Fresh", 0.72 + i * 0.048)
            beam((x, 0.032, z + 0.036), (x, 0.057, z + 0.036), 0.023, 0.024, IRON, 0.005)


def dormers():
    for high in (False, True):
        begin("GableHatch" if high else "Dormer", None, high)
        w, h = (1.34, 1.72) if high else (0.82, 0.68)
        reach = 1.74 if high else 0.67
        if lod == 1:
            rail(0, -reach / 2, h / 2, w, reach, h, OAK)
            if high:
                for s in [-1, 1]:
                    beam((s * 0.78, -0.77, 1.648), (0, -0.77, 2.386), 1.989, 0.091, TILE)
                face([(-0.67, 0, h), (0, 0, 2.37), (0.67, 0, h)], Z, BOARD)
            else:
                beam((0, 0.142, h + 0.026), (0, -reach, h + 0.245), w + 0.18, 0.08, TILE)
            continue
        if lod == 2:
            if high:
                face([(-0.68, 0, 0), (-0.68, 0, h), (0, 0, 2.36), (0.68, 0, h), (0.68, 0, 0)], Z, OAK)
                for s in [-1, 1]:
                    p = [
                        (0, 0.14, 2.36),
                        (s * 0.77, 0.14, 1.65),
                        (s * 0.77, -reach, 1.65),
                        (0, -reach, 2.36),
                    ]
                    face(p[::(-s)], Y, TILE)
            continue
        rail(0, -0.081, h / 2, w, 0.06, h, OAK, tone=0.69)
        rail(0, -0.128, -0.046, w, 0.32, 0.153, OAK)
        for s in [-1, 1]:
            x = s * (w / 2 - 0.046)
            beam((x, -0.019, 0), (x, -0.019, h), 0.092, 0.133, OAK, 0.005)
            beam((x, -0.062, h / 2), (x, -reach, h / 2), 0.076, h, BOARD)
        for z in [0.047, h - 0.046]:
            rail(0, 0.015, z, w, 0.135, 0.093, OAK, cut=0.005)
        if not high:
            beam((0, 0.142, h + 0.026), (0, -reach, h + 0.245), w + 0.18, 0.08, TILE)
            continue
        for s in [-1, 1]:
            beam((s * 0.78, -0.77, 1.648), (0, -0.77, 2.386), 1.989, 0.091, TILE)
            if not lod:
                beam((s * 0.778, 0.205, 1.609), (0, 0.205, 2.346), 0.081, 0.113, OAK, 0.006)
        face([(-0.67, -0.013, h - 0.01), (0, -0.013, 2.37), (0.67, -0.013, h - 0.01)], Z, BOARD)
        for x in [-0.51, 0, 0.51]:
            beam((x, -0.019, h - 0.038), (x, -0.019, 2.32 - abs(x) * 0.89), 0.064, 0.075, OAK, 0.005)
        for i in range(6):
            x = -0.51 + i * 0.204
            beam((x, -0.068, 0.081), (x, -0.068, 0.732), 0.197, 0.038, BOARD, 0.005)
        for z in [0.17, 0.659]:
            rail(0, -0.037, z, 1.17, 0.048, 0.069, OAK, cut=0.005)


def build(level, out):
    global m, lod
    lod = level
    m = Mesh(lod, "Herlin")
    stall(True)
    awning(False)
    door("Arch")
    drain()
    stall(False)
    awning(True)
    door("Straight")
    door("Dutch")
    furnishings()
    windows()
    goods()
    dormers()
    m.save(out / f"kit{lod}.npz")
    path = out / f"kit{lod}.npz"
    data = dict(np.load(path))
    for name, row in catalog.items():
        mask = data["part"] == name
        n = int(mask.sum())
        row["triangles"][lod] = n
        if not n:
            continue
        xyz = data["xyz"][mask]
        if lod == 0:
            row["size"] = np.ptp(xyz.reshape(-1, 3), axis=0).round(4).astype(float).round(4).tolist()
            row["materials"] = sorted(set(data["mat"][mask].tolist()))
            row["centre"] = round(float((xyz[:, :, 0].min() + xyz[:, :, 0].max()) * 0.5), 5)
            row["base"] = round(float(xyz[:, :, 2].min()), 5)
        if name.startswith("Rain"):
            strength = np.tile([[0, 1, 1], [0, 1, 0], [1, 0, 0], [1, 0, 1]], (n // 4, 1))
            fade = np.clip(xyz[:, :, 2] * 1.17, 0, 1)
            data["Wear"][mask] = (
                np.array([0.12, 0, 0.02, 0.34])
                + np.array([0.85, 0.08, 0.63, 0.53]) * (strength * fade)[:, :, None]
            )
        if name == "Dutch":
            dark = mask & (data["xyz"][:, :, 1].max(axis=1) < -0.079)
            data["Wear"][dark] = [0.86, 0.98, 0.78, 0.9]
        if name == "Jugs":
            data["Wear"][mask] = [0.27, 0.18, 0.07, 0.29]
        if name in ["Dormer", "GableHatch"]:
            dark = mask & (data["xyz"][:, :, 1].max(axis=1) < -0.046)
            data["Wear"][dark] = [0.74, 0.99, 0.72, 0.92]
        if name in ["TableLeg", "TableStay", "RoofOne", "RoofThree", "Jugs", "Spout"]:
            data["Wear"][mask] *= [0.21, 1, 0.29, 0.8]
    np.savez(path, **data)


def generate(out):
    for level in range(3):
        build(level, out)
    for name, row in catalog.items():
        near, mid, far = row["triangles"]
        assert 4 * mid <= near <= row["limit"], (name, row)
        assert not far or name in ("RoofOne", "RoofThree", "GableHatch")
    (out / "teile.json").write_text(json.dumps(catalog, indent=2) + "\n")


def copies(out):
    """Адаптер только для изолированного запуска. Подмены действуют до выхода Python."""
    original = houses.Plot.entry
    block = houses.Wall.block

    def trim(p, name, *args, **kw):
        if (
            p.name == "jet"
            and not p.lod
            and p.mesh.seed.startswith("house_-1414_614")
            and ("rod" in name or "batten" in name)
        ):
            return
        if (
            p.lod < 2
            and p.name == "backFalse"
            and name.startswith(("board", "gate", "strap"))
            and p.mesh.seed.startswith("house_-1414_614")
        ):
            return
        if (
            p.lod < 2
            and p.name == "shop"
            and (
                name in ["head0", "jamb00", "jamb01", "bench", "turnsill", "worksill"]
                or name.startswith(("turnrod", "turnbatten", "workrod", "workbatten"))
            )
        ):
            return
        block(p, name, *args, **kw)

    houses.Wall.block = trim
    houses.shelf = lambda *a: None
    shutter = joinery.shutter

    def replace(p, name, *args):
        if p.name not in ["shop", "jet"]:
            shutter(p, name, *args)

    joinery.shutter = replace

    def entry(self, p, l, r):
        if p.lod == 2:
            original(self, p, l, r)
            return

    houses.Plot.entry = entry
    # Мотки на колышках справа принадлежат самому дому канатчика.
    coils = houses.Plot.coils

    def trade(self, p):
        if p.lod:
            coils(self, p)
        else:
            p.block("hooks", BOARD, 0.72, 2.51, 2.075, 2.181, -0.059, 0, bevel=0.005)
            for x in [0.99, 1.52, 2.139]:
                p.block("pin" + str(x), OAK, x - 0.029, x + 0.029, 2.101, 2.163, -0.241, -0.056, end=True)
                for j in range(2):

                    def q(n, k):
                        t = tau * n / 14
                        a = tau * k / 4
                        return p.point(
                            x + (0.172 + 0.026 * cos(a)) * (1 - 0.38 * sin(t)) * cos(t),
                            1.786 + (0.411 + 0.026 * cos(a)) * sin(t),
                            -0.113 - 0.061 * j - 0.026 * sin(a),
                        )

                    for n in range(14):
                        for k in range(4):
                            f = [q(n, k), q(n, k + 1), q(n + 1, k + 1), q(n + 1, k)]
                            p.mesh.face("fibre", "Rope", f, unit(f[3] - f[0]))

    houses.Plot.coils = trade
    seen = set()
    plans = json.loads((K.parents[2] / "docs/history/maps/grundriss-west.json").read_text())["buildings"]
    for row in json.loads((K / "plots.json").read_text()):
        record = next(x for x in plans if x["id"] == row["id"])
        plot = houses.Plot(row, record["outline"])
        plot.build(out)
        for level in range(3):
            path = out / f"{row['asset']}{level}.npz"
            data = dict(np.load(path))
            kit = dict(np.load(out / f"kit{level}.npz"))
            chunks = [data]

            def put(name, x, y, z, angle=pi, scale=(1, 1, 1), swap=None):
                mask = kit["part"] == name
                if level == 0:
                    assert mask.any(), name
                    seen.add(name)
                if not mask.any():
                    return
                p = {k: v[mask] for k, v in kit.items()}
                rot = np.array([[cos(angle), sin(angle), 0], [-sin(angle), cos(angle), 0], [0, 0, 1]])
                p["xyz"] = ((p["xyz"] * scale) @ rot + [x, y, z]).astype("f")
                if np.prod(scale) < 0:
                    for k in ["xyz", "Metres", "Piece", "Wear"]:
                        p[k] = p[k][:, ::-1]
                if swap:
                    p["mat"] = np.array([swap.get(k, k) for k in p["mat"]])
                chunks.append(p)

            if not plot.rope:
                put("Arch", 0, 0, 0.155, swap={"Ashlar": STONE} if level else {})
                put("TableLeg", 1.703, 0, 0)
                put("RoofOne", 1.703, 0, 1.56)
                put("Spout", -2.85, -plot.jet, 4.96)
                put("Rain1", -2.85, -plot.jet, 3.932, scale=(1.34, 1, 1.73))
                put("SillStone", 0, 0, 0, swap={"Ashlar": STONE} if level else {})
                put("Stool", -1.42, 0, 0)
                put("Rings", -1.481, 0, 1.284)
                put("Shields", -1.481, 0, 1.695)
                put("Hitch", -2.37, 0, 0.98)
                put("Jugs", 1.64, -0.311, 0.958)
                put("AlarmHook", -2.86, -0.026, 1.705)
                put("CageNarrow", -1.355, -plot.jet, 4.07)
                put("CageWide", 1.098, -plot.jet, 4.07)
                put(
                    "Straight",
                    *plot.rear_plane[:2],
                    0.155,
                    np.arctan2(-plot.back[1], -plot.back[0]),
                    (0.92 / 0.94, 1, 1),
                )
                put("Rain2", -1.72, -plot.jet, 3.015)
                put("Rain4", -0.986, -plot.jet, 3.015)
                put("Rain3", 1.657, -plot.jet, 3.015)
                put("Rain2", 0.553, -plot.jet, 3.015)
            else:
                put("Dutch", 0, 0, 0.155)
                put("SillWood", 0, 0, 0)
                put("TableStay", -1.4105, 0, 0)
                put("RoofThree", -1.337, 0, 1.741)
                put("Trestle", 1.53, 0, 0)
                for side in [-1, 1]:
                    put("Ajar", -1.4105, -0.04, 1.156, scale=(side * 1.499 / 1.257, 1, 1.016))
                put("Open", -1.1665, -plot.jet, 4.07)
                put("Ajar", 1.215, -plot.jet, 4.07, scale=(1.07 / 1.257, 1, 1))
                put("Closed", -1.1665, -plot.jet, 4.07, scale=(-1, 1, 1))
                put("Rain4", -1.67, -plot.jet, 3.015)
                put("Rain3", -0.695, -plot.jet, 3.015)
                put("Rain2", 1.57, -plot.jet, 3.015)
                put("Rain4", 0.824, -plot.jet, 3.015)
            pos = 2.12
            slope = plot.k[1]
            put(
                "Dormer" if plot.rope else "GableHatch",
                plot.r + slope * pos - 0.143,
                pos,
                6.42,
                -pi / 2 - np.arctan(slope),
            )

            combined = {k: np.concatenate([c[k] for c in chunks]) for k in data}
            assert len(combined["mat"]) <= (15000, 3000, 450)[level]
            assert set(combined["mat"]) <= set(data["mat"])
            assert len(set(combined["mat"])) <= (8, 5, 3)[level]
            print(
                path.stem, len(combined["mat"]), set(data["mat"]), set(combined["mat"]) - set(data["mat"])
            )
            np.savez(path, **combined)
    assert seen == set(catalog), set(catalog) - seen


if __name__ == "__main__":
    out = Path(sys.argv[1])
    generate(out)
    copies(out)
