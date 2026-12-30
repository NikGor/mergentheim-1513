"""Двор № 39. Геометрия трёх уровней, сборка в осях от оси подготовленного входа на Ochsengasse."""

from pathlib import Path
import math
import sys
import random
import numpy as np
from shapely import Polygon, box, union_all
from dimensions import D, R, GATE, RADIUS, SPRING, EAVE, TOP, FLOOR, SEAM, HERE

sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "buergerhaeuser" / k) for k in ["relief", "konstruktor"]]
from section import Plane, Frame, Section, window, peg, d, OAK, BOARD, STONE, IRON, X, Y
from finish import Timber
from house import cover, deck
from joinery import shutter

CUT = "Ashlar"
LEFT, RIGHT = GATE - RADIUS, GATE + RADIUS
HEAD = FLOOR - 0.22
VENT = -2.31
OLD = -4.707
CLOSE = [(-5.195, 4.348, 0.735, 1.148), (-0.604, 4.546, 0.822, 1.206)]
WICKET = (GATE + 0.201, GATE + 1.12, 0.222, 2.095)


def arc(center, r, h, rise=None, extra=0, n=17):
    rise = r if rise is None else rise
    radius = (r * r + rise**2) / (2 * rise)
    a = math.asin(r / radius)
    return [
        (center + (radius + extra) * math.sin(t), h + rise - radius + (radius + extra) * math.cos(t))
        for t in np.linspace(a, -a, n + 1)
    ]


def opening(x, r, spring, lo, rise=None, n=17):
    return Polygon([(x - r, lo), (x + r, lo), *arc(x, r, spring, rise, n=n)])


def surround(p, x, r, lo, spring, rise=None, width=0.18, n=11, face=-0.048, rear=0.264, broken=False):
    inner = arc(x, r, spring, rise, n=n)
    outer = arc(x, r, spring, rise, width, n)
    if rise is not None:
        # Пята лучковой арки лежит на горизонтальном верхе косяка.
        outer[0] = (x + r + width, spring)
        outer[-1] = (x - r - width, spring)
    rng = random.Random(x)
    old = x == OLD
    if old:
        # Непрерывная подливка под пятами и клиньями. Утолщена к откосу,
        # чтобы косой луч не видел светлую стену в шве.
        bed = Polygon([*inner, *reversed(outer)])
        p.solid("bedMortar", CUT, bed, -0.009, 0.079, tone=0.70)
    for i in range(n):
        block = Polygon([inner[i], inner[i + 1], outer[i + 1], outer[i]]).buffer(
            -0.005 if old else -0.002, join_style=2
        )
        p.solid(f"stone{i}", CUT, block, face + rng.uniform(-0.009, 0.009), rear, bevel=0.009)
    for side in (-1, 1):
        a, b = sorted([x + side * r, x + side * (r + width)])
        if old:
            p.block("jambMortar", CUT, a, b, lo, spring, -0.009, 0.079, tone=0.70)
        end = lo
        while end < spring - 0.001:
            start = end
            end += rng.uniform(0.275, 0.48)
            if end > spring - 0.173:
                end = spring
            trim = rng.uniform(0.028, 0.097) if broken else 0
            p.block(
                f"pier{side}_{start:.3f}",
                CUT,
                a - trim * (side < 0),
                b + trim * (side > 0),
                start + 0.003,
                end - 0.003,
                face + rng.uniform(-0.009, 0.01),
                rear,
                bevel=0.009,
            )
        if r > 1:
            p.block(
                "impost",
                CUT,
                a - 0.028,
                b + 0.028,
                spring - 0.102,
                spring - 0.009,
                face - 0.04,
                rear + 0.014,
                bevel=0.014,
            )


