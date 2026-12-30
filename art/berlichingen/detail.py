"""Следы перекладки, двор и упрощённые силуэты на дальнем уровне."""

import math
import numpy as np
from shapely import box, Polygon
from dimensions import D, R, GATE, RADIUS, SPRING, EAVE, TOP, SEAM
from frame import Plane, OAK, BOARD, X, Y

WELL = (4.785, D + 3.46, -0.072054)
BASE = "Lime_Rubble"
SLOPE = math.hypot(1, (TOP - EAVE) / (D / 2))
ROW = 13 / 7 / SLOPE - 0.256


def split_surface(m, start, axis, limits):
    """Режем треугольники по линиям волокон и рядов без внутренних перегородок."""
    faces = m.faces[start:]
    del m.faces[start:]
    for row in faces:
        parts = [list(row[2])]
        lo, hi = min(row[2][:, axis]), max(row[2][:, axis])
        for h in limits:
            if not lo + 1.0e-6 < h < hi - 1.0e-6:
                continue
            result = []
            for poly in parts:
                a, b = [], []
                for u, v in zip(poly, poly[1:] + poly[:1]):
                    d, e = u[axis] - h, v[axis] - h
                    if d <= 1.0e-8:
                        a.append(u)
                    if d >= -1.0e-8:
                        b.append(u)
                    if (d > 1.0e-8 and e < -1.0e-8) or (d < -1.0e-8 and e > 1.0e-8):
                        t = u + (v - u) * d / (d - e)
                        a.append(t)
                        b.append(t)
                result.extend(q for q in (a, b) if len(q) >= 3)
            parts = result
        for poly in parts:
            for i in range(1, len(poly) - 1):
                tri = np.array([poly[0], poly[i], poly[i + 1]])
                m.faces.append((*row[:2], tri, *row[3:]))


def settle(m, start):
    # Прогиб 53 мм под коньком, на мауэрлате остаётся исходная высота.
    span = np.linspace(-R, R, [17, 9, 5][m.lod])[1:-1]
    split_surface(m, start, 0, sorted([*span, -3.8, 1.4]))
    split_surface(m, start, 1, [ROW, ROW + 1 / 7 / SLOPE, D - ROW])
    for row in m.faces[start:]:
        x, y, z = row[2].T
        z -= 0.053 * np.maximum(0, 1 - (x / R) ** 2) * np.maximum(0, 1 - abs(y - D / 2) / (D / 2))


def traces(m):
    # Из общего атласа. Трещина над перемычкой, скол у косяка.
    import json
    from dimensions import HERE

    # Сдвиг вдоль трещины из карты окола K6. Корень от пяты старого окна.
    p = Plane(m, "Plaster")
    m.part = "Fault"
    crack = json.loads((HERE.parent / "steinhaus_k6" / "traces.json").read_text())["crack"]
    for k, (u, v) in enumerate(zip(crack, crack[1:])):
        z = 4.2 - k * 0.0237
        a = -4.909 + u * 0.00219 + 0.004 * math.sin(9 * k)
        b = -4.909 + v * 0.00219 + 0.004 * math.sin(9 * (k + 1))
        w = 0.002 + 0.003 * (1 + math.sin(1.34 * k))
        p.solid(
            "split",
            "Limestone",
            Polygon([(a - w, z), (b - w, z - 0.0237), (b + w, z - 0.0237), (a + w, z)]),
            -0.003,
            None,
        )
    for key, a, b, lo, hi in [
        ("Fissure", -5.021, -2.523, 2.23, 4.047),
        ("Flake", -1.76, -1.233, 1.122, 1.512),
        ("Fissure", -0.482, 0.367, 2.561, 3.48),
    ]:
        m.part = key
        p.block(key, "Sign", a, b, lo, hi, -0.0027, None)


