"""Деревянное колесо в сборочной раме, отходы тески и кольцо на горне."""

from math import cos, sin, tau
import numpy as np
from section import Plane, X, Y, Z, OAK, IRON, TILE, Polygon
from yardwork import sloping_roof


def ring(p, name, x, z, r, thickness, depth, width, material, n):
    def point(a, h):
        return (x + h * cos(a), z + h * sin(a))

    for j in range(n):
        low, high = tau * j / n, tau * (j + 1) / n
        quad = [point(low, r - thickness), point(low, r), point(high, r), point(high, r - thickness)]
        a = (low + high) * 0.5
        p.solid(name + str(j // 3), material, Polygon(quad), depth, depth + width, (-sin(a), cos(a)))


def shop(m, parts, smith, member, shift, lift):
    m.part = "Awning"
    p = Plane(m, "shop")
    for name, item in parts.items():
        if item[1] not in (7, 8):
            continue
        if m.lod == 2 and not name.startswith("CanPost"):
            continue
        if m.lod == 1 and name.startswith(("CanRafter", "CanBrace", "RackTie")):
            continue
        member(m, name, item, lambda v: v + [shift, 0, 0], lift if item[1] == 8 else 0)
    a, b, d = (-3.07 + shift, -1.43 + shift, 1.31) if smith else (1.18, 3.54, 1.47)
    # Уклон снят с CanRafter в исходнике. Низ настила опирается на
    # поперечные латы, а сами латы лежат на пяти ногах.
    fall = 0.683 * (d + 0.35) / (d + 0.165)
    sloping_roof(p, a - 0.167, b + 0.167, 3.10, d + 0.35, fall, True, rafters=False)
    if m.lod == 2:
        return
    if not m.lod:
        # Реальные ряды по уклону малого ската, у свеса выступают носики.
        length = np.hypot(d + 0.35, fall)
        roof = Plane(m, "cover", p.point(0, 3.10, 0.045), X, (-Y * (d + 0.35) - fall * Z) / length)
        for j in range(10):
            u = 0.138 + j * (length - 0.315) / 9
            roof.block("batten" + str(j), OAK, a - 0.064, b + 0.064, u - 0.035, u + 0.035, -0.080, -0.0175)
        count = round((b - a + 0.334) / 0.182)
        for j in range(10):
            edges = np.linspace(a - 0.167, b + 0.167, count + 1)
            if j % 2:
                edges = np.r_[edges[0], (edges[:-1] + edges[1:]) / 2, edges[-1]]
            for i, (l, h) in enumerate(zip(edges, edges[1:])):
                y = (j + 1) * length / 10
                poly = [
                    (l + 0.002, y - length / 10),
                    (h - 0.002, y - length / 10),
                    (h - 0.002, y),
                    (h - 0.029, y + 0.024),
                    (l + 0.029, y + 0.024),
                    (l + 0.002, y),
                ]
                roof.solid(
                    f"tile_{i}_{j}",
                    TILE,
                    Polygon(poly),
                    0.066,
                    0.083 + 0.003 * ((j * 5 + i * 7) % 4),
                    grain=(0, 1),
                )
    if smith:
        m.part = "Ironwork"
        x = shift - 2.287
        for z in (0.14, 0.491):
            # Кованая стяжка у пня, под нижней опорой наковальни.
            ring(
                Plane(m, "band", (x, -0.705, z + lift), X, Y),
                "bind",
                0,
                0,
                0.235,
                0.012,
                -0.037,
                0.037,
                IRON,
                14,
            )
        # Простой обод висит на уже расставленном Hook, справа от горна.
        # Ни двойного шва, ни второй улики на нём нет.
        p.block("pad", OAK, -1.683, -1.524, 1.552, 1.718, -0.081, 0.018, grain=(0, 1))
        ring(p, "hoop", -1.542, 1.058, 0.362, 0.024, -0.115, 0.061, IRON, 42 if not m.lod else 18)
        if not m.lod:
            for j in range(3):
                u = x + 0.46 + j * 0.14
                p.block("haft", IRON, u, u + 0.019, 0.832, 1.892 - j * 0.081, -0.079, -0.054, grain=(0, 1))
                p.block("jaw", IRON, u - 0.022, u + 0.04, 0.817, 0.942, -0.095, -0.042)
                ring(p, "tong", u + 0.011, 1.905 - j * 0.081, 0.042, 0.011, -0.078, 0.027, IRON, 10)
            p.block("hold", IRON, x + 0.39, x + 0.831, 1.712, 1.742, -0.105, 0)
        # Остаток угля на поду, без открытого пламени.
        if not m.lod:
            rng = np.random.default_rng(133)
            for i in range(38):
                u = x + rng.uniform(-0.392, 0.271)
                h = rng.uniform(0.028, 0.083)
                p.solid(
                    "coal" + str(i),
                    "Dark",
                    Polygon(
                        [
                            (u - h, 0.85),
                            (u + h, 0.85),
                            (u + 0.65 * h, 0.86 + 0.86 * h),
                            (u - 0.18 * h, 0.865 + 1.26 * h),
                            (u - h, 0.865 + 0.54 * h),
                        ]
                    ),
                    rng.uniform(0.06, 0.57),
                    0.67,
                )
        return
    m.part = "Spokes"
    # Двенадцать спиц. Косяки между перекладинами, низ обода на RackBed.
    x = 2.40
    z = 0.14 + 0.578 + lift
    ring(p, "felloe", x, z, 0.578, 0.067, -0.962, 0.102, "Oak_Fresh", 36 if not m.lod else 18)
    ring(p, "hub", x, z, 0.112, 0.071, -1.125, 0.428, "Oak_Fresh", 16)
    for j in range(12):
        a = tau * j / 12
        u, v = np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)])
        poly = Polygon(
            [
                np.array([x, z]) + u * h + v * w
                for h, w in ((0.102, -0.031), (0.518, -0.019), (0.518, 0.019), (0.102, 0.031))
            ]
        )
        p.solid("spoke" + str(j), "Oak_Fresh", poly, -0.936, -0.886, u)
    if m.lod:
        return
    ring(p, "iron", x, z, 0.119, 0.012, -1.118, 0.039, IRON, 16)
    # Свежие вытесанные заготовки у правой стойки.
    for j in range(5):
        h = 1.31 + j * 0.122
        u = 3.56 + 0.07 * j
        p.solid(
            "stock" + str(j),
            "Oak_Fresh",
            Polygon([(u, 0.12), (u + 0.062, 0.12), (u - 0.18, h), (u - 0.234, h)]),
            -0.569 + j * 0.023,
            -0.504 + j * 0.023,
            (-0.229, h),
        )
