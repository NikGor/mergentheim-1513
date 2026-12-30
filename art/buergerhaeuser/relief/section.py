"""Разрез Б из общего справочника D37. Глубина Plane положительна внутрь."""

import sys
from pathlib import Path
from math import cos, sin, tau
import numpy as np
from shapely import Polygon, box as box, get_parts, Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [
    str(HERE.parent / "konstruktor"),
    str(ROOT / ".agents/skills/fachwerk-construction/scripts"),
]
from frame import (
    Plane,
    Frame as Frame,
    Mesh as Mesh,
    X as X,
    Y as Y,
    Z as Z,
    OAK,
    BOARD,
    IRON,
    GLASS as GLASS,
    LIME,
    STONE,
    TILE as TILE,
    outline as outline,
)
from wandprofil import level
from joinery import shutter


def d(role):
    return -level(role)


class Section(Plane):
    """Те же запилы Frame на всю толщину. Лицо детали задаёт роль до первой цифры."""

    def solid(self, name, mat, shape, depth, back, grain=(1, 0), bevel=0, **kw):
        if shape.geom_type == "MultiPolygon":
            for piece in get_parts(shape):
                self.solid(name, mat, piece, depth, back, grain, bevel, **kw)
            return
        if self.lod == 2:
            return super().solid(name, mat, shape, depth, None, grain)
        if mat == LIME:
            start = len(self.mesh.faces)
            self.panel(name, shape, "B")

            # В узком месте затирка выступает перед тонким ригелем. Оставить обе
            # грани торца, если с ним соприкасается утопленная заготовка.
            def visible(face):
                xyz = face[2] - self.o
                z = xyz @ self.depth
                if z.max() < 0.1:
                    return True
                if (
                    z.min() > 0.19
                    and (xyz @ self.v).min() >= getattr(self, "inner_lime", float("inf")) - 0.001
                ):
                    return True
                if z.min() > 0.01:
                    return False
                uv = np.column_stack([xyz @ self.u, xyz @ self.v])
                point = Point((uv.min(0) + uv.max(0)) / 2)
                return any(g.distance(point) < 1.0e-6 for g in getattr(self, "recesses", []))

            self.mesh.faces[start:] = [face for face in self.mesh.faces[start:] if visible(face)]

            return
        role = name.split("_")[0]
        if role in ("rail", "post", "plate", "jamb", "stud", "lap", "tenon"):
            depth = d(role)
        if depth > 0:
            if not hasattr(self, "recesses"):
                self.recesses = []
            self.recesses.append(shape)
        start = len(self.mesh.faces)
        super().solid(name, mat, shape, depth, back, grain, 0, **dict(kw, inside=False))
        # У массивных узлов амбара оставляем внутреннюю пласть до самого запила.
        if name.startswith(getattr(self, "keep_back", ())):
            return
        # Снаружи видны торцы и щёки, задняя пласть остаётся в закрытом объёме.
        self.mesh.faces[start:] = [
            face for face in self.mesh.faces[start:] if ((face[2] - self.o) @ self.depth).min() < 0.19
        ]


def wall(p):
    return Section(p.mesh, p.name, p.o, p.u)


def cut(p, key, a, b, path, mat):
    # Продольное тело из поперечного сечения, включая оба скоса.
    t = Plane(p.mesh, p.name + key, p.point(a, 0, 0), p.depth)
    t.solid("profile", mat, Polygon(path), a - b, 0, end=True)


def base(p, a, b):
    if p.lod == 2:
        p.block("base", OAK, a, b, -1.56, 0.36, 0, None)
        return
    if p.lod:
        p.block("foot", STONE, a, b, -1.56, 0.212, d("foot"), 0.20)
        p.block("top", STONE, a, b, 0.212, 0.36, d("plinth"), 0.20)
        return
    if p.name == "front" or (p.name == "yard" and getattr(p.mesh, "quoin_radius", 0)):
        from footing import courses

        return courses(p, a, b)
    cut(
        p,
        "base",
        a,
        b,
        [
            (0.20, -1.56),
            (d("foot"), -1.56),
            (d("foot"), 0.205),
            (d("plinth"), 0.222),
            (d("plinth"), 0.342),
            (d("plate"), 0.36),
            (0.20, 0.36),
        ],
        STONE,
    )