def masonry(p, area, voids, front, back, material=STONE):
    shape = area.difference(union_all(voids))
    if material != "Lime_Rubble":
        p.solid("wall", material, shape, front, back)
        return
    # Сквозные вырезы и откосы остаются от одного тела, дробим лишь наружную грань.
    start = len(p.mesh.faces)
    p.solid("wall", material, shape, front, back)
    faces = p.mesh.faces
    faces[start:] = [f for f in faces[start:] if not np.allclose((f[2] - p.o) @ p.depth, front)]
    from shapely import get_parts, intersection
    import shapely

    step = (0.25, 0.5, 1.0)[p.lod]
    if p.mesh.part == "Mended":
        step *= 0.375
    if p.mesh.part == "Core" and not p.lod:
        step = 0.15
    left, bottom, right, top = area.bounds
    edges = np.r_[left, np.arange(math.ceil((left + 0.04) / step) * step, right - 0.04, step), right]
    limit = top - 0.045 if p.mesh.part in ("Core", "Mended") else min(top - 0.05, 3.55)
    heights = np.r_[bottom, np.arange(max(0.0, bottom + step), limit, step), top]
    tiles = shapely.box(edges[:-1], heights[:-1, None], edges[1:], heights[1:, None])
    for cell in get_parts(intersection(tiles.ravel(), shape)):
        if cell.area > 1e-5:
            p.solid("wash", material, cell, front, None)


def bond(p, x, z0, top, direction):
    rng = random.Random(x)
    east = x > SEAM
    z = z0
    i = 0
    while z < top - 0.01:
        end = min(top, z + rng.uniform(0.151, 0.283) if east else z + rng.uniform(0.164, 0.457))
        if top - end < 0.13:
            end = top
        # Несколько длинных связей, у восточного угла теснее постель.
        length = rng.uniform(0.205, 0.414) if east else rng.uniform(0.255, 0.554)
        if i in (2, 8, 15):
            length += 0.158 if east else 0.236
        back = rng.uniform(0.39, 0.563) if length < 0.37 else rng.uniform(0.231, 0.342)
        u = x - direction * 0.009
        v = x + direction * length
        chip = rng.uniform(0.021, 0.068) if z < 1.12 else rng.uniform(0.004, 0.018)
        bottom = z + 0.003
        high = end - 0.004
        shape = Polygon(
            [
                (u, bottom + chip),
                (u + direction * chip * 0.74, bottom),
                (v - direction * 0.01, bottom + 0.006),
                (v, bottom + 0.019),
                (v - direction * 0.006, high),
                (u + direction * 0.019, high - 0.002),
                (u, high - chip * 0.47),
            ]
        )
        p.solid("bond" + str(i), CUT, shape, -rng.uniform(0.014, 0.036), back, bevel=0.007)
        z = end
        i += 1


def studded(p, x, z, r, depth):
    if p.lod:
        return
    cap = Polygon([(x + r * math.cos(a), z + r * math.sin(a)) for a in np.arange(8) * math.pi / 4])
    p.solid("stud", IRON, cap, depth - 0.008, depth, bevel=0.002)


def ring(p, x, z, depth):
    p.block("plate", IRON, x - 0.052, x + 0.052, z + 0.009, z + 0.127, depth - 0.01, depth, bevel=0.005)
    p.block(
        "eye", IRON, x - 0.019, x + 0.019, z + 0.049, z + 0.091, depth - 0.054, depth - 0.009, bevel=0.005
    )
    if p.lod:
        return
    before = p.mesh.part
    p.mesh.part = "Grip"
    for i in range(48):

        def at(j, k):
            a = j * math.tau / 48
            b = k * math.tau / 12
            r = 0.067 + 0.009 * math.cos(b)
            return p.point(
                x + r * math.cos(a), z + 0.001 + r * math.sin(a), depth - 0.048 - 0.009 * math.sin(b)
            )

        for k in range(12):
            p.mesh.face("polish", IRON, [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)], p.u)

    p.mesh.part = before


def strap(p, x, sign, z, length, depth):
    shape = Polygon(
        [
            (x + sign * t, z + h)
            for t, h in [
                (0, -0.041),
                (0.08, -0.041),
                (0.14, -0.029),
                (length - 0.099, -0.017),
                (length - 0.066, -0.034),
                (length, 0),
                (length - 0.066, 0.034),
                (length - 0.099, 0.017),
                (0.14, 0.029),
                (0.08, 0.041),
                (0, 0.041),
            ]
        ]
    )
    p.solid("strap", IRON, shape, depth - 0.013, depth)
    a, b = sorted([x, x + sign * 0.055])
    p.block("heel", IRON, a, b, z - 0.079, z + 0.079, depth - 0.039, depth + 0.019, bevel=0.008)
    for t in np.linspace(0.102, length - 0.064, max(3, round(length / 0.234))):
        studded(p, x + sign * t, z, 0.014, depth - 0.013)


