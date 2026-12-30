"""Разборный исходник склада и три уровня для игры. Запускать обычным Python с Shapely 2.1."""

from math import sin, cos, pi
from random import Random
import sys
import numpy as np
from shapely import Polygon, box, union_all
from plan import (
    xy,
    ID,
    site,
    roof,
    origins,
    axes,
    normals,
    length,
    camera,
    profile,
    offset,
    transform,
    top,
    thick,
    floors,
    openings,
    supports,
    stairs,
    posts,
    eaves,
    peak,
)
from frame import Mesh, Plane, unit, OAK, BOARD, IRON, STONE, TILE, X, Y
from houses import Wall, Joists
from joinery import door
from stone import cover, quoins, front

CUT = "Limestone"
rng = Random(4224919813)
mesh = Mesh(0, ID)
mesh.clean_cut = True
mesh.part = "Base"


class Corner(Wall):
    """Продлеваем ус и наружу на величину выступа углового камня."""

    def point(self, x, z, depth):
        if depth < 0:
            for limit, slope in zip(self.limits, self.slopes):
                if abs(x - limit) < 1e-7:
                    x += depth * slope
        return super().point(x, z, depth)


def wall(i):
    w = length[i] / 2
    return Corner(mesh, "wall%d" % i, origins[i], axes[i]).bind(
        -w, w, [normals[i - 1], normals[(i + 1) % 4]], thick, (thick, thick)
    )


def stone(p, key, shape, d=0, back=0.33, bevel=0.011):
    p.solid(key, CUT, shape, d, back, bevel=bevel, tone=rng.uniform(0.78, 1.04))


def jambs(p, k, a, b, l, h, r):
    # Косяки с разбежкой швов, длинная перемычка, отдельный порог.
    for x in (a - r, b):
        n = max(1, round((h - l) / 0.46))
        cuts = [l] + [l + (h - l) * (j + rng.uniform(-0.24, 0.24)) / n for j in range(1, n)] + [h]
        for j, (z, t) in enumerate(zip(cuts, cuts[1:])):
            stone(p, k + str(x) + str(j), box(x, z, x + r, t), rng.uniform(-0.022, 0), thick)
    stone(p, k + "head", box(a - r, h, b + r, h + r), -0.017, thick)
    if k in "DP":
        # Верх стёрт на проходе. Над серединой порога зазор под створкой.
        mid = (a + b) / 2
        worn = Polygon(
            [
                (a - r, l - r),
                (b + r, l - r),
                (b + r, l),
                (b - 0.04, l),
                (mid + 0.17, l - 0.009),
                (mid - 0.08, l - 0.012),
                (a + 0.08, l - 0.003),
                (a - r, l),
            ]
        )
        stone(p, k + "sill", worn, -0.26, thick, 0.009)
        stone(p, k + "step", box(a - 0.04, l - 0.185, b + 0.07, l - 0.056), -0.48, -0.26, 0.018)
    else:
        stone(p, k + "sill", box(a - r, l - r, b + r, l), -0.16 if k == "H" else -0.06, thick)


def pointed(x, w, l, h, r):
    # Две дуги с разными центрами и общими постелями клиньев.
    spring = 1.14

    def chain(extra):
        q = w / 2
        radius = ((h - spring) ** 2 + q * q) / (2 * q)
        cx = radius - q
        angle = np.arccos(cx / radius)
        left = [
            (x + cx - (radius + extra) * cos(t), spring + (radius + extra) * sin(t))
            for t in np.linspace(0, angle, 9)
        ]
        left[-1] = (x, spring + np.sqrt((radius + extra) ** 2 - cx**2))
        return (
            [(x - q - extra, l)] + left + [(2 * x - u, z) for u, z in left[-2::-1]] + [(x + q + extra, l)]
        )

    return chain(0), chain(r)


def arch(p, op, small):
    k, _, x, w, l, h, *_ = op
    ring, outer = pointed(x, w, l, h, 0.216)
    for i in range(len(ring) - 1):
        block = Polygon([ring[i], ring[i + 1], outer[i + 1], outer[i]])
        stone(p, "arch%d" % i, block, rng.uniform(-0.033, -0.01), thick, 0.012)
    a, b = outer[0][0], outer[-1][0]
    stone(p, "counter", box(a, l - 0.18, b, l), -0.225, thick, 0.022)
    mesh.part = "Infill1414"
    infill = Polygon(ring).difference(opening(p, small))
    patch(p, infill, 0.047)
    mesh.part = "Base"
    return Polygon(outer).union(box(a, l - 0.18, b, l))


