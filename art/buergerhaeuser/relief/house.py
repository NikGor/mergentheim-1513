"""Сборка по паспорту. Обмер № 13, два эталона и серийные пролёты используют общий обход стен."""

from section import (
    Plane,
    Frame,
    X,
    Y,
    Z,
    OAK,
    BOARD,
    IRON,
    TILE,
    wall,
    base,
    door,
    window,
    peg,
    d,
    box,
    Polygon,
    np,
    cos,
    sin,
    tau,
)
from pathlib import Path
import sys, json
from math import hypot


def stand(p, a, b):
    # Полки, клёпки и гнутые обручи находятся за проёмом. Прилавок и поднятый щит на подкосах.
    p.block("back", BOARD, a, b, 1.08, 2.52, 1.06, 1.10, grain=(0, 1), tone=0.78)
    for i, x in enumerate((a, b - 0.05)):
        p.block(f"wall{i}", BOARD, x, x + 0.05, 1.08, 2.52, 0.19, 1.06)
    p.block("ceiling", BOARD, a, b, 2.485, 2.52, 0.19, 1.06)
    p.block("top", BOARD, a - 0.11, b + 0.11, 1.055, 1.126, -0.67, 1.06)
    canopy = Plane(p.mesh, "Canopy", p.point(0, 2.509, -0.031), p.u, -cos(0.275) * p.depth - sin(0.275) * Z)
    n = 1 if p.lod else 11
    for i in range(n):
        x = a - 0.04 + (b - a + 0.08) * i / n
        canopy.block(str(i), BOARD, x, x + (b - a + 0.08) / n - 0.002, 0, 1.19, -0.023, 0.023, grain=(0, 1))
    if p.lod:
        return
    for j, x in enumerate((a + 0.105, b - 0.105)):
        t = Plane(p.mesh, "Prop" + str(j), p.point(x, 0, 0), p.depth)
        t.solid(
            "bracket",
            OAK,
            Polygon([(0, 0.64), (0, 0.785), (-0.425, 1.055), (-0.578, 1.055)]),
            -0.042,
            0.042,
            (-1, 0.74),
        )
        t.solid(
            "stay",
            OAK,
            Polygon([(0.018, 1.48), (0.018, 1.55), (-0.845, 2.246), (-0.928, 2.222)]),
            -0.029,
            0.029,
            (-1, 0.8),
        )
        if not p.lod:
            canopy.block(
                "hinge" + str(j), IRON, x - 0.03, x + 0.03, -0.05, 0.51, -0.034, -0.023, grain=(0, 1)
            )
            p.block("shoe" + str(j), IRON, x - 0.044, x + 0.044, 1.449, 1.597, -0.041, 0.071)
    p.block("shelf", BOARD, a, b, 1.696, 1.748, 0.58, 1.06)
    if p.lod:
        return

    def tub(x, z, r, h, y):
        for j in range(12):

            def pt(k, height, rad):
                return p.point(x + rad * cos(tau * k / 12), z + height, y + rad * sin(tau * k / 12))

            for k, (u, v, r1, r2) in enumerate(
                [
                    (0, 0.5 * h, r * 0.83, r),
                    (0.5 * h, h, r, r * 0.83),
                    (0.13 * h, 0.21 * h, 0.915 * r, 0.935 * r),
                    (0.77 * h, 0.85 * h, 0.94 * r, 0.919 * r),
                ]
            ):
                p.mesh.face(
                    f"tub{x}/{j}/{k // 2}",
                    # На одну бочку идёт один подбор дуба, разница между клёпками мала.
                    BOARD if k < 2 else IRON,
                    [pt(j, u, r1), pt(j + 1, u, r1), pt(j + 1, v, r2), pt(j, v, r2)],
                    Z,
                    tone=0.94 + 0.097 * sin(j * 2.39 + 5.3 * x) if k < 2 else None,
                )
        p.mesh.face(f"head{x}", BOARD, [pt(j, h, r * 0.83) for j in range(12)], p.u)

    for args in [
        (a + 0.38, 1.126, 0.165, 0.365, -0.23),
        (b - 0.56, 1.126, 0.225, 0.47, 0.23),
        (b - 0.34, 1.748, 0.183, 0.401, 0.818),
        (b - 0.752, 1.748, 0.124, 0.24, 0.77),
    ]:
        tub(*args)
    for i in range(4):
        x = a + 0.35 + i * 0.219
        p.block(f"hook{i}", OAK, x - 0.014, x + 0.014, 2.319, 2.348, 0.534, 1.06)
        for j in range(16):

            def pt(k, y):
                return p.point(x + 0.204 * cos(k * tau / 16), 2.121 + 0.204 * sin(k * tau / 16), y)

            p.mesh.face(
                f"hoop{i}",
                "Oak_Fresh",
                [pt(j, 0.554), pt(j + 1, 0.554), pt(j + 1, 0.581), pt(j, 0.581)],
                p.u,
            )

            def inner(k):
                return p.point(x + 0.19 * cos(k * tau / 16), 2.121 + 0.19 * sin(k * tau / 16), 0.554)

            p.mesh.face(
                f"hoop{i}", "Oak_Fresh", [pt(j, 0.554), pt(j + 1, 0.554), inner(j + 1), inner(j)], p.u
            )