def planks(p, g, face, width=0.199):
    a, z, b, h = g.bounds
    spans = np.linspace(a, b, round((b - a) / width) + 1)
    if p.lod:
        p.solid("plank", BOARD, g, face, face + 0.083, grain=(0, 1))
        return
    p.solid("lining", OAK, g, face + 0.046, face + 0.083)
    for i, (l, r) in enumerate(zip(spans, spans[1:])):
        shape = g.intersection(box(l + 0.002, z - 0.01, r - 0.002, h + 0.01))
        if shape.area > 0.00001:
            # Стыки досок непрерывны. Дополнительные вершины на лицевой стороне под следы.
            k = len(p.mesh.faces)
            key = "plank" + str(i)
            p.solid(key, BOARD, shape, face, face + 0.046, grain=(0, 1), bevel=0.004)
            if p.mesh.part == "Portal":
                from detail import split_surface

                split_surface(p.mesh, k, 2, [0.127, 0.211, 0.326, 0.487, 0.721, 1.63, 2.52, 3.46])


def gate(p):
    p.mesh.part = "Portal"
    surround(p, GATE, RADIUS, 0.013, SPRING, width=0.297, n=17, face=-0.068, rear=0.328)
    hole = opening(GATE, RADIUS, SPRING, 0.048)
    x0, x1, z0, z1 = WICKET
    depth = 0.195
    # Сквозной вырез во всей толщине восточной створки, у калитки свои притвор и петли.
    for sign in (-1, 1):
        a, b = sorted([GATE + sign * 0.003, GATE + sign * RADIUS])
        leaf = hole.intersection(box(a, 0.048, b, 4.1))
        if sign > 0:
            leaf = leaf.difference(box(x0, z0, x1, z1))
        planks(p, leaf, depth)
        edge = GATE + sign * RADIUS
        for z in [0.353, 1.724, 2.40]:
            strap(p, edge, -sign, z, 0.482 if sign > 0 and z < 2.1 else 1.335, depth)
        for k, z in enumerate([0.711, 1.351, 2.684]):
            for x in np.linspace(a + 0.09, b - 0.09, 9):
                if leaf.contains(box(x - 0.03, z - 0.03, x + 0.03, z + 0.03)):
                    studded(p, x, z, 0.017, depth)
    # Накрываем вертикальный стык створок и верх/низ калитки со двора.
    p.block(
        "overlap", OAK, GATE - 0.054, GATE + 0.058, 0.064, 3.994, depth + 0.082, depth + 0.119, grain=(0, 1)
    )
    for a, b in [(z0 - 0.02, z0 + 0.026), (z1 - 0.027, z1 + 0.02)]:
        p.block("rabbet", OAK, x0 - 0.021, x1 + 0.023, a, b, depth + 0.058, depth + 0.083)
    for a, b, lo, hi in [
        (x0 - 0.076, x0, z0 - 0.072, z1 + 0.075),
        (x1, x1 + 0.076, z0 - 0.072, z1 + 0.075),
        (x0, x1, z1, z1 + 0.075),
        (x0, x1, z0 - 0.072, z0),
    ]:
        p.block("wicket", OAK, a, b, lo, hi, depth - 0.04, depth, bevel=0.007)
    angle = math.radians(12)
    q = Plane(p.mesh, "Wicket", p.point(x1, 0, depth), p.u * math.cos(angle) - p.depth * math.sin(angle))
    size = x1 - x0
    planks(q, box(-size + 0.01, z0 + 0.01, -0.007, z1 - 0.012), 0, 0.159)
    for z in [z0 + 0.219, z1 - 0.226]:
        strap(q, -0.008, -1, z, size * 0.74, 0)
    ring(q, -size + 0.156, 1.139, 0)
    # Камни от колёс, ноги у земли шире верхних граней.
    for side in (-1, 1):
        c = GATE + side * (RADIUS + 0.082)
        rings = []
        for z, r, dx in [
            (-0.08, 0.214, 0),
            (0.153, 0.207, 0.007),
            (0.447, 0.167, 0.051),
            (0.57, 0.118, 0.089),
            (0.599, 0.086, 0.091),
        ]:
            rings.append(
                [
                    p.point(c + side * dx + r * math.cos(a), z, -0.273 + r * math.sin(a))
                    for a in np.arange(9) * math.tau / 9
                ]
            )
        for low, high in zip(rings, rings[1:]):
            for j in range(9):
                p.mesh.face("guard", CUT, [low[j - 1], low[j], high[j], high[j - 1]], X)
        p.mesh.face("cap", CUT, rings[-1], X)
        p.mesh.face("foot", CUT, rings[0][::-1], X)
    for i, (a, b) in enumerate([(1.02, 1.301), (1.301, 1.589), (1.589, 2.035)]):
        p.block("mount", CUT, a + 0.003, b - 0.003, -0.06, 0.231 + i * 0.208, -0.697, -0.057, bevel=0.016)