def patch(p, area, depth):
    # Полоса известкового раствора в старом шве, местами расплылась.
    from shapely import segmentize

    g = segmentize(area.buffer(-0.032, join_style=2), 0.114)

    def ragged(ring):
        return [
            (x + rng.uniform(-0.014, 0.014), z + rng.uniform(-0.014, 0.014))
            for x, z in list(ring.coords)[:-1]
        ]

    core = Polygon(ragged(g.exterior), [ragged(r) for r in g.interiors])
    assert core.is_valid and area.contains(core)
    p.solid("mortar", CUT, area.difference(core), depth - 0.004, None, tone=1.13)
    p.solid("fill", STONE, area, depth, thick)


def bars(p, k, a, b, l, h, kind):
    # Отдельные щёки из камня. Тыльная плоскость за толщиной стены.
    p.block(k + "shade", "Dark", a - 0.01, b + 0.01, l - 0.01, h + 0.01, thick - 0.001, thick + 0.025)
    if kind == "vent":
        return
    if kind == "pair":
        mid = (a + b) / 2
        stone(p, k + "mullion", box(mid - 0.079, l, mid + 0.079, h), -0.009, 0.42)
        for t in (a, b - 0.053, mid - 0.132, mid + 0.079):
            p.block(k + str(t), OAK, t, t + 0.053, l, h, 0.051, 0.157, grain=(0, 1), bevel=0.004)
        for t in (a, mid + 0.079):
            p.block(k + "rail", OAK, t + 0.053, t + 0.388, h - 0.31, h - 0.259, 0.063, 0.151, bevel=0.003)
            p.block(
                k + "shield",
                BOARD,
                t + 0.053,
                t + 0.388,
                l + 0.008,
                h - 0.31,
                0.163,
                0.194,
                grain=(0, 1),
                tone=1.22,
            )
        return
    n = 3 if kind == "bar" else 1
    for j in range(n):
        t = a + (b - a) * (j + 1) / (n + 1)
        p.block(k + str(j), IRON, t - 0.013, t + 0.013, l, h, 0.087, 0.113, grain=(0, 1), bevel=0.004)
    if n == 3:
        for t in (l + 0.26, h - 0.22):
            p.block(k + str(t), IRON, a, b, t - 0.012, t + 0.012, 0.066, 0.087, bevel=0.003)


def opening(p, op):
    k, kind, x, w, l, h, *_ = op
    r = 0.18 if kind in ("door", "hatch", "fill") else 0.114 if kind in ("bar", "pair") else 0.081
    a, b = x - w / 2, x + w / 2
    jambs(p, k, a, b, l, h, r)
    if kind == "fill":
        prior = mesh.part
        mesh.part = "Infill1414" if k == "C" else "Infill1509"
        patch(p, box(a, l, b, h), 0.039 if k == "C" else 0.029)
        mesh.part = prior
    elif kind in ("door", "hatch"):
        # Конструктор считает от собственной коробки, здесь она за каменной щекой.
        leaf = Plane(mesh, k, p.point(0, 0, 0.064), p.u)
        door(leaf, k, a, b, l, h, kind == "hatch")
        for t in (a, b - 0.032):
            p.block(k + "stop", OAK, t, t + 0.032, l, h, 0.080, 0.108, grain=(0, 1), bevel=0.004)
        p.block(k + "lip", OAK, a + 0.032, b - 0.032, h - 0.032, h, 0.080, 0.108, bevel=0.003)
    else:
        bars(p, k, a, b, l, h, kind)
    return box(a - r, l - r, b + r, h + r)


