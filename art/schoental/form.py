"""Schöntal. Форма по L70. Координаты плана X/Z, размеры и высоты в метрах."""

from pathlib import Path
import math
from random import Random
import sys
import json
import numpy as np
from shapely import Polygon, box, union_all, get_parts
from hof import HERE, court

sys.path[:0] = [
    str(HERE.parent / "buergerhaeuser/konstruktor"),
    str(HERE.parent / "steinhaus_k4"),
    str(HERE.parent / "buergerhaeuser/relief"),
    str(HERE.parents[1] / "tools"),
]
import houses
from frame import Mesh, Plane, Frame, STONE, BOARD, OAK, TILE, GLASS, IRON, LIME, unit, X, Y, Z
from joinery import door, shutter
from houses import Plot
from stone import cover
from section import Section, d as depth_of
from surface import facing, weather, track, guards, herbs
from distance import Shell
from solid import bounds
from stadtaufbau.geometry import Model

CUT = "Limestone"
rng = Random(1371)
ground = Model(HERE.parents[1] / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
rows = json.loads((HERE / "parts.json").read_text())


def world(a, h=0.0):
    return np.array([a[0], -a[1], h], float)


def wall(a, b, name):
    x = world(b) - world(a)
    return Plane(mesh, name, world(a), unit(x)), np.linalg.norm(x)


def shift(p, d):
    return Plane(mesh, p.name, p.o + p.depth * d, p.u)


def beam(name, a, b, width, depth=None, mat=OAK, bevel=0):
    # Прямой брус с продольной текстурой, включая наклонные подкосы.
    u = unit(b - a)
    v = unit(np.cross(u, X if abs(u[2]) > 0.95 else Z))
    q = Plane(mesh, name, a, u, v)
    depth = depth or width
    q.block(
        name, mat, 0, np.linalg.norm(b - a), -width / 2, width / 2, -depth / 2, depth / 2, bevel=bevel
    )


def rod(name, a, b, r, mat, n=10):
    u = unit(b - a)
    v = unit(np.cross(u, X if abs(u[2]) > 0.95 else Z))
    q = Plane(mesh, name, a, v, np.cross(v, u))
    shape = Polygon([(r * math.cos(t), r * math.sin(t)) for t in np.arange(n) * math.tau / n])
    q.solid(name, mat, shape, 0, np.linalg.norm(b - a), end=True)


def vessel(name, pt, profile, mat, n=16):
    # Профиль идёт снизу вверх по наружной стороне.
    for i in range(n):

        def at(k, rz):
            t = k * math.tau / n
            r, h = rz
            return pt + np.array([r * math.cos(t), r * math.sin(t), h])

        for a, b in zip(profile, profile[1:]):
            p, q = at(i, a), at(i + 1, a)
            if b[0] == 0:
                mesh.face(name, mat, [p, q, at(i, b)], unit(q - p))
            else:
                mesh.face(name, mat, [p, q, at(i + 1, b), at(i, b)], unit(q - p) if mat == IRON else Z)


def layer(p, name, mat, g, d, back=None, **kw):
    for poly in get_parts(g):
        if poly.geom_type == "Polygon" and poly.area > 0.00001:
            p.solid(name, mat, poly, d, back, **kw)


class Course(Plot):
    def roof(self, target):
        # Глубокая деревянная доска на щипце здесь не нужна.
        super().roof(target)
        target.faces[:] = [f for f in target.faces if f[1] != BOARD]


def tiles(name, corners, eave, peak):
    if not mesh.lod:
        shell.roofs.append((name, corners, eave, peak))
    a, b, c, d = np.array(corners, dtype=float)
    roof = Course(
        dict(trade="rope", width=np.linalg.norm(a - b), depth=np.linalg.norm(c - b)), np.array(corners)
    )
    roof.jet = 0
    roof.pitch = (peak - eave) / roof.r
    houses.EAVE = eave
    matrix = np.eye(3)
    matrix[:2, :2] = np.diag([1, -1]) @ roof.axes
    start = len(mesh.faces)
    uv.update(cover(mesh, roof, eave, peak, matrix, world(roof.origin)))
    for i in range(start, len(mesh.faces)):
        mesh.faces[i] = (name + "Roof", *mesh.faces[i][1:])
    # Видимые с земли пятки стропил и основание конькового ряда принадлежат узлу Plot.roof.
    return np.linalg.norm(roof.ridge_end - roof.xy[2])


def finish(p, n, hi, openings, top=None, lime=None, thick=0.59, edges=(0, 1)):
    """Несущая кладка с проёмами и отдельная кромка сохранившейся извести."""
    h0, h1 = hi if isinstance(hi, tuple) else (hi, hi)
    shape = Polygon([(0, -1.65), (n, -1.65), (n, h1), *([] if top is None else [top]), (0, h0)])
    holes = union_all(openings)
    assert abs(sum(g.area for g in openings) - holes.area) < 0.001, p.name
    assert holes.is_empty or shape.buffer(0.001).covers(holes), (p.name, holes.difference(shape).wkt)
    if p.name in ("TowerNorth", "TowerEast"):
        lime = 8.27
    if p.name in ("Choir", "ChapelYard", "EastEnd", "WestEnd"):
        lime = 0.36
    shell.wall(p, n, shape, openings, lime)
    if p.name in ("Front", "Yard", "Press"):
        holes = holes.union(box(*[openings[-1].bounds[0], -1.66, openings[-1].bounds[2], -0.54]))
    area = shape.difference(holes)
    mesh.part = p.name + "Stone"
    start = len(mesh.faces)
    layer(p, "core", STONE, area, 0, thick)
    if lime is not None:
        mesh.faces[start:] = [f for f in mesh.faces[start:] if ((f[2] - p.o) @ p.depth).max() > 0.0001]
        facing(p, n, area, lime)
    mesh.part = p.name + "Corners"
    lo = -0.15
    for j in range(4 if p.name in ("Choir", "ChapelYard", "EastEnd") else 13):
        h = rng.uniform(0.214, 0.36)
        for side in edges:
            w = rng.uniform(0.29, 0.49) + 0.13 * ((j + side) % 2)
            a, b = (n - w, n) if side else (0, w)
            stone = Polygon([(a, lo + 0.01), (b, lo + 0.015), (b, lo + h - 0.012), (a, lo + h)])
            if not stone.intersects(holes) and lo + h < min(h0, h1):
                p.solid(
                    "quoin", CUT, stone, -rng.uniform(0.027, 0.058), 0.11, tone=rng.uniform(0.72, 0.97)
                )
        lo += h


def jambs(p, a, b, lo, hi, t, front=-0.073, depth=0.57):
    for i in [a - t, b]:
        cuts = np.linspace(lo, hi, max(2, round((hi - lo) / 0.42) + 1))
        for z, y in zip(cuts, cuts[1:]):
            p.block(
                "jamb",
                CUT,
                i,
                i + t,
                z,
                y,
                front + rng.uniform(-0.008, 0.009),
                depth,
                grain=(0, 1),
                bevel=0.009,
            )


def opening(p, x, w, lo, hi, rise, kind, t=0.19):
    """Арки. Для стрельчатой вершины разметка двумя циркульными дугами."""
    mesh.part = p.name + "Reveals"
    a, b = x - w / 2, x + w / 2
    gate = kind == "gate"
    jambs(p, a, b, lo, hi, t, depth=0.66)

    def arc(d):
        r = w / 2
        if rise > r:
            k = (rise**2 - r**2) / (2 * r)
            steps = np.linspace(0, math.acos(k / (k + r + d)), 7)
            return [
                (x + sign * ((k + r + d) * math.cos(theta) - k), hi + (k + r + d) * math.sin(theta))
                for sign in (-1, 1)
                for theta in (steps if sign < 0 else steps[-2::-1])
            ]
        radius = (r * r + rise**2) / (2 * rise)
        angle = math.asin(r / radius)
        return [
            (
                x + (r + d) * math.sin(theta) / math.sin(angle),
                hi + (rise + d) * (math.cos(theta) - math.cos(angle)) / (1 - math.cos(angle)),
            )
            for theta in np.linspace(-angle, angle, 14)
        ]

    inside, outer = arc(0), arc(t)
    for i in range(len(inside) - 1):
        p.solid(
            "voussoir",
            CUT,
            Polygon([inside[i], inside[i + 1], outer[i + 1], outer[i]]),
            rng.uniform(-0.09, -0.068),
            0.65,
            tone=rng.uniform(0.72, 1.02),
        )
    lower = lo if gate else lo - t
    if not gate:
        p.block("sill", CUT, a - t, b + t, lo - t, lo, -0.17, 0.57, bevel=0.013)
    shape = Polygon([(a, lo), *inside, (b, lo)])
    if kind in ["blank", "high"]:
        mesh.part = p.name + "Plug"
        p.solid("plug", STONE, shape, 0.146, 0.54)
        if kind == "high":
            for k in (a + 0.105, b - 0.105):
                q = Polygon(
                    [
                        (-0.18, lo - 0.61),
                        (-0.18, lo - t),
                        (0.32, lo - t),
                        (0.32, lo - 0.42),
                        (0.18, lo - 0.55),
                    ]
                )
                Plane(mesh, "corbel", p.point(k, 0, 0), -p.depth).solid(
                    "console", CUT, q, -0.124, 0.124, bevel=0.016
                )
    elif kind == "lancet":
        mesh.part = "Lancets"
        p.solid("pane", GLASS, shape, 0.24, 0.31)
        p.solid("back", BOARD, shape, 0.47, None)
        for h in np.arange(lo + 0.47, hi + rise, 0.56):
            layer(p, "bar", IRON, shape.intersection(box(a, h - 0.018, b, h + 0.018)), 0.207, 0.233)
        for u in np.linspace(a + 0.19, b - 0.19, 4):
            layer(
                p,
                "lead",
                IRON,
                shape.intersection(box(u - 0.009, lo, u + 0.009, hi + rise)),
                0.218,
                0.228,
            )
    elif not gate:
        mesh.part = p.name + "Door"
        parts = 2 if w > 1.47 else 1
        for u in np.linspace(a, b, parts + 1)[:-1]:
            door(shift(p, 0.107), kind, u, u + w / parts, lo, hi)
        p.solid("tympanum", OAK, Polygon(inside), 0.155, 0.24, grain=(0, 1))
        p.block("cap", OAK, a, b, hi - 0.048, hi + 0.012, 0.117, 0.156)
        for u in np.arange(a + 0.14, b, 0.16):
            layer(
                p,
                "cut",
                BOARD,
                Polygon(inside).intersection(box(u - 0.005, hi, u + 0.005, hi + rise)),
                0.151,
                None,
            )
    return Polygon([(a - t, lower), *outer, (b + t, lower)])


def slit(p, x, lo, w=0.29, h=0.72, plug=False):
    a, b = x - w / 2, x + w / 2
    hi = lo + h
    t = 0.14 if plug else 0.097
    mesh.part = p.name + "Lights"
    for j in (a - t, b):
        p.block("jamb", CUT, j, j + t, lo, hi, -0.069, 0.54, grain=(0, 1))
    p.block("lintel", CUT, a - t, b + t, hi, hi + t, -0.077, 0.54)
    p.block("sill", CUT, a - t, b + t, lo - t, lo, -0.15, 0.53)
    p.block("shadow", BOARD, a, b, lo, hi, 0.44, None)
    if plug:
        # Два малых продуха в старых отверстиях под полку.
        mesh.part = "KemenatePlug"
        c = x + 0.054 if x < 4 else x - 0.09
        p.solid(
            "plug",
            STONE,
            box(a, lo, b, hi).difference(box(c - 0.094, hi - 0.78, c + 0.094, hi - 0.22)),
            0.105,
            0.4,
        )
    else:
        p.block("grille", IRON, x - 0.014, x + 0.014, lo, hi, 0.204, 0.234, grain=(0, 1))
    return box(a - t, lo - t, b + t, hi + t)


def fabric(p, n, lo, hi, count, lights):
    mesh.part = p.name + "Frame"
    shell.tiers.append((p, n, lo, hi, count, lights))
    frame_plane = Section(p.mesh, p.name, p.o, p.u)
    f = Frame(frame_plane, box(0, lo, n, hi))
    bot, top = lo + 0.186, hi - 0.194
    f.beam("plate_bed", 0, n, lo, bot)
    f.beam("plate_head", 0, n, top, hi)
    posts = np.linspace(0, n - 0.187, count + 1)
    for i, x in enumerate(posts):
        f.beam(f"post_{i}", x, x + 0.187, bot, top, True)
    for i, (l, r) in enumerate(zip(posts, posts[1:])):
        a, b = l + 0.187, r
        if i in lights and p.name == "Yard":
            f.beam(f"hole{i}", a, b, bot, top, mat=None)
            p.block("shade", BOARD, a, b, bot, top, 0.41, None)
            p.block("bottom", OAK, a - 0.16, b + 0.16, bot - 0.089, bot + 0.085, -0.161, 0.41)
            for x in [a + 0.107, b - 0.107]:
                p.block("bracket", OAK, x - 0.076, x + 0.081, bot - 0.31, bot, -0.14, 0.42, end=True)
            shutter(p, "hoist", a, bot + 0.101, top - 0.023, b - a - 0.018, 1, 153)
        elif i in lights:
            f.beam(f"rail_sill{i}", a, b, bot, bot + 0.19)
            f.beam(f"hole{i}", a, b, bot + 0.19, top, mat=None)
            p.block("shade", BOARD, a, b, bot + 0.19, top, 0.26, None)
            for x in np.linspace(a + 0.098, b - 0.098, 7):
                p.block("bars", OAK, x - 0.038, x + 0.038, bot + 0.19, top, 0.06, 0.147, grain=(0, 1))
            p.block("peg", OAK, a, b, bot + 0.68, bot + 0.78, 0.146, 0.207)
        elif i % 4 in (0, 1, 3):
            u, v = (a + 0.18, b - 0.18) if i % 2 else (b - 0.18, a + 0.18)
            lap = i % 4 == 0
            key = f"lap_{i}" if lap else f"tenon_{i}"
            f.brace(key, box(a, bot, b, top), (u, bot), (v, top), 0.158)
            if lap:
                # На пересечении с ригелем сохранено лицо раскоса.
                f.beam(f"rail_{i}", a, b, bot + 0.71, bot + 0.844)
                f.cross(key, f"rail_{i}")
        else:
            f.beam(f"rail_{i}", a, b, bot + 0.71, bot + 0.844)
    f.close()
    # Дубовые нагели в заплечиках. Выход нагеля 3 мм.
    for j, u in enumerate(posts):
        for h in (lo + 0.093, hi - 0.097):
            point = p.point(u + 0.09, h, depth_of("plate"))
            rod("pin", point - p.depth * 0.003, point + p.depth * 0.019, 0.015, OAK, 6)


def tower():
    a, b, c, d = (-137.6, -42.6), (-128.6, -42.071), (-128.6, -55), (-136.41, -55)
    hi, peak = 8.99, 15.26
    rear = tiles("Tower", [a, b, c, d], hi, peak)
    p, n = wall(a, b, "Kemenate")
    op = [
        opening(p, 3.8, 1.68, 0.15, 2.38, 0.79, "door", 0.25),
        opening(p, 7.18, 1.28, 4.27, 6.37, 0.37, "high"),
    ]
    op.extend(slit(p, x, 5.25, 1.31, 1.78, True) for x in (1.84, 4.49))
    op.extend(slit(p, x, z, 0.27, 0.87) for x, z in [(4.34, 9.43), (4.59, 12.05)])
    finish(p, n, hi, op, (n / 2, peak), lime=7.95, thick=0.88)
    p, n = wall(c, d, "TowerNorth")
    finish(
        p,
        n,
        hi,
        [slit(p, x, z, 0.31, 0.89) for x, z in [(1.72, 7.09), (4.19, 9.68), (3.96, 12.05)]],
        (rear, peak),
        thick=0.84,
    )
    p, n = wall(d, a, "TowerWest")
    finish(
        p,
        n,
        hi,
        [slit(p, x, h, 0.35, 1.04) for x, h in [(2.13, 5.32), (4.78, 5.32), (9.11, 5.32), (7.22, 1.97)]],
        lime=5.8,
        thick=0.78,
    )
    p, n = wall(b, c, "TowerEast")
    finish(p, n, hi, [slit(p, 11, 6.74, 0.34, 1.02)], thick=0.75)
    mesh.part = "TowerJoists"
    for i in range(14):
        y = -43.27 - i * 0.837
        beam("joist", world((-137.12 + 0.076 * i, y), 4.09), world((-128.84, y), 4.09), 0.18, 0.23)


def gate():
    a, b, c, d = (-128.6, -42.071), (-110, -41.277), (-110, -50.51), (-128.6, -51.30)
    eave = 6.93
    tiles("Loft", [d, a, b, c], eave, 11.24)
    for start, end, front in [(a, b, True), (c, d, False)]:
        p, n = wall(start, end, "Front" if front else "Yard")
        x = (-117.5 - start[0]) / p.u[0]
        width = 2.8 / abs(p.u[0])
        op = [
            slit(p, q, 1.47, 0.38, 1.04)
            for q in ([2.1, 5.19, 8.11, 14.43, 16.81] if front else [2.83, 11.86, 16.21])
        ]
        if front:
            # Каменное устье. В пяте оставляем ещё 4 см по ширине у задней кромки.
            op.append(opening(p, x, width + 0.267, -0.55, 3.56, 0.91, "gate", 0.26))
        else:
            op.append(box(x - width / 2 - 0.032, -0.55, x + width / 2 + 0.032, 4.02))
            for u in [x - width / 2 - 0.22, x + width / 2 + 0.034]:
                p.block("jamb", OAK, u, u + 0.184, -0.1, 4.02, -0.068, 0.43, grain=(0, 1))
            p.block("lintel", OAK, x - 1.833, x + 1.833, 3.75, 4.028, -0.12, 0.486)
        finish(p, n, 4.76, op, lime=None, edges=())
        mesh.part = "Jetty"
        p.block("band", OAK, 0, n, 4.75, 4.97, depth_of("block"), 0.51)
        for u in np.linspace(0.08, n - 0.25, 22):
            p.block("end", OAK, u, u + 0.175, 4.755, 4.936, -0.155 + depth_of("tip"), 0.167, end=True)
        fabric(shift(p, -0.155), n, 4.97, eave, 10 if front else 9, {2, 6, 7} if front else {3})
    guards(mesh, ground, height)
    mesh.part = "Passage"
    for x, s in [(-118.902, -1), (-116.098, 1)]:
        p, n = wall((x, -50.82 if s > 0 else -41.46), (x, -41.46 if s > 0 else -50.82), "passage")
        p.block("wall", STONE, 0, n, -0.49, 4.72, 0, 0.33)
    ceiling = Plane(mesh, "ceiling", world((-117.5, -41.48), 4.65), X, Y)
    ceiling.block("boards", BOARD, -1.67, 1.67, 0, 9.36, -0.104, 0)
    for z in np.linspace(-42.25, -50.11, 9):
        beam("beam", world((-119.1, z), 4.534), world((-115.91, z), 4.534), 0.178, 0.248)


def bell():
    mesh.part = "Bellcote"
    p = Plane(mesh, "cote", world((-106.3, -45.95)), X, Z)
    for x in (-0.68, 0.68):
        for d in (-0.68, 0.68):
            p.block("post", OAK, x - 0.087, x + 0.087, 11.44, 14.55, d - 0.087, d + 0.087, grain=(0, 1))
            for s in (-1, 1):
                u = p.point(x, 14.05, d)
                v = p.point(x * 0.28 if s == 1 else x, 14.49, d if s == 1 else d * 0.28)
                beam("brace", u, v, 0.102)
    for z in [12.73, 14.53]:
        for d in (-0.68, 0.68):
            p.block("tie", OAK, -0.77, 0.77, z - 0.087, z + 0.087, d - 0.087, d + 0.087)
            p.block("tie", OAK, d - 0.087, d + 0.087, z - 0.087, z + 0.087, -0.596, 0.596, end=True)
    beam("yoke", p.point(-0.713, 14.04, 0), p.point(0.713, 14.04, 0), 0.176, 0.192)
    centre = p.point(0, 0, 0)
    vessel(
        "bell",
        centre,
        [(0.29, 13.23), (0.33, 13.27), (0.254, 13.37), (0.163, 13.76), (0.096, 13.83), (0.07, 14)],
        IRON,
    )
    rod("clapper", centre + Z * 13.12, centre + Z * 13.54, 0.034, IRON)
    pts = [p.point(x, 14.58, z) for x, z in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        mesh.face("cap", "Shingle", [a, b, centre + Z * 16.41], unit(b - a))
        beam("eave", a, b, 0.096)
    rod("finial", centre + Z * 16.28, centre + Z * 16.98, 0.038, IRON)
    beam("cross", centre + Z * 16.76 - X * 0.19, centre + Z * 16.76 + X * 0.19, 0.053, mat=IRON)


def chapel():
    a, b, c, d = (-110.0, -41.277), (-97, -41.2), (-96.90, -50.46), (-110.0, -50.51)
    hi, peak = 7.68, 12.84
    rear = tiles("Chapel", [d, a, b, c], hi, peak)
    for u, v, street in [(a, b, True), (c, d, False)]:
        p, n = wall(u, v, "Choir" if street else "ChapelYard")
        windows = [2.09, 6.42, 10.66] if street else [9.18, 11.73]
        op = [opening(p, x, 0.96, 2.52, 5.55, 0.91, "lancet", 0.156) for x in windows]
        finish(p, n, hi, op, lime=1.38)
        mesh.part = "Buttress"
        for x in [0.32, 4.23, 8.52, 12.61] if street else [8.33, 10.45, 12.76]:
            for lo, top, w, proj in [
                (-0.42, 0.61, 0.855, 1.05),
                (0.61, 3.56, 0.723, 0.868),
                (3.56, 6.41, 0.627, 0.516),
            ]:
                p.block("pier", STONE, x - w / 2, x + w / 2, lo, top, -proj, 0.063)
                q = Plane(mesh, "drip", p.point(x, top, 0), p.depth)
                q.solid(
                    "slope",
                    CUT,
                    Polygon([(-proj - 0.07, -0.04), (-proj - 0.07, 0.043), (0.06, 0.68), (0.06, -0.04)]),
                    -w * 0.56,
                    w * 0.56,
                    bevel=0.014,
                )
    p, n = wall(b, c, "EastEnd")
    finish(
        p,
        n,
        hi,
        [opening(p, n / 2, 1.33, 2.33, 5.56, 1.12, "lancet"), slit(p, n / 2, 9.43, 0.27, 0.87)],
        (rear, peak),
        lime=2.04,
    )
    p, n = wall(d, a, "WestEnd")
    finish(p, n, hi, [slit(p, n / 2, 11.31, 0.27, 0.62)], (n / 2, peak), lime=8.33, edges=())
    herbs(mesh, ground, height, uv)
    mesh.part = "ChapelTruss"
    for i in range(15):
        x = -109.71 + i * 0.879
        foot = world((x, -41.57), hi - 0.12)
        other = world((x, -50.23), hi - 0.12)
        crown = world((x, -45.893), peak - 0.18)
        beam("tie", foot, other, 0.168, 0.231)
        for h in (foot, other):
            beam("rafter", h, crown, 0.164, 0.182)
    bell()


def cellar():
    # Следуем излому L70 под северной стеной часовни. Арка обращена на запад.
    a, b, c, d = (-105.10, -50.30), (-96.90, -50.46), (-96.5, -62.7), (-102.60, -62.8)
    hi = 3.98
    roof_end = tiles("Cellar", [a, b, c, d], hi, 6.97)
    p, n = wall(b, c, "CellarEast")
    finish(p, n, hi, [slit(p, u, 2.04) for u in (3.1, 8.03)])
    p, n = wall(c, d, "CellarNorth")
    finish(p, n, hi, [slit(p, 1.36, 2.38), slit(p, 4.26, 2.38)], (roof_end, 6.97))
    side = [d, (-102.70, -59.70), (-103.80, -58.60), (-104.10, -54.90), (-104.8, -54.9), a]
    # Плечо проёма пересекает колено стены, облицовка идёт от первого до второго устоя.
    p, n = wall(side[1], side[3], "CellarEntry")
    x = n * 0.49
    opening_hole = opening(p, x, 2.73, 0.049, 1.95, 0.745, "cellar", 0.239)
    finish(p, n, hi, [opening_hole], edges=())
    mesh.part = "Ramp"
    for j in (-1, 1):
        q = Plane(mesh, "cheek", p.point(x + j * 1.52, 0, 0), -p.depth)
        q.solid(
            "cheek", STONE, Polygon([(0, -0.31), (1.78, -0.31), (1.78, 0.41), (0, 1.36)]), -0.16, 0.16
        )
        q.solid(
            "cap",
            CUT,
            Polygon([(0, 1.36), (1.78, 0.41), (1.78, 0.53), (0, 1.48)]),
            -0.19,
            0.19,
            bevel=0.015,
        )
    # Невысокий гребень перед спуском отводит дождь от порога.
    mesh.part = "Apron"
    q = Plane(mesh, "apron", p.point(x, 0, 0), -p.depth)
    q.solid(
        "slope",
        CUT,
        Polygon([(0, -0.078), (2.37, -0.078), (2.37, -0.030), (1.69, 0.195), (0, 0.049)]),
        -1.355,
        1.355,
    )
    for i, (u, v) in enumerate([(d, side[1]), (side[3], side[4]), (side[4], a)]):
        p, n = wall(u, v, "CellarFoot")
        finish(p, n, hi, [] if i != 2 else [slit(p, 2.52, 1.95)], edges=())
    # Восточный скат двора уже северного торца. Выносы принимают деревянные консоли.
    mesh.part = "CellarEaves"
    for y in np.linspace(-51.18, -62.21, 10):
        beam(
            "corbel",
            world((-102.1, y), 3.7),
            world((-105.1 + (abs(y) - 50.3) * 0.199, y), 3.7),
            0.136,
            0.163,
        )


def screw(foot):
    # Деревянная резьба на стволе. Гайка в подвижном конце продольной балки.
    mesh.part = "Spindle"
    rod("spindle", foot + 0.29 * Z, foot + 3.46 * Z, 0.118, OAK, 14)

    def helix(t, rad, lift):
        return foot + [rad * math.cos(t), rad * math.sin(t), 0.67 + 0.137 * t / math.tau + lift]

    for i in range(19 * 13):
        t = i * math.tau / 13
        for sign in (-1, 1):
            a = helix(t, 0.112, sign * 0.044)
            b = helix(t + math.tau / 13, 0.112, sign * 0.044)
            q = [a, b, helix(t + math.tau / 13, 0.157, 0), helix(t, 0.157, 0)]
            mesh.face("thread", OAK, q if sign < 0 else q[::-1], unit(b - a))
    rod("handle", foot + Z * 0.56 - X * 0.91, foot + Z * 0.56 + X * 0.91, 0.049, OAK)
    vessel("foot", foot, [(0.365, 0.021), (0.38, 0.302), (0.225, 0.432), (0.08, 0.44)], CUT, 10)


def press():
    # Плановое место пресса — ось корзины. Продольное коромысло видно поперёк створа.
    p = Plane(mesh, "press", world((-126.624, -63.93)), Y, Z)
    mesh.part = "PressFrame"
    for x in [-1.52, 1.01]:
        p.block("sole", CUT, x - 0.22, x + 0.22, -0.076, 0.26, -0.98, 0.98, end=True)
        for d in [-0.368, 0.368]:
            p.block(
                "post",
                OAK,
                x - 0.156,
                x + 0.156,
                0.254,
                3.64,
                d - 0.123,
                d + 0.123,
                grain=(0, 1),
                bevel=0.016,
            )
            beam("spur", p.point(x, 0.32, d * 2.35), p.point(x, 1.17, d), 0.125)
        p.block("stay", OAK, x - 0.182, x + 0.182, 3.35, 3.65, -0.568, 0.568, end=True)
    p.block("bed", OAK, -1.69, 1.34, 0.27, 0.56, -0.63, 0.63, bevel=0.011)
    p.block("runner", OAK, -0.89, 0.89, 0.56, 0.693, -0.85, 0.85)
    p.solid(
        "lever",
        OAK,
        Polygon([(-1.89, 2.115), (2.07, 2.57), (2.07, 3.01), (-1.89, 2.63)]),
        -0.226,
        0.226,
        bevel=0.025,
    )
    rod("pivot", p.point(-1.52, 2.39, -0.61), p.point(-1.52, 2.39, 0.61), 0.106, OAK)
    p.block("nut", OAK, 1.27, 1.81, 2.453, 3.12, -0.29, 0.29, grain=(0, 1), bevel=0.013)
    screw(p.point(1.54, 0, 0))
    mesh.part = "Basket"
    for i in range(26):
        t = i * math.tau / 26
        a = np.array([math.cos(t), math.sin(t), 0])
        q = Plane(mesh, "basket", p.o + 0.696 * a, np.cross(Z, a))
        q.block("slat", OAK, -0.074, 0.074, 0.696, 1.65, 0, 0.052, grain=(0, 1), bevel=0.005)
    for z in [0.773, 1.42, 1.546]:
        vessel("hoop", p.o, [(0.71, z), (0.71, z + 0.064)], IRON, 26)
    p.block("follower", OAK, -0.532, 0.532, 1.667, 1.806, -0.45, 0.45)
    for i in range(3):
        p.block(
            "packing",
            OAK,
            -0.247,
            0.247,
            1.806 + i * 0.181,
            1.987 + i * 0.181,
            -0.219,
            0.219,
            bevel=0.009,
            end=(i == 1),
        )
    p.block("run", OAK, -0.136, 0.136, 0.588, 0.649, -1.35, -0.699, end=True)
    for x in [-0.136, 0.104]:
        p.block("lip", OAK, x, x + 0.032, 0.649, 0.713, -1.35, -0.699, end=True)
    vat = p.point(0, 0, -1.447)
    vessel(
        "vat", vat, [(0.322, 0.021), (0.415, 0.55), (0.381, 0.557), (0.271, 0.093), (0, 0.093)], BOARD, 20
    )
    for z in [0.102, 0.449]:
        r = 0.331 + (z - 0.03) * 0.179
        vessel("band", vat, [(r, z), (r + 0.009, z + 0.049)], IRON, 20)


def shed():
    a, b, c, d = (-136.41, -55), (-128.37, -55), (-127.90, -62.6), (-135.6, -63)
    hi, peak = 4.96, 8.48
    rear = tiles("Store", [a, b, c, d], hi, peak)
    p, n = wall(d, a, "NorthWest")
    finish(p, n, hi, [slit(p, 1.98, 2.38)])
    p, n = wall(c, d, "Store")
    finish(p, n, hi, [slit(p, 5.51, 2.13)], (rear, peak))
    p, n = wall(b, c, "StoreEast")
    finish(p, n, hi, [])
    # Пристройка 1449 к низу давильни, открытые ворота на 40 см севернее корзины.
    a, b, c, d = (-129.4, -57.45), (-124.56, -57.45), (-124.56, -66.55), (-129.4, -66.55)
    hi, peak = 4.58, 7.19
    rear = tiles("Press", [a, b, c, d], hi, peak)
    p, n = wall(b, c, "Press")
    x = 6.85
    gate = box(x - 1.70, -0.55, x + 1.70, 3.713)
    old = opening(p, 2.49, 2.80, 0.05, 1.99, 0.99, "blank", 0.226)
    finish(p, n, hi, [old, gate], thick=0.424)
    mesh.part = "GreatDoors"
    p.block("lintel", OAK, x - 2.05, x + 2.05, 3.713, 4.027, -0.116, 0.44, bevel=0.014)
    for sign, angle in [(-1, 163), (1, 177)]:
        u = x + sign * 1.7
        p.block(
            "jamb",
            OAK,
            min(u, u + sign * 0.197),
            max(u, u + sign * 0.197),
            -0.18,
            3.713,
            -0.073,
            0.441,
            grain=(0, 1),
        )
        shutter(shift(p, -0.107), "open", u, 0.08, 3.63, 1.681, -sign, angle)
    for u in [0.43, 4.48, 8.87]:
        beam("brace", p.point(u, 3.107, -0.027), p.point(u, 4.396, -0.31), 0.167)
    p, n = wall(a, b, "PressSouth")
    finish(p, n, hi, [slit(p, 3.51, 2.1)], (n / 2, peak), thick=0.428)
    p, n = wall(c, d, "PressNorth")
    finish(p, n, hi, [slit(p, 2.09, 2.48), slit(p, 3.17, 4.91)], (rear, peak), thick=0.424)
    p, n = wall(d, a, "PressRear")
    finish(p, n, hi, [])
    mesh.part = "PressFrame"
    for y in np.linspace(-65.86, -57.88, 10):
        beam("tie", world((-129.07, y), 4.302), world((-124.41, y), 4.302), 0.188, 0.24)
    # Каменный пол под станом. Фундамент принимает нагрузку винта.
    mesh.part = "PressBed"
    floor = Plane(mesh, "paving", world((-124.56, -57.45)), X, Y)
    floor.block("flags", CUT, -4.81, 0.035, 0, 9.1, -0.027, 0.276)
    for i in range(10):
        floor.block("sill", CUT, 0.029, 0.371, 5.15 + 0.34 * i, 5.488 + 0.34 * i, -0.023, 0.196)
    press()


def work_goods():
    # Две пустые бочки и скамья перед заделанными воротами. Проезд свободен.
    mesh.part = "Cooper"
    for a, b in [(-123.87, -58.56), (-123.79, -59.54)]:
        pt = world((a, b), ground.height((a, b)) - height + 0.012)
        vessel(
            "cask",
            pt,
            [(0.325, 0.012), (0.408, 0.512), (0.324, 1.045), (0.302, 1.053), (0.297, 1.015), (0, 1.015)],
            BOARD,
        )
        for z in [0.126, 0.322, 0.778, 0.897]:
            r = 0.417 - abs(z - 0.506) * 0.159
            vessel("ring", pt, [(r, z), (r + (0.007 if z < 0.5 else -0.007), z + 0.043)], IRON)
    p = Plane(mesh, "bench", world((-123.44, -60.87), -0.082), Y)
    p.block("bench", OAK, -0.832, 0.883, 0.42, 0.554, -0.264, 0.219, bevel=0.011)
    for x in [-0.58, 0.611]:
        p.block("leg", OAK, x - 0.071, x + 0.057, -0.054, 0.42, -0.225, 0.19, grain=(0, 1))


def yard():
    track(mesh, court, ground, height)


def save(folder, row):
    path = folder / (row["asset"] + (f"_{mesh.lod}" if mesh.lod else "") + ".npz")
    mesh.save(path)
    with np.load(path) as arrays:
        data = dict(arrays)
    for i, coords in uv.items():
        data["Metres"][i] = coords
    mat = data["mat"]
    part = data["part"]
    xyz = data["xyz"]
    wear = data["Wear"]
    x, y, z = xyz.transpose(2, 0, 1)
    # На боковых гранях контрфорсов, откосах и щёчках спуска ряды также горизонтальны.
    normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    vertical = (mat == STONE) & (abs(normal[:, 2]) < np.linalg.norm(normal, axis=1) * 0.0001)
    along = normal[vertical, 1::-1] * [-1.0, 1.0]
    along /= np.linalg.norm(along, axis=1)[:, None]
    data["Metres"][vertical, :, 0] = np.einsum("ijk,ik->ij", xyz[vertical, :, :2], along)
    data["Metres"][vertical, :, 1] = z[vertical]
    wet = np.clip((0.76 + 0.095 * np.cos(x * 3 + y * 2.7) - z) * 1.61, 0, 1)
    for m, tone, scale in [
        (STONE, 0.987, 1.18),
        (CUT, 0.899, 1.0),
        (LIME, 1.0, 1.0),
        ("Earth", 0.865, 1.0),
    ]:
        idx = mat == m
        if not idx.any():
            continue
        data["Piece"][idx] = [tone, 2.143]
        if m == STONE:
            data["Metres"][idx] *= scale
        wear[idx, :, 0] = 0.08 + 0.39 * wet[idx]
        wear[idx, :, 2] = 0.524 * wet[idx]
        wear[idx, :, 3] = 0.56
    idx = np.char.endswith(part, "Plug")
    data["Metres"][idx] = data["Metres"][idx] * 1.17 + [0.314, 0.419]
    data["Piece"][idx] = [1.24, 2.412]
    wear[mat == TILE] = [0, 0, 0, 0.15]
    wear[mat == GLASS] = [0.0, 0.0, 0.0, 0.15]
    data["Piece"][mat == GLASS] = [1.12, 2.24]
    data["Piece"][mat == IRON] = [1.09, 2.53]
    data["Piece"][part == "Bellcote", :, 0] = 1.06
    data["Piece"][mat == "Shingle"] = [1.06, 2.351]
    wear[mat == "Earth"] = [0.025, 0, 0.042, 0.131]
    data["Piece"][mat == "Earth"] = [1.11, 2.14]
    fittings = np.isin(part, ["GreatDoors", "PressFrame", "Spindle", "Basket", "Cooper"])
    timber = fittings & np.isin(mat, [BOARD, OAK])
    # Под открытым небом каркас посерел. Прижим и винт под навесом очищают перед работой.
    polished = np.isin(part, ["Spindle", "Basket"]) & np.isin(mat, [OAK, BOARD])
    mat[polished] = "Oak_Fresh"
    data["Piece"][timber, :, 0] *= 1.255
    data["Piece"][polished, :, 0] *= 0.74
    wear[timber, :, 3] = 0.27
    weather(data, row, mesh)
    # Общий завал стен и крыши каждой части. Опирание пресса не наклоняем.
    fixed = np.isin(
        part,
        ["Spindle", "Basket", "PressFrame", "Cooper", "Court", "PressBed", "Passage", "Grass", "Guards"],
    )
    x[~fixed] += z[~fixed] * 0.002
    y[~fixed] -= z[~fixed] * 0.0024
    xyz -= world(row["origin"])
    assert np.isfinite(xyz).all() and np.isfinite(data["Metres"]).all()
    np.savez(path, **data)
    print(row["asset"], len(mat), len(set(mat)), float(z.max()))
    return len(mat)


def build(folder):
    global mesh, uv, height, shell
    count = 0
    for row, funcs in zip(rows, [(tower, shed, work_goods), (gate, yard), (chapel, cellar)]):
        height = row["height"] = ground.height(row["origin"])
        shell = Shell()
        mesh = Mesh(0, "house_" + row["asset"])
        mesh.clean_cut = True
        mesh.coats = {}
        uv = {}
        for fn in funcs:
            fn()
        count += save(folder, row)
        bounds(folder, row)
        for lod in (1, 2):
            mesh = Mesh(lod, "house_" + row["asset"])
            mesh.clean_cut = True
            mesh.coats = {}
            uv = {}
            shell.build(mesh, tiles, row)
            if row["asset"] == "Durchfahrt" and lod == 1:
                yard()
            save(folder, row)
    print("Total", count)
    (folder / "placement.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