def well(m):
    """Отдельная невысокая горловина well_10 с двумя деревянными стойками и воротом."""
    m.part = "Well10"
    x, y, z = WELL
    p = Plane(m, "Rim", (x, y, z), X, Y)
    n = 13 if not m.lod else 10
    for course, (lo, hi, rad) in enumerate(
        [(-0.18, 0.282, 0.727), (0.285, 0.593, 0.699), (0.596, 0.827, 0.753)]
    ):
        for i in range(n):
            angle = (i + 0.48 * (course % 2)) * math.tau / n
            a, b = angle + 0.003, angle + math.tau / n - 0.003
            shape = Polygon(
                [(r * math.cos(t), r * math.sin(t)) for r, t in ((rad, a), (rad, b), (0.468, b), (0.468, a))]
            )
            p.solid("rim", "Limestone", shape, -hi, -lo, bevel=0.009)
    p.solid(
        "shaft",
        "Dark",
        Polygon([(0.49 * math.cos(t), 0.49 * math.sin(t)) for t in np.arange(n) * math.tau / n]),
        -0.158,
        None,
    )
    p = Plane(m, "Windlass", (x, y, z))
    for side in (-0.609, 0.609):
        p.block("fork", OAK, side - 0.072, side + 0.072, 0.81, 1.961, -0.077, 0.077, grain=(0, 1))
    from shapely import Point

    q = Plane(m, "Shaft", (x, y, z + 1.71), Y)
    q.solid("axle", OAK, Point(0, 0).buffer(0.087, quad_segs=3), -0.847, 0.805, end=True)
    if not m.lod:
        for i in range(11):
            a = -0.119 + i * 0.022
            q.solid("cord" + str(i), "Rope", Point(0, 0).buffer(0.107, quad_segs=3), a, a + 0.021, bevel=0.004)
        p.block("rope", "Rope", -0.127, -0.11, 0.12, 1.706, -0.105, -0.088, grain=(0, 1))
    p.block("arm", OAK, 0.761, 0.829, 1.401, 1.773, -0.063, 0.063, grain=(0, 1))
    p.block("handle", OAK, 0.828, 1.032, 1.405, 1.461, -0.027, 0.027)
    m.part = "Sight"


def far(m):
    from hof import masonry, opening, framing, HEAD, VENT, OLD, CLOSE

    for back in (False, True):
        p = Plane(m, "Mass", (0, D if back else 0, 0), -X if back else X)
        m.part = "Yard" if back else "Core"
        a, b = (-SEAM, R) if back else (-R, SEAM)
        masonry(p, box(a, -1.51, b, EAVE), [], 0, None, BASE)
        m.part = "Gatehouse"
        a, b = (-R, -SEAM) if back else (SEAM, R)
        masonry(p, box(a, -1.51, b, HEAD), [], 0.069, None, BASE)
        framing(m, a, b, D if back else 0, back)
        m.part = "Portal"
        p.solid(
            "arch",
            OAK,
            opening(-GATE if back else GATE, RADIUS, SPRING, 0.035, n=11),
            0.041,
            None,
            grain=(0, 1),
        )
        if not back:
            for x, z, w, h in CLOSE:
                p.block("shutter", OAK, x - w / 2, x + w / 2, z, z + h, -0.041, None, grain=(0, 1))
            p.solid("door", OAK, opening(0, 0.553, 2.214, 0.247, 0.233, n=5), -0.031, None, grain=(0, 1))
            p.solid("vent", OAK, opening(VENT, 0.434, 0.776, 0.149, n=5), -0.031, None)
            p.solid("blocked", BASE, opening(OLD, 0.578, 1.98, 0.021, 0.253, n=5), -0.019, None)
        else:
            for x in [-0.18, 4.84]:
                p.block("shutter", OAK, x - 0.38, x + 0.38, 4.41, 5.49, -0.041, None, grain=(0, 1))
    m.part = "Sight"
    p = Plane(m, "Shed")
    p.block("back", OAK, 1.37, 6.186, -0.16, 3.275, D + 7.19, D + 7.24)
    Plane(m, "Pitch", (6.331, D, 0), Y).solid(
        "cap", OAK, Polygon([(3.927, 2.616), (7.45, 3.532), (7.45, 3.627), (3.927, 2.711)]), 0, 5.083
    )
    x, y, z = WELL
    p.block("well", BASE, x - 0.704, x + 0.704, z - 0.16, z + 0.827, y - 0.7, y + 0.7)