def masonry(i):
    p = wall(i)
    half = length[i] / 2
    for j, (lo, hi) in enumerate([(-1.56, 3.28), (3.28, eaves)]):
        mesh.part = "Base" if j == 0 else "Storey"
        face = box(-half, lo, half, hi)
        holes = []
        for op in openings[i]:
            if lo <= op[4] < hi and op[0] != "B":
                holes.append(arch(p, op, openings[0][1]) if op[1] == "arch" else opening(p, op))
        if i == 0 and j:
            holes.append(box(0.86, 5.98, 1.12, 6.26))
        spare = face.difference(union_all(holes))
        assert abs(spare.area + sum(g.area for g in holes) - face.area) < 1e-6
        quoins(p, i, half, lo, hi, j)
        front(p, spare, i, half, lo, hi, True)
        # Сплошная внутренняя грань. Откосы образованы тёсаной рамой.
        p.solid("body", STONE, spare, 0.18, thick)
    if i % 2:
        mesh.part = "Gables"
        g = Polygon(profile(i))
        for op in openings[i]:
            if op[4] > eaves:
                g = g.difference(opening(p, op))
        p.solid("gable", STONE, g, 0, thick)


def hoist():
    mesh.part = "Lift"
    p = wall(0)
    p.block("boom", OAK, 0.86, 1.12, 5.98, 6.26, -1.68, 1.42, end=True, bevel=0.009)
    p.block("pin", OAK, 0.77, 1.21, 6.26, 6.49, 1.09, 1.29, grain=(0, 1))
    # Поперечный стопор прижат первой парой балок к верхнему поясу.
    p.block("key", OAK, 0.03, 1.96, 6.49, 6.65, 1.09, 1.29)
    q = Plane(mesh, "wheel", (0, 0, 0), Y)
    for n, x in enumerate((0.887, 1.057)):
        q.solid(
            str(n),
            OAK,
            Polygon([(-1.61, 6.03), (-1.31, 6.03), (-1.34, 5.67), (-1.46, 5.58), (-1.58, 5.67)]),
            -x - 0.036,
            -x,
            grain=(0, 1),
            bevel=0.004,
        )

    def disk(key, mat, r, a, b):
        g = Polygon([(-1.46 + cos(t) * r, 5.751 + sin(t) * r) for t in np.arange(20) * pi / 10])
        q.solid(key, mat, g, -b, -a, end=True, bevel=0.003)

    disk("round", OAK, 0.156, 0.932, 1.048)
    disk("spindle", IRON, 0.027, 0.852, 1.128)

    def cord(path):
        pts = np.array(path)
        rings = []
        for i, c in enumerate(pts):
            v = unit(np.cross(X, pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]))
            rings.append([c + 0.018 * (X * cos(t) + v * sin(t)) for t in np.arange(7) * 2 * pi / 7])
        for a, b in zip(rings, rings[1:]):
            for j in range(7):
                mesh.face("hemp", "Rope", [a[j - 1], a[j], b[j], b[j - 1]], unit(b[j] - a[j]))

    cord(
        [(0.99, -1.64, 4.14)]
        + [(0.99, -1.46 - 0.172 * cos(t), 5.751 + 0.172 * sin(t)) for t in np.linspace(0, pi, 15)]
        + [(0.99, -1.28, 4.21), (0.99, -1.35, 4.09), (0.99, -1.52, 4.06), (0.99, -1.64, 4.14)]
    )
    for i in range(5):
        p.block(
            str(i),
            "Rope",
            0.954,
            1.026,
            4.14 + i * 0.032,
            4.174 + i * 0.032,
            -1.676,
            -1.606,
            bevel=0.008,
        )


