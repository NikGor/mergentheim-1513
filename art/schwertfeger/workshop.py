"""Burgstraße. Старые стойки на оба этажа. В метрах от дверного порога, X вдоль улицы."""

from pathlib import Path
import math
import sys
import json
from random import Random
import numpy as np
from shapely import box, Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "buergerhaeuser/relief"),
    str(HERE.parent / "buergerhaeuser/konstruktor"),
]
from section import (
    Section,
    Plane,
    Frame,
    Mesh,
    OAK,
    BOARD,
    STONE,
    TILE,
    IRON,
    LIME,
    GLASS,
    X,
    Y,
    Z,
    d,
    peg,
    base,
    door,
    window,
)
from finish import Timber
from house import cover, deck
from frame import unit

ROW = json.loads((HERE / "city.json").read_text())
LABEL = ROW["asset"]
SOURCE = next(
    s
    for s in json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"]
    if s["id"] == ROW["id"]
)
O = np.array(ROW["origin"][:2])
U = unit(np.subtract(*SOURCE["outline"][1::-1]))
V = np.array([U[1], -U[0]])
PLAN = (np.asarray(SOURCE["outline"]) - O) @ np.column_stack((U, V))
R = PLAN[1, 0]
D = PLAN[2:, 1].mean()
MID, EAVE = 2.924, 5.565
HIP, TOP = 1.6, 10.48
PITCH = (TOP - EAVE) / R
LOW, HIGH = 0.562, EAVE - 0.204
LEFT, RIGHT = -3.383, -0.857
SOLE, HEAD = 0.935, 2.369
CUT = "Ashlar"
assert SOURCE["years"] == ROW["house_age"]["years"] and np.allclose(SOURCE["door"]["path"][0], O)
assert abs(2 * R - SOURCE["width"]) < 0.01 and np.allclose(O - 1.6 * V, ROW["street"])


def deform(p):
    # Верхний и нижний торцы остаются плоскими, к участку подгоняем только глубину.
    x, y = p[:, :, 0].copy(), p[:, :, 1].copy()
    a, b = PLAN[3], PLAN[2]
    dx = ((a[0] + R) * (R - x) + (b[0] - R) * (R + x)) / (2 * R)
    t = np.maximum(y, 0) / D
    p[:, :, 0] = x + dx * t
    p[:, :, 1] = y + ((b[1] - a[1]) * 0.5 / R) * x * t


class Stock(Timber):
    def face(self, name, mat, points, grain, edge=None, tone=None):
        # Утопленные стёкла сохраняются на среднем плане.
        if self.lod == 1 and mat == GLASS:
            return Mesh.face(self, name, mat, points, grain, edge, tone)
        return super().face(name, mat, points, grain, edge, tone)


def joint(f, tag, cell, start, end, rail=None, width=0.149):
    f.brace("lap_" + tag, cell, start, end, width)
    if rail:
        f.cross("lap_" + tag, rail)


def frame(p, shape, front):
    # С улицы разрез Б остаётся и на среднем плане.
    if p.lod and not front:
        return Frame(p, shape)
    return Frame(Section(p.mesh, p.name + "Timber", p.o, p.u), shape)


def casement(f, p, key, u, v, lo, hi, bottom, top, angles=None, glass=True):
    m = p.mesh
    for j, x in enumerate((u - 0.114, v)):
        f.beam("stud_" + key + str(j), x, x + 0.114, bottom, top, True)
    f.beam("rail_sill" + key, u, v, lo - 0.143, lo)
    f.beam("rail_head" + key, u, v, hi, hi + 0.147)
    f.beam("void" + key, u, v, lo, hi, mat=None)
    previous = m.part
    m.part = p.name + key + "Case"
    window(p, key, u, v, lo, hi, angles, 2, glass)
    m.part = previous


def gable(p, rear):
    m = p.mesh
    m.part = p.name + "Gable"
    top = TOP if rear else TOP - HIP * 1.53
    end = (TOP - top) / PITCH
    pts = [(-R, EAVE), (R, EAVE), (end, top)]
    if not rear:
        pts.append((-end, top))
    f = Frame(p if m.lod else Section(m, p.name + "Gable", p.o, p.u), Polygon(pts))
    w = 0.189
    for s in (-1, 1):
        nose = (0, top - w * PITCH) if rear else (end - w, top)
        f.add(
            "post_rafter" + str(s),
            Polygon([(s * x, z) for x, z in [(R, EAVE), (end, top), nose, (R - w, EAVE)]]),
            (-s, PITCH),
        )

    def half(z):
        return (TOP - z) / PITCH - w

    floor, cap = EAVE + 0.166, top if not rear else EAVE + 2.335
    for i, level in enumerate((floor, cap)):
        z = level - 0.166
        f.add(
            "plate_" + str(i),
            Polygon([(-half(z), z), (half(z), z), (half(level), level), (-half(level), level)]),
        )
    f.beam("post_centre", -0.16, 0.028, floor, cap - 0.166, True)
    if not rear:
        casement(f, p, "Loft", 0.156, 0.835, 6.218, 7.218, floor, cap - 0.166, (None, 157))
    for s, l in [(-1, -0.16), (1, 0.028)]:
        if s == 1 and not rear:
            l = 0.949
        cell = Polygon(
            [(l, floor), (s * half(floor), floor), (s * half(cap - 0.166), cap - 0.166), (l, cap - 0.166)]
        )
        joint(
            f,
            "knee" + str(s),
            cell,
            (s * (half(floor) - 0.227), floor),
            (s * (1.15 if not rear else 0.712), cap - 0.166),
            width=0.14,
        )
    if rear:
        f.add(
            "post_tip",
            Polygon(
                [
                    (-0.086, cap),
                    (0.086, cap),
                    (0.086, TOP - PITCH * (w + 0.086)),
                    (0, TOP - w * PITCH),
                    (-0.086, TOP - PITCH * (w + 0.086)),
                ]
            ),
            (0, 1),
        )
    f.close()


