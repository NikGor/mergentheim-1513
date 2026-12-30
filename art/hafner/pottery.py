"""Жилой дом на Hafner Markt. От порога X к югу, Y во двор, Z вверх."""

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
    GLASS,
    X,
    Y,
    Z,
    d,
    peg,
    door,
    window,
)
from finish import Timber
from house import deck
from eaves import LongRoof
from frame import unit

ROW = json.loads((HERE / "city.json").read_text())
LABEL = ROW["asset"]
SOURCE = next(
    s
    for s in json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"]
    if s["id"] == ROW["id"]
)
O = np.array(ROW["origin"][:2])
U = unit(np.subtract(*SOURCE["outline"][:2]))
V = np.array([U[1], -U[0]])
PLAN = (np.asarray(SOURCE["outline"])[[1, 0, 3, 2]] - O) @ np.column_stack((U, V))
R = PLAN[1, 0]
D = PLAN[2:, 1].mean()
FIRST, SECOND, EAVE = 3.002, 5.774, 8.231
JET, OVER = 0.184, 0.297
SHOP = (-2.404, -0.756)
CUT = "Ashlar"
CLAY = "Clay"
assert SOURCE["years"] == ROW["house_age"]["years"] and np.allclose(SOURCE["door"]["path"][0], O)
assert abs(2 * R - SOURCE["width"]) < 0.01 and np.allclose(O - 1.6 * V, ROW["street"])


def deform(p):
    """Фасад и выступающие вещи остаются на одной линии, стены сходятся к задним углам."""
    x, y = p[..., 0].copy(), p[..., 1].copy()
    a, b = PLAN[3], PLAN[2]
    dx = ((a[0] + R) * (R - x) + (b[0] - R) * (R + x)) / (2 * R)
    t = np.maximum(y, 0) / D
    p[..., 0] = x + dx * t
    p[..., 1] = y + ((b[1] - a[1]) * 0.5 / R) * x * t


class Stock(Timber):
    def face(self, name, mat, points, grain, edge=None, tone=None):
        if self.lod == 1 and mat == GLASS:
            return Mesh.face(self, name, mat, points, grain, edge, tone)
        return super().face(name, mat, points, grain, edge, tone)


def shop(m, p):
    m.part = "Counter"
    a, b = SHOP
    if m.lod == 2:
        p.block("dark", OAK, a, b, 0.963, 2.218, 0.63, None, tone=0.69)
        for x in (a, b - 0.048):
            p.block("inner", OAK, x, x + 0.048, 0.963, 2.218, 0, 0.63, grain=(0, 1))
        p.block("counter", OAK, a, b, 0.911, 1.0, -0.224, 0.63)
        p.block("arch", OAK, a, b, 2.218, 2.405, 0, 0.63)
        m.face("shutter", OAK, [(a, -1.301, 2.014), (b, -1.301, 2.014), (b, 0, 2.38), (a, 0, 2.38)], X)
        return
    p.block("back", BOARD, a - 0.065, b + 0.065, 0.935, 2.295, 0.63, 0.663, grain=(0, 1))
    for x in [a, b - 0.048]:
        p.block("inner", BOARD, x, x + 0.048, 0.942, 2.252, 0.18, 0.63, grain=(0, 1))
    p.block(
        "counter", OAK, a - 0.064, b + 0.064, 0.911, 1.0, -0.224, 0.63, bevel=0.008 if m.lod == 0 else 0
    )
    if not m.lod:
        p.block("upper", BOARD, a, b, 1.507, 1.556, 0.208, 0.626)
        for x in (a + 0.105, b - 0.105):
            Plane(m, "knee", (x, 0, 0), Y).solid(
                "rest",
                OAK,
                Polygon([(-0.168, 0.91), (-0.009, 0.692), (0.042, 0.692), (0.042, 0.91)]),
                -0.044,
                0.044,
                (-1, 1),
            )
    u = unit(-Y - 0.239 * Z)
    q = Plane(m, "fold", (0, -0.045, 2.39), X, u)
    n = 1 if m.lod else 9
    for i in range(n):
        x = a - 0.077 + i * (b - a + 0.154) / n
        q.block(
            "plank" + str(i),
            BOARD,
            x,
            x + (b - a + 0.154) / n - 0.002,
            0,
            1.401 + 0.012 * math.sin(1.38 * i),
            -0.026,
            0.023,
            grain=(0, 1),
            bevel=0.003 if not m.lod else 0,
            tone=0.871 + 0.147 * math.cos(i * 13.8),
        )
    if m.lod:
        return
    for y in [0.146, 1.083]:
        q.block("rail", OAK, a - 0.064, b + 0.058, y, y + 0.092, -0.082, -0.026)
    for x in [a + 0.028, b - 0.028]:
        q.block("hinge", IRON, x - 0.032, x + 0.032, -0.049, 0.463, 0.023, 0.04)
        p.block("hook", IRON, x - 0.045, x + 0.045, 2.344, 2.454, -0.122, 0.087)
        side = Plane(m, "prop", (x, 0, 0), Y)
        side.solid(
            "stay",
            OAK,
            Polygon(
                [
                    (-0.023, 1.544),
                    (-0.023, 1.624),
                    tuple(q.point(x, 1.091, -0.081)[1:]),
                    tuple(q.point(x, 1.166, -0.081)[1:]),
                ]
            ),
            -0.031,
            0.031,
            (-1, 0.51),
        )
        p.block("stop", IRON, x - 0.046, x + 0.046, 1.486, 1.679, -0.046, 0.029)