def stone_window(p, x, z, w, h, opening_angle=0):
    a, b = x - w / 2, x + w / 2
    for s in [-1, 1]:
        low, high = sorted([x + s * w / 2, x + s * (w / 2 + 0.143)])
        for k in range(3):
            p.block(
                f"return{s}_{k}",
                CUT,
                low,
                high,
                z + h * k / 3 + 0.002,
                z + h * (k + 1) / 3 - 0.002,
                -0.04,
                0.28,
                bevel=0.007,
            )
    p.block("bed", CUT, a - 0.172, b + 0.152, z - 0.152, z, -0.107, 0.351, bevel=0.012)
    p.block("crown", CUT, a - 0.189, b + 0.187, z + h, z + h + 0.187, -0.042, 0.351, bevel=0.009)
    # Оконная коробка в старом каменном ядре заглублена отдельно от деревянного верха.
    q = Plane(p.mesh, "stoneWindow", p.point(0, 0, 0.191), p.u)
    window(q, "seat", a, b, z, z + h, lights=1, glass=False)
    sill = Plane(p.mesh, "outer", p.point(0, 0, 0.147), p.u)
    shutter(sill, "leaf", b - 0.014, z + 0.017, z + h - 0.012, w - 0.027, -1, opening_angle)


def blocked(p):
    x = OLD
    surround(p, x, 0.578, 0.021, 1.98, 0.253, 0.156, n=9, face=-0.033, broken=True)
    p.block("worn", CUT, x - 0.69, x + 0.706, -0.012, 0.148, -0.151, 0.322, bevel=0.012)
    form = opening(x, 0.578, 1.98, 0.148, 0.253, n=9)
    # Утопленный бут с полным раствором и остатком затирки.
    masonry(p, form, [], 0.025, 0.51, "Lime_Rubble")

    # Уцелевшая полоса затирки обходит пяты. Нижние края сбиты,
    # верх не следует за дугой: здесь работали короткими взмахами кельмы.
    rim = [
        (-0.69, 0.55),
        (-0.91, 0.73),
        (-0.89, 1.04),
        (-0.83, 1.19),
        (-0.93, 1.38),
        (-0.88, 1.66),
        (-1.09, 1.72),
        (-1.04, 1.91),
        (-0.95, 1.99),
        (-1.01, 2.13),
        (-0.83, 2.25),
        (-0.78, 2.43),
        (-0.51, 2.49),
        (-0.48, 2.59),
        (-0.23, 2.55),
        (-0.14, 2.68),
        (0.29, 2.59),
        (0.59, 2.61),
        (0.57, 2.51),
        (0.76, 2.45),
        (0.81, 2.33),
        (0.99, 2.31),
        (0.97, 2.14),
        (1.14, 2.01),
        (1.09, 1.82),
        (0.97, 1.79),
        (0.95, 1.53),
        (1.02, 1.40),
        (1.08, 1.07),
        (0.97, 0.98),
        (0.94, 0.73),
        (1.03, 0.62),
        (0.96, 0.39),
        (0.83, 0.46),
        (0.76, 0.32),
        (0.69, 0.34),
    ]
    rng = random.Random(1503)
    path = []
    for a, b in zip(rim, rim[1:]):
        for u, v in np.linspace(a, b, 1 if p.lod else 4, endpoint=False):
            path.append((x + u + rng.uniform(-0.027, 0.027), v + rng.uniform(-0.026, 0.026)))
    path.append((x + rim[-1][0], rim[-1][1]))
    inner = opening(x, 0.656, 1.98, 0.12, 0.32, n=9)
    patch = Polygon(path).buffer(0).difference(inner)
    p.solid("plaster1503", "Lime", patch, -0.006, 0.005)