def endwall(m, rear=False):
    p = Plane(m, "rear" if rear else "front", (0, D if rear else 0, 0), -X if rear else X)
    m.part = p.name + "Base"
    for a, b in [(-R, -0.47), (0.47, R)]:
        base(p, a, b)
    m.part = p.name + "Door"
    door(p, -0.47, 0.47, 2.17, step=0.063 if not rear else 0.069)
    m.part = p.name + "Frame"
    f = frame(p, box(-R, 0.36, R, EAVE), not rear)
    for i, (a, b) in enumerate([(-R, -0.47), (0.47, R)]):
        f.beam("plate_floor" + str(i), a, b, 0.36, LOW)
    f.beam("plate_top", -R, R, HIGH, EAVE)
    axes = [-R + 0.10, -0.618, 0.618, R - 0.1]
    for i, x in enumerate(axes):
        f.beam("post_" + str(i), x - 0.1, x + 0.1, LOW, HIGH, True)
    for i, x in enumerate([-0.518, 0.47]):
        f.beam("jamb_" + str(i), x, x + 0.048, LOW, 2.17, True)
    f.beam("jamb_cap", -0.518, 0.518, 2.17, 2.347)
    f.beam("void_door", -0.47, 0.47, 0.36, 2.17, mat=None)
    for i, (a, b) in enumerate(zip(axes, axes[1:])):
        l, r = a + 0.1, b - 0.1
        rail = "rail_" + str(i)
        if i == 0 and not rear:
            # Выпуски балок внутри пролёта, главные стойки без разрыва на уровне пола.
            f.beam("void_deck", l, r, MID - 0.11, MID + 0.11, mat=None)
            off = Plane(m, "shopDeck", p.point((l + r) * 0.5, 0, 0), p.u)
            m.part = "Joists"
            deck(off, (r - l) / 2, MID, 0.002, np.linspace(-(r - l) / 2 + 0.24, (r - l) / 2 - 0.24, 4))
            m.part = p.name + "Frame"
            for j, (x0, x1) in enumerate(((l, LEFT), (RIGHT, r))):
                f.beam("stud_shop" + str(j), x0, x1, LOW, MID - 0.11, True)
            f.beam("rail_shop", LEFT, RIGHT, SOLE - 0.15, SOLE)
            f.beam("rail_shophead", LEFT, RIGHT, HEAD, HEAD + 0.143)
            f.beam("void_display", LEFT, RIGHT, SOLE, HEAD, mat=None)
            cell = box(l, MID + 0.11, r, HIGH)
            joint(f, "crown", cell, (l, HIGH - 0.118), (r - 0.261, MID + 0.11), width=0.184)
        else:
            f.beam(rail, l, r, MID - 0.09, MID + 0.09)
            if i == 1:
                continue
            if i == 0:
                casement(f, p, "Yard", l + 0.376, l + 1.178, 1.262, 2.152, LOW, MID - 0.09, glass=False)
                joint(f, "rear", box(l, MID + 0.09, r, HIGH), (l + 0.29, MID + 0.09), (r - 0.18, HIGH))
            else:
                joint(f, "foot", box(l, LOW, r, HIGH), (l, LOW + 0.281), (r, HIGH - 0.303), rail, 0.18)
                # Окно жилой клети сидит на коротких стойках у двери.
                casement(
                    f,
                    p,
                    "Room",
                    0.86,
                    1.788,
                    3.718,
                    4.677,
                    MID + 0.09,
                    HIGH,
                    (None, 147) if not rear else None,
                    not rear,
                )
    f.close()
    if not rear:
        for x in axes:
            for z in [LOW + 0.087, MID, HIGH - 0.088]:
                peg(p, x, z)
        for x, z in [(2.122, 2.929), (-3.233, 5.013), (-1.238, 3.258)]:
            peg(p, x, z, -0.01)
    gable(p, rear)


def flank(m, s):
    m.part = "East" if s == 1 else "West"
    p = Plane(m, m.part, (s * R, 0 if s == 1 else D, 0), s * Y)
    a, b = (0.2, D - 0.2) if m.lod != 2 else (0, D)
    base(p, a, b)
    f = frame(p, box(a, 0.36, b, EAVE), False)
    f.beam("plate_floor", a, b, 0.36, LOW)
    f.beam("plate_top", a, b, HIGH, EAVE)
    nodes = list(np.linspace(a, b, 6 if m.lod == 2 else 7))
    for i, x in enumerate(nodes[1:-1]):
        f.beam("post_" + str(i), x - 0.095, x + 0.095, LOW, HIGH, True)
    for i, (l, r) in enumerate(zip(nodes, nodes[1:])):
        if i > 0:
            l += 0.095
        if i < len(nodes) - 2:
            r -= 0.095
        key = "rail_" + str(i)
        f.beam(key, l, r, MID - 0.083, MID + 0.083)
        if i in ((0, 4) if m.lod == 2 else (0, 2, 5)):
            x, y = (l + 0.19, r - 0.193) if i != len(nodes) - 2 else (r - 0.198, l + 0.217)
            joint(f, "side" + str(i), box(l, LOW, r, HIGH), (x, LOW), (y, HIGH), key)
        elif i == 4:
            mid = (l + r) / 2
            casement(f, p, "Slit", mid - 0.257, mid + 0.257, 3.984, 4.645, MID + 0.083, HIGH, glass=False)
    f.close()