def framing():
    # Настил лежит на поперечных балках, две линии продольных прогонов.
    p = Plane(mesh, "structure")
    deck = Plane(mesh, "deck", right=X, up=Y)
    footprint = Polygon(xy).buffer(-0.91, join_style=2)
    a, b, c, d = stairs
    for j, h in enumerate(floors):
        mesh.part = ("Joists", "Ties")[j]
        base = 0 if j == 0 else floors[0]
        for y in supports:
            deck.solid("girder", OAK, site.carrier(y), -h + 0.29, -h + 0.61)
            for x in posts:
                if not j:
                    p.block("socle", CUT, x - 0.22, x + 0.22, -1.56, 0.25, y - 0.22, y + 0.22)
                p.block(
                    "post",
                    OAK,
                    x - 0.125,
                    x + 0.125,
                    base if j else 0.25,
                    h - 0.61,
                    y - 0.125,
                    y + 0.125,
                    grain=(0, 1),
                )
                for sign in (-1, 1):
                    q = Polygon(
                        [
                            (x + sign * u, h - v)
                            for u, v in [(0.125, 1.42), (0.125, 1.21), (0.725, 0.61), (0.935, 0.61)]
                        ]
                    )
                    p.solid("brace", OAK, q, y - 0.072, y + 0.072, grain=(sign, 1))
        joist = Joists(mesh, site)
        for i, x in enumerate(np.linspace(-site.r + 1.1, site.r - 1.1, 18)):
            k = site.m + (site.k[1] - site.k[-1]) * x / (2 * site.r)
            rear = site.rear(k, x)[1]
            spans = [(0.55, rear - 0.53)]
            if a < x + k * 6.9 < b:
                spans = [(0.55, c - 0.17), (d + 0.17, rear - 0.53)]
                # У косых балок торцы у проёма должны целиком попасть на обмен.
                lo = a + 0.101 - min(k * (c - 0.17), k * (d + 0.17))
                hi = b - 0.101 - max(k * (c - 0.17), k * (d + 0.17))
                x = np.clip(x, lo, hi)
            for lo, hi in spans:
                joist.block(str(i), OAK, x - 0.091, x + 0.091, h - 0.29, h - 0.05, lo, hi, end=True)
        for x in (a - 0.1, b + 0.1):
            p.block(
                "trimmer", OAK, x - 0.10, x + 0.10, h - 0.29, h - 0.05, supports[0], supports[1], end=True
            )
        for y in (c - 0.085, d + 0.085):
            p.block("header", OAK, a, b, h - 0.29, h - 0.05, y - 0.085, y + 0.085)
        deck.solid("boards", BOARD, footprint.difference(box(a, c, b, d)), -h, -h + 0.05)
        # Боковины на двух поперечинах площадок, шаг равный по высоте.
        for y in (c + 0.02, d - 0.11):
            p.solid(
                "string",
                OAK,
                Polygon([(a, base), (a + 0.24, base), (b, h - 0.2), (b, h)]),
                y,
                y + 0.09,
                grain=(b - a, h - base),
            )
        for i in range(18):
            t = base + (h - base) * (i + 1) / 18
            p.block(
                str(i),
                BOARD,
                a + (b - a) * i / 18,
                a + (b - a) * (i + 1) / 18,
                t - 0.055,
                t,
                c + 0.03,
                d - 0.03,
                end=True,
            )
    mesh.part = "Truss"
    # Лежни, стойки, продольные связи и прогоны под ригелями.
    for y in supports:
        for lo, hi in ((6.94, 7.14), (10.39, 10.66)):
            deck.solid("plate", OAK, site.carrier(y), -hi, -lo)
        for x in posts:
            p.block(
                "standing", OAK, x - 0.102, x + 0.102, 7.14, 10.39, y - 0.103, y + 0.103, grain=(0, 1)
            )
            for s in (-1, 1):
                p.solid(
                    "brace",
                    OAK,
                    Polygon(
                        [
                            (x + s * u, z)
                            for u, z in [(0.102, 9.42), (0.102, 9.62), (0.872, 10.39), (1.072, 10.39)]
                        ]
                    ),
                    y - 0.071,
                    y + 0.071,
                    grain=(s, 1),
                )
    # Сечение через пару. Внизу ноги садятся на брус в толще стены.
    for n in (0, 2):
        wall(n).block("plate", OAK, -length[n] / 2 + 0.6, length[n] / 2 - 0.6, 6.94, 7.11, 0.05, 0.38)
    for i, x in enumerate(np.linspace(-5.18, 6.45, 17)):
        q = Plane(mesh, f"pair{i}", (x, 0, 0), Y)
        north = site.rear(0, x)[1]
        sy = top((x, 1, 0)) - eaves
        ny = top((x, north - 1, 0)) - eaves
        mid = north * ny / (sy + ny)
        height = top((x, mid, 0))
        for side, slope, y in ((1, sy, 0), (-1, ny, north)):
            start = y + side * 0.025
            shape = Polygon(
                [
                    (start, 7.11),
                    (start, eaves + 0.025 * slope),
                    (mid, height),
                    (mid, height - 0.24),
                    (y + side * 0.22 / slope, 7.11),
                ]
            )
            q.solid(str(side), OAK, shape, -0.079, 0.079, grain=(side, slope))

        def left(z):
            return (z - eaves + 0.24) / sy

        def right(z):
            return north - (z - eaves + 0.24) / ny

        q.solid(
            "collar",
            OAK,
            Polygon(
                [(left(10.66), 10.66), (right(10.66), 10.66), (right(10.86), 10.86), (left(10.86), 10.86)]
            ),
            -0.075,
            0.075,
        )