def rubble(p, area, start, top, left, right, depth, seed):
    """Рваный окол по краям невысоких постелей. У пары камней общая постель над двумя рядами."""
    rng = random.Random(seed)
    z = start
    while z < top - 0.01:
        upper = min(top, z + rng.uniform(0.144, 0.254))
        if top - upper < 0.069:
            upper = top
        l = left
        while l < right - 0.001:
            r = min(right, l + rng.uniform(0.189, 0.429))
            if right - r < 0.127:
                r = right
            divisions = [z, upper]
            if upper - z > 0.161 and rng.random() < 0.39:
                divisions.insert(1, z + (upper - z) * rng.uniform(0.4, 0.62))
            for u, v in zip(divisions, divisions[1:]):

                def nick():
                    return rng.uniform(0.009, 0.039)

                shape = Polygon(
                    [
                        (l + 0.006, u + nick()),
                        (l + nick(), u + 0.005),
                        (r - nick(), u + 0.006),
                        (r - 0.006, u + nick()),
                        (r - 0.007, v - nick()),
                        (r - nick(), v - 0.007),
                        (l + nick(), v - 0.006),
                        (l + 0.007, v - nick()),
                    ]
                )
                g = shape.intersection(area)
                if g.area > 0.002:
                    p.solid(
                        "repair", STONE, g, depth + rng.uniform(-0.011, 0.011), depth + 0.053, bevel=0.005
                    )
            l = r
        z = upper


def front(m):
    p = Plane(m, "Core")
    m.part = "Core"
    vents = [
        opening(VENT, 0.434, 0.776, 0.149),
        opening(OLD, 0.578, 1.98, 0.021, 0.253, 9),
        opening(0, 0.553, 2.214, 0.247, 0.233, 9),
    ]
    holes = [box(x - w / 2, z, x + w / 2, z + h) for x, z, w, h in CLOSE]
    slit = box(-6.716, 1.514, -6.492, 2.128)
    masonry(p, box(-R, -1.51, SEAM, EAVE), vents + holes + [slit], 0, 0.726, "Lime_Rubble")
    for x, z, w, h in CLOSE:
        stone_window(p, x, z, w, h, 29 if x > -1 else 0)
    p.block("shade", "Dark", -6.716, -6.492, 1.514, 2.128, 0.46, 0.49)
    for a, b in [(-6.811, -6.716), (-6.492, -6.399)]:
        p.block(f"slitSide{a}", CUT, a, b, 1.516, 2.126, -0.032, 0.267, bevel=0.005)
    for z in [1.434, 2.128]:
        p.block("slit", CUT, -6.829, -6.378, z, z + 0.08, -0.034, 0.204, bevel=0.006)
    bond(p, -R, -0.085, EAVE, 1)
    bond(p, SEAM, -0.085, EAVE, -1)
    m.part = "Mended"
    blocked(p)
    # Прежняя постель выходит из-под обмазки у старого входа и ближе к западному углу.
    for j, (a, b, peak) in enumerate(
        [
            (-R + 0.498, OLD - 0.795, 0.334),
            (OLD + 0.81, VENT - 0.587, 0.196),
            (VENT + 0.589, -0.833, 0.217),
        ]
    ):
        area = Polygon([(a, -0.06), (b, -0.06), (b, 0.114), (0.63 * a + 0.37 * b, peak), (a, 0.247)])
        if not m.lod:
            rubble(p, area, -0.056, peak, a, b, -0.023, 1388 + j)
    surround(p, VENT, 0.434, 0.149, 0.776, width=0.127, n=9)
    p.block("ventbed", CUT, VENT - 0.574, VENT + 0.56, 0.013, 0.149, -0.079, 0.347, bevel=0.009)
    p.solid("shadow", "Dark", vents[0], 0.565, 0.595)
    p.block("lining", "Dark", VENT - 0.434, VENT + 0.434, 0.127, 0.148, 0.346, 0.565)
    for i in range(-2, 3):
        h = 0.776 + math.sqrt(0.434**2 - (i * 0.15) ** 2)
        p.block("upright", IRON, VENT + i * 0.15 - 0.014, VENT + i * 0.15 + 0.014, 0.143, h, 0.137, 0.171)
    for z in [0.376, 0.696, 0.948]:
        half = 0.434 if z < 0.77 else math.sqrt(0.434**2 - (z - 0.776) ** 2)
        p.block("grille", IRON, VENT - half, VENT + half, z, z + 0.033, 0.104, 0.137)
    m.part = "Entry"
    surround(p, 0, 0.553, 0.247, 2.214, 0.233, 0.185, 9, broken=True)
    for i in range(2):
        p.block(
            "step",
            CUT,
            -0.822 + i * 0.112,
            0.844 - i * 0.112,
            -0.04,
            0.126 + 0.121 * i,
            -0.445 + i * 0.29,
            0.349,
            bevel=0.01,
        )
    planks(p, vents[-1], 0.223, 0.166)
    for z in [0.583, 1.915]:
        strap(p, -0.545, 1, z, 0.785, 0.223)
    ring(p, 0.346, 1.294, 0.223)
    m.part = "Gatehouse"
    q = Plane(m, "Annex", (0, 0.069, 0))
    masonry(q, box(SEAM, -1.51, R, HEAD), [opening(GATE, RADIUS, SPRING, -0.001)], 0, 0.608, "Lime_Rubble")
    bond(q, R, -0.072, HEAD, -1)
    gate(q)
    framing(m, SEAM, R, 0, False)