def masonry(m):
    """Один угловой камень принадлежит обеим стенам. Его хвост задаёт начало смежного ряда."""
    cap = FIRST - 0.11 - 0.184
    if m.lod == 2:
        for sign in (-1, 1):
            p = Plane(m, "ground", (0, 0 if sign == 1 else D, 0), sign * X)
            top = FIRST - 0.11 if sign == 1 else FIRST + 0.11
            door(p, -0.47, 0.47, 2.161, step=0.06)
            p.block("lintel", OAK, -0.47, 0.47, 2.161, top, 0, None)
            p.block("end", OAK, 0.47, R, -1.56, top, 0, None)
            if sign == -1:
                p.block("end", OAK, -R, -0.47, -1.56, top, 0, None)
            if sign == 1:
                a, b = SHOP
                p.block("pier", OAK, -R, a, -1.56, top, 0, None)
                p.block("pier", OAK, b, -0.47, -1.56, top, 0, None)
                p.block("base", OAK, a, b, -1.56, 0.911, 0, None)
                p.block("head", OAK, a, b, 2.405, top, 0, None)
                p.block("firstDeck", OAK, -R, R, FIRST - 0.11, FIRST + 0.11, -JET, 0.158)
            p = Plane(m, "return", (sign * R, 0, 0), sign * Y)
            p.block("dark", OAK, *sorted([0, sign * D]), -1.56, FIRST + 0.11, 0, None)
        shop(m, Plane(m, "front"))
        return
    levels = [-1.56, 0.152, 0.348, 0.596, 0.844, 1.059, 1.353, 1.637, 1.839, 2.103, 2.349, 2.559, cap]
    if m.lod:
        levels = [-1.56, cap]
    rng = Random(1483)
    for rear in [False, True]:
        s = -1 if rear else 1
        p = Plane(m, "yard" if rear else "front", (0, D if rear else 0, 0), s * X)
        m.part = "Yard" if rear else "Street"
        a, b = SHOP
        for i, (l, r) in enumerate([(-0.629, -0.47), (0.47, 0.629)]):
            p.block("jamb" + str(i), OAK, l, r, -0.029, 2.161, d("jamb"), 0.363, grain=(0, 1))
            p.block("stone", STONE, l, r, -1.56, -0.029, 0, 0.363)
        p.block("head", OAK, -0.629, 0.629, 2.161, 2.354, d("jamb"), 0.362)
        p.block("over", STONE, -0.629, 0.629, 2.354, cap, 0, 0.362)
        door(p, -0.47, 0.47, 2.161, step=0.06)
        if not rear:
            for x in [a - 0.127, b]:
                p.block("post", OAK, x, x + 0.127, 0.911, 2.218, 0, 0.385, grain=(0, 1))
            p.block("head", OAK, a - 0.127, b + 0.127, 2.218, 2.405, -0.013, 0.63)
            if m.lod:
                p.block("shopBase", STONE, a - 0.127, b + 0.127, -1.56, 0.911, 0, 0.381)
            else:
                p.block("foot", STONE, a - 0.127, b + 0.127, -1.56, 0.152, d("foot"), 0.381)
                p.block("sill", STONE, a - 0.127, b + 0.127, 0.152, 0.348, d("plinth"), 0.381)
                p.block("shopBase", STONE, a - 0.127, b + 0.127, 0.348, 0.911, 0, 0.381)
            p.block("shopCap", STONE, a - 0.127, b + 0.127, 2.405, cap, 0, 0.381)
            shop(m, p)
        m.part = p.name + "Stone"
        for j in [-1, 1]:
            # Соседняя стена начинается ровно за постелью углового камня, и в тылу, и с улицы.
            side = Plane(m, "return", (s * j * R, 0, 0), s * j * Y)
            stop = 0.629 if rear or j > 0 else -(a - 0.127)
            for i, (low, high) in enumerate(zip(levels, levels[1:])):
                course = (i + rear + (j > 0)) % 2
                t = 0.364 + 0.114 * course + rng.uniform(-0.033, 0.014)
                w = min(R - stop - 0.009, 0.43 - 0.113 * course + rng.uniform(-0.018, 0.021))
                out = 0.021 + rng.uniform(0.002, 0.021) if i >= 2 else (0.099 if i == 0 else 0.072)
                l, r = sorted([j * (R - w), j * (R + out)])
                p.block(
                    "quoin" + str(i),
                    CUT,
                    l,
                    r,
                    low,
                    high,
                    -out,
                    t,
                    bevel=0.011 if not m.lod else 0,
                    tone=rng.uniform(0.71, 1.12),
                )
                lo, hi = sorted([j * (R - w), j * stop])
                left, right = sorted([s * j * (D - t if rear else t), s * j * D / 2])
                relief = d("foot" if high <= 0.152 else "plinth") if high <= 0.348 else 0
                p.block("course", STONE, lo, hi, low, high, relief, None if m.lod else 0.306)
                side.block("side", STONE, left, right, low, high, relief, None if m.lod else 0.29)
        p.block("cap", OAK, -R, R, cap, FIRST - 0.11, d("plate"), 0.21)
        deck(p, R, FIRST, 0 if rear else JET, np.linspace(-R + 0.136, R - 0.136, 8))
        flank = Plane(m, "side", (s * R, 0, 0), s * Y)
        flank.block("plate", OAK, *sorted([s * 0.208, s * (D - 0.208)]), cap, FIRST + 0.11, 0, 0.19)