def distance(out, lod):
    target = Mesh(lod, ID)
    target.clean_cut = True
    far = lod == 2
    for i, ops in enumerate(openings):
        p = Plane(target, "low" + str(i), origins[i], axes[i])
        half = length[i] / 2
        skin = Polygon([(-half, -1.56), (half, -1.56)] + profile(i)[::-1])
        for k, kind, x, w, l, h, *_ in ops:
            if k == "B" or (far and i and w < 0.28):
                continue
            a, b = x - w / 2, x + w / 2
            r = 0.18 if kind in ("door", "fill", "hatch") else 0.09
            hole = box(a, l, b, h)
            frame = box(a - r, l - r, b + r, h + r)
            if kind == "arch":
                ring, outer = pointed(x, w, l, h, 0.216)
                hole = Polygon(ring).simplify(0.035)
                frame = Polygon(outer).simplify(0.035).union(box(a - 0.216, l - 0.18, b + 0.216, l))
            skin = skin.difference(hole if far and kind != "arch" else frame)
            if far and kind == "arch":
                p.solid(k + "frame", STONE, frame.difference(hole), 0, None)
            if not far:
                p.solid(k + "frame", CUT, frame.difference(hole), -0.02, 0.13)
            if kind in ("fill", "arch"):
                depth = 0.039 if not far else 0
                if kind == "arch":
                    slot = box(-4.76, 1.08, -4.34, 1.88)
                    hole = hole.difference(slot)
                    p.solid("grille", BOARD if far else "Dark", slot, 0 if far else 0.08, None, tone=0.69)
                p.solid(k, STONE, hole, depth, None)
            else:
                leaf = kind in ("door", "hatch", "pair")
                p.solid(
                    k,
                    BOARD if leaf or far else "Dark",
                    hole,
                    0 if far else 0.112,
                    None,
                    grain=(0, 1),
                    tone=0.91 if leaf else 0.69,
                )
                if not far and kind == "pair":
                    p.block("mullion", CUT, x - 0.08, x + 0.08, l, h, 0, 0.112)
        p.solid("wall", STONE, skin, 0, None)
    p = Plane(target, "low")
    p.block("boom", BOARD, 0.86, 1.12, 5.98, 6.26, -1.68, 0.04, end=True)
    if not far:
        p.block("pulley", BOARD, 0.89, 1.09, 5.6, 6, -1.58, -1.34)
        for t in (1.28, 1.64):
            p.block("rope", BOARD, 0.968, 1.01, 4.14, 5.81, -t - 0.02, -t + 0.02, grain=(0, 1))
    uv = cover(target, roof, eaves, peak, transform, offset)
    path = out / f"K4_{lod}.npz"
    target.save(path)
    with np.load(path) as raw:
        data = dict(raw)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    pos = data["xyz"].mean(axis=1)
    stone = data["mat"] == STONE
    data["Piece"][stone] = [0.91, 2.1]
    y = data["xyz"][:, :, 2]
    spray = np.clip((0.7 - y) * 1.5, 0, 1)
    data["Wear"][stone, :, 0] = 0.79 * spray[stone]
    data["Wear"][stone, :, 2] = 0.71 * spray[stone]
    data["Wear"][stone, :, 3] = (0.61 + 0.12 * spray)[stone]
    data["Wear"][data["mat"] == TILE, :, 3] = 0.066
    if far:
        data["Wear"][(data["mat"] == BOARD) & (data["Piece"][:, 0, 0] < 0.70)] = [0.7, 0.95, 0.6, 1.0]
    data["Wear"][(data["mat"] == CUT)] = [0.04, 0, 0.03, 0.64]
    for k, kind, x, w, l, h, *_ in openings[0]:
        if kind in ("arch", "fill"):
            ids = (
                stone
                & (np.abs(pos[:, 0] - x) < w / 2)
                & (pos[:, 1] < 0.05)
                & (pos[:, 2] > l)
                & (pos[:, 2] < h)
            )
            data["Piece"][ids] = [1.225 if k == "J" else 0.695, 2.1]
            data["Wear"][ids] = [0.03, 0.0, 0.04, 0.12] if k == "J" else [0.09, 0.0, 0.40, 0.75]
    np.savez(path, **data)