def framing(m, a, b, y, back):
    m.part = "Framing" if not back else "CourtFrame"
    u = -X if back else X
    p = Section(m, "East" if not back else "Yard", (0, y, 0), u)
    middle = (a + b) / 2
    r = (b - a) / 2
    deck(
        Plane(m, "Joists", p.point(middle, 0, 0), u),
        r,
        FLOOR - 0.11,
        0,
        np.linspace(-r + 0.14, r - 0.14, 9),
    )
    f = Frame(p, box(a, FLOOR, b, EAVE))
    low = FLOOR + 0.184
    high = EAVE - 0.193
    f.beam("plate_bottom", a, b, FLOOR, low)
    f.beam("plate_top", a, b, high, EAVE)
    axes = [a + 0.104, middle - 0.166, b - 0.104]
    for i, x in enumerate(axes):
        f.beam(f"post_{i}", x - 0.104, x + 0.104, low, high, True)
        for z in [low + 0.078, high - 0.078]:
            if m.lod < 2:
                peg(p, x, z)
    for i, (l, r) in enumerate(zip(axes, axes[1:])):
        l += 0.104
        r -= 0.104
        u0, u1 = (l + 1.62, l + 2.406) if not i else (l + 0.542, l + 1.312)
        if back:
            u0, u1 = (l + 1.443, l + 2.22) if not i else (l + 0.371, l + 1.084)
        z = 5.25 + 0.059 * i
        h = z + 1.01 - 0.073 * i
        f.beam("rail_sill" + str(i), l, r, z - 0.138, z)
        f.beam("rail_head" + str(i), u0, u1, h, h + 0.13)
        for k, (x0, x1) in enumerate([(u0 - 0.13, u0), (u1, u1 + 0.13)]):
            f.beam(f"stud_{i}{k}", x0, x1, z, high, True)
        if m.lod == 2:
            f.beam("leaf_" + str(i), u0, u1, z, h, True)
        else:
            f.add("window" + str(i), box(u0, z, u1, h), mat=None)
        if m.lod < 2:
            # За закрытой ставней на среднем плане остаются рама и подоконник.
            corner = Plane(m, "frontEast", p.o, p.u) if m.lod and not back else p
            window(corner, str(i), u0, u1, z, h, lights=1, glass=False)
            shutter(
                Plane(m, "shut", p.point(0, 0, d("shutter") + 0.065), u),
                str(i),
                u1 - 0.049,
                z + 0.069,
                h - 0.054,
                u1 - u0 - 0.098,
                -1,
                0,
            )
        start, end = (l + 0.122, u0 - 0.318) if not i else (r - 0.116, u1 + 0.344)
        key = "tenon_" + str(i)
        f.brace(key, box(l, low, r, high), (start, high), (end, low), 0.165)
        f.cross(key, "rail_sill" + str(i))
    f.close()