def deck(p, r, datum, jet, centres, continuous=False):
    # Отметка проходит по оси выпущенной балки. Верхняя стена опирается на неё всей толщиной.
    lo, hi = datum - 0.11, datum + 0.11
    if p.lod == 2:
        p.block("tie", OAK, -r, r, lo, hi, -jet, 0.2)
        return
    if p.lod and not jet:
        p.block("flush", OAK, -r, r, lo, hi, d("block"), 0.20)
        return
    last = -r
    for i, x in enumerate(centres):
        a, b = x - 0.084, x + 0.084
        if a - last > 1e-6:
            # У ткача на среднем плане торцы вкладыша закрыты щеками соседних балок.
            back = (
                None
                if p.lod == 1
                and p.mesh.seed in ("house_Parcel", "house_Loom", "house_Herbs", "house_Tow", "house_Hod")
                and i
                else 0.20
            )
            p.block("block" + str(i), OAK, last, a, lo, hi, d("block"), back)
        p.block(f"end{i}", OAK, a, b, lo, hi, -jet + d("tip"), 0.20, end=True, tone=1.18)
        last = b
    if last < r - 1.0e-6:
        p.block("last", OAK, last, r, lo, hi, d("block"), 0.20)


def pair(f, key, l, r, lo, mid, top, legs=(1, -1), width=0.134):
    f.beam("rail_" + key, l, r, mid - 0.064, mid + 0.064)
    for s in legs:
        x = l if s == 1 else r
        for j, (z, t, y, u) in enumerate(
            [(lo, mid - 0.064, mid - 0.226, lo), (mid + 0.064, top, mid + 0.24, top)]
        ):
            f.brace(
                f"lap_{key}{s}/{j}", box(l, z, r, t), (x, y), (x + s * min(0.60, (r - l) * 0.65), u), width
            )