def aperture(f, p, key, u, v, lo, hi, bottom, top, angles=None, glass=True):
    for j, x in enumerate((u - 0.114, v)):
        f.beam("stud_" + key + str(j), x, x + 0.114, bottom, top, True)
    f.beam("rail_sill" + key, u, v, lo - 0.135, lo)
    f.beam("rail_head" + key, u, v, hi, hi + 0.136)
    f.beam("void" + key, u, v, lo, hi, mat=None)
    m = p.mesh
    prev = m.part
    m.part = prev + key + "Case"
    window(p, key, u, v, lo, hi, angles, 2, glass)
    m.part = prev


def timber(m, upper, rear, flank):
    lo, hi, off = (SECOND + 0.11, EAVE, OVER) if upper else (FIRST + 0.11, SECOND - 0.11, JET)
    s = -1 if rear else 1
    name = (("South" if s == 1 else "North") if flank else ("Yard" if rear else "Street")) + str(
        int(upper)
    )
    m.part = name
    if flank:
        p = Plane(m, name, (s * R, 0, 0), s * Y)
        a, b = sorted((s * (0.2 - off), s * (D - 0.2)))
    else:
        p = Plane(m, name, (0, D if rear else -off, 0), s * X)
        a, b = -R, R
    exterior = not (rear or flank)
    face = Section(m, name, p.o, p.u) if not m.lod or exterior else p
    f = Frame(face, box(a, lo, b, hi))
    bot, top = lo + 0.163, hi - 0.178
    f.beam("plate_floor", a, b, lo, bot)
    f.beam("plate_top", a, b, top, hi)
    l, r = a, b
    if not flank:
        l += 0.2
        r -= 0.2
        f.beam("post_left", a, l, bot, top, True)
        f.beam("post_right", r, b, bot, top, True)
    mid = (a + b) / 2 + (0.273 if upper else -0.149)
    f.beam("post_centre", mid - 0.093, mid + 0.093, bot, top, True)
    for k, (left, right) in enumerate([(l, mid - 0.093), (mid + 0.093, r)]):
        if exterior:
            # Две пары светов на разных осях. Ставни в соседних пролётах открыты в разные стороны.
            x, w, dz, h, angles = [
                [(-1.884, 1.127, 0.615, 1.046, (None, 154)), (0.554, 0.813, 0.731, 0.962, (None, 164))],
                [(-1.767, 0.771, 0.59, 0.873, (146, None)), (0.759, 1.003, 0.514, 0.928, None)],
            ][upper][k]
            aperture(f, p, "Lights" + str(k), x, x + w, bot + dz, bot + dz + h, bot, top, angles)
            if k:
                left = x + w + 0.114
            else:
                right = x - 0.114
        elif k == 1 and not upper and (not flank or not rear) and m.lod != 2:
            x = left + 0.227
            aperture(f, p, "Vent", x, x + 0.586, bot + 0.814, bot + 1.655, bot, top, None, False)
            left = x + 0.70
        z = (bot + top) * 0.5
        rail = "rail_" + str(k)
        add_rail = (not exterior and m.lod != 2) or (exterior and k == 1)
        if add_rail:
            f.beam(rail, left, right, z - 0.066, z + 0.066)
        sign = 1 if (k == 0) == upper else -1
        aa, bb = left + 0.143, right - 0.143
        if sign == -1:
            aa, bb = bb, aa
        if m.lod == 2 and k == 0 and not exterior:
            continue
        f.brace("lap_" + str(k), box(left, bot, right, top), (aa, bot), (bb, top), 0.151)
        if add_rail:
            f.cross("lap_" + str(k), rail)
    f.close()
    if exterior and not m.lod:
        for x in (a + 0.105, mid, b - 0.105):
            for z in (bot + 0.063, top - 0.062):
                peg(p, x, z)
    if not upper:
        if flank:
            p.block("rim", OAK, a, b, SECOND - 0.11, SECOND + 0.11, 0, 0.2)
        else:
            deck(p, R, SECOND, 0 if rear else OVER - JET, np.linspace(-R + 0.136, R - 0.136, 8))