def yard(m):
    m.part = "Yard"
    p = Plane(m, "Rear", (0, D, 0), -X)
    windows = [(-0.18, 4.4, 0.736, 1.118), (4.84, 4.416, 0.772, 1.062), (6.318, 1.266, 0.533, 0.821)]
    holes = [box(x - w / 2, z, x + w / 2, z + h) for x, z, w, h in windows]
    masonry(p, box(-SEAM, -1.51, R, EAVE), holes + [box(2.04, 0.092, 3.126, 2.241)], 0, 0.52, "Lime_Rubble")
    for spec in windows:
        stone_window(p, *spec)
    planks(p, box(2.04, 0.092, 3.126, 2.241), 0.129)
    for z in [0.386, 1.886]:
        strap(p, 2.045, 1, z, 0.642, 0.129)
    masonry(p, box(-R, -1.51, -SEAM, HEAD), [opening(-GATE, RADIUS, SPRING, -0.1)], 0, 0.499, "Lime_Rubble")
    surround(p, -GATE, RADIUS, 0.015, SPRING, width=0.285, n=17)
    framing(m, -R, -SEAM, D, True)
    m.part = "Through"
    p = Plane(m, "Passage")
    for a, b in [(LEFT - 0.44, LEFT), (RIGHT, RIGHT + 0.424)]:
        p.block("wall", STONE, a, b, -1.51, HEAD, 0.677, D - 0.499)
    p.block("loft", OAK, LEFT, RIGHT, HEAD, FLOOR, 0.677, D - 0.499)
    for i, y in enumerate(np.linspace(1.0, D - 0.8, 13)):
        p.block(f"joist{i}", OAK, LEFT, RIGHT, HEAD - 0.167, HEAD, y - 0.079, y + 0.079)
    # Укладка улицы доходит до колодца. Оставляем её под воротами.
    # Две стойловые ячейки в просвете, остальной двор остаётся свободным.
    m.part = "Sight"
    from detail import well

    well(m)
    start = len(m.faces)
    for x in [-1.4, 0.81, 3.02]:
        for y in [D + 4.23, D + 7.13]:
            p.block(
                "stall",
                OAK,
                x - 0.087,
                x + 0.087,
                -0.16,
                2.53 + (y - D - 4.23) * 0.26,
                y - 0.084,
                y + 0.084,
                grain=(0, 1),
            )
    for x in [-1.4, 0.81, 3.02]:
        Plane(m, "beam", (x, D, 0), Y).solid(
            "rafter", OAK, Polygon([(4, 2.47), (7.4, 3.354), (7.4, 3.519), (4, 2.635)]), -0.098, 0.098
        )
    Plane(m, "shed", (3.361, D, 0), Y).solid(
        "roof", BOARD, Polygon([(3.927, 2.616), (7.45, 3.532), (7.45, 3.627), (3.927, 2.711)]), 0, 5.083
    )
    p.block("back", BOARD, -1.6, 3.216, -0.16, 3.292, D + 7.19, D + 7.24)
    p.block("ridge", OAK, -1.62, 3.21, 3.221, 3.335, D + 7.035, D + 7.227)
    p.block("rail", OAK, -1.62, 3.21, 2.351, 2.524, D + 4.13, D + 4.31)
    if not m.lod:
        for i in range(22):
            p.block(
                "board" + str(i),
                BOARD,
                -1.60 + i * 0.219,
                -1.384 + i * 0.219,
                -0.146,
                3.262,
                D + 7.146,
                D + 7.19,
                grain=(0, 1),
            )
        for x in [-1.4, 0.81, 3.02]:
            for side in (-1, 1):
                if (x == 3.02 and side == 1) or (x == -1.4 and side == -1):
                    continue
                p.solid(
                    "brace",
                    OAK,
                    Polygon([(x, 1.732), (x + 0.648 * side, 2.359), (x + 0.461 * side, 2.359), (x, 1.929)]),
                    D + 4.157,
                    D + 4.291,
                    grain=(side, 1),
                )

    for row in m.faces[start:]:
        row[2][:, 0] += 2.97