def roof(m):
    m.part = "Hip"
    i = len(m.faces)
    cover(m, R, D, EAVE, TOP, 0, HIP)
    turn = np.array([-1.0, -1.0, 1.0])
    for j in range(i, len(m.faces)):
        part, mat, points, grain, *data, center = m.faces[j]
        pts = points * turn + D * Y
        # Сток у Page. Сокращаем только западный свес по его скату.
        clip = np.maximum(0, -R - pts[:, 0]) * 0.43
        pts[:, 0] += clip
        pts[:, 2] += clip * PITCH
        m.faces[j] = (part, mat, pts, grain * turn, *data, center * turn + D * Y)
    if m.lod != 2:
        cap = TOP - HIP * 1.53
        half = R * (TOP - cap) / (TOP - EAVE)
        Plane(m, "Hip").block("bed", OAK, -half, half, cap - 0.045, cap + 0.071, -0.033, 0.125)


# Ось точила направлена поперёк улицы. Наружное плечо кривошипа обращено к мастеру.
WX, WY, WZ = 1.893, -0.756, 0.972
WR = 0.505
WATER = 0.559
CRANK = (0.219, -0.163)


def lathe(p, name, mat, x, z, profile, n, rough=0):
    """Тело вращения с отверстием под ось. Профиль от передней ступицы по ободу."""
    rings = []
    for r, y in profile:
        ring = []
        for j in range(n):
            t = math.tau * j / n
            wear = (
                rough * (0.34 * math.sin(11 * t) + 0.18 * math.cos(5 * t) + 0.48 * math.sin(23 * t))
                if r > 0.451
                else 0
            )
            rad = r + wear
            ring.append(p.point(x + rad * math.cos(t), z + rad * math.sin(t), y))
        rings.append(ring)
    for i, (first, last) in enumerate(zip(rings, rings[1:] + rings[:1])):
        for j in range(n):
            p.mesh.face(name + str(i), mat, [first[j - 1], last[j - 1], last[j], first[j]], p.u)


def spindle(p, name, mat, x, z, r, y0, y1, n=10):
    ring = Polygon(
        [(x + r * math.cos(math.tau * j / n), z + r * math.sin(math.tau * j / n)) for j in range(n)]
    )
    p.solid(name, mat, ring, y0, y1, end=True)


def wheel(m, p):
    m.part = "Grindstone"
    if m.lod:
        spindle(p, "stone", CUT, WX, WZ, WR, WY - 0.102, WY + 0.102, 16)
        p.block("axle", OAK, WX - 0.044, WX + 0.044, WZ - 0.04, WZ + 0.04, -1.333, -0.27)
        return
    profile = [
        (0.042, -0.099),
        (0.102, -0.101),
        (0.267, -0.105),
        (0.392, -0.104),
        (0.434, -0.103),
        (0.465, -0.10),
        (0.489, -0.091),
        (0.501, -0.079),
        (0.505, -0.049),
        (0.502, -0.026),
        (0.497, 0.006),
        (0.505, 0.048),
        (0.501, 0.071),
        (0.49, 0.092),
        (0.466, 0.099),
        (0.398, 0.104),
        (0.09, 0.101),
        (0.042, 0.098),
    ]
    lathe(p, "rim", CUT, WX, WZ, [(r, WY + y) for r, y in profile], 64, 0.0036)
    m.part = "Axle"
    spindle(p, "axle", IRON, WX, WZ, 0.038, -1.382, -0.254, 14)
    # Втулка между шейкой и камнем, заплечики не дают валу уйти вбок.
    lathe(
        p,
        "bush",
        IRON,
        WX,
        WZ,
        [(0.037, WY - 0.107), (0.043, WY - 0.107), (0.043, WY + 0.104), (0.037, WY + 0.104)],
        16,
    )
    for y in [-1.226, -0.34]:
        lathe(
            p,
            "collar",
            IRON,
            WX,
            WZ,
            [(0.037, y), (0.058, y), (0.059, y + 0.025), (0.037, y + 0.025)],
            14,
        )
    for y in [WY - 0.126, WY + 0.10]:
        lathe(
            p,
            "flange",
            IRON,
            WX,
            WZ,
            [(0.039, y), (0.091, y), (0.098, y + 0.006), (0.098, y + 0.026), (0.039, y + 0.026)],
            16,
        )
    m.part = "Crank"
    sx, sz = CRANK
    q = unit(np.array([sx, sz]))
    v = np.array([-q[1], q[0]])
    a = np.array([WX, WZ])
    profile = [
        (-0.046, -0.036),
        (-0.046, 0.036),
        (0.031, 0.043),
        (0.091, 0.022),
        (0.293, 0.019),
        (0.301, -0.021),
        (0.085, -0.024),
        (0.032, -0.039),
    ]
    p.solid("elbow", IRON, Polygon([a + t * q + s * v for t, s in profile]), -1.355, -1.308, bevel=0.004)
    gx, gz = WX + sx, WZ + sz
    spindle(p, "pin", IRON, gx, gz, 0.014, -1.607, -1.313)
    lathe(
        p,
        "handle",
        BOARD,
        gx,
        gz,
        [
            (0.015, -1.59),
            (0.029, -1.59),
            (0.034, -1.567),
            (0.028, -1.536),
            (0.027, -1.438),
            (0.036, -1.409),
            (0.029, -1.392),
            (0.015, -1.392),
        ],
        12,
    )
    spindle(p, "head", IRON, gx, gz, 0.024, -1.616, -1.591)