def clay(m, cx, cy, cz, w, height, shift):
    # Лепёшка после обминки на доске. Наплыв у основания и две вмятины от ладони.
    m.part = "Kneading"
    n = 18 if m.lod == 0 else 8
    rings = []
    # Срез кома расплющен на доске. Под обмятым краем остался подворот.
    profile = [(0,.143),(.035,.166),(.072,.144),(.087,.161),(.113,.162),(.148,.147),(.193,.106),(.203,.061),(.171,.025)]
    for i, (h, r) in enumerate(profile if not m.lod else profile[::2]):
        ring = []
        for j in range(n):
            t = math.tau*j/n
            u,v = math.cos(t),math.sin(t)
            radius = r * (1 + .091*math.sin(3*t+shift+h*8)+.073*math.cos(5*t-i*.36))
            press = math.exp(-((u-.41)**2+(v+.91)**2)*7)
            fold = math.sin(2*t+shift+h*6)
            x = .135*h+1.12*radius*u
            y = radius*v*(1-.23*press)
            z = h + (.018*fold+.008*math.sin(5*t+i*.55)-.042*press*h/.2 if i else 0)
            ring.append(np.array([cx+w*x,cy+w*y,cz+height*z]))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            m.face("press", CLAY, [a[j - 1], a[j], b[j], b[j - 1]], X)
    m.face("crown", CLAY, rings[-1], X)