def main_floor(p, r, datum, rear):
    ground = datum - 0.31
    a, b = (1, 2.31) if rear else (0.81, 2.43)
    c, e = (-2.35, -1.16) if rear else (-2.94, -0.84)
    hi = 2.41 if rear else 2.53
    door(p, a, b, hi, not rear, not rear)
    for i, (l, h) in enumerate([(-r, a), (b, r)]):
        base(p, l, h)
        p.block("sill" + str(i), OAK, l, h, 0.36, 0.534, d("plate"), 0.20)
    p.block("head", OAK, -r, r, ground, datum - 0.11, d("plate"), 0.20)
    f = Frame(wall(p) if not (p.lod and rear) else p, box(-r, 0.534, r, ground))
    for i, (l, h) in enumerate(
        [
            (-r, -r + 0.20),
            (c - 0.14, c),
            (e, e + 0.14),
            (-0.05, 0.16),
            (a - 0.166, a),
            (b, b + 0.166),
            (r - 0.2, r),
        ]
    ):
        role = "jamb" if i in (4, 5) and not rear else "stud" if i in (1, 2) else "post"
        f.beam(role + "_" + str(i), l, h, 0.534, ground, True)
        if not rear:
            for z in [1.32, hi + 0.094]:
                peg(p, (l + h) / 2, z, d(role))
    f.beam("door", a, b, 0.534, hi, mat=None)
    f.beam("post_head" if rear else "jamb_head", a, b, hi, hi + 0.19)
    f.beam("rail_sill", c, e, 0.955, 1.10)
    f.beam("shop", c, e, 1.1, 2.52, mat=None)
    f.beam("rail_hatch", c, e, 2.52, 2.674)
    if rear:
        window(p, "yard", c, e, 1.10, 2.52, (165, None) if not p.lod else None, glass=False)
    else:
        stand(p, c, e)
    for i, (l, h) in enumerate(
        [(-r + 0.20, c - 0.14), (e + 0.14, -0.05), (0.16, a - 0.166), (b + 0.166, r - 0.2)]
    ):
        if not p.lod or not rear or i in (0, 3):
            pair(f, str(i), l, h, 0.534, 1.335, ground, [1 if i in (0, 2) else -1], 0.116)
    f.close()


def upper_floor(p, r, datum, rear):
    f = Frame(wall(p) if not (p.lod and rear) else p, box(-r, datum + 0.11, r, 5.92))
    lo, hi = datum + 0.28, 5.74
    f.beam("plate_base", -r, r, datum + 0.11, lo)
    f.beam("plate_top", -r, r, hi, 5.92)
    for i, (l, h) in enumerate([(-r, -r + 0.2), (-0.047, 0.157), (r - 0.2, r)]):
        f.beam("post_" + str(i), l, h, lo, hi, True)
        for z in (4.412, 5.805, 3.476):
            peg(p, (l + h) / 2, z, d("plate") if z != 4.412 else 0)
    for i, (l, h) in enumerate([(-r + 0.2, -0.047), (0.157, r - 0.2)]):
        mid = (l + h) / 2
        w = 0.6 if rear else (0.862 if not i else 0.799)
        a, b = mid - w, mid + w
        f.beam(f"rail_{i}", l, h, 4.36, 4.5)
        f.beam(f"window{i}", a, b, 4.5, hi, mat=None)
        for j, (x, sg) in enumerate([(l, 1), (h, -1)]):
            if rear and p.lod:
                continue
            f.brace(f"lap_{i}{j}", box(l, lo, h, 4.36), (x, 4.259), (x + 0.455 * sg, lo), 0.14)
            f.brace(
                f"lap_high{i}{j}", box(x, 4.5, a if not j else b, hi), (x, 4.612), (x + 0.54 * sg, hi), 0.14
            )
        angles = ((174, 154), (0, 173))[i] if not rear else None
        window(p, str(i), a, b, 4.50, hi, angles, 3 if not i else 2, not rear)
    f.close()


