"""Пробы Winkel. Blender, X поперёк щели, Y от улицы, Z вверх."""

import json
import struct
import sys
from pathlib import Path
from math import sin, cos, atan, pi, ceil
from random import Random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "geraete"))
from game_mesh import COLORS, Batch, OAK, BOARD, IRON, STRAW, NEW, BARK, unit

COLORS["MAT_Earth"] = "50372a"
from parts import moved, block, loft, rx, ry, rz

# X,Z устья, направление вглубь, высота земли, отступ, чистая ширина,
# точка камеры и цель по исходному обмеру. Поворачиваем только корень.
SITES = {
    "3a": [-66.35, 66.70, -0.12, 1, 0.528, 0.32, 1.10, -66.900, 62.323, -66.603, 68.684],
    "2g": [-40.445, -82.85, -1, 0, -0.514, 0.43, 3.575, -34.685, -83.857, -42.450, -82.882],
    "2c": [-65.55, 58.65, 0.18, -1, 0.511, 0.245, 0.894, -65.343, 62.934, -65.131, 56.694],
    "2f": [-19.64, 41.755, -1, 0, 0.224, 1.08, 1.78, -14.774, 40.790, -21.639, 41.692],
    "3b": [-97.4, 51.9, 0.19, -1, 0.682, 0.36, 1.56, -97.048, 56.583, -97.079, 49.926],
    "3h": [-40.445, -82.85, -1, 0, -0.514, 0.43, 3.575, -34.685, -83.857, -42.450, -82.882],
}


SITES.update(
    {
        "2h": [-17.94, 29.847, -1, -0.008, 0.173, 0.62, 4.59, -11.522, 28.924, -19.94, 29.796],
        "3g": SITES["2f"].copy(),
        "3f": SITES["3a"].copy(),
        "2a": [-38.142, -62.576, -1, -0.068, -0.379, 0.36, 0.445, -34.222, -63.599, -40.139, -62.667],
        "2b": [81.15, -3.05, 0.059, 1, 0.605, 0.40, 0.677, 79.71, -6.967, 81.321, -1.057],
        "3e": [-190.021, 38.251, -0.036, -1, 0.843, 0.56, 1.12, -189.84, 42.57, -190.1, 36.25],
    }
)
SITES["3c"] = SITES["2a"].copy()
WIDTHS = {
    "2a": (0.24, 2.7),
    "2b": (0.42, 1.9),
    "3c": (0.26, 1.0),
    "3e": (1.12, 1.6),
    "3f": (1.0, 1.8),
    "3g": (1.7, 3.0),
    "2h": (3, 7),
    "2c": (0.5, 1.02),
    "2f": (1.78, 3.0),
    "3a": (1.0, 1.8),
    "3b": (1.0, 1.8),
    "2g": (3.0, 7.0),
    "3h": (3.0, 7.0),
}


def limits(key):
    return (2500 if key in ("3a", "2c", "3b", "2a", "2b", "3c", "3e", "3f") else 6000, 300, 40)