def basin(m, p):
    m.part = "Trough"
    s = WX - 0.714
    t = WX + 0.714
    if m.lod:
        p.block("bed", BOARD, s, t, 0.255, 0.605, -1.017, -0.497)
    else:
        p.block("sole", OAK, s, t, 0.253, 0.331, -1.018, -0.494, bevel=0.006)
        for i, y in enumerate([-1.018, -0.553]):
            for k in range(2):
                z = 0.331 + 0.143 * k
                p.block(
                    "stave" + str(i) + str(k),
                    BOARD,
                    s,
                    t,
                    z,
                    z + 0.142,
                    y,
                    y + 0.059,
                    bevel=0.004,
                    tone=0.84 + 0.08 * i + 0.04 * k,
                )
            for x in [s + 0.043, t - 0.077]:
                p.block("strap", IRON, x, x + 0.034, 0.24, 0.619, y - 0.008, y + 0.066, bevel=0.003)
        for x in [s, t - 0.06]:
            p.block("end", BOARD, x, x + 0.06, 0.331, 0.612, -0.959, -0.553, grain=(0, 1))
        m.part = "Water"
        # Плоскость воды в дощатом корыте пересекает только погружённый обод.
        m.face(
            "water",
            "Water",
            [
                (s + 0.06, -0.959, WATER),
                (t - 0.06, -0.959, WATER),
                (t - 0.06, -0.553, WATER),
                (s + 0.06, -0.553, WATER),
            ],
            X,
        )
    m.part = "Deadmen"
    for i, x in enumerate([s + 0.139, t - 0.242]):
        p.block(
            "sleeper" + str(i),
            OAK,
            x,
            x + 0.11,
            -0.108,
            0.253,
            -1.094,
            -0.416,
            bevel=0.006 if not m.lod else 0,
            grain=(0, 1),
        )
    for j, y in enumerate([-1.192, -0.494]):
        if m.lod:
            p.block("post", OAK, WX - 0.11, WX + 0.11, -0.09, WZ + 0.039, y, y + 0.152, grain=(0, 1))
            continue
        p.block("foot" + str(j), OAK, WX - 0.385, WX + 0.385, -0.082, 0.139, y, y + 0.152, bevel=0.005)
        opening = Polygon(
            [
                (WX + 0.044 * math.cos(math.tau * k / 16), WZ + 0.044 * math.sin(math.tau * k / 16))
                for k in range(16)
            ]
        )
        for k, (lo, hi) in enumerate([(0.139, WZ), (WZ, WZ + 0.093)]):
            p.solid(
                "bearing" + str(k),
                OAK,
                box(WX - 0.136, lo, WX + 0.136, hi).difference(opening),
                y,
                y + 0.152,
                (0, 1),
                bevel=0.002,
            )
        for sgn in (-1, 1):
            q = [(0.264, 0.139), (0.365, 0.139), (0.136, 0.486), (0.136, 0.329)]
            p.solid(
                "footbrace",
                OAK,
                Polygon([(WX + sgn * x, z) for x, z in q]),
                y + 0.039,
                y + 0.119,
                (-sgn, 0.97),
            )
            x = WX + sgn * 0.091
            p.block("bolt", IRON, x - 0.011, x + 0.011, WZ - 0.051, WZ + 0.107, y + 0.065, y + 0.089)
    wheel(m, p)


def lean_to(m, p):
    m.part = "Shelter"
    if m.lod == 2:
        p.solid("slope", OAK, box(0.763, 2.214, 3.664, 2.317), -1.863, -1.77)
        m.face(
            "shelter",
            OAK,
            [(0.763, -1.914, 2.313), (3.664, -1.914, 2.313), (3.664, 0, 2.713), (0.763, 0, 2.713)],
            X,
        )
        return
    a, b = 0.812, 3.58
    p.block("wallplate", OAK, a, b, 2.465, 2.59, -0.116, 0.076)
    p.block("plate", OAK, a, b, 2.113, 2.245, -1.794, -1.656)
    for i, x in enumerate((0.922, 3.469)):
        p.block(
            "post" + str(i),
            OAK,
            x - 0.071,
            x + 0.071,
            0.164,
            2.113,
            -1.791,
            -1.659,
            grain=(0, 1),
            bevel=0.005 if not m.lod else 0,
        )
        p.block(
            "pad" + str(i),
            CUT,
            x - 0.112,
            x + 0.111,
            -0.082,
            0.164,
            -1.84,
            -1.61,
            bevel=0.013 if not m.lod else 0,
        )
        if not m.lod:
            s = 1 if i == 0 else -1
            g = [(0.071, 1.668), (0.071, 1.818), (0.363, 2.113), (0.518, 2.113)]
            p.solid("knee", OAK, Polygon([(x + s * u, z) for u, z in g]), -1.769, -1.678, (s, 1))
            peg(p, x, 2.158, -1.794)
    u = unit(np.array([0.0, -1.0, -0.206]))
    canopy = Plane(m, "Shelter", (0, 0, 2.695), X, u)
    for x in [0.922, 2.153, 3.469]:
        canopy.block("rafter", OAK, x - 0.05, x + 0.05, 0, 1.974, -0.112, 0, grain=(0, 1))
    rng = Random(1456)
    n = 14 if not m.lod else 1
    for i in range(n):
        l = 0.725 + 2.976 * i / n
        canopy.block(
            "roofboard" + str(i),
            BOARD,
            l,
            l + 2.976 / n - 0.002,
            0,
            2.064 + rng.uniform(-0.041, 0.033),
            0,
            rng.uniform(0.042, 0.05),
            grain=(0, 1),
            bevel=0.003 if not m.lod else 0,
            tone=rng.uniform(0.715, 0.938),
        )
    m.part = "Bench"
    q = Plane(m, "bench", (2.959, 0, 0), Y)
    q.block(
        "seat",
        BOARD,
        -1.597,
        -0.351,
        0.439,
        0.511,
        -0.179,
        0.179,
        bevel=0.011 if not m.lod else 0,
        tone=1.053,
    )
    for y in (-1.432, -0.542):
        q.block("slab", OAK, y - 0.056, y + 0.056, -0.061, 0.439, -0.146, 0.146, grain=(0, 1))
    if not m.lod:
        q.block("stretcher", OAK, -1.376, -0.598, 0.208, 0.278, -0.035, 0.035)
        for y in [-1.432, -0.542]:
            for dx in [-0.103, 0.103]:
                p.block("tenon", OAK, 2.939 + dx, 2.979 + dx, 0.51, 0.514, y - 0.028, y + 0.028)
    basin(m, p)