def gable(p, r, lo, top, limit):
    rear = limit < top
    slope = (top - lo) / r
    apex = top - 0.153 * hypot(1, slope)

    def x(z):
        return (apex - z) / slope

    def band(z, t):
        return Polygon([(-x(z), z), (x(z), z), (x(t), t), (-x(t), t)])

    shape = Polygon([(-r, lo), (r, lo), (0, top)]).intersection(box(-r, lo, r, limit))
    f = Frame(p if p.lod else wall(p), shape)
    for s in (-1, 1):
        f.add(f"post_rafter{s}", Polygon([(s * r, lo), (0, top), (0, apex), (s * x(lo), lo)]), (-s, slope))
    f.add("plate_collar", band(8.46, 8.64))
    f.beam("post_middle", -0.07, 0.07, lo, 8.46, True)
    if rear and p.lod:
        f.beam("post_top", -0.07, 0.07, 8.64, limit, True)
        f.close()
        return
    for s, mid in [(-1, -0.93), (1, 1.24)]:
        a, b = mid - 0.401, mid + 0.401
        f.add(f"rail_{s}", band(6.91, 7.05).intersection(box(0.07 * s, 6.91, r * s, 7.05)))
        f.beam(f"window{s}", a, b, 7.05, 8.46, mat=None)
        window(
            p,
            str(s),
            a,
            b,
            7.05,
            8.46,
            None if rear or p.lod else ((158, None) if s == -1 else (None, 172)),
            2,
            False,
        )
        f.brace(
            f"lap_knee{s}", box(s * 0.07, lo, s * 1.35, 6.91), (s * 0.07, 6.819), (s * 0.493, lo), 0.132
        )
        f.brace(
            f"lap_head{s}",
            box(s * 0.07, 7.05, b if s == -1 else a, 8.46),
            (s * 0.07, 7.34),
            (s * (0.441 if s < 0 else 0.60), 8.46),
            0.123,
        )
        if not p.lod:
            f.beam(f"post_foot{s}", *sorted([s * 1.887, s * 2.045]), lo, 6.91, True)
            f.add(
                f"post_stud{s}",
                box(1.887 * s, 7.05, 2.045 * s, 8.46).intersection(band(7.05, 8.46)),
                (0, 1),
            )
            f.brace(
                f"lap_toe{s}", box(s * 1.887, lo, s * 1.08, 6.91), (s * 1.887, 6.70), (s * 1.46, lo), 0.133
            )
            f.brace(
                f"lap_side{s}",
                band(lo, 6.91).intersection(box(s * 2.045, lo, s * r, 6.91)),
                (s * 2.045, 6.82),
                (s * 2.80, lo),
                0.145,
            )
    if rear:
        f.beam("post_top", -0.07, 0.07, 8.64, limit, True)
    else:
        f.beam("post_top", -0.07, 0.07, 8.64, 9.564, True)
        f.add("rail_top", band(9.564, 9.70))
        f.beam("high", -0.498, 0.498, 9.7, 10.62, mat=None)
        window(p, "top", -0.498, 0.498, 9.7, 10.62, None, 2, True)
        f.add("plate_upper", band(10.62, 10.755))
        f.add("rail_smoke", band(11.45, 11.56))
        vent = Polygon([(-x(11.56), 11.56), (x(11.56), 11.56), (0, apex)])
        f.add("smoke", vent, mat=None)
        # Открытый треугольник. В глубине видна нижняя сторона вытяжного короба.
        p.solid("hood", OAK, vent, 0.24, None if p.lod else 0.285, grain=(0, 1), tone=0.7)
        for u, v in zip(vent.exterior.coords, list(vent.exterior.coords)[1:]):
            p.mesh.face(
                "throat", OAK, [p.point(*u, 0), p.point(*v, 0), p.point(*v, 0.24), p.point(*u, 0.24)], p.u
            )
    f.close()