def drying(m):
    m.part = "YardTools"
    p = Plane(m, "drying")
    if m.lod == 2:
        for x in [0.853, 2.741]:
            p.block("post", OAK, x - 0.05, x + 0.05, -0.09, 2.093, -1.477, -1.372, grain=(0, 1))
        p.block("shelf", OAK, 0.754, 2.854, 1.028, 1.097, -0.638, -0.082)
        m.face(
            "shade",
            OAK,
            [(0.678, -1.534, 2.073), (2.93, -1.534, 2.073), (2.93, 0, 2.49), (0.678, 0, 2.49)],
            X,
        )
        return
    # Крытый поставец для сырой посуды. Поленница входит под полку.
    p.block("shelf", BOARD, 0.754, 2.854, 1.028, 1.097, -0.638, -0.082, bevel=0.006 if not m.lod else 0)
    for x in [0.853, 2.741]:
        p.block("leg", OAK, x - 0.05, x + 0.05, -0.056, 1.028, -0.602, -0.509, grain=(0, 1))
        if not m.lod:
            p.block("rail", OAK, x - 0.059, x + 0.059, 0.91, 1.028, -0.626, 0.064, grain=(0, 1))
        p.block("post", OAK, x - 0.05, x + 0.05, 0.163, 1.966, -1.477, -1.372, grain=(0, 1))
        p.block(
            "pad",
            CUT,
            x - 0.094,
            x + 0.094,
            -0.119,
            0.163,
            -1.514,
            -1.337,
            bevel=0.012 if not m.lod else 0,
        )
        if not m.lod:
            sign = 1 if x < 1 else -1
            shape = Polygon(
                [
                    (x + sign * a, z)
                    for a, z in [(0.05, 1.594), (0.05, 1.725), (0.254, 1.966), (0.399, 1.966)]
                ]
            )
            p.solid("knee", OAK, shape, -1.465, -1.392, (sign, 1))
    p.block("tie", OAK, 0.731, 2.87, 1.966, 2.06, -1.49, -1.36)
    if not m.lod:
        p.block("head", OAK, 0.718, 2.872, 2.351, 2.46, -0.116, 0.061)
    q = Plane(m, "cover", (0, 0, 2.539), X, unit(-Y - 0.269 * Z))
    for x in [] if m.lod else [0.851, 1.837, 2.741]:
        q.block("rafter", OAK, x - 0.044, x + 0.044, 0, 1.601, -0.101, 0, grain=(0, 1))
    n = 1 if m.lod else 12
    for i in range(n):
        x = 0.651 + i * 2.293 / n
        q.block(
            "board" + str(i),
            BOARD,
            x,
            x + 2.293 / n - 0.001,
            0,
            1.684 + 0.031 * math.cos(7.7 * i),
            0,
            0.04,
            grain=(0, 1),
        )
    if m.lod:
        return
    p.block("work", BOARD, 0.923, 1.61, 0.503, 0.553, -1.202, -0.754, bevel=0.006 if not m.lod else 0)
    for x in [1.01, 1.523]:
        p.block("support", OAK, x - 0.036, x + 0.036, -0.104, 0.503, -1.127, -0.819, grain=(0, 1))
    clay(m, 1.252, -0.987, 0.553, 1.0, 0.931, 0.0)
    # Комки ещё не промешанной глины частично уходят в жидкую массу.
    clay(m, 1.895, -1.014, 0.327, 0.676, 0.375, 2.1)
    clay(m, 2.266, -0.991, 0.315, 0.792, 0.46, 3.8)
    clay(m, 2.386, -1.072, 0.316, 0.506, 0.308, -0.61)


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
    prism(-0.56, 0.56, -0.577, 0, -0.21, 0.06)
    prism(-0.56, 0.56, D, D + 0.577, -0.21, 0.06)
    prism(0.77, 2.86, -1.491, -0.046, -0.09, 1.423)
    prism(-2.51, -0.668, -1.396, -0.01, 2.02, 2.386)
    prism(-2.47, -0.693, -0.224, 0, 0.911, 1.33)
    for x in [0.853, 2.741]:
        prism(x - 0.058, x + 0.058, -1.48, -1.36, 1.42, 2.058)
    col = np.array(pieces)
    deform(col)
    np.save(folder / (LABEL + "_col.npy"), col)