def peg(p, x, z, depth=0):
    if p.lod or p.name.startswith("yard"):
        return
    g = Polygon([(x + 0.014 * cos(i * tau / 7), z + 0.014 * sin(i * tau / 7)) for i in range(7)])
    p.solid(f"pin{x}/{z}", "Oak_Fresh", g, depth - 0.008, depth + 0.005, end=True)


def dutch_top(p, a, b, hi, t):
    """Верхняя половина над закрытой дверцей повёрнута на 78° внутрь."""
    split = 1.264
    wall = 1.234
    p.block("interior", OAK if p.lod else "Dark", a, b, split, hi, wall, None)
    p.block("cap", OAK, a, b, split - 0.042, split, t - 0.017, 0.202)
    # Верх, низ и щеки ниши вплотную к четверти. На среднем уровне
    # остаются обе половины и вся глубина короба.
    for i, (u, v) in enumerate(
        [((a, split), (b, split)), ((b, split), (b, hi)), ((b, hi), (a, hi)), ((a, hi), (a, split))]
    ):
        lip = 0.18 if p.mesh.seed in ("house_Awl", "house_Plane") else 0.20
        points = [p.point(*u, lip), p.point(*u, wall), p.point(*v, wall), p.point(*v, lip)]
        p.mesh.face(f"reveal{i}", OAK, points[::-1], p.depth)
    theta = 78 * tau / 360
    span = b - a - 0.054
    pivot = b - 0.027
    # В закрытом положении лицевая пласть на той же глубине, что и нижняя.
    # Четверть 25 мм, толщина 54 мм, ось по внутреннему ребру.
    q = Plane(p.mesh, "inward", p.point(pivot, 0, t + 0.054), -cos(theta) * p.u + sin(theta) * p.depth)
    for angle in np.linspace(0, theta, 79):
        assert pivot - span * cos(angle) - 0.054 * sin(angle) > a + 0.025
        assert t + 0.054 + span * sin(angle) < 1.123
    if p.lod:
        q.block("upper", OAK, 0, span, split + 0.025, hi - 0.025, 0, None, grain=(0, 1))
    else:
        for i in range(5):
            q.block(
                f"upper{i}",
                OAK,
                span * i / 5,
                span * (i + 1) / 5,
                split + 0.025,
                hi - 0.025,
                0,
                0.054,
                grain=(0, 1),
            )
        for i, z in enumerate([split + 0.197, hi - 0.195]):
            q.block(f"strap{i}", IRON, 0, 0.57, z - 0.022, z + 0.022, 0.054, 0.067)
            p.block(f"pin{i}", IRON, b - 0.048, b - 0.011, z - 0.041, z + 0.041, t + 0.035, t + 0.073)
        # В глубине за дугой створки лежат деревянные плашки.
        p.block("shelf", OAK, a, b, 1.598, 1.645, 1.123, wall)
        for i in range(2):
            p.block(
                f"slat{i}",
                "Oak_Fresh",
                a + 0.08 + 0.012 * i,
                a + 0.397 - 0.011 * i,
                1.645 + 0.059 * i,
                1.704 + 0.059 * i,
                1.129 + 0.017 * i,
                wall,
            )
    return split - 0.042