def side(p, l, h, datum, eave, jet, gate=False):
    # Наружная стена между торцами двух угловых стоек.
    if gate:
        a, b = -8.25, -4.88
        door(p, a, b, datum - 0.52, True)
        spans = [(l, a), (b, h)]
    else:
        spans = [(l, h)]
    for i, (u, v) in enumerate(spans):
        base(p, u, v)
        p.block(f"sill{i}", OAK, u, v, 0.36, 0.534, d("plate"), 0.20)
    p.block("tie", OAK, l, h, datum - 0.31, datum + 0.11, d("plate"), 0.20)
    for k, (u, v, z, t) in enumerate(
        [
            (l, h, 0.534, datum - 0.31),
            (l - jet if p.u[1] > 0 else l, h if p.u[1] > 0 else h + jet, datum + 0.11, eave),
        ]
    ):
        f = Frame(wall(p) if not p.lod else p, box(u, z, v, t))
        if k:
            f.beam("plate_base", u, v, z, z + 0.17)
            z += 0.17
            f.beam("plate_cap", u, v, t - 0.18, t)
            t -= 0.18
        posts = [a - 0.1, b + 0.1] if gate else [u + (v - u) * i / 3 for i in [1, 2]]
        for j, x in enumerate(posts):
            f.beam(f"post_{j}", x - 0.1, x + 0.1, z, t, True)
        for j, (aa, bb) in enumerate(
            [(u, posts[0] - 0.1), (posts[0] + 0.1, posts[1] - 0.1), (posts[1] + 0.1, v)]
        ):
            if gate and not k and j == 1:
                f.beam("opening", aa, bb, z, datum - 0.52, mat=None)
                f.beam("jamb_lintel", aa, bb, datum - 0.52, t)
                continue
            mid = (aa + bb) / 2
            f.beam(f"stud_{j}", mid - 0.071, mid + 0.071, z, t, True)
            for m, (x, y) in enumerate([(aa, mid - 0.071), (mid + 0.071, bb)]):
                if p.lod:
                    f.beam(f"rail_{j}{m}", x, y, (z + t) / 2 - 0.06, (z + t) / 2 + 0.06)
                else:
                    pair(f, f"{j}{m}", x, y, z, (z + t) / 2, t, [1 if not m else -1])
        f.close()


def cover(m, r, depth, eave, top, jet, hip=0, eaves_mm=(256, 256), front_cut=None):
    slope = (top - eave) / r
    first = -jet - (0.084 if hip and m.seed == "house_Flail" else 0.344)
    # Узкая задняя кромка Flail оставляет прежнюю кровлю Spun свободной.
    last = depth + (0.084 if not hip and m.seed == "house_Flail" else 0.27)
    end = depth - hip if hip else last
    run = (last - end) * 1.53 / slope

    def skin_face(name, material, points, u):
        # При подгонке к трапеции излом начинается за передней стеной.
        # Делим скат, подшивку и торец в том же сечении до триангуляции,
        # иначе диагональ уводит край ската от верхней кромки щипца.
        if front_cut is None:
            return m.face(name, material, points, u)
        cut = front_cut
        for sign in (-1, 1):
            polygon = []
            for a, b in zip(points, points[1:] + points[:1]):
                if sign * (a[1] - cut) >= 0:
                    polygon.append(a)
                if (a[1] - cut) * (b[1] - cut) < 0:
                    polygon.append(a + (b - a) * ((cut - a[1]) / (b[1] - a[1])))
            if len(polygon) >= 3:
                m.face(name, material, polygon, u)

    def roofskin(points, u):
        skin = [a + 0.155 * Z for a in points]
        skin_face("tiles", TILE, skin, u)
        skin_face("soffit", OAK, points[::-1], u)
        for i, j in zip(range(len(points)), list(range(1, len(points))) + [0]):
            if points[i][0] == points[j][0] == 0 or (
                points[i][1] != points[j][1] and min(points[i][1], points[j][1]) >= end
            ):
                continue
            skin_face("verge", TILE, [points[i], points[j], skin[j], skin[i]], u)

    for s in (-1, 1):
        # При полувальме готовую крышу разворачиваем к улице на 180°.
        overhang = eaves_mm[int((s if not hip else -s) > 0)] / 1000

        def pt(x, y):
            return np.array([s * x, y, top - slope * x])

        coords = [pt(0, first), pt(r + overhang, first), pt(r + overhang, last)]
        if hip:
            coords.append(pt(run, last))
        roofskin((coords + [pt(0, end)])[::s], s * Y)
        if m.lod == 2:
            continue
        for y in [first + (0.052 if m.seed == "house_Bantam" else 0.082), last - 0.07]:
            edge = Plane(m, "verge", (0, y, 0), X)
            x0 = run if y > 0 else 0
            edge.solid(
                "barge" + str(s),
                OAK,
                Polygon(
                    [
                        (s * x, top - slope * x + z)
                        for x, z in [(x0, 0), (r + overhang, 0), (r + overhang, -0.183), (x0, -0.183)]
                    ]
                ),
                -0.052,
                0.052,
                (s, -slope),
            )
        if not m.lod:
            # В тесном промежутке между домами стропила заканчиваются на обвязке.
            # За плоскость стены выходят только настил и черепица.
            if overhang <= 0.10:
                continue
            for i, y in enumerate(np.arange(first + 0.46, last - 0.25, 0.755)):
                x0 = r - 0.04
                Plane(m, "tail", (0, y, 0), X).solid(
                    str(i),
                    OAK,
                    Polygon(
                        [
                            (s * x, top - slope * x + z)
                            for x, z in [
                                (x0, 0),
                                (r + overhang - 0.036, 0),
                                (r + overhang - 0.036, -0.159),
                                (x0, -0.159),
                            ]
                        ]
                    ),
                    -0.066,
                    0.066,
                    (s, -slope),
                )
    if hip:
        roofskin([pt(0, end), pt(run, last), np.array([-run, last, top - slope * run])], -X)
    if m.lod == 2:
        return
    ridge = Plane(m, "ridge", (0, first, top), X)
    n = 1 if m.lod else round((end - first) / 0.508)
    for i in range(n):
        low = (end - first) * i / n
        ridge.solid(
            str(i),
            TILE,
            Polygon([(-0.156, -0.087), (-0.138, 0.127), (0, 0.369), (0.138, 0.127), (0.156, -0.087)]),
            low,
            (end - first) * (i + 1) / n,
            end=True,
        )


