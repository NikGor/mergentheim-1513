"""Деревянные переплёты и ставни. В пробе положение закреплено."""

from math import cos, sin, radians, tau
from random import Random
from frame import BOARD, GLASS, IRON, OAK, Plane, Polygon


def shutter(wall, name, x, lo, hi, width, side, angle):
    a = radians(angle)
    u = side * cos(a) * wall.u - sin(a) * wall.depth
    plane = Plane(wall.mesh, wall.name + name, wall.point(x, 0, -0.048), u)
    count = max(3, round(width / 0.18)) if not wall.lod else 1
    rng = Random(wall.name + name)
    cuts = [0] + [(i + rng.uniform(-0.13, 0.13)) * width / count for i in range(1, count)] + [width]
    for i, (l, r) in enumerate(zip(cuts, cuts[1:])):
        tip = rng.uniform(-0.008, 0.009)
        plane.block(
            str(i),
            BOARD,
            l + 0.001,
            r - 0.001,
            lo + tip,
            hi + tip * 0.61,
            -0.017,
            0.017,
            grain=(0, 1),
            bevel=0.004,
            tone=rng.uniform(0.76, 1.06) if not wall.lod else 0.95,
        )
    if not wall.lod:
        for i, z in enumerate([lo + 0.17, hi - 0.17]):
            d = -0.042 if side < 0 else 0.017
            plane.block(f"bar{i}", BOARD, 0, width - 0.026, z - 0.048, z + 0.048, d, d + 0.025, bevel=0.003)
            d = -0.049 if side < 0 else 0.042
            plane.block(f"strap{i}", IRON, -0.018, width * 0.76, z - 0.018, z + 0.018, d, d + 0.007)
            # Поворотная втулка, палец и неподвижная лапка в косяке.
            wall.block(name + f"pin{i}", IRON, x - 0.015, x + 0.015, z - 0.066, z + 0.048, -0.071, -0.011)
            wall.block(name + f"heel{i}", IRON, x - 0.022, x + 0.022, z - 0.063, z - 0.039, -0.062, 0.019)
            plane.block(f"eye{i}", IRON, -0.017, 0.021, z - 0.03, z + 0.03, -0.048, 0.048)
            for k in range(3):
                x0 = width * (0.14 + 0.26 * k)
                cap = Polygon(
                    [(x0 + 0.011 * cos(tau * m / 6), z + 0.011 * sin(tau * m / 6)) for m in range(6)]
                )
                plane.solid(
                    f"stud{i}{k}",
                    IRON,
                    cap,
                    -0.055 if side < 0 else 0.049,
                    -0.049 if side < 0 else 0.055,
                    bevel=0 if wall.mesh.seed.startswith("house_") else 0.0015,
                )


def window(wall, key, a, b, lo, hi, angles, lights=2, glazed=True, recess=None):
    mid = (a + b) / 2
    if wall.lod == 2:
        wall.block(
            key, OAK, a - 0.005, b + 0.005, lo - 0.005, hi + 0.005, 0.001, None, grain=(0, 1), tone=0.69
        )
        return
    # Отдельные стёкла слегка развернуты в пределах четверти переплёта.
    if recess is not None:
        recess(wall, key, a, b, lo, hi)
    elif wall.lod or not glazed:
        # Тёмная сторона притвора в глубине ниши. Жилые окна с решёткой.
        pad = 0.009 if wall.lod and wall.mesh.seed.startswith("house_") else 0
        wall.block(key + "stop", BOARD, a - pad, b + pad, lo - pad, hi + pad, 0.186, 0.2, tone=0.69)
    else:
        for i in range(lights):
            x0, x1 = a + i * (b - a) / lights, a + (i + 1) * (b - a) / lights
            for j, (z0, z1) in enumerate(((lo, hi - 0.32), (hi - 0.32, hi))):
                delta = 0.016 if (i + j) % 2 else -0.014
                wall.mesh.face(
                    key + f"pane{i}{j}",
                    GLASS,
                    [
                        wall.point(x, z, d)
                        for x, z, d in [
                            (x0, z0, 0.17),
                            (x1, z0, 0.17 + delta),
                            (x1, z1, 0.17 + delta),
                            (x0, z1, 0.17),
                        ]
                    ],
                    wall.u,
                )
        wall.block(key + "stop", BOARD, a, b, lo, hi, 0.192, 0.2, tone=0.705)
    for i, x in enumerate([a + 0.03, b - 0.03] + ([mid] if lights == 2 else [])):
        wall.block(
            key + f"post{i}", BOARD, x - 0.03, x + 0.03, lo, hi, 0.045, 0.193, grain=(0, 1), bevel=0.003
        )
    wall.block(key + "sill", BOARD, a - 0.096, b + 0.096, lo - 0.064, lo, -0.127, 0, bevel=0.005)
    wall.block(key + "rail", BOARD, a, b, hi - 0.342, hi - 0.301, 0.065, 0.193, bevel=0.003)
    if not glazed and not wall.lod:
        for i in range(1, 6):
            if lights == 2 and i == 3:
                continue
            x = a + (b - a) * i / 6
            wall.block(key + f"rod{i}", OAK, x - 0.017, x + 0.017, lo, hi, 0.108, 0.142, grain=(0, 1))
        for i in range(1, 4):
            h = lo + (hi - lo - 0.342) * i / 4
            wall.block(key + f"batten{i}", OAK, a, b, h - 0.018, h + 0.018, 0.079, 0.108)
    if not wall.lod and glazed:
        for i in range(1, lights * 3):
            x = a + (b - a) * i / (lights * 3)
            if lights == 2 and i == 3:
                continue
            wall.block(key + f"lead{i}", IRON, x - 0.009, x + 0.009, lo, hi, 0.132, 0.191)
        for i in range(1, 5):
            z = lo + i * (hi - lo) / 5
            wall.block(key + f"strip{i}", IRON, a, b, z - 0.007, z + 0.007, 0.119, 0.133)
    for i, (x, side) in enumerate([(a, 1), (b, -1)]):
        shutter(wall, key + str(i), x, lo + 0.018, hi - 0.012, (b - a) / 2 - 0.005, side, angles[i])