def save(out):
    for i in range(4):
        masonry(i)
    hoist()
    framing()
    uv = cover(mesh, roof, eaves, peak, transform, offset)
    np.save(out / "xy.npy", xy)
    path = out / "K4.npz"
    mesh.save(path)
    with np.load(path) as raw:
        data = dict(raw)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    xyz, part, mat = data["xyz"], data["part"], data["mat"]
    # Все фазы используют библиотечный бут. Швы отдельной закладки
    # не продолжают прежний ряд. Изменяем начало координат целиком.
    stone = mat == STONE
    for key, shift, tone in [("Infill1414", (0.765, 0.465), 0.695), ("Infill1509", (1.41, 0.83), 1.225)]:
        ids = (part == key) & stone
        data["Metres"][ids] += shift
        data["Piece"][ids] = [tone, 2.1]
    for i, rec in enumerate(mesh.faces):
        if mat[i] == CUT:
            data["Piece"][i] = [rec[4], 2 + rec[5]]
            data["Metres"][i] += rec[7:9]
    x, y, z = xyz.transpose(2, 0, 1)
    wear = data["Wear"]
    apron = np.clip((0.65 + 0.175 * np.sin(x * 2.7 + y) + 0.10 * np.cos(7 * x - 4 * y) - z) * 2.1, 0, 1)
    wall = np.exp(-y * y / 0.14)

    def mark(u, v, w, h):
        return wall * np.exp(-((x - u) ** 2 / w**2 + (z - v) ** 2 / h**2))

    washed = mark(-3.87, 4.76, 0.64, 0.34) + mark(3.85, 3.28, 0.59, 0.42)
    washed *= np.clip(0.77 + 0.41 * np.sin(23 * x + 16 * z) + 0.27 * np.cos(17 * z - 9 * x), 0, 1)
    rub = mark(1.02, 2.77, 0.45, 0.37) + mark(-0.78, 0.85, 0.19, 0.53)
    drip = wall * np.maximum(mark(0.09, 3.39, 0.099, 0.81), mark(1.9, 3.37, 0.092, 1.42)) * (z < 3.49)
    dry = np.clip((z - 5.8) / 1.32, 0, 1)
    worn = stone | (mat == CUT)
    wear[worn, :, 0] = np.clip(0.90 * apron + 0.68 * drip, 0, 1)[worn]
    wear[worn, :, 1] = np.clip(0.09 * apron + 0.70 * drip, 0, 1)[worn]
    wear[worn, :, 2] = np.clip(0.75 * apron + 0.81 * drip, 0, 1)[worn]
    wear[worn, :, 3] = np.clip(
        0.61
        + 0.108 * np.cos(2.85 * x + 2 * y - z)
        + 0.18 * apron
        - 0.18 * dry
        - 0.83 * washed
        - 0.77 * rub,
        0,
        1,
    )[worn]
    # Песок со ступени сбит подошвами. Известь и след тюка светлее бута.
    wear[(mat == CUT) & (abs(x.mean(1)) < 0.72) & (y.mean(1) < 0) & (z.mean(1) < 0.09)] = [
        0.13,
        0,
        0.07,
        0.07,
    ]
    data["Piece"][stone, :, 0] = 0.91 + 0.28 * (washed[stone] + rub[stone]).mean(axis=1, keepdims=True)
    data["Piece"][stone, :, 1] = 2.1
    for key, tone in [("Infill1414", 0.695), ("Infill1509", 1.225)]:
        data["Piece"][stone & (part == key)] = [tone, 2.1]
    wear[part == "Infill1414", :, 2] = 0.34
    wear[part == "Infill1414", :, 3] = 0.72
    wear[part == "Infill1509", :, 3] = 0.1
    wear[mat == TILE, :, 3] = 0.066
    assert np.isfinite(xyz).all() and len(xyz) <= 33750 and len(set(mat)) <= 8
    for key in np.unique(part):
        print(key, (part == key).sum())
    np.savez(path, **data)
    np.savetxt(out / "eye.txt", camera)
    for lod in (1, 2):
        distance(out, lod)
    print("Burgstrasse", camera, "ridge", profile(1)[1], profile(3)[1])


if __name__ == "__main__":
    from pathlib import Path

    save(Path(sys.argv[1]))