def assemble(m, spec, corners):
    from neighbours import elevation, fit, loft, long_wall
    from remote import far

    r, depth = corners[1, 0], corners[2:, 1].mean()
    datum, jet = spec["datum"], spec["jetty"]
    eave, hip = spec["eave"] + spec.get("attic_storey", 0), spec["hip"]
    measured = spec["layout"] == "survey"
    regular = spec["layout"] == "bays"
    early = spec["frame_type"] == "continuous"
    top = spec["ridge"] if measured else eave + spec["pitch"] * r
    m.quoin_radius = r if spec.get("quoins") or spec.get("bonded_base") else 0
    m.broad = spec["finish"] == "broad"
    if (
        ("door_fraction" in spec and (spec["asset"] != "Strap" or m.lod != 2))
        or (spec.get("attic_ends") and spec["floors"] > 1 and r > 5)
        or spec["asset"]
        in (
            "Hide",
            "Loom",
            "Dayman",
            "Herbs",
            "Tow",
            "Hod",
            "Sheaf",
            "Prune",
            "Twig",
            "Taper",
            "Cress",
            "Cot",
            "Girdle",
            "Stitch",
        )
    ):
        # Широкое основание закрыто глинобитным полом на уровне земли.
        m.part = "Ground"
        m.face(
            "floor",
            OAK,
            [np.array([x, y, -0.10]) for x, y in [(-r, 0), (r, 0), (r, depth), (-r, depth)]],
            X,
        )
    if regular:
        import bays

        m.rain = spec["rain"]
        m.deep_plot = spec.get("street_card") == 6
        if m.deep_plot:
            m.lime_age = max(0.08, min(0.69, (1513 - spec["years"]["alteration"]) * 0.019))
        m.joinery = 1.038 + 0.011 * (spec["seed"] % 11)

    def gable_end(p, rear):
        limit = top - hip * 1.53 if rear == (measured or spec.get("rear_hip", False)) else top
        if regular and spec["front"] == "eaves":
            return
        if measured:
            gable(p, r, eave, top, limit)
        elif regular:
            bays.attic(p, r, eave, top, limit, spec, rear)
            if not rear and (spec.get("street_card") == 1 or spec["asset"] == "Chaff") and spec["gable"] != "blind":
                from merchant import winch

                winch(p, spec["loft"][0], eave + spec["loft"][3] + 0.025)
        else:
            loft(p, r, eave, top, limit, early, rear)

    if spec["asset"] == "Draper":
        from draper import build as corner

        return corner(m, spec, corners, gable_end)
    if m.lod == 2:
        if regular:
            bays.distant(m, spec, r, depth, gable_end)
        else:
            far(
                m,
                r,
                depth,
                datum,
                eave,
                top,
                jet,
                hip if measured else 0,
                spec["entry"],
                spec["light"],
                spec["far_upper"],
                custom=None if measured else gable_end,
            )
            if measured:
                return
    else:
        for rear in [False, True]:
            s = -1 if rear else 1
            p = Plane(m, "yard" if rear else "front", (0, depth if rear else 0, 0), s * X)
            m.part = "Yard" if rear else "Street"
            over = 0 if rear else jet
            if measured:
                main_floor(p, r, datum, rear)
                deck(p, r, datum, over, np.linspace(-3.68, 3.68, 11))
                up = Plane(m, p.name + "upper", p.point(0, 0, -over), p.u)
                upper_floor(up, r, datum, rear)
            elif regular:
                up = bays.front(p, r, spec, over, rear)
            else:
                up = elevation(p, r, datum, eave, over, early, rear, spec)
            m.part += "Gable"
            gable_end(up, rear)
            m.part = "East" if rear else "West"
            flank = Plane(m, m.part, (s * r, 0, 0), s * Y)
            ends = sorted((s * 0.2, s * (depth - 0.2)))
            if measured:
                side(flank, *ends, datum, eave, jet, rear)
            elif regular:
                bays.flank(flank, *ends, spec)
            else:
                long_wall(m, flank, *ends, datum, eave, jet, early)

    if spec.get("attic_storey"):
        from merchant import storey

        storey(m, spec, r, depth)
    if regular and spec["front"] == "eaves":
        from eaves import LongRoof
        from fixtures import screens

        from close_row import head_plan, rebate, stop_ends

        if spec.get("return_step"):
            rebate(m, spec, r)
        if step := spec.get("head_step"):
            # Только верхняя обвязка и щипец уступают скату соседнего дома.
            rebate(m, dict(spec, return_step=step, datum=eave - .065), r)
        fit(m, corners, False, "jamb" if spec.get("street_card") == 2 or spec.get("quoins") else "eaves")
        if "common_arch" in spec:
            from common_arch import interior

            interior(m, spec)
        if spec.get("abut"):
            from close_row import seams, flashing, cladding

            seams(m, spec, corners)
            flashing(m, spec, corners)
            cladding(m, spec, corners)
        if spec.get("abut") or step:
            stop_ends(m, spec, corners)
        head = dict(spec, return_step=step) if step else spec
        LongRoof(dict(spec, eave=eave), head_plan(head, corners)).build(m, spec)
        screens(m, spec)
        return
    m.part = "Roof"
    start = len(m.faces)
    if measured:
        return cover(m, r, depth, eave, top, jet, hip)
    if spec.get("rear_hip"):
        # У сыровара полувальма во двор. Учитываем вынос только спереди.
        cover(m, r, depth, eave, top, jet, hip, spec.get("eaves_mm", (256, 256))[::-1])
    else:
        cover(
            m, r, depth + jet, eave, top, 0, hip, spec.get("eaves_mm", (256, 256)),
            front_cut={"Rushlight": depth - 0.20, "Bantam": 0.20, "Herbpot": 0.20}.get(spec["asset"]),
        )
    if spec.get("slope_patch"):
        from eaves import LongRoof, unit

        # Вдоль правого карниза ось Y. Подводим подложку к лицу старой черепицы.
        rise = unit(-X + Z * ((top-eave) / r))
        origin = r*X + 1.3*Y + (eave+.155)*Z + .63*rise - np.cross(Y, rise)*.083
        LongRoof.new_tiles(m, origin, Y, rise, [3, 5, 4, 3])
    if hip and not spec.get("rear_hip"):
        # Полувальма на уличном конце крыши, край в плоскости верхних стоек.
        turn = np.array([-1.0, -1.0, 1.0])
        for i in range(start, len(m.faces)):
            part, mat, pts, grain, *data, center = m.faces[i]
            m.faces[i] = (part, mat, pts * turn + depth * Y, grain * turn, *data, center * turn + depth * Y)
    if regular:
        bays.smoke(m, spec, r, depth, top)
        if spec["asset"] in ("Whorl", "Buckle", "Rushlight", "Cleatpin") and m.lod != 2:
            # Под свесом торец стропильной ноги садится на продольный брус.
            m.part = "Plate"
            for k in (-1, 1):
                p = Plane(m, "wallplate", (k * r, 0, 0), k * Y)
                p.block(
                    "edge", OAK, *sorted((-jet * k, depth * k)), eave - 0.324, eave - 0.15, -0.093, 0.045
                )
    fit(
        m,
        corners,
        spec["roof"] == "shingle",
        "jamb"
        if spec.get("street_card") == 2
        or spec.get("quoins")
        or (spec["asset"] in ("Sill", "Page", "Bearer") and m.lod != 2)
        else "straight"
        if spec.get("street_card") == 6
        else spec["gable"]
        if regular and spec["gable"] in ("double", "blind", "side")
        else False,
    )
    if "common_arch" in spec:
        from common_arch import interior

        interior(m, spec)
    if regular:
        from fixtures import screens

        screens(m, spec)