def roof(m):
    m.part = "Gables"
    for side in (-1, 1):
        p = Plane(m, "End", (side * R, 0 if side > 0 else D, 0), Y * side)
        p.block(
            "side",
            STONE,
            0.677 if side > 0 else 0.52,
            D - (0.499 if side > 0 else 0.726),
            -1.51,
            HEAD if side == 1 else EAVE,
            0,
            0.49,
        )
        if side == 1:
            p.block("header", OAK, 0.2, D - 0.2, HEAD, FLOOR, 0, 0.2)
            f = Frame(Section(m, "EastEnd", p.o, p.u), box(0.2, FLOOR, D - 0.2, EAVE))
            f.beam("plate_bottom", 0.2, D - 0.2, FLOOR, FLOOR + 0.184)
            f.beam("plate_top", 0.2, D - 0.2, EAVE - 0.193, EAVE)
            for i, y in enumerate([2.4, 5.08, 7.921]):
                f.beam(f"post_{i}", y - 0.088, y + 0.088, FLOOR + 0.184, EAVE - 0.193, True)
            f.close()
        p.solid(
            "gable",
            STONE if side < 0 else "Lime_Rubble",
            Polygon([(0, EAVE), (D, EAVE), (D / 2, TOP)]),
            0,
            0.278,
        )
    m.part = "Roof"
    start = len(m.faces)
    cover(m, D / 2, R * 2, EAVE, TOP, 0)
    # Карниз вдоль улицы. Короткий западный обрез оставляет место для крыши Axle.
    for row in m.faces[start:]:
        pts = row[2]
        x = R - pts[:, 1]
        y = D / 2 + pts[:, 0]
        pts[:, 0] = np.interp(x, [-R - 0.27, -R, R, R + 0.344], [-R - 0.014, -R, R, R + 0.114])
        pts[:, 1] = y
        # Из конструктора вместе с крышкой поворачивается и направление волокон.
        # Оси конструктора общие, присваиваем новую ось только этой грани.
    for i in range(start, len(m.faces)):
        row = m.faces[i]
        a, b, c = row[3]
        m.faces[i] = (*row[:3], np.array([-b, a, c]), *row[4:])
    from detail import settle

    settle(m, start)
    # Сквозная линия опоры скатов на стенах и дымоход у бывшего очага.
    for edge in [0, D - 0.181]:
        Plane(m, "Tie").block("wallplate", OAK, -R, R, EAVE - 0.056, EAVE + 0.082, edge, edge + 0.181)
    m.part = "Flue"
    p = Plane(m, "Chimney", (0, -2.962, 0))
    p.block("flue", STONE, -3.794, -3.235, 11.06, 13.608, 6.45, 7.136)
    p.block("cap", CUT, -3.843, -3.186, 13.608, 13.734, 6.412, 7.174, bevel=0.014)
    p.block("lip", STONE, -3.772, -3.254, 13.734, 13.842, 6.482, 7.1)
    p.block("soot", "Dark", -3.685, -3.343, 13.842, 13.846, 6.561, 7.023)


def model(lod):
    from detail import far, traces

    m = Timber(lod, "house_Berlichingen")
    m.joinery = 0.914
    m.broad = True
    m.clean_cut = True
    m.omit_hidden = lod == 1
    m.rain = [(3.394, 5.25, 0.618, 0.13)]
    m.lime_age = 0.24
    m.soot_top = 13.846
    if lod < 2:
        front(m)
        yard(m)
        if not lod:
            traces(m)
    else:
        far(m)
    roof(m)
    return m


def build(folder):
    m = model(0)
    part, mat, xyz = map(np.asarray, list(zip(*(face[:3] for face in m.faces))))
    a, b, c = xyz.transpose(1, 0, 2)
    assert np.isfinite(xyz).all() and np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1.0e-10)
    print("Треугольники", dict(zip(*np.unique(part, return_counts=True))), "дом", sum(part != "Sight"))
    assert sum(part != "Sight") <= 45000
    # Серый просмотр не подменяет исходник для установки.
    np.save(folder / "Well.npy", xyz[part == "Well10"].astype("f"))
    keep = part != "Well10"
    np.savez(folder / "forms.npz", part=part[keep], mat=mat[keep], xyz=xyz[keep].astype("f"))


if __name__ == "__main__":
    build(Path(sys.argv[-1]))