class Gap(Batch):
    def __init__(self, key, width, variant, level):
        super().__init__(level)
        # Визуальный бут выступает за коллизию стен. На высоте глаз
        # зазоры закрываем отдельными крайними досками на поперечинах.
        self.key, self.clear, self.variant = key, width, variant
        self.w = (
            width
            - {
                "2c": 0.238,
                "2f": 0.207,
                "3a": 0.242,
                "3b": 0.24,
                "2g": 0.24,
                "3h": 0.466,
                "3e": 0.14,
                "3c": 0.055,
                "2a": min(.04,.066*width),
                "2b": 0.21,
                "2h": 0.27,
                "3g": 0.27,
                "3f": 0.24,
            }[key]
        )
        self.rand = Random(key + str(variant)).uniform

    def timber(self, x, y, z, a, b, c, mat=OAK, rot=None, **kw):
        # Простые сечения для дальних и тонких деталей.
        grain = unit(max(range(3), key=(a, b, c).__getitem__))
        self.add(moved(block(a, b, c), (x, y, z), rot), mat, rot @ grain if rot else grain, **kw)

    def boards(self, left, right, y, low, high, pitch=0.16):
        n = max(1, round((right - left) / pitch))
        cuts = (
            [left]
            + [left + (right - left) * (i + self.rand(-0.235, 0.235)) / n for i in range(1, n)]
            + [right]
        )
        for a, b in zip(cuts, cuts[1:]):
            top = high + self.rand(-0.036, 0.035)
            self.timber(
                (a + b) / 2,
                y + self.rand(-0.006, 0.006),
                (low + top) / 2,
                b - a + 0.001,
                0.036,
                top - low,
                BOARD,
                age=0.52,
                wet=0.055,
                tone=self.rand(1.03, 1.43),
            )

    def back(self, y, h, w):
        if self.lod:
            self.timber(0, y, h / 2, w, 0.075, h, BOARD, age=0.92)
            return
        self.boards(-w / 2, w / 2, y, 0.06, h, 0.192)
        margin = {"2c": 0.017, "2f": 0.014, "3a": 0.017, "3b": 0.062, "2g": 0.018, "3h": 0.018}.get(
            self.key, 0.018
        )
        half = self.clear / 2 - margin
        for sign in (-1, 1):
            top = min(2.46, h)
            self.timber(
                sign * (half + w / 2) / 2,
                y,
                (top + 0.65) / 2,
                half - w / 2 + 0.004,
                0.036,
                top - 0.65,
                BOARD,
                age=0.88,
            )
        self.timber(0, y + 0.048, 1.08, half * 2, 0.06, 0.085)
        for x in (-w / 2 + 0.055, w / 2 - 0.055):
            self.timber(x, y + 0.13, h / 2 - 0.1, 0.108, 0.11, h + 0.2)
        for z in (0.32, h - 0.24):
            self.timber(0, y + 0.048, z, w, 0.06, 0.098)

    def hardware(self, x, direction, length, z):
        for h in (0.33, z - 0.22):
            self.timber(x + direction * length / 2, -0.057, h, length, 0.067, 0.097)
            self.timber(x + direction * 0.109, -0.099, h, 0.27, 0.018, 0.042, IRON)
            self.bar((x, -0.099, h - 0.073), (x, -0.099, h + 0.074), 0.021, IRON, 6)
            for dx in (-0.03, 0.095, 0.23):
                self.bar((x + direction * dx, -0.091, h), (x + direction * dx, -0.12, h), 0.011, IRON, 5)

    def latch(self, x, h):
        self.timber(x, -0.097, h, 0.422, 0.055, 0.064, age=0.46)
        for dx in (-0.126, 0.126):
            self.timber(x + dx, -0.12, h, 0.041, 0.045, 0.15, IRON)
            for dz in (-0.061, 0.061):
                self.timber(x + dx, -0.063, h + dz, 0.041, 0.081, 0.027, IRON)

    def elder(self):
        for i in range((9, 2, 1)[self.lod]):
            a = i * 2.39
            foot = Vector((0.048 * sin(a), 0.74, -0.09))
            tip = Vector((0.34 * cos(a), 0.63 + 0.61 * sin(a), 2.35 - 0.069 * i))
            if self.lod < 2:
                self.bar(foot, tip, 0.012, OAK, 5)
            for j in range((16, 14, 6)[self.lod]):
                t = self.rand(0.62, 1.08) if j else 1.0
                p = foot.lerp(tip, t)
                ang = a + j * 2.4
                size = self.rand(0.195, 0.31) if not self.lod else 0.374
                side = Vector((cos(ang), sin(ang), self.rand(-0.33, 0.33))) * size
                radial = Vector((-sin(ang), cos(ang), 0))
                mid = p + radial * size * 0.49 + Vector((0, 0, size * 1.14))
                end = mid + radial * size * 0.82 + Vector((0, 0, size * self.rand(0.04, 1.08)))
                for k, (b, c) in enumerate(((p, mid), (mid, end)) if not self.lod else ((p, end),)):
                    low = 0.751 + 0.124 * k
                    high = low + 0.124 if not self.lod else 0.999
                    self.add(
                        ([b - side, b + side, c + side, c - side], [(0, 1, 2, 3)]),
                        "MAT_Foliage",
                        ("paint", [(1.001, low), (1.249, low), (1.249, high), (1.001, high)]),
                    )

    def wattle(self):
        w = self.w
        self.back(1.46, 2.02, w - 0.017)
        self.elder()
        if self.lod:
            self.timber(0, 0, 0.59, w, 0.085, 1.0, OAK)
            if self.lod == 1:
                for i in range(9):
                    self.timber(0, -0.05, 0.15 + i * 0.109, w, 0.046, 0.048, BOARD)
                for x in (-w / 2 + 0.04, 0, w / 2 - 0.04):
                    self.timber(x, 0, 0.55, 0.067, 0.119, 1.29)
            return
        # Две плети по краям, ячейка 9 общей карты — побег винограда.
        for sign in (-1, 1):
            for i in range(8):
                x = sign * (w * 0.43 + 0.032 * sin(i * 1.72))
                start = Vector((x, -0.098, 0.013 + i * 0.131))
                side = Vector((0.131, 0.046 * cos(i), 0.03 * sin(i)))
                tip = start + Vector((0.041 * cos(i), -0.044, 0.293))
                self.add(
                    ([start - side, start + side, tip + side, tip - side], [(0, 1, 2, 3)]),
                    "MAT_Foliage",
                    ("paint", [(1.251, 0.251), (1.499, 0.251), (1.499, 0.499), (1.251, 0.499)]),
                )
        hinge = -0.06 if self.variant else 0.06
        for section, (l, r) in enumerate(((-w / 2, hinge), (hinge, w / 2))):
            posts = [l + 0.035, (l + r) / 2, r - 0.035]
            for j, x in enumerate(posts):
                self.bar(
                    (x, 0, 0.112 if section else -0.19),
                    (x + self.rand(-0.016, 0.016), 0, self.rand(1.135, 1.26)),
                    0.029,
                    OAK,
                    5,
                )
            for i in range(18):
                rings = []
                z = 0.145 + 0.052 * i
                for j, x in enumerate([l + 0.004, *posts, r - 0.004]):
                    y = (0.053 if 0 < j < 4 else 0.012) * (-1) ** (i + j)
                    height = z + self.rand(-0.011, 0.011) + 0.012 * sin(i * 1.6 + x * 6)
                    rings.append(
                        [(x, y + 0.016 * cos(k * pi / 2), height + 0.016 * sin(k * pi / 2)) for k in range(4)]
                    )
                self.add(loft(rings), OAK, 0, age=0.32, tone=self.rand(1.15, 1.48))
        # Шарнир на деревянной оси и две петли из лозы.
        self.timber(w / 2 - 0.038, 0.078, 0.52, 0.076, 0.085, 1.42)
        for z in (0.27, 0.95):
            self.ring((w / 2 - 0.075, 0.044, z), 0.075, 0.086, 0.029, OAK, 7)
        self.timber(hinge, -0.086, 0.73, 0.302, 0.044, 0.044, OAK)
        for x in (hinge - 0.078, hinge + 0.076):
            self.timber(x, -0.067, 0.73, 0.027, 0.123, 0.093, OAK)

    def roof(self, y, length, w, h, rise):
        angle = self.pitch = atan(rise / length)
        along = length / cos(angle)
        if self.lod:
            self.timber(0, y + length / 2, h + rise / 2, w, along, 0.105, "MAT_Tile", rx(angle))
            return
        n = round(along * 7) if self.key != "3h" else 17
        for i in range(n):
            t = (i + 0.5) / n
            self.timber(0, y + length * t, h + rise * t - 0.066, w - 0.07, 0.066, 0.074, OAK, rx(angle))
            self.timber(
                0, y + length * t, h + rise * t, w, along / n + 0.027, 0.054, "MAT_Tile", rx(angle - 0.084)
            )
        for x in (-w / 2 + 0.113, 0, w / 2 - 0.113):
            self.timber(x, y + length / 2, h + rise / 2 - 0.152, 0.10, along, 0.12, OAK, rx(angle))

    def gates(self):
        w = self.w
        self.back(getattr(self,"back_y",2.42), 2.395, w)
        self.roof(-0.238, 0.93, self.clear - 0.055, 2.185, 0.36)
        if self.lod == 2:
            self.timber(0, 0, 0.89, w, 0.11, 1.79, BOARD)
            return
        mid = (0.06, -0.10)[self.variant]
        for s in (-1, 1):
            # Для широкого двора оставляем створки по два метра.
            half = min(2.08, w / 2)
            x = s * (half - 0.079)
            if w / 2 > half:
                edge = s * w / 2
                if self.lod:
                    self.timber((edge + s * half) / 2, 0, 0.94, w / 2 - half, 0.06, 1.66, BOARD)
                else:
                    self.boards(*sorted((s * half, edge)), 0, 0.12, 1.83)
                    for z in (0.34, 1.53):
                        self.timber((edge + s * half) / 2, 0.057, z, w / 2 - half, 0.077, 0.11)
                    self.timber(edge - s * 0.055, 0.146, 0.87, 0.11, 0.11, 2.1)
            self.box((x, 0, 0.89), (0.154, 0.173, 2.22), BOARD, tone=1.30, age=0.48)
            pin = x - s * 0.085
            span = abs(mid - pin)
            if self.lod:
                self.timber((pin + mid) / 2, 0, 0.946, span, 0.06, 1.66, BOARD)
                self.timber((pin + mid) / 2, -0.075, 0.93, span, 0.09, 0.11)
                continue
            self.boards(min(pin, mid), max(pin, mid), 0, 0.12, 1.83)
            self.hardware(pin, -s, span, 1.82)

            self.timber(mid + s * 0.041, -0.052, 0.967, 0.079, 0.062, 1.69)
            for z in (0.33, 1.60):
                for i in range(1, round(span / 0.17)):
                    u = pin - s * i * 0.17
                    self.bar((u, -0.086, z), (u, -0.12, z), 0.011, OAK, 5)
            # Опора прогона и подкос под передними концами стропил.
            self.timber(s * (w / 2 - 0.145), 0.515, 1.0, 0.154, 0.154, 2.30)
            self.timber(s * (w / 2 - 0.37), 0.51, 1.89, 0.10, 0.10, 0.62, OAK, ry(-s * 0.77))
        if not self.lod:
            self.timber(0, 0.0, 2.008, self.clear - 0.065, 0.15, 0.13)
            self.timber(0, 0.515, 2.205, self.clear - 0.065, 0.15, 0.13)
            self.latch(mid, 1.16)

    def chips(self, width):
        for i in range(13):
            x = self.rand(-width * 0.43, width * 0.43)
            y = self.rand(-0.21, 0.06)
            self.timber(
                x,
                y,
                0.008 + self.rand(0, 0.006),
                self.rand(0.025, 0.107),
                self.rand(0.006, 0.019),
                0.008,
                NEW,
                rz(i * 2.39),
                age=0.23,
            )

    def logs(self):
        w = self.w
        if self.lod:
            self.back(0.84, 1.97, w - 0.004)
        else:
            # Два ряда круглых кольев вразбежку, крайние стоят на цоколе.
            n = ceil((self.clear - 0.037) / 0.096)
            step = (self.clear - 0.038) / n
            for i in range(2 * n - 1):
                x = (i / 2 + 0.5 - n / 2) * step
                z = 0.635 if abs(x) + 0.05 > w / 2 else -0.15
                self.bar(
                    (x, 0.822 + 0.088 * (i % 2), z),
                    (x, 0.822 + 0.088 * (i % 2), self.rand(1.82, 2.13)),
                    step * 0.527,
                    BOARD,
                    7,
                    age=0.41,
                    tone=1.55,
                )
            self.timber(0, 1.02, 1.22, self.clear - 0.044, 0.13, 0.115)
            self.chips(w)
        for x in () if self.lod == 2 else (-w * 0.32, w * 0.32):
            self.timber(x, 0.32, 0.068, 0.128, 0.75, 0.146, wet=0.32)
        if self.lod:
            self.timber(0, 0.32, 0.718, w - 0.04, 0.64, 1.15, BOARD)
            if self.lod == 1:
                for i in range(5):
                    self.bar(
                        ((i - 2) * w * 0.19, -0.041, 1.31),
                        ((i - 2) * w * 0.19, 0.68, 1.31),
                        w * 0.094,
                        BOARD,
                        6,
                    )
            return
        for y in (0.075, 0.57):
            self.timber(0, y, 0.177, w - 0.024, 0.105, 0.076)
        n = max(2, min(5, round(w / 0.135)))
        for row in range(10):
            edges = [-0.5] + [(i + self.rand(-0.17, 0.17)) / n - 0.5 for i in range(1, n)] + [0.5]
            for j, (l, r) in enumerate(zip(edges, edges[1:])):
                if row == 9 and (j + self.variant) % 3 == 0:
                    continue
                x = (l + r) * w / 2
                h = 0.267 + row * 0.099 + self.rand(-0.009, 0.009)
                a = (r - l) * w * 0.484
                # Внешняя дуга, радиальный раскол и узкая обломанная вершина.
                shape = [
                    (-1, -0.38),
                    (-0.58, -0.66),
                    (0.07, -0.73),
                    (0.73, -0.60),
                    (1, -0.33),
                    (0.16, 0.71),
                    (-0.11, 0.61),
                ]
                angle = self.rand(-0.60, 0.60) + pi * ((row + j) % 2)
                y0 = self.rand(-0.104, 0.035)

                def point(u, v, y):
                    u *= a
                    v *= self.rand(0.068, 0.081)
                    return (x + u * cos(angle) - v * sin(angle), y, h + u * sin(angle) + v * cos(angle))

                rings = [[point(u, v, y) for u, v in shape] for y in (y0, self.rand(0.64, 0.732))]
                if row >= 9:
                    rings.insert(
                        1,
                        [
                            (Vector(a1) + Vector(a2)) * 0.5 + Vector((0.0025, 0, 0.001))
                            for a1, a2 in zip(*rings)
                        ],
                    )
                self.split_log(rings, 0, bark_count=4, age=0.19, tone=self.rand(0.89, 1.18))
                rim = rings[0][:5]
                inside = [(x + 0.84 * (p[0] - x), y0 - 0.002, h + 0.81 * (p[2] - h)) for p in rim]
                self.add(
                    (rim + inside, [(i, i + 1, i + 6, i + 5) for i in range(4)]), BARK, 0, age=0.88, tone=0.62
                )

    def prop(self, source, center, angle=0):
        rotation = rz(angle)
        self.geos.extend(moved(g, center, rotation) for g in source.geos)
        for mat, axis, wet, age, soot, i, tone in source.settings:
            if isinstance(axis, tuple):
                axis = ("hoop", rotation @ axis[1], rotation @ axis[2] + Vector(center))
            else:
                axis = rotation @ unit(axis)
            self.settings.append((mat, axis, wet, age, soot, i, tone))

    def fence(self):
        from small import barrel

        w = self.w
        if self.lod == 2:
            self.timber(0, 0, 0.98, w, 0.11, 1.93, BOARD)
            return
        sign = 1 if self.variant else -1
        self.back(1.34, 2.93, w)
        self.roof(0.18, 1.27, w - 0.04, 2.07, 1.0)
        if not self.lod:
            for x in (-w / 2 + 0.116, w / 2 - 0.116):
                self.timber(x, 0.335, 0.923, 0.118, 0.123, 2.1)
            self.timber(0, 0.335, 1.897, w - 0.07, 0.122, 0.134)
            self.timber(0, 1.29, 2.657, w - 0.07, 0.122, 0.134)
        pivot = 0.5 * w - 0.133
        length = 0.697
        joint = pivot - length - 0.063
        for x in (-w / 2 + 0.061, w / 2 - 0.061, sign * joint):
            self.timber(x, 0, 0.832, 0.117, 0.138, 2.112)
        if self.lod == 1:
            self.timber(0, 0, 0.97, w, 0.058, 1.74, BOARD)
        else:
            for a, b in ((-pivot, joint - 0.055), (joint + 0.058, pivot)):
                self.boards(*sorted((a * sign, b * sign)), 0, 0.12, 1.818)
            self.hardware(sign * pivot, -sign, length, 1.81)
            self.latch(sign * (joint + 0.056), 0.944)
            for z in (0.32, 1.55):
                self.timber((joint - pivot) / 2 * sign, 0.072, z, pivot + joint, 0.083, 0.109)
        tub = Batch(self.lod)
        barrel(tub, True)
        self.prop(tub, (-sign * 0.285, -0.39, -0.006))
        if not self.lod:
            for side in (-1, 1):
                self.timber(side * (w / 2 + 0.043), 0.085, 1.235, 0.097, 0.286, 1.20, BOARD, tone=1.32)
            ground = []
            for j in range(21):
                t = 2 * pi * j / 21
                r = self.rand(0.435, 0.536)
                ground.append((-sign * 0.285 + r * cos(t), -0.40 + r * sin(t) * 0.88, 0.006))
            self.add((ground, [tuple(range(21))]), "MAT_Earth", 0, wet=0.62)

    def shed(self, w, length, h, rise):
        if self.key != "3h":
            self.back(length - 0.18, h + rise - 0.19, w)
        elif self.lod:
            self.back(6.74, 3.16, w)
        self.roof(-0.09, length, w, h, rise)
        if self.lod:
            return
        for t in (0.18, length - 0.29):
            head = h + rise * (t + 0.09) / length - 0.213
            for sign in (-1, 1):
                x = sign * (w / 2 - 0.117)
                self.timber(x, t, (head - 0.41) / 2, 0.136, 0.14, head + 0.15)
                self.timber(x - 0.143 * sign, t, head - 0.275, 0.083, 0.086, 0.416, OAK, ry(-sign * 0.795))
            self.timber(0, t, head - 0.065, w - 0.093, 0.133, 0.13)

    def lumber(self):
        w = self.w - 0.10
        self.shed(w, 2.24, 2.04, getattr(self,"rise",.565))
        if self.lod:
            self.timber(0, 1, 0.48, w - 0.31, 1.98, 0.96)
            if self.lod == 1:
                for s in (-1, 1):
                    self.timber(s * (w / 2 - 0.115), 0.18, 0.97, 0.135, 0.14, 2.14)
            return
        for y in (0.16, 1.68):
            self.timber(0, y, 0.077, w - 0.29, 0.154, 0.172)
        self.chips(w)
        span = w - 0.43
        n = max(2, round(span / 0.203))
        z = 0.163
        for row, height in enumerate((0.216, 0.081, 0.154, 0.060)):
            cuts = [0] + [(j + self.rand(-0.19, 0.19)) / n for j in range(1, n)] + [1]
            for u, v in zip(cuts, cuts[1:]):
                y = self.rand(-0.125, 0.167)
                self.box(
                    ((u + v - 1) * span / 2, 0.936 + y / 2, z + height / 2),
                    ((v - u) * span - 0.004, 1.872 - y, height),
                    OAK,
                    age=0.42,
                    tone=self.rand(0.97, 1.48),
                )
            z += height
            for y in (0.25, 1.68):
                self.timber(0, y, z + 0.018, span, 0.06, 0.036, BOARD)
            z += 0.036
        count = min(5, max(2, round(span / 0.185)))
        for row in (0, 1):
            for j in range(count - row):
                x = (j + 0.5 - (count - row) * 0.5) * span / count
                r = span / count * self.rand(0.449, 0.50)
                y = self.rand(-0.09, 0.041)
                h = z + r + row * span / count * 0.81
                self.bar((x, y, h), (x, 1.91, h), r, OAK, 11, age=0.61)
                self.bar((x, y - 0.004, h), (x, y + 0.006, h), r * 0.895, NEW, 8, tone=self.rand(0.83, 1.25))
        for j in range(3):
            sign = 1 if self.variant else -1
            x = sign * (w * 0.5 - 0.18 - j * 0.057)
            self.bar(
                (x, -0.297 + self.rand(-0.024, 0.012), 0.008),
                (x - sign * 0.28, -0.092, self.rand(1.48, 1.85)),
                0.025 + 0.003 * (j % 3),
                OAK,
                7,
                tone=1.35,
            )

    def wagon(self):
        from running import rig

        w = self.w
        # Дышло под навесом. В глубине боковые стены расходятся.
        self.shed(w - 0.085, 1.66, 2.184, 0.912)
        if not self.lod:
            self.roof(1.57, 5.25, w - 0.085, 3.096, 0.24)
            self.back(6.74, 3.16, w - 0.085)
            self.timber(0, 6.65, 3.06, w - 0.19, 0.133, 0.13)
        if self.lod == 2:
            self.timber(0, 1.96, 1.0, 1.72, 3.54, 2.0, BOARD)
            return
        if self.lod == 1:
            for sign in (-1, 1):
                self.timber(sign * (w / 2 - 0.16), 0.18, 1.0, 0.135, 0.14, 2.28)
            self.timber(0, 2, 1.49, 1.25, 3.26, 1.03, BOARD)
            for x in (-0.79, 0.79):
                for y in (0.9, 3.14):
                    self.bar((x - 0.06, y, 0.62), (x + 0.06, y, 0.62), 0.62, BOARD, 7)
            return
        side = 1 if self.variant else -1
        wagon = Batch(1)
        rig(wagon, "Wagon")
        # Опустить дышло и поперечину относительно передней оси.
        for verts, _ in wagon.geos:
            if max(v[0] for v in verts) > 2.0:
                for p in verts:
                    p.z -= 0.208 * max(0, p.x - 1.12)

        # Прутья торца следуют тем же стойкам, что в образце Wagon.
        from bodies import rim

        for row in range(22):
            points = rim(0.047 + row * 0.043)[11:15]
            braid = []
            for j, p in enumerate(points):
                x = p.x - 0.034 + 0.013 * (-1) ** (row + j)
                braid.append(
                    [(x - 0.014, p.y, p.z - 0.022), (x + 0.012, p.y, p.z), (x - 0.012, p.y, p.z + 0.022)]
                )
            wagon.add(loft(braid), BOARD, 1, age=0.76, tone=self.rand(1.05, 1.46))
        for i in range(-2, 3):
            wagon.bar((-1.428, i * 0.184, 1.072), (-1.619, i * 0.297, 2.053), 0.018, OAK, 6, tone=1.35)
        self.prop(wagon, (side * min(0.29, max(0, w / 2 - 1.36)), 1.864, 0.001), pi / 2 + side * 0.124)
        for t in (3.24, 5.14, 6.56):
            z = 3.096 + 0.24 * (t - 1.57) / 5.25 - 0.213
            self.timber(0, t, z - 0.065, w - 0.19, 0.133, 0.13)
            for sign in (-1, 1):
                self.timber(sign * (w / 2 - 0.16), t, (z - 0.41) / 2, 0.136, 0.14, z + 0.15)
        # Рыхлая копна. Стебли идут от гребня к земле, свисают за край.
        x0 = -side * (self.clear / 2 - 0.748)
        y0 = 0.57 if self.clear >= 3.35 else 5.32
        rings = []
        for t, r in ((-0.02, 0.395), (0.21, 0.426), (0.52, 0.357), (0.71, 0.248), (0.855, 0.075)):
            rings.append(
                [
                    (
                        x0 + r * cos(i * pi / 9) * self.rand(0.86, 1.08),
                        y0 + 1.29 * r * sin(i * pi / 9) * self.rand(0.90, 1.09),
                        t * self.rand(0.94, 1.04),
                    )
                    for i in range(18)
                ]
            )
        self.add(loft(rings), STRAW, 2)
        for i in range(990):
            a = self.rand(0, 2 * pi)
            z = self.rand(0.065, 0.87)
            r = 0.41 * (1 - (z / 0.91) ** 2) ** 0.5
            v = Vector((cos(a), 1.29 * sin(a), 0))
            b = Vector((-sin(a), cos(a), 0)) * self.rand(0.002, 0.009)
            p = Vector((x0, y0, z)) + v * r
            tip = (
                p
                + v * self.rand(0.025, 0.085)
                + Vector((self.rand(-0.105, 0.105), self.rand(-0.08, 0.08), -self.rand(0.02, 0.104)))
            )
            tip.z = max(0.007, tip.z)
            self.add(([p - b, p + b, tip], [(0, 1, 2)]), STRAW, tip - p)

    def woven(self, w, y, h):
        # Между кольями прут поочерёдно выходит на улицу и уходит за кол.
        if self.lod:
            self.timber(0, y, h / 2, w, 0.075, h, BOARD)
            return
        n = max(2, round(w / 0.345))
        for j in range(n + 1):
            x = (j / n - 0.5) * (w - 0.07)
            self.bar((x, y, -0.15), (x, y, h + self.rand(0.05, 0.17)), 0.031, OAK, 6)
        for i in range(round(h / 0.051)):
            rings = []
            for j in range(n + 1):
                x = (j / n - 0.5) * (w - 0.07)
                z = 0.055 + i * 0.051 + self.rand(-0.012, 0.012)
                b = y + 0.061 * (-1) ** (i + j)
                rings.append(
                    [(x, b + 0.023 * cos(k * pi / 2), z + 0.033 * sin(k * pi / 2)) for k in range(4)]
                )
            self.add(loft(rings), BOARD, 0, tone=self.rand(0.82, 1.35))

    def cart(self):
        from running import wheel

        w = self.w
        self.woven(w, 0, 1.065)
        self.back(5.69, 2.92, w - 0.23)
        if self.lod == 2:
            return
        self.roof(4.90, 1.01, w - 0.23, 2.43, 0.67)
        if self.lod:
            self.timber(0, 1.22, 0.93, 1.6, 0.9, 0.67, BOARD)
            for x in (-0.57, 0.57):
                self.bar((x, 0.73, 0.48), (x, 0.59, 0.48), 0.475, OAK, 9)
            return
        for sign in (-1, 1):
            x = sign * (w / 2 - 0.23)
            self.timber(x, 5.02, 1.08, 0.14, 0.14, 2.53)
            self.timber(x - sign * 0.19, 5.02, 2.04, 0.095, 0.105, 0.52, rot=ry(-sign * 0.8))
        self.timber(0, 5.02, 2.23, w - 0.24, 0.16, 0.13)
        m = Batch(1)
        for sign in (-1, 1):
            wheel(m, (0, sign * 0.59, 0.49), 0.49, sign)
            for j in range(5):
                m.box((0, sign * (0.39 + j * 0.015), 0.74 + j * 0.123), (1.64, 0.045, 0.115), BOARD, age=0.58)
                m.box((sign * 0.79, 0, 0.74 + j * 0.123), (0.046, 0.76 + j * 0.03, 0.115), BOARD)
            for x in (-0.72, 0.72):
                m.box((x, sign * 0.46, 0.95), (0.056, 0.067, 0.78), OAK, rx(-sign * 0.12))
            m.box((0, sign * 0.31, 0.58), (1.72, 0.074, 0.115), OAK)
            m.bar(
                (0.64, sign * 0.32, 0.56),
                (min(1.69, w / 2 - 0.2), sign * 0.46, 2.32),
                0.051,
                BOARD,
                7,
                tone=1.22,
            )
        m.box((0, 0, 0.49), (0.14, 1.45, 0.14))
        m.box((0, 0, 0.65), (1.6, 0.82, 0.055), BOARD)
        m.box((-0.69, 0, 0.28), (0.078, 0.082, 0.6))
        self.prop(m, (0, 1.61, 0), -0.43 if self.variant else pi + 0.43)

    def wall(self):
        w = self.w
        self.back(2.04, 2.51, w - 0.08)
        if self.lod == 2:
            self.timber(0, 0, 0.54, w, 0.26, 1.08, "MAT_Rubble")
            return
        self.roof(1.15, 1.14, w - 0.06, 2.18, 0.52)
        mid = (0.14 if self.variant else -0.14) * (w - 1)
        for sign in (-1, 1):
            x = mid + sign * 0.398
            outer = sign * w / 2
            self.timber(x, 0, 0.55, 0.105, 0.142, 1.46)
            if self.lod:
                self.timber((outer + x) / 2, 0, 0.53, abs(outer - x), 0.29, 1.06, "MAT_Rubble")
                continue
            self.timber(sign * (w / 2 - 0.15), 1.29, 0.95, 0.12, 0.13, 2.25)
            for j in range(7):
                low, high = sorted((x + sign * 0.052, outer))
                count = max(1, round((high - low) / 0.34) + (j % 2))
                cuts = (
                    [low]
                    + [low + (high - low) * (i + self.rand(-0.20, 0.20)) / count for i in range(1, count)]
                    + [high]
                )
                for a, b in zip(cuts, cuts[1:]):
                    self.box(
                        ((a + b) / 2, self.rand(-0.015, 0.015), 0.067 + j * 0.153),
                        (b - a - 0.003, 0.35 if j == 6 else self.rand(0.282, 0.33), 0.153),
                        "MAT_Rubble",
                        ry(self.rand(-0.035, 0.035)),
                    )
        self.timber(0, 1.29, 1.98, w - 0.15, 0.135, 0.14)
        self.boards(mid - 0.34, mid + 0.34, 0, 0.06, 1.17)
        if not self.lod:
            self.hardware(mid - 0.343, 1, 0.65, 1.17)
            self.latch(mid + 0.28, 0.69)

    def cooper(self):
        w = self.w
        self.back(1.35, 2.14, w)
        if self.lod == 2:
            self.timber(0, 0.35, 0.55, w * 0.68, 0.55, 1.1)
            return
        pitch = 0.29
        n = round(w / 0.146) if not self.lod else 1
        for i in range(n):
            self.timber(((i + 0.5) / n - 0.5) * w, 0.58, 2.08, w / n + 0.002, 1.76, 0.054, BOARD, rx(pitch))
        for s in (-1, 1):
            x = s * (w / 2 - 0.065)
            self.timber(x, 0.14, 0.82, 0.092, 0.10, 1.96)
            self.timber(x, 0.58, 1.99, 0.1, 1.75, 0.13, OAK, rx(pitch))
            self.timber(x, 0.32, 1.62, 0.078, 0.52, 0.085, OAK, rx(0.79))
        self.timber(0, 0.14, 1.77, w, 0.12, 0.115)
        r = min(0.254, (w - 0.21) * 0.35)
        x0 = (-1 if self.variant else 1) * (w / 2 - r - 0.14)
        if self.lod:
            self.bar((x0, 0.24, 0), (x0, 0.24, 1.24), r, BOARD, 9)
            for z in (0.25, 0.94):
                self.ring((x0, 0.24, z), r, r + 0.02, 0.05, IRON, 9)
            return
        for i in range(16):
            a = 2 * pi * i / 16
            h = self.rand(1.02, 1.32)
            rings = []
            for t in (0, 0.25, 0.5, 0.75, 1):
                b = r + 0.046 * sin(t * pi)
                rings.append(
                    [
                        (x0 + (b + dr) * cos(a + da), 0.22 + (b + dr) * sin(a + da), t * h)
                        for dr, da in [(0, -0.183), (0.032, -0.183), (0.032, 0.183), (0, 0.183)]
                    ]
                )
            self.add(loft(rings), BOARD, 2, tone=self.rand(0.83, 1.45))
        for z in (0.25, 0.915):
            self.ring((x0, 0.22, z), r + 0.061, r + 0.074, 0.036, OAK, 18)
        for j in range(3):
            radius = min(0.32, w * 0.36) - j * 0.027
            self.ring(
                (-x0, 0.01 - j * 0.052, radius), radius - 0.013, radius, 0.038, IRON, 20, rx(1.32 - j * 0.09)
            )
        self.chips(w)

    def plug(self):
        w = self.w
        if self.lod:
            self.timber(0, 0, 1.0, w, 0.045, 2.0, BOARD)
            return
        self.boards(-w / 2, w / 2, 0, 0.64, 2.02, 0.108)
        foot = max(0.038, w - 0.19)
        self.boards(-foot / 2, foot / 2, 0.006, 0.12, 0.67, 0.108)
        for z in (0.38, 1.58):
            self.timber(0, 0.056, z, foot if z < 0.6 else w, 0.071, 0.085)
        for x in (-foot / 2 + 0.012, foot / 2 - 0.012):
            self.timber(x, 0.109, 0.92, 0.035, 0.057, 2.04)
        if w>.32:self.chips(max(0.065,w-.19))

    def wicket(self):
        # В широком ходе створка сохраняет ширину. По бокам стоят неподвижные щиты.
        w = min(self.w,.78)
        outer=self.clear-.024
        if not self.lod and self.w > w:
            for side in (-1,1):
                left,right=sorted((side*w/2,side*self.w/2))
                self.boards(left,right,0,.085,1.43,.134)
                for z in (.31,1.22):
                    self.timber((left+right)/2,.054,z,right-left+.034,.075,.09)
                self.timber(side*(self.w/2-.035),.044,.89,.075,.077,2.13)
                self.timber(side*(outer+self.w)/4,0,1.05,(outer-self.w)/2,.04,.86,BOARD)
        if self.lod:
            self.timber(0, 0, 1.03, self.w, 0.044, 2.04, BOARD)
            if self.lod == 1:
                self.timber(0, -0.053, 0.87, w * 0.8, 0.065, 0.065)
            return
        for j in range(3):
            self.box(
                (0, -0.31 * j, 0.015), (w - 0.034, 0.302, 0.073), "MAT_Rubble", rz(self.rand(-0.025, 0.025))
            )
        self.box((0, 0, 0.10), (w, 0.18, 0.138), "MAT_Rubble")
        for sign in (-1, 1):
            self.timber(sign * (w / 2 - 0.027), 0, 1.02, 0.054, 0.096, 2.21)
        self.boards(-w / 2 + 0.054, w / 2 - 0.054, 0, 0.174, 1.42, 0.10)
        self.timber(0, 0.007, 1.46, self.w, 0.101, 0.091)
        for j in range(6):
            self.timber(
                0,
                0.09,
                1.554 + j * 0.113,
                self.clear - 0.024,
                0.04,
                0.113,
                BOARD,
                age=0.89,
                tone=self.rand(0.61, 0.91),
            )
        for z in (0.33, 1.27):
            self.timber(0, -0.039, z, w - 0.083, 0.046, 0.078)
            self.timber((-1 if self.variant else 1) * (w / 2 - 0.072), -0.072, z, 0.137, 0.014, 0.042, IRON)
        self.timber(0, -0.071, 0.86, w - 0.025, 0.052, 0.059)
        for sign in (-1, 1):
            self.timber(sign * (w / 2 - 0.066), -0.09, 0.86, 0.025, 0.077, 0.135, OAK)

    def ladder(self):
        w = self.w
        # Плетень до низа выноса. Тёмная обшивка за прутьями закрывает просветы.
        h = getattr(self, "screen_height", 2.69)
        screen = getattr(self, "screen_width", max(0.088, w - 0.19))
        back = getattr(self, "back_width", self.clear - 0.012)
        self.woven(screen, 1.73, h)
        if self.lod == 2:
            return
        self.timber(0, 1.84, (h + 0.67) / 2, back, 0.038, h - 0.54, BOARD, tone=0.73)
        self.timber(0, 1.84, 0.31, screen, 0.038, 0.64, BOARD, tone=0.73)
        s = 1 if self.variant else -1
        x = s * (w / 2 - 0.055)
        # Длинные шесты стоят у противоположного косяка, пятки у фасада.
        if w > 0.36:
            for i, height in enumerate((2.26, 2.48, 2.11) if not self.lod else (2.26,)):
                foot = -s * (min(w * 0.115, 0.095) - 0.014 * i)
                tip = -s * (w / 2 - 0.095 - 0.015 * i)
                self.bar((foot, -0.29 + 0.087 * i, -0.06),
                         (tip, 0.097 + 0.108 * i, height), 0.032, BOARD, 7 if not self.lod else 5)
        for y in (-0.065, 0.72, 1.49):
            self.timber(x, y, 1.2, 0.062, 0.063, 1.05)
            self.timber(x - 0.052 * s, y, 1.13, 0.162, 0.046, 0.058)
            self.timber(x - 0.11 * s, y, 1.193, 0.038, 0.045, 0.123)
        for z in (1.194, 1.52):
            self.timber(x - 0.048 * s, 0.687, z, 0.049, 1.88, 0.062, BOARD)
        if self.lod:
            return
        for j in range(6):
            y = -0.164 + j * 0.316
            self.bar((x - 0.048 * s, y, 1.204), (x - 0.048 * s, y, 1.52), 0.023, OAK, 7)
        for i in range(3):
            z = 0.79 + i * 0.065
            self.bar((x - 0.048 * s, -0.31 + i * 0.066, z), (x - 0.048 * s, 1.61, z), 0.029, BOARD, 7)
        for y in (-0.065, 1.49):
            self.timber(x - 0.052 * s, y, 0.728, 0.158, 0.046, 0.058)
            self.timber(x - 0.11 * s, y, 0.81, 0.037, 0.046, 0.18)

    def passage(self):
        # Дверца распахнута внутрь вдоль стены. Сбоку у конца хода — нужник.
        w = self.w
        sign = -1 if self.variant else 1
        x = sign * (w / 2 - 0.053)
        if self.lod < 0:
            self.timber(x - sign * 0.0975 * w, w / 2, 0.79, 0.138, w + 0.12, 1.67, OAK, rz(sign * 0.195))
            self.timber(x - sign * 0.31, 4.19, 2.85, 0.70, 0.91, 1.42)
            return
        self.timber(x, 0, 0.8, 0.104, 0.104, 1.98)
        if self.lod:
            self.timber(x - sign * 0.0975 * w, w / 2, 0.73, 0.04, w, 1.36, BOARD, rz(sign * 0.195))
            self.timber(x - sign * 0.31, 4.19, 2.85, 0.70, 0.91, 1.42, BOARD)
            return
        n = round(w / 0.139)
        for j in range(n):
            y = (j + 0.5) * w / n
            self.timber(
                x - sign * 0.195 * y,
                y,
                0.754,
                0.04,
                w / n,
                1.32 + self.rand(-0.05, 0.05),
                BOARD,
                rz(sign * 0.195),
                age=0.92,
            )
        for z in (0.25, 1.23):
            self.timber(x - sign * (0.04 + 0.0975 * w), w / 2, z, 0.046, w, 0.085, OAK, rz(sign * 0.195))
            self.bar((x, 0, z - 0.074), (x, 0, z + 0.074), 0.024, IRON, 7)
            self.timber(x - sign * 0.082, 0.116, z, 0.026, 0.29, 0.048, IRON, rz(sign * 0.195))
        self.timber(x - sign * (0.195 * w + 0.065), w - 0.13, 0.87, 0.065, 0.36, 0.065, OAK, rz(sign * 0.195))
        for j in range(12):
            self.box(
                (0, 0.348 * j, 0.001),
                (min(0.69, w - 0.38), 0.343, 0.037),
                "MAT_Ashlar",
                rz(self.rand(-0.026, 0.026)),
            )
        # Два шипованных кронштейна под выносом. Стойки опираются на землю у стены.
        for y in (3.77, 4.59):
            self.timber(x, y, 1.00, 0.086, 0.093, 2.38)
            self.timber(x - sign * 0.255, y, 1.87, 0.089, 0.092, 0.744, OAK, ry(-sign * 0.78))
        first = len(self.geos)
        mid = x - sign * 0.31
        self.boards(mid - 0.35, mid + 0.35, 3.75, 1.34, 2.68, 0.125)
        for a in (-1, 1):
            self.timber(mid + 0.32 * a, 4.18, 2.01, 0.058, 0.86, 1.37, BOARD)
            self.timber(mid + 0.32 * a, 4.18, 1.27, 0.1, 1.08, 0.12)
        for z in (1.36, 2.65):
            self.timber(mid, 4.18, z, 0.72, 0.95, 0.084, BOARD)
        self.timber(mid, 3.718, 2.35, 0.67, 0.06, 0.085)
        self.timber(mid, 3.718, 1.62, 0.67, 0.06, 0.085)
        for vertices, _ in self.geos[first:]:
            for v in vertices:
                v.z += 0.87

    def create(self, name):
        mesh = super().create(name)
        if self.lod >= 0:
            uv = mesh.uv_layers[0]
            wear = mesh.color_attributes["Wear"]
            for loop in mesh.uv_layers["Piece"].data:
                if loop.uv.x:
                    loop.uv.x = min(1.23, max(0.69, loop.uv.x))
            for face in mesh.polygons:
                mat = mesh.materials[face.material_index].name
                for i in face.loop_indices:
                    p = mesh.vertices[mesh.loops[i].vertex_index].co
                    if mat == "MAT_Tile" and face.normal.z > 0.6:
                        uv.data[i].uv = (p.x, p.y * face.normal.z - p.z * face.normal.y)
                    if mat == "MAT_Rubble":
                        # Бут темнеет от брызг у земли, верх ограды выветрен.
                        wear.data[i].color=(.16+.58*max(0.,1.-p.z*1.6),.16,.22+.38*max(0.,1.-p.z*2),.73)
                    if mat in (BOARD, OAK):
                        wear.data[i].color[0] = max(0, min(0.66, (0.36 - p.z) * 1.6))
            mesh.update()
        return mesh

    def draw(self):
        if self.key == "3e":
            self.passage()
        elif self.lod < 0:
            self.timber(0, 0, 0.94, self.clear, 0.175, 2.16)
            if self.key == "2f":
                self.timber(0.285 if not self.variant else -0.285, -0.39, 0.45, 0.60, 0.63, 0.94)
        else:
            {
                "3h": self.wagon,
                "2h": self.cart,
                "3g": self.wall,
                "3f": self.cooper,
                "2a": self.plug,
                "2b": self.wicket,
                "3c": self.ladder,
                "3b": self.lumber,
                "2f": self.fence,
                "2c": self.logs,
                "3a": self.wattle,
                "2g": self.gates,
            }[self.key]()