def build(out, name):
    import os

    os.environ["HOUSE_WORK"] = str(out.parent)
    from passport import read

    spec, corners = read(name)
    if spec["layout"] == "burg":
        from burg import probes

        probes(spec, out)
    elif spec.get("houses"):
        from courtyard import probes

        probes(spec, out)
    elif spec["layout"] == "bays":
        from bays import probes

        probes(spec, corners[1, 0], out)
    spec.update(asset=name, source=f"art/buergerhaeuser/relief/{name}.blend", scene=name)
    if "common_arch" in spec:
        from common_arch import collision

        np.save(out / (name + ".col.npy"), collision(spec))
    if spec.get("yard_work") in ("stairs","lean_to") or "wicket" in spec:
        from yardwork import collision

        np.save(out / (name + ".col.npy"), collision(spec))
    np.save(out / (name + ".npy"), np.array(corners))
    for ext in (".pose", ".json"):
        (out / (name + ext)).write_text(json.dumps(spec, indent=2) + "\n")
    for lod in range(3):
        from finish import Timber

        m = Timber(lod, "house_" + name)
        # Оттенок обжига на всё поле, включая дальнюю модель.
        # Возраст, мох и отдельные замены остаются у шейдера D45.
        m.tile_firing = spec.get("tile_firing")
        m.clean_cut = True
        m.omit_hidden = lod == 1
        if spec["layout"] == "burg":
            from burg import build_pair

            build_pair(m, spec, corners)
        elif spec.get("houses"):
            from courtyard import compound

            compound(m, spec)
        else:
            assemble(m, spec, corners)
        # Две встречные грани на одной и той же плоскости контакта скрыты.
        if spec.get("quoins") or name == "Pressing":
            from alley import mend_fields

            mend_fields(m)
        from contact import joint_faces

        from rebates import returns

        m.faces = joint_faces(m.faces)
        if name == "Clasp" and lod == 1:
            # Освобождаем место под щёки стоек за счёт подошвы глубоко под землёй.
            m.faces = [f for f in m.faces if f[2][:, 2].max() >= -1.5]
        returns(m, spec)
        if "wicket" in spec:
            import wicket

            wicket.build(m, spec)
        path = out / f"{name}{lod}.npz"
        m.save(path, m.weather)
        if name in ("BurgAcht", "Draper") or spec.get("stone_ground"):
            from merchandise import limestone

            limestone(path, lod, bare_flue=bool(spec.get("chimney")))


if __name__ == "__main__":
    for name in sys.argv[2:]:
        build(Path(sys.argv[1]), name)