def door(p, a, b, hi, double=False, workshop=False, step=0.076, dutch=False, shoulder=0.09,
         pivot=False):
    if p.lod == 2:
        p.block("gate", OAK, a, b, -1.56, hi, 0, None, grain=(0, 1))
        return
    lo = min(0.156, step + 0.088)
    t = d("gate" if double else "door") + (0.007 if dutch else 0)
    p.block("threshold", STONE, a, b, -1.56, lo, d("threshold"), 0.20)
    p.block("step", STONE, a - shoulder, b + shoulder, -0.18, step, -0.577, d("threshold"))
    for i, (x, sg) in enumerate([(a, 1), (b, -1)]):
        p.block(
            "stop" + str(i),
            OAK,
            *sorted((x, x + sg * 0.025)),
            lo,
            hi,
            d("stop" if double else "doorstop"),
            t,
            grain=(0, 1),
        )
        if double and not p.lod:
            p.solid(
                "knee" + str(i),
                OAK,
                Polygon([(x, hi), (x + sg * 0.28, hi), (x, hi - 0.28)]),
                0.012,
                0.079,
                (sg, 1),
            )
    p.block("stopH", OAK, a + 0.025, b - 0.025, hi - 0.025, hi, t - 0.032, t)
    if dutch:
        hi = dutch_top(p, a, b, hi, t)
    if p.lod:
        p.block("door", BOARD, a, b, lo, hi, t, None, grain=(0, 1))
        if double:
            p.block(
                "meeting",
                BOARD,
                (a + b) / 2 - 0.02,
                (a + b) / 2 + 0.02,
                lo,
                hi - 0.03,
                t - 0.017,
                t,
                grain=(0, 1),
            )
        return
    from finish import nail, plank

    count = 2 if double else 1
    w = (b - a) / count
    for i in range(count):
        x = a + i * w
        p.block(
            "inside" + str(i),
            "Dark" if dutch else BOARD,
            x,
            x + w,
            lo,
            hi,
            t + 0.024,
            0.20,
            grain=(0, 1),
            tone=0.73,
        )
        n = round(w / 0.165)
        side = 1 if double and not i else -1
        left = x + 0.027 if side == 1 else x + w - 0.027
        tip = left + side * w * 0.67
        if pivot:
            # Пятник зажат между порогом и пятой поворотной стойки.
            # Верхний шип входит в обойму под притолокой.
            assert double
            axis = left + side * .06
            for z in (lo, hi - .047):
                p.block("cup", IRON, axis - .071, axis + .071, z, z + .047, t - .117, t)
            p.block("heel", OAK, axis - .048, axis + .048, lo + .09, hi - .09,
                    t - .094, t, grain=(0, 1))
            for z in (lo + .044, hi - .093):
                p.block("pintle", IRON, axis - .024, axis + .024, z, z + .049,
                        t - .073, t - .025, grain=(0, 1))
            left = axis + side * .048
        studs = [
            (left + (tip - left) * (0.12 + 0.37 * k), z) for k in range(3) for z in (lo + 0.29, hi - 0.354)
        ]
        cuts = [x] + [x + w * (j + 0.091 * sin(13 * i + 7 * j)) / n for j in range(1, n)] + [x + w]
        gap = 0.005 if dutch else 0.002
        for j in range(n):
            repair = workshop and i and j == n - 2 and not p.lod
            plank(
                p,
                f"leaf{i}/{j}",
                cuts[j] + gap,
                cuts[j + 1] - gap,
                lo + 0.006,
                hi - 0.005,
                t,
                repair,
                [0.69, 1.09, 0.77, 1.23, 0.84, 1.02][j]
                if dutch
                else 1.206
                if repair
                else 0.75 + 0.071 * ((j * 2 + 3 * i) % 6),
                studs if p.name == "front" else [],
            )
        for k, (u, z) in enumerate(studs):
            nail(p, f"nail{i}/{k}", u, z, t - 0.014)
        for z in [lo + 0.29, hi - 0.354]:
            p.solid(
                f"strap{i}/{z}",
                IRON,
                Polygon(
                    [
                        (left, z - 0.032),
                        (tip, z - 0.014),
                        (tip + side * 0.037, z),
                        (tip, z + 0.014),
                        (left, z + 0.032),
                    ]
                ),
                t - 0.014,
                t,
            )
            if not pivot:
                p.block(
                    f"eye{i}/{z}", IRON, left - 0.016, left + 0.016, z - 0.053, z + 0.059, t - 0.038, t + 0.003
                )

    if double:
        mid = (a + b) / 2
        p.block(
            "meeting", BOARD, mid - 0.021, mid + 0.021, lo + 0.01, hi - 0.027, t - 0.017, t, grain=(0, 1)
        )
    if dutch:
        p = Plane(p.mesh, p.name, p.point(0, -0.157, 0), p.u)
    x = a + w - 0.18 if double else a + 0.18
    p.solid(
        "lock", IRON, Polygon([(x - 0.055, 1.14), (x, 1.24), (x + 0.055, 1.14), (x, 1.025)]), t - 0.015, t
    )
    p.block("loop", IRON, x - 0.014, x + 0.014, 1.118, 1.166, t - 0.076, t - 0.012)

    def ring(i, j):
        r = 0.074 + 0.013 * cos(tau * j / 5)
        return p.point(
            x + r * cos(tau * i / 16), 1.072 + r * sin(tau * i / 16), t - 0.065 + 0.013 * sin(tau * j / 5)
        )

    for u, z in [(x, 1.197), (x, 1.071)]:
        nail(p, "lockRivet", u, z, t - 0.015, 0.011)
    if workshop:
        p.solid(
            "escutcheon",
            IRON,
            Polygon(
                [
                    (x - 0.034, 0.912),
                    (x - 0.044, 0.962),
                    (x, 1.03),
                    (x + 0.044, 0.962),
                    (x + 0.034, 0.912),
                    (x, 0.896),
                ]
            ),
            t - 0.014,
            t,
        )
        p.block("slot", "Dark", x - 0.007, x + 0.007, 0.931, 0.974, t - 0.016, t - 0.014)
    for i in range(16):
        for j in range(5):
            p.mesh.face("pull", IRON, [ring(i, j), ring(i, j + 1), ring(i + 1, j + 1), ring(i + 1, j)], p.u)