def check_widths():
    for key, (low, high) in WIDTHS.items():
        for width in (low, (low + high) / 2, high):
            for variant in (0, 1):
                for lod, limit in enumerate(limits(key)):
                    batch = Gap(key, width, variant, lod)
                    batch.draw()
                    count = sum(len(face) - 2 for _, faces in batch.geos for face in faces)
                    assert count <= limit, (key, width, variant, lod, count)
    print("PASS widths", flush=True)


def check_export(path):
    data = path.read_bytes()
    model = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    for mesh in model["meshes"]:
        if mesh["name"].startswith("G_SM_"):
            for primitive in mesh["primitives"]:
                assert {"TEXCOORD_0", "TEXCOORD_1", "COLOR_0", "TANGENT"} <= primitive["attributes"].keys()


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check_widths()
    bpy.context.scene.name = "Winkel"
    ledger = json.loads((HERE / "plaetze.json").read_text())
    records = ledger["sites"] + ledger["survey"]
    assert len({r["id"] for r in records}) == len(records) == 66
    assert len(ledger["access"]) == 23
    for r in ledger["access"]:
        if r["status"]=="keep_clear":
            assert not r["model"]
            continue
        assert r["model"] in ("2a","2b","2g") and "drive" not in r["use"]
        assert r["model"] != "2g" or r["yard"]
    for card in {r["card"] for r in records}:
        used = []
        for r in records:
            key = r["model"]
            if r["card"] != card or key is None:
                continue
            assert key not in used[-3:] and key != "3e", r["id"]
            assert key != "2g" or r["yard"], r["id"]
            lo, hi = WIDTHS[key]
            assert lo <= r.get("cut", r["width"]) <= hi, r["id"]
            used.append(key)
        assert len(set(used)) >= min(len(used), 5), card
    street = [r for r in records + ledger["access"] if r["model"]]
    assert all(r["status"] == "accepted" and "door" not in r.get("use", []) for r in street)
    jobs = [(k, v, None) for k, v in SITES.items() if k != "3e"] + [
        (r["model"], [0] * 6 + [r.get("cut", r["width"])], r) for r in street
    ]
    placement = []
    for index, (key, site, row) in enumerate(jobs):
        width = site[6]
        for variant in [row["variant"]] if row else (0, 1):
            name = "Winkel" + key + str(variant)
            if row:
                name = "Winkel" + row["id"]
                placement.append(
                    dict(
                        id="winkel_" + row["id"].lower(),
                        asset=name,
                        kind="prop",
                        source="art/strassen/winkel/Winkel.blend",
                        scene="Winkel",
                        status=row["status"],
                        points=[dict(at=row["at"], angle=row["angle"])],
                        distance=75,
                        house_tone=0.65,
                    )
                )
            group = bpy.data.collections.new(name)
            bpy.context.scene.collection.children.link(group)
            counts = []
            for level in (0, 1, 2, -1):
                batch = Gap(key, width, variant, level)
                if row and row["id"].startswith("A"):batch.back_y=.94
                if row and "rise" in row:batch.rise=row["rise"]
                if row and "screen_width" in row:
                    batch.screen_width = row["screen_width"]
                    batch.back_width = row["back_width"]
                if row and "screen_height" in row:
                    batch.screen_height = row["screen_height"]
                batch.draw()
                tag = "COL_" + name if level < 0 else f"SM_{name}_Body_LOD{level}"
                mesh = batch.create(tag)
                obj = bpy.data.objects.new(tag, mesh)
                group.objects.link(obj)
                counts.append(len(mesh.loop_triangles))
                if level == 0 and key != "3e":
                    tree = BVHTree.FromPolygons(
                        [v.co for v in mesh.vertices],
                        [
                            p.vertices[:]
                            for p in mesh.polygons
                            if mesh.materials[p.material_index].name != "MAT_Foliage"
                        ],
                    )
                    for lateral in (-1.6, 0, 1.6):
                        start = Vector((lateral, -4, 1.65))
                        for j in range(19):
                            target = Vector(
                                (
                                    width * 0.90 * (j / 18 - 0.5),
                                    {
                                        "2c": 0.84,
                                        "2f": 1.34,
                                        "3a": 1.46,
                                        "3b": 2.06,
                                        "3h": 6.74,
                                        "3c": 1.84,
                                        "2b": 0.09,
                                        "3f": 1.35,
                                        "2h": 5.69,
                                        "3g": 2.04,
                                    }.get(key, 0),
                                    1.65,
                                )
                            )
                            assert tree.ray_cast(start, target - start, 14)[0], (tag, lateral, j)
                obj.select_set(True)
            print("GAME", name, counts, flush=True)
            assert all(x <= limit for x, limit in zip(counts, limits(key)))
            filename = key + ("-1" if variant else "") + ".glb"
            if row:
                filename = row["id"] + ".glb"
            bpy.ops.export_scene.gltf(
                filepath=str(out / filename),
                use_selection=True,
                export_materials="VIEWPORT",
                export_vertex_color="ACTIVE",
                export_all_vertex_colors=False,
                export_tangents=True,
                export_yup=True,
            )
            check_export(out / filename)
            root = bpy.data.objects.new(name, None)
            for obj in group.objects:
                obj.select_set(False)
                obj.parent = root
                obj.hide_set(not obj.name.endswith("_LOD0"))
                obj.hide_render = not obj.name.endswith("_LOD0")
            group.objects.link(root)
            root.location = (8 * (index % 3), 10 * ((10 if row else 5 * variant) + index // 3), 0)
    (out / "placement.json").write_text(json.dumps(dict(items=placement), indent=2) + "\n")
    (out / "street.json").write_text(json.dumps(street))
    road = json.loads((HERE.parent / "ochsen.json").read_text())[0]["probes"]
    # Западнее обмера дороги идём между порогами 178–183 и 204–209.
    west = [
        [-198, 44.9],
        [-193, 43.8],
        [-188, 42.9],
        [-183, 42.37],
        [-178, 42.36],
        [-173, 42.8],
        [-168, 43.8],
        [-163, 44.9],
        [-158, 46.2],
        [-153, 47.5],
    ]
    (out / "route.json").write_text(json.dumps(west + road))
    (out / "sites.json").write_text(json.dumps({k:v for k,v in SITES.items() if k!="3e"}))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Winkel.blend"), compress=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    for pair in args[1:]:
        key, value = pair.split("=")
        lo, hi = WIDTHS[key]
        if not lo <= float(value) <= hi:
            raise ValueError(f"{key}: {lo} … {hi} m")
        SITES[key][6] = float(value)
    build(Path(args[0]).resolve())