def build(folder):
    for lod in range(3):
        m = Stock(lod, "house_" + LABEL)
        m.joinery = 1.023
        m.broad = True
        m.clean_cut = True
        m.omit_hidden = lod == 1
        m.rain = [(-1.779, 4.041, 0.583, 0.139), (1.796, 6.42, 0.746, 0.104), (2.723, 5.51, 1.53, 0.174)]
        m.lime_age = 0.338
        masonry(m)
        for upper in [False, True]:
            for rear in [False, True]:
                for flank in [False, True]:
                    timber(m, upper, rear, flank)
        drying(m)
        roof_start = len(m.faces)
        spec = dict(
            SOURCE,
            asset=LABEL,
            previous=SOURCE["label"],
            new_plot=True,
            eave=EAVE,
            pitch=1.279,
            hip=0,
            jetty=OVER,
            chimney=0,
            dormers={},
            attic_storey=1,
        )
        LongRoof(spec, PLAN).build(m, spec)
        path = folder / (LABEL + ("_" + str(lod) if lod else "") + ".npz")
        m.save(path, m.weather)
        with np.load(path) as raw:
            data = dict(raw)
        pts, mat, part, piece, wear = (data[k] for k in ["xyz", "mat", "part", "Piece", "Wear"])
        deform(pts[:roof_start])
        x, y, z = pts.transpose(2, 0, 1)
        stone = np.isin(mat, [STONE, CUT])
        wet = np.clip((0.601 + 0.144 * np.sin(5.23 * x - 2.26 * y) - z) * 1.6, 0, 1)
        wear[stone, :, 2] = 0.55 * wet[stone]
        wear[stone, :, 0] = 0.061 + 0.47 * wet[stone]
        wear[part == "Kneading"] = [0.24, 0.104, 0.72, 0.19]
        wear[(part == "Kneading") & (x.mean(1) > 1.65)] = [0.356, 0.126, 0.935, 0.231]
        wear[(part == "Counter") & (y.mean(1) > 0.58), :, 1] = 0.78
        piece[mat == TILE, :, 0] *= 0.95
        mat[np.isin(mat, [BOARD, "Dark"])] = OAK
        if lod == 1:
            # Стена скрывает спинки и торцы крупных камней, дощечки прилавка и подкладки.
            normals = unit(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]))
            inside = (
                np.isin(part, ["frontStone", "yardStone", "Street", "Yard"])
                & (mat != OAK)
                & (z.mean(1) > 0.38)
            )
            hidden = inside & (abs(normals[:, 2]) > 0.94)
            keep = ~hidden
            data = {k: v[keep] for k, v in data.items()}
            mat, piece = data["mat"], data["Piece"]
        if lod:
            mat[np.isin(mat, [IRON, CLAY])] = OAK
            mat[mat == CUT] = STONE
        if lod == 2:
            mat[np.isin(mat, [STONE, GLASS])] = OAK
        t = piece[:, :, 0]
        t[t > 0] = np.clip(t[t > 0], 0.69, 1.23)
        print("Final", len(mat), np.unique(mat))
        np.savez(path, **data)
    collision(folder)


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