def window(p, key, a, b, lo, hi, angles=None, lights=2, glass=True, *, summer=False):
    p = Plane(p.mesh, p.name + key, p.o, p.u)
    if p.lod == 2:
        p.block("window", OAK, a, b, lo, hi, 0, None, grain=(0, 1), tone=0.72)
        return
    # Косяки входят в проём, наружу выходит только плечо.
    if p.lod and not glass and not summer and not (hasattr(p.mesh, "rain") and p.name.startswith("front")):
        p.block("board", BOARD, a, b, lo, hi, 0.145, None, grain=(0, 1))
        return
    cut(
        p,
        "sill",
        a - 0.045,
        b + 0.045,
        [
            (d("sill"), lo + 0.003),
            (d("sill"), lo + 0.055),
            (0.06, lo + 0.083),
            (0.2, lo + 0.083),
            (0.2, lo),
            (0, lo),
        ],
        OAK,
    )
    for i, x in enumerate((a, b - 0.067)):
        p.block(f"case{i}", OAK, x, x + 0.067, lo + 0.058, hi, d("frame"), 0.2, grain=(0, 1))
    p.block("lintel", OAK, a + 0.067, b - 0.067, hi - 0.073, hi, d("frame"), 0.2)
    a += 0.067
    b -= 0.067
    lo += 0.08
    hi -= 0.073
    if glass:
        from finish import glazing

        if p.mesh.seed == "house_Sack":
            # Правый свет закрыт щитом до фрамуги, над ним ещё один ряд ромбов.
            lights = 4
            x = b - (b - a) / lights
            glazing(p, a, x, lo, hi)
            glazing(p, x, b, hi - 0.32, hi)
            p.block("lining", BOARD, x, b, lo, hi - 0.32, 0.145, None, grain=(0, 1))
            if not p.lod:
                for i in range(3):
                    u = x + i * (b - x) / 3
                    p.block(
                        "board" + str(i),
                        BOARD,
                        u + 0.003,
                        u + (b - x) / 3 - 0.003,
                        lo,
                        hi - 0.32,
                        0.012,
                        0.048,
                        grain=(0, 1),
                        tone=0.85 + i * 0.11,
                    )
                for i, z in enumerate([lo + 0.138, hi - 0.511]):
                    p.block("strap" + str(i), IRON, b - 0.37, b + 0.047, z, z + 0.034, -0.006, 0.012)
        elif lights == 3:
            # Летом один нижний свет открыт внутрь. Уходящий в комнату
            # переплёт виден за четвертью, верхняя фрамуга остаётся на месте.
            x = a + (b - a) / lights
            glazing(p, x, b, lo, hi)
            glazing(p, a, x, hi - 0.31, hi)
            if p.lod:
                p.block("shade", OAK, a, x, lo, hi - 0.31, d("pane"), None, grain=(0, 1), tone=0.69)
            else:
                p.block("shade", "Dark", a, x, lo, hi - 0.31, 0.582, 0.59)
                for k, u in enumerate([a, x - 0.025]):
                    p.block("reveal" + str(k), OAK, u, u + 0.025, lo, hi - 0.31, 0.149, 0.584, grain=(0, 1))
                for k, z in enumerate([lo, hi - 0.338]):
                    p.block("return" + str(k), OAK, a, x, z, z + 0.028, 0.149, 0.584)
                p.block("stay", OAK, a + 0.128, a + 0.164, lo, hi - 0.31, 0.454, 0.48, grain=(0, 1))
                for k in range(16):

                    def pt(j, r):
                        return p.point(
                            a + 0.29 + r * cos(tau * j / 16), lo + 0.38 + r * sin(tau * j / 16), 0.313
                        )

                    p.mesh.face(
                        "rim",
                        OAK,
                        [pt(k, 0.174), pt(k + 1, 0.174), pt(k + 1, 0.156), pt(k, 0.156)],
                        p.u,
                        tone=1.19,
                    )
                p.block("rack", OAK, a + 0.278, a + 0.302, lo + 0.524, lo + 0.554, 0.305, 0.584)
        else:
            # Край стекла сидит в четверти, в том числе у косого пролёта.
            rebate = 0.009 if p.mesh.seed == "house_Stirrup" else 0.0
            glazing(p, a - rebate, b + rebate, lo, hi)
        p.block("cross", OAK, a, b, hi - 0.32, hi - 0.264, d("bar") - 0.005, 0.15)
        half = 0.042 if p.mesh.seed == "house_Sack" else 0.023
        for j in range(1, lights):
            x = a + j * (b - a) / lights
            for k, (l, h) in enumerate(((lo, hi - 0.32), (hi - 0.264, hi))):
                p.block(f"light{j}/{k}", OAK, x - half, x + half, l, h, d("bar"), 0.15, grain=(0, 1))
    elif summer:
        # Коробка за переплётом открыта внутрь. Дальний откос прячется
        # за плечом косяка, чтобы при взгляде снизу не было видно небо.
        depth = .46 if not p.lod else .182
        lip = .012 if not p.lod else .067
        p.block("shade", OAK if p.lod else "Dark", a-lip, b+lip, lo-lip, hi+lip, depth, None, tone=.69 if p.lod else .76)
        if not p.lod:
            for j, x in enumerate((a-.011, b-.013)):
                p.block(f"reveal{j}", OAK, x, x+.024, lo-.01, hi+.01, .156, depth+.007, grain=(0, 1))
            for j, z in enumerate((lo-.011, hi-.013)):
                p.block(f"return{j}", OAK, a-.012, b+.012, z, z+.024, .154, depth+.012)
        cells = max(2, round((b-a)/.32))
        for j in range(1, cells):
            x = a + j*(b-a)/cells
            p.block(f"mullion{j}", OAK, x-.021, x+.021, lo, hi, .119, .163, grain=(0, 1))
        p.block("cross", OAK, a, b, hi-.315, hi-.27, .107, .148)
    else:
        n = 1 if p.lod else max(3, round((b - a) / 0.19))
        gap = 0.005 if p.mesh.broad and not p.lod else 0
        if gap:
            p.block("lining", "Dark", a, b, lo, hi, 0.188, None, tone=0.70)
        for j in range(n):
            p.block(
                f"board{j}",
                BOARD,
                a + (b - a) * j / n + gap,
                a + (b - a) * (j + 1) / n - gap,
                lo,
                hi,
                0.145,
                0.188 if gap else None if p.lod else 0.2,
                bevel=gap,
                tone=(0.72 + 0.12 * ((3 * j) % 5)) if gap else None,
                grain=(0, 1),
            )
    if angles:
        roll = Plane(p.mesh, p.name + "leaf", p.point(0, 0, d("shutter") + 0.017 + 0.048), p.u)
        for i, angle in enumerate(angles):
            if angle is not None:
                start = len(p.mesh.faces)
                shutter(
                    roll,
                    str(i),
                    a if not i else b,
                    lo + 0.011,
                    hi - 0.009,
                    (b - a) * 0.5 - 0.003,
                    1 - 2 * i,
                    angle,
                )
                if not p.lod:
                    # Шляпки на ставне: видимая грань, изнанка утоплена в жиковину.
                    faces = p.mesh.faces[start:]
                    if p.mesh.broad:
                        # Общие скобы остаются целыми. По каждой доске
                        # собираем фаски с лицом до усушки на 4 процента.
                        from math import radians

                        theta = radians(angle)
                        axis = (1 - 2 * i) * cos(theta) * p.u - sin(theta) * p.depth
                        groups = {}
                        for row in faces:
                            if row[1] in (OAK, BOARD) and abs(row[3][2]) > 0.99:
                                groups.setdefault(row[5], []).append(row[2])
                        for boards in groups.values():
                            pos = np.concatenate(boards) @ axis
                            centre = (pos.min() + pos.max()) / 2
                            for points in boards:
                                points -= 0.04 * ((points @ axis) - centre)[:, None] * axis
                    front = []
                    for row in faces:
                        if row[1] == IRON and np.ptp(row[2], axis=0).max() < 0.025:
                            n = np.cross(row[2][1] - row[2][0], row[2][2] - row[2][0])
                            if abs(n[2]) > 1.0e-6 or np.linalg.norm(n) < 0.00005:
                                continue
                        front.append(row)
                    p.mesh.faces[start:] = front