# У меча размер от крестовины до острия. У заготовок остаются тёмные плечики ковки.
LONG_AXIS = unit(X + 0.256 * Z)
LONG_BASE = np.array([-2.861, 0.212, 1.598])
STANDING = [
    ("MesserA", 2.5, 0.684, 0.048, 0.022),
    ("BlankA", 6.5, 0.722, 0.036, 0.027),
    ("BlankB", 4.5, 0.752, 0.038, -0.033),
    ("BlankC", 5.5, 0.685, 0.032, 0.046),
    ("MesserB", 3.5, 0.615, 0.044, 0.064),
]


def sectioned_blade(m, p, length, width, tag):
    """Поперечники в долях ширины, высота ребра в мм. У мессера левая кромка остаётся обухом."""
    if tag.startswith("Messer"):
        shape = [
            (-0.5, -2.9),
            (-0.425, -3.3),
            (-0.18, -2.93),
            (0.34, -1.62),
            (0.454, -0.68),
            (0.5, 0),
            (0.34, 1.62),
            (-0.425, 3.3),
            (-0.5, 2.9),
        ]
        stages = [(0, 0, 1), (0.48, 0, 0.98), (0.778, 0, 0.949), (0.91, 0.181, 0.59), (1, 0.533, 0.023)]
    else:
        shape = [
            (-0.5, 0),
            (-0.286, -1.67),
            (-0.132, -4.12),
            (-0.083, -4.35),
            (0, -3.48),
            (0.083, -4.35),
            (0.132, -4.12),
            (0.286, -1.67),
            (0.5, 0),
            (0, 4.14),
        ]
        stages = [(0, 0, 1), (0.364, 0, 0.862), (0.733, 0, 0.664), (0.919, 0, 0.391), (1, 0, 0.017)]
    # Тонкие продольные канавки у кромки, положение риски не зависит от освещения.
    if not m.lod:
        k = 3 if tag.startswith("Messer") else 1
        a, b = np.array(shape[k - 1]), np.array(shape[k])
        shape[k:k] = [tuple(a + (b - a) * t + [0, w]) for t, w in ((0.395, 0), (0.46, 0.19), (0.581, 0))]
    if m.lod:
        shape = [(-0.5, 0), (0, -3.9), (0.5, 0), (0, 3.9)]
        stages = stages[::2]
    rings = []
    for z, bias, scale in stages:
        rings.append(
            [
                p.point(width * (bias + scale * u), z * length, 0.001 * depth * math.sqrt(scale))
                for u, depth in shape
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for k in range(len(shape)):
            edge = k in ((3, 5, 7, 8) if tag.startswith("Messer") else (1, 3, 4, 11))
            m.part = tag + ("Edge" if edge else "Flat")
            m.face("facet" + str(k), IRON, [a[k - 1], a[k], b[k], b[k - 1]], p.v)
    m.part = tag
    m.face("tip", IRON, rings[-1], p.u)
    m.face("heel", IRON, rings[0][::-1], p.u)


def blades(m, l, r):
    for tag, i, length, width, tilt in STANDING:
        m.part = tag
        blank = tag.startswith("Blank")
        x = l + (r - l) * i / 8
        g = 1.169 if blank else 1.212
        v = unit(Z + tilt * X)
        u = unit(np.cross(Y, v))
        p = Plane(m, "steel", (x, 0.382, g), u, v)
        sectioned_blade(m, p, length, width, tag)
        if blank:
            p.solid(
                "tang",
                IRON,
                Polygon([(-0.009, -0.162), (0.006, -0.162), (0.012, 0.001), (-0.012, 0.001)]),
                -0.003,
                0.003,
                (0, 1),
            )
            continue
        p.block("tang", IRON, -0.017, 0.017, -0.202, 0, -0.003, 0.003, grain=(0, 1))
        p.block("guard", IRON, -0.072, 0.083, -0.019, 0, -0.014, 0.014, bevel=0.003 if not m.lod else 0)
        if m.lod:
            continue
        contour = Polygon(
            [
                (-0.023, -0.201),
                (0.025, -0.201),
                (0.021, -0.177),
                (0.016, -0.143),
                (0.019, -0.02),
                (-0.019, -0.02),
                (-0.018, -0.153),
            ]
        )
        for depth in [-0.016, 0.003]:
            p.solid("scale", BOARD, contour, depth, depth + 0.013, (0, 1), bevel=0.002, tone=1.18)
        for z in [-0.173, -0.111, -0.048]:
            spindle(p, "rivet", IRON, 0, z, 0.006, -0.019, 0.019, 8)
        spindle(p, "nagel", IRON, 0, -0.009, 0.008, -0.039, -0.012, 8)
    m.part = "Longsword"
    p = Plane(m, "sword", LONG_BASE, unit(np.cross(Y, LONG_AXIS)), LONG_AXIS)
    sectioned_blade(m, p, 0.95, 0.05, m.part)
    p.block("guard", IRON, -0.127, 0.127, -0.016, 0, -0.012, 0.012, bevel=0.003 if not m.lod else 0)
    p.block(
        "grip",
        BOARD,
        -0.016,
        0.016,
        -0.253,
        -0.016,
        -0.016,
        0.016,
        grain=(0, 1),
        bevel=0.006 if not m.lod else 0,
    )
    spindle(p, "pommel", IRON, 0, -0.268, 0.038, -0.015, 0.015, 8 if m.lod else 16)
    if m.lod:
        return
    for z in (-0.232, -0.04):
        p.block("ferrule", IRON, -0.017, 0.017, z, z + 0.012, -0.017, 0.017, bevel=0.002)
    for a, b in ((-0.019, -0.015), (0.015, 0.019)):
        spindle(p, "boss", IRON, 0, -0.268, 0.024, a, b, 12)
    m.part = "Hooks"
    # Две скобы с отогнутыми концами. Между стоящими клинками доходят до задней стенки.
    for s, w in ((0.046, 0.024), (0.674, 0.017)):
        p.block("hook", IRON, w, w + 0.014, s - 0.01, s + 0.01, -0.032, 0.401)
        p.block("lip", IRON, -0.01, w, -0.01 + s, 0.01 + s, -0.032, -0.021)


def display(m):
    m.part = "Counter"
    p = Plane(m, "shop")
    a, b = LEFT, RIGHT
    if m.lod == 2:
        p.block("recess", OAK, a, b, SOLE, HEAD, 0, None)
        m.face("board", OAK, [(a, -1.437, 2.069), (b, -1.437, 2.069), (b, 0, 2.443), (a, 0, 2.443)], X)
        return
    l, r = a + 0.076, b - 0.076
    for i, x in enumerate((a, r)):
        p.block("case" + str(i), OAK, x, x + 0.076, SOLE, HEAD, d("frame"), 0.224, grain=(0, 1))
    p.block("ledge", OAK, l, r, SOLE, 1.008, d("sill"), 0.628)
    p.block("lintel", OAK, l, r, HEAD - 0.078, HEAD, d("frame"), 0.638)
    m.part = "Recess"
    p.block("back", LIME, l, r, 1.008, HEAD - 0.078, 0.602, 0.634, tone=1.17)
    for x in [l - 0.045, r]:
        p.block("return", BOARD, x, x + 0.045, 1.008, HEAD - 0.078, 0.224, 0.602, grain=(0, 1))
    p.block("rack", OAK, l, r, 1.316, 1.366, 0.415, 0.471)
    p.block("toe", OAK, l, r, 1.009, 1.061, 0.343, 0.361)
    p.block("stop", OAK, l, r, 1.009, 1.061, 0.411, 0.482)
    if not m.lod:
        for i in range(1, 8):
            x = l + (r - l) * i / 8
            p.block("divider", OAK, x - 0.011, x + 0.011, 1.318, 1.361, 0.343, 0.415)
        p.block("keep", BOARD, l, r, 1.332, 1.357, 0.333, 0.343)
    blades(m, l, r)
    m.part = "Grille"
    for i in range(1, 8):
        x = l + (r - l) * i / 8
        p.block(
            "bar" + str(i),
            IRON,
            x - 0.014,
            x + 0.014,
            1.008,
            HEAD - 0.078,
            0.096,
            0.124,
            grain=(0, 1),
            bevel=0.002 if not m.lod else 0,
        )
        if not m.lod:
            for j, z in enumerate([1.397, 1.978]):
                p.block(
                    "bond" + str(j),
                    IRON,
                    x - 0.022,
                    x + 0.022,
                    z - 0.025,
                    z + 0.025,
                    0.053,
                    0.133,
                    bevel=0.004,
                )
    for z in [1.397, 1.978]:
        p.block("cross", IRON, l, r, z - 0.015, z + 0.015, 0.067, 0.096)
    m.part = "ShopShutter"
    q = Plane(m, "shield", (0, -0.045, 2.437), X, unit(-Y - 0.248 * Z))
    n = 1 if m.lod else 12
    for i in range(n):
        x = a - 0.074 + i * (b - a + 0.148) / n
        q.block(
            "plank" + str(i),
            BOARD,
            x,
            x + (b - a + 0.148) / n - 0.002,
            0,
            1.435 + 0.008 * math.sin(1.38 * i),
            -0.026,
            0.023,
            grain=(0, 1),
            bevel=0.003 if not m.lod else 0,
            tone=0.871 + 0.147 * math.cos(i * 13.8),
        )
    if m.lod:
        return
    for y in [0.146, 1.026]:
        q.block("rail", OAK, a - 0.064, b + 0.058, y, y + 0.097, -0.082, -0.026)
    for x in [a + 0.028, b - 0.028]:
        q.block("hinge", IRON, x - 0.038, x + 0.038, -0.049, 0.463, 0.023, 0.04)
        p.block("hook", IRON, x - 0.045, x + 0.045, 2.399, 2.499, -0.122, 0.087)
        side = Plane(m, "prop", (x, 0, 0), Y)
        side.solid(
            "stay",
            OAK,
            Polygon(
                [
                    (-0.023, 1.57),
                    (-0.023, 1.655),
                    tuple(q.point(x, 1.034, -0.081)[1:]),
                    tuple(q.point(x, 1.119, -0.081)[1:]),
                ]
            ),
            -0.031,
            0.031,
            (-1, 0.51),
        )
        p.block("stop", IRON, x - 0.046, x + 0.046, 1.521, 1.697, -0.046, 0.029)


def stack(m):
    # Крышка держится на четырёх коротких упорах. Выходы по бокам.
    m.part = "Flue"
    x, y = -1.935, 2.41
    z = TOP + x * PITCH
    p = Plane(m, "forge", (x, y, 0), X)
    cap = z + 1.655
    p.block(
        "shaft", CUT, -0.306, 0.306, z - 0.501, cap + (0.113 if m.lod == 2 else -0.163), -0.318, 0.318
    )
    if m.lod == 2:
        return
    p.block("lip", CUT, -0.343, 0.343, cap - 0.262, cap - 0.164, -0.351, 0.351)
    for u in (-0.297, 0.213):
        for v in (-0.297, 0.213):
            p.block("foot", CUT, u, u + 0.084, cap - 0.164, cap, v, v + 0.084)
    p.block("stone", CUT, -0.394, 0.394, cap, cap + 0.113, -0.416, 0.416, bevel=0.018 if not m.lod else 0)
    if m.lod:
        return
    p.block("black", BOARD, -0.192, 0.192, cap - 0.163, cap - 0.159, -0.192, 0.192)
    for sign in (-1, 1):
        a, b = sorted([0.318 * sign, 0.387 * sign])
        p.solid(
            "flashing",
            TILE,
            Polygon(
                [(-0.361, z - 0.347), (0.362, z + 0.376 * PITCH), (0.362, z + 0.665), (-0.361, z - 0.29)]
            ),
            a,
            b,
            (1, PITCH),
        )


def collision(folder):
    pieces = []

    def prism(a, b, c, e, lo, hi):
        points = np.array(
            [[x, y, z] for z in [lo, hi] for x, y in [(a, c), (b, c), (b, e), (a, e)]], float
        )
        faces = [[4, 5, 6], [4, 6, 7], [0, 2, 1], [0, 3, 2]]
        for i in range(4):
            j = (i + 1) % 4
            faces.extend([[i, j, 4 + j], [i, 4 + j, 4 + i]])
        pieces.extend(points[faces])

    prism(-R, R, 0, D, -1.56, EAVE)
    prism(-0.56, 0.56, -0.577, 0, -0.21, 0.063)
    for x in [0.922, 3.469]:
        prism(x - 0.104, x + 0.104, -1.842, -1.614, -0.085, 2.134)
    prism(1.166, 2.622, -1.178, -0.325, -0.057, 0.623)
    prism(WX - 0.525, WX + 0.525, -1.076, -0.484, 0.623, 1.474)
    prism(WX - 0.087, WX + 0.267, -1.61, -1.076, 0.745, 1.013)
    prism(2.782, 3.135, -1.58, -0.332, -0.073, 0.511)
    prism(0.753, 3.623, -1.984, -0.01, 2.159, 2.39)
    prism(LEFT - 0.07, RIGHT + 0.07, -1.437, -0.033, 2.069, 2.436)
    col = np.array(pieces)
    deform(col)
    np.save(folder / (LABEL + "_col.npy"), col)


def build(folder):
    for lod in range(3):
        m = Stock(lod, "house_" + LABEL)
        m.joinery = 1.037
        m.broad = True
        m.clean_cut = True
        m.omit_hidden = lod == 1
        m.rain = [(0.89, 3.72, 0.595, 0.157), (1.837, 3.71, 0.222, 0.121), (3.487, 5.51, 1.53, 0.174)]
        m.lime_age = 0.585
        endwall(m)
        endwall(m, True)
        flank(m, 1)
        flank(m, -1)
        roof(m)
        stack(m)
        display(m)
        lean_to(m, Plane(m, "outside"))
        path = folder / (LABEL + ("_" + str(lod) if lod else "") + ".npz")
        m.save(path, m.weather)
        with np.load(path) as raw:
            data = dict(raw)
        if lod == 0:
            data = smoke_vertices(data)
        finish(data, lod)
        if lod == 0:
            # У общей постели обвязки и цоколя нет видимой грани с обеих сторон.
            k = np.all(abs(data["xyz"][:, :, 2] - 0.36) < 1e-6, axis=1) & np.isin(
                data["part"], ["rearBase", "rearFrame", "East", "West"]
            )
            data = {key: value[~k] for key, value in data.items()}
        deform(data["xyz"])
        np.savez(path, **data)
    collision(folder)


def smoke_vertices(data):
    """Малые треугольники нужны лишь в двух полях над очагом, на более крупном шаге потемнеет вся стена."""
    q = data["xyz"]
    x, y, z = q.transpose(2, 0, 1)
    target = (
        (data["mat"] == LIME)
        & (data["part"] == "frontFrame")
        & (x.max(1) < -0.68)
        & (z.min(1) > 2.49)
        & (z.min(1) < 3.15)
    )
    n = 6
    # Барицентрическая сетка. Сохраняет плоскость поля, исходные рёбра, UV и уклон обмазки.
    tris = []
    for i in range(n):
        for j in range(n - i):
            tris.append([(i, j), (i + 1, j), (i, j + 1)])
            if i + j < n - 1:
                tris.append([(i + 1, j), (i + 1, j + 1), (i, j + 1)])
    bary = np.array(tris) / n
    weights = np.concatenate([bary, 1 - bary.sum(2, keepdims=True)], axis=2)
    result = {}
    for key, v in data.items():
        fill = (
            np.repeat(v[target], len(tris))
            if v.ndim == 1
            else np.einsum("ijk,lko->lijo", weights, v[target]).reshape(-1, 3, v.shape[2])
        )
        result[key] = np.concatenate([v[~target], fill.astype(v.dtype)])
    return result


def finish(data, lod):
    pts, mat, part, piece, wear = (data[k] for k in ["xyz", "mat", "part", "Piece", "Wear"])
    x, y, z = pts.transpose(2, 0, 1)
    n = unit(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]))
    shop = (part == "frontFrame") & (mat == LIME)
    if lod:
        shadow = np.exp(-(((x + 1.541) / 2.21) ** 2) - ((z - 2.563) / 0.722) ** 2)
    else:
        height = z - 2.601
        drift = x + 1.966 + 0.25 * height + 0.055 * np.sin(x * 11 + height * 7)
        shadow = 0.90 * np.exp(-((drift / 0.722) ** 2) - (height / 0.967) ** 2)
        shadow += 0.43 * np.exp(-(((x + 2.331) / 1.337) ** 2) - (height / 0.347) ** 2)
        shadow += 0.19 * np.exp(-(((drift + 0.427) / 0.344) ** 2) - (height / 1.26) ** 2)
    wear[shop, :, 1] = np.clip(shadow[shop], 0, 0.947)
    soot = np.clip((z - 8.027) * 0.914, 0, 1)
    flue = part == "Flue"
    wear[flue, :, 1] = (0.139 + 0.84 * soot)[flue]
    wear[flue, :, 0] = 0.33
    wet = np.clip((0.646 + 0.14 * np.sin(5.23 * x - 2.26 * y) - z) * 1.6, 0, 1)
    stone = np.isin(mat, [STONE, CUT])
    wear[stone, :, 2] = 0.66 * wet[stone]
    wear[stone, :, 0] = 0.087 + 0.55 * wet[stone]
    piece[stone] = [0.87, 2.184]
    masonry = stone & (abs(n[:, 2]) < 0.52)
    data["Metres"][masonry, :, 0] = (pts[masonry] * unit(np.cross(Z, n[masonry]))[:, None]).sum(2)
    data["Metres"][masonry, :, 1] = pts[masonry, :, 2]
    wheel = (part == "Grindstone") & (mat == CUT)
    radius = np.sqrt((x - WX) ** 2 + (z - WZ) ** 2)
    # На щеках единый рисунок песчаника. Обод развёрнут по дуге, шов внизу под водой.
    face = wheel & (abs(n[:, 1]) > 0.65)
    data["Metres"][face] = pts[face][:, :, [0, 2]]
    edge = wheel & ~face
    theta = np.unwrap(np.arctan2(x[edge] - WX, z[edge] - WZ), axis=1)
    data["Metres"][edge, :, 0] = WR * theta
    data["Metres"][edge, :, 1] = y[edge]
    wetstone = np.clip((0.647 - z) * 6.7, 0, 1)
    wear[wheel, :, 2] = (0.13 + 0.72 * wetstone)[wheel]
    wear[wheel, :, 0] = (0.076 + 0.24 * wetstone)[wheel]
    piece[wheel, :, 0] = (1.01 + 0.161 * np.cos(96 * radius))[wheel]
    basin = part == "Trough"
    wear[basin, :, 2] = np.clip(0.67 + 0.24 * np.cos(x[basin] * 6), 0, 1)
    wear[basin, :, 0] = 0.335
    # Тёмная окалина на заготовках до линии заточки. На свежей грани нет копоти.
    bevel = np.char.endswith(part, "Edge")
    ground = np.char.endswith(part, "Flat") & ~np.char.startswith(part, "Blank")
    raw = np.char.startswith(part, "Blank") & ~bevel
    polished = (ground | bevel) & (mat == IRON)
    wear[(part == "Recess") & (mat == LIME), :, 1] = 0.395
    wear[raw] = [0.082, 0.16, 0.026, 0.64]
    wear[polished] = [0.76, 0, 0, 0.017]
    wear[part == "Longsword", :, 0] = 0.85
    wear[bevel] = [0.98, 0, 0, 0.004]
    piece[raw, :, 0] = 0.95
    wear[ground, :, 0] = np.where(n[ground, 0, None] + n[ground, 2, None] > 0.04, 0.96, 0.53)
    # Продольная риска с карты железа. Ось U проходит вдоль клинка.
    du = data["Metres"][:, :, 0]
    dv = data["Metres"][:, :, 1]
    du[polished] = 0.6 * 479.5 / 1024 + (du[polished] - du[polished].mean(1, keepdims=True)) * 0.00086
    dv[polished] = -0.6 * 440.5 / 1024 + (dv[polished] - dv[polished].mean(1, keepdims=True)) * 0.016
    piece[polished, :, 0] = np.where(n[polished, 0, None] + n[polished, 2, None] > 0.04, 1.22, 0.81)
    piece[bevel, :, 0] = 1.23
    wear[(part == "MesserA") | (part == "MesserB"), :, 0] = 0.35
    wear[(part == "Recess") & (mat != LIME), :, 1] = 0.57
    wear[part == "Grille", :, 1] = 0.284
    wear[part == "Crank", :, 3] = 0.036
    grip = (part == "Crank") & (mat == BOARD)
    wear[grip, :, 3] = 0.18
    piece[mat == BOARD, :, 0] *= 0.871
    piece[mat == OAK, :, 0] *= 1.03
    piece[mat == TILE, :, 0] *= 0.865
    mat[mat == STONE] = CUT
    mat[mat == "Dark"] = BOARD
    if lod:
        mat[np.isin(mat, [IRON, BOARD])] = OAK
    if lod == 2:
        mat[np.isin(mat, [CUT, GLASS])] = OAK
    tint = piece[:, :, 0]
    tint[tint > 0] = np.clip(tint[tint > 0], 0.69, 1.23)
    print("Final", len(pts), np.unique(mat))


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