def stud(wall, name, x, z, r=0.015, d=-0.009, metal=False):
    contour = Polygon([(x + r * cos(i * tau / 8), z + r * sin(i * tau / 8)) for i in range(8)])
    wall.solid(name, IRON if metal else OAK, contour, d, None if metal else 0.002, end=True, tone=1.22)


def door(wall, name, a, b, lo, hi, loft=False):
    if wall.lod == 2:
        wall.block(
            name, OAK, a - 0.005, b + 0.005, lo - 0.005, hi + 0.005, 0.001, None, grain=(0, 1), tone=0.72
        )
        return
    wall.block(name + "stop", BOARD, a, b, lo, hi, 0.083, 0.118, grain=(0, 1), tone=0.71)
    count = round((b - a) / 0.19) if not wall.lod else 2
    for i in range(count):
        x = a + (b - a) * i / count
        wall.block(
            name + str(i),
            BOARD,
            x + 0.001,
            x + (b - a) / count - 0.001,
            lo + 0.005,
            hi - 0.005,
            0.048,
            0.083,
            grain=(0, 1),
            bevel=0.004,
            tone=0.98 + 0.08 * cos(i * 2.7) if not wall.lod else 0.98,
        )
    if wall.lod:
        return
    for j, z in enumerate([lo + 0.225, hi - 0.23]):
        # Жиковина с сужением, палец у правого косяка.
        tip = b - (b - a) * 0.64
        shape = Polygon([(tip, z - 0.013), (b - 0.01, z - 0.03), (b - 0.01, z + 0.03), (tip, z + 0.013)])
        wall.solid(name + f"strap{j}", IRON, shape, 0.032, 0.048, bevel=0.002)
        wall.block(name + f"hook{j}", IRON, b - 0.023, b, z - 0.069, z + 0.038, 0.007, 0.062)
        for k in range(4):
            stud(
                wall, name + f"rivet{j}{k}", tip + 0.038 + (b - tip - 0.094) * k / 3, z, 0.009, 0.031, True
            )
    if loft:
        return
    x = a + 0.18
    wall.block("plate", IRON, x - 0.048, x + 0.048, 0.984, 1.187, 0.035, 0.048, bevel=0.005)
    wall.block("eye", IRON, x - 0.015, x + 0.015, 1.123, 1.155, -0.008, 0.04)
    for i in range(16):

        def p(j, r, d):
            return wall.point(x + r * cos(tau * j / 16), 1.069 + r * sin(tau * j / 16), d)

        for j in range(5):

            def ring(m, n):
                return p(m, 0.071 + 0.009 * cos(tau * n / 5), -0.014 + 0.009 * sin(tau * n / 5))

            wall.mesh.face(
                "pull", IRON, [ring(i, j), ring(i, j + 1), ring(i + 1, j + 1), ring(i + 1, j)], wall.u
            )


def shelf(wall, a, b):
    if wall.lod:
        return
    wall.block("shelf", BOARD, a - 0.185, b + 0.185, 0.99, 1.056, -0.39, -0.071, bevel=0.005)
    for i, x in enumerate((a - 0.077, b + 0.077)):
        plane = Plane(wall.mesh, f"bracket{i}", wall.point(x, 0, 0), wall.depth)
        plane.solid(
            "support",
            OAK,
            Polygon(
                [
                    (-0.34, 0.99),
                    (-0.041, 0.66 + 0.041 * 0.33 / 0.34),
                    (-0.041, 0.79 + 0.041 * 0.20 / 0.21),
                    (-0.21, 0.99),
                ]
            ),
            -0.042,
            0.042,
            (1, -1),
            bevel=0.004,
        )
        wall.block(f"tenon{i}", OAK, x - 0.042, x + 0.042, 0.69, 0.99, -0.041, 0, grain=(0, 1), bevel=0.004)
