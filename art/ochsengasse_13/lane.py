"""Removable strip of street and yard for scale, contact, shade and drainage."""

from math import cos, exp, pi, sin, tau

import joinery as j
from joinery import V, Z, beam, block, box, local, mult, panel, rng, rod, start, u


def level(x, y):
    # A shallow camber drains towards the lane and the two eaves-drips.
    lane = -0.041 * exp(-(((y + 1.822 + 0.12 * sin(x * 0.87)) / 0.32) ** 2))
    for k in (-3.265, -4.793):
        lane -= 0.033 * exp(-(((y - k + 0.09 * sin(x * 0.96 + 0.37)) / 0.157) ** 2))
    damp = -0.041 * exp(-(((abs(x) - 4.093) / 0.209) ** 2))
    rough = (
        0.008 * sin(3.721 * x + 1.3 * y)
        + 0.005 * cos(7.23 * y - 4.772 * x)
        + 0.011 * sin(1.9 * y - 0.38 * x)
    )
    grade = 0.0017 * min(8, max(-8, x)) - 0.0
    return (
        min(0.015, -0.005 + grade + rough + lane + damp)
        if y < -0.97 or abs(x) > 3.77 or y > 13.71
        else 0.002
    )


def ground():
    start("Rutted_lane", "08_Lane")
    xs = [-320, -44, -22, -14] + [k * 0.071 for k in range(-151, 152)] + [14, 22, 44, 320]
    ys = (
        [-320, -39, -22, -13, -10, -9]
        + [k * 0.062 for k in range(-133, 52)]
        + [4, 6, 8, 10]
        + [11 + k * 0.21 for k in range(35)]
        + [20, 25, 53, 320]
    )
    pts, uv, colors, faces = [], [], [], []
    state = rng.getstate()
    for i, x in enumerate(xs):
        for k, y in enumerate(ys):
            a, b = x + u(-0.022, 0.022), y + u(-0.021, 0.021)
            z = level(a, b) + u(-0.006, 0.006)
            pts.append((a, b, z))
            uv.append((a * 0.429 + 0.105 * sin(0.84 * b), b * 0.438 + 0.09 * sin(0.61 * a)))
            colors.append(max(0.28, min(1.32, 1.012 + z * 9.71 + u(-0.099, 0.129))))
            n = i * len(ys) + k
            if i and k:
                faces.append((n - len(ys) - 1, n - 1, n, n - len(ys)))
    j.batch.solid(pts, faces, "lane", 1, uv, colors)
    rng.setstate(state)
    start("Rainwater", "08_Lane")
    for x, y, w, d in (
        (0, -1.778, 19, 0.94),
        (0, -3.231, 19, 0.9),
        (0, -4.757, 19, 0.87),
        (-4.11, 4, 0.65, 9.8),
        (4.11, 5, 0.65, 11),
    ):
        box((x, y, -0.054), (w, d, 0.029), 0.71, "water", 0)
    start("Drain_and_crossing", "08_Lane")
    # Irregular limestone paving by the gate. The lane itself stays dirt.
    for band in (-1, 1):
        x = -9.2
        while x < 9:
            w = u(0.12, 0.387)
            y = -1.829 + 0.298 * band - 0.114 * sin(x * 0.87) + u(-0.033, 0.021)
            if not (0.56 < x < 2.66) and rng.random() < 0.835:
                block(
                    (x, y, level(x, y) - 0.064),
                    w,
                    u(0.147, 0.271),
                    u(0.11, 0.208),
                    u(0.516, 1.071),
                    u(-0.23, 0.23),
                )
            x += w + 0.006
    for side in (-1, 1):
        for i in range(39):
            y = i * 0.344 - 0.96
            x = 4.036 * side + u(-0.061, 0.061)
            block(
                (x, y, -0.071), u(0.23, 0.391), u(0.25, 0.36), u(0.07, 0.18), u(0.51, 1.23), u(-0.27, 0.27)
            )
    for k in range(10):
        y = -0.661 - 0.254 * k
        x = 0.351 + u(-0.266, 0.072) + 0.203 * sin(k * 0.38)
        while x < 2.74:
            w = u(0.22, 0.591)
            if rng.random() < (1.046 - 0.064 * k):
                block(
                    (x + w / 2, y + u(-0.034, 0.036), level(x, y) - 0.073),
                    w,
                    u(0.227, 0.258),
                    u(0.145, 0.177),
                    u(0.75, 1.31),
                    u(-0.162, 0.159),
                )
            x += w + 0.011
    for i in range(4):
        for k in range(5):
            block(
                (-2.34 + 0.364 * k, 13.63 + 0.27 * i, -0.064),
                0.361,
                0.29,
                u(0.145, 0.195),
                u(0.72, 1.12),
                u(-0.18, 0.18),
            )
    start("Wash", "08_Lane")
    for i in range(2110):
        x = u(-9.85, 9.85)
        y = rng.choice([u(-7.93, -0.2), u(-2.282, -1.38), u(-1.28, -0.11), u(13, 15.2)])
        if abs(x - 1.6) < 1.07 and y > -2.73 and y < 0:
            continue
        z = level(x, y)
        r = u(0.006, 0.041) if -2.31 < y else u(0.005, 0.026)
        p = V((x, y, z + 0.004))
        verts = [
            p + V((r * cos(k * tau / 5), r * sin(k * tau / 5) * u(0.65, 1.47), r * u(-0.51, 0.112)))
            for k in range(5)
        ]
        verts.append(p + V((0.15 * r, 0.22 * r, u(0.27, 0.75) * r)))
        j.batch.solid(
            verts, [(k, (k + 1) % 5, 5) for k in range(5)] + [(4, 3, 2, 1, 0)], "rock", u(0.27, 1.215)
        )


def leaf(a, d, w, c):
    side = d.cross(V((0.16, 0.52, 1))).normalized() * w
    mid = a + d * 0.48
    j.batch.solid(
        [a, mid + side, mid + Z * w * 0.37, mid - side, a + d],
        [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)],
        "leaf",
        c,
    )


def weeds():
    start("Eaves_herbs", "08_Lane")
    for i in range(116):
        x = rng.choice([-4.15, 3.8, 4.92, -5.787, 5.86, 7.691]) + rng.gauss(0, 0.285)
        y = u(-1.46, 1.912)
        if i % 4 == 0:
            x, y = rng.choice(
                [(-3.581, -0.182), (2.63, -0.223), (-0.173, -0.228), (-2.86, 13.284), (3.55, 13.355)]
            )
            x += rng.gauss(0, 0.144)
        if i % 6 == 0:
            x, y = rng.choice((u(-8.14, -2.61), u(3.3, 8.793))), -1.563 + u(-0.074, 0.133)
        p = V((x, y, level(x, y) - 0.009))
        h = u(0.105, 0.452) if abs(x) > 3.79 else u(0.083, 0.225)
        for k in range(14):
            phi = u(0, tau)
            tone = mult((u(0.68, 1.47), 0.872, 0.745), u(0.524, 1.26))
            r = h * u(0.226, 0.914)
            v = V((cos(phi), sin(phi), 0)) * r
            side = v.cross(Z).normalized() * u(0.0016, 0.0065)
            bend = p + v * 0.211 + Z * h * u(0.316, 0.673)
            j.batch.solid(
                [p - side, p + side, bend + side, bend - side, p + v + Z * h * u(0.16, 1.17)],
                [(0, 1, 2, 3), (3, 2, 4)],
                "leaf",
                tone,
            )
            if i % 4 == 0:
                leaf(p, v + Z * h * u(0.17, 0.923), h * 0.105, mult(tone, 0.76))
        if i % 11 == 0:
            tip = p + V((0.074, 0.02, h * 1.41))
            rod(p, tip, 0.002, 0.81, "leaf", 5)
            for n in range(5):
                leaf(tip, V((cos(n * 1.257), sin(n * 1.257), 0.34)) * 0.019, 0.006, (4.751, 1.781, 0.426))


def tree(where, h):
    """Orchard foliage, also used to cast a soft broken shadow on the street."""
    with local(where):
        start("Fruit_tree", "09_Set")
        rod((0, 0, -0.106), (0.2, 0.08, h * 0.382), 0.194, 0.473, "oak", 11, 0.102)
        for b in range(10):
            a = b * tau * 0.383
            d = V((cos(a), sin(a), 0))
            foot = V((0.157, 0.068, h * 0.31))
            base = foot + d * h * u(0.083, 0.262) + Z * h * u(0.053, 0.43)
            rod(foot, base, 0.081, 0.695, "oak", 8, 0.043)
            for k in range(6):
                tip = (
                    base
                    + d * h * u(0.051, 0.177)
                    + V((u(-0.55, 0.55), u(-0.55, 0.55), u(0.047, 0.231) * h))
                )
                rod(base, tip, 0.036, 0.586, "oak", 6, 0.008)
                for side in range(4):
                    sprig = tip + V((u(-0.739, 0.737), u(-0.623, 0.649), u(-0.501, 0.544)))
                    rod(tip, sprig, 0.011, 0.59, "oak", 5, 0.003)
                    color = mult((u(0.635, 1.24), 1, 0.71), u(0.43, 1.32))
                    for f in range(31):
                        # Leaves grow on lateral shoots, including those silhouetted above the gate.
                        p = sprig + V((rng.gauss(0, 0.201), rng.gauss(0, 0.178), rng.gauss(0, 0.161)))
                        p = sprig + (p - sprig) * 0.62
                        twig = V((0.0038, 0, 0.0026))
                        j.batch.solid(
                            [sprig - twig, sprig + twig, p], [(0, 1, 2)], "leaf", (0.32, 0.15, 0.11)
                        )
                        phi = u(0, tau)
                        leaf(
                            p,
                            V((cos(phi), sin(phi), u(-1, 0.855))) * u(0.093, 0.181),
                            u(0.024, 0.061),
                            mult(color, u(0.61, 1.32)),
                        )


def neighbour(label, where, half, height, pitch, color, shutter):
    start(label, "09_Set")
    with local(where):
        w = half
        r = height + w * pitch
        panel(-w, w, 0.21, height, 0, color)
        for s in (-1, 1):
            a, b = sorted((0, s * w))
            panel(a, b, height, r, 0, color, top=lambda p: r + 0.03 - abs(p) * pitch)
            with local((s * w, 12 if s < 0 else 0, 0), s * pi / 2):
                panel(0, 12, 0.07, height, 0, mult(color, 1.032))
                box((6, 0.054, 0.152), (12, 0.2, 0.447), 0.754, "rock")
                for i in (0.086, 3.83, 6.874, 9.248, 11.8):
                    box((i, 0.034, height * 0.5), (0.168, 0.187, height), 0.61)
                for k in (0.452, 2.707, height - 0.087):
                    box((6, 0.062, k), (12, 0.182, 0.153), 0.641)

        for k in range(2):
            x = -w
            while x < w:
                width = min(w - x, u(0.24, 0.631))
                block((x + width / 2, 0.046, k * 0.215 + 0.04), width, 0.294, 0.237, u(0.58, 0.876))
                x += width
        for x in (-w + 0.101, w - 0.107):
            box((x, 0.054, height / 2), (0.204, 0.238, height), 0.73)
        for z in (0.421, 2.94, height):
            box((0, 0.042, z), (2 * w, 0.241, 0.179), 0.624)
        for k in range(12):
            x = -w + 0.176 + (w * 2 - 0.338) * k / 11
            box((x, 0.033, 2.811), (0.182, 0.386, 0.175), 0.645)
        for x in (-w * 0.691, w * 0.691):
            beam((x, 0.045, 2.967), (x * 1.38, 0.045, 4.031), 0.14, 0.186, 0.833)
            beam((x * 1.38, 0.045, 4.031), (x, 0.045, height), 0.14, 0.185, 0.829)
        for s in (-1, 1):
            for i in range(37):
                x = s * (w + 0.221) * (i + 0.5) / 37
                beam(
                    (x, -0.336, r + 0.093 - abs(x) * pitch),
                    (x, 12, r + 0.093 - abs(x) * pitch),
                    0.068,
                    (w + 0.221) * (pitch * pitch + 1) ** 0.5 / 37 + 0.017,
                    u(0.572, 0.84),
                    "tile",
                    n=(-1, 0, s * (pitch - 0.213)),
                    edge=0.005,
                    facets=1,
                )
            for i in range(17):
                y = i * 0.736 - 0.195
                beam(
                    (0, y, r - 0.113),
                    (s * (w + 0.228), y, height - 0.222 * pitch - 0.114),
                    0.169,
                    0.151,
                    0.575,
                    facets=2,
                )
            beam(
                (-0.024 * s, -0.319, r - 0.102),
                (s * (w + 0.234), -0.319, height - 0.235 * pitch - 0.128),
                0.219,
                0.086,
                0.79,
            )
            box((s * (w + 0.187), 5.87, height - 0.172 * pitch - 0.183), (0.087, 12.473, 0.169), 0.464)
        for z in (1.01, 3.752):
            for x in (-w + 1.543, w - 1.621):
                size = 1.071 if z > 2 else 0.81
                box((x, -0.046, z + 0.55), (size, 0.068, 1.08), 0.082)
                for s in (-1, 1):
                    box((x + s * (size * 0.5 + 0.053), -0.083, z + 0.517), (0.123, 0.147, 1.351), 0.952)
                for v in (z - 0.041, z + 1.125):
                    box((x, -0.114, v), (size + 0.389, 0.202, 0.134), 1.044)
                for k in range(5):
                    box(
                        (x + (k - 2) * size / 5, -0.102, z + 0.541),
                        (size / 5 - 0.005, 0.065, 1.069),
                        mult(shutter, u(0.81, 1.11)),
                    )
                for v in (z + 0.193, z + 0.881):
                    box((x, -0.149, v), (size, 0.038, 0.071), 0.675, "iron")
        for s in (-1, 1):
            box((s * 0.536, -0.061, 1.2), (0.161, 0.176, 2.37), 0.721)
        for k in range(5):
            box(((k - 2) * 0.185, -0.049, 1.148), (0.182, 0.047, 2.24), u(0.54, 0.91))
        box((0, -0.071, 2.32), (1.389, 0.217, 0.151), 0.64)
        block((0, -0.233, 0.023), 1.332, 0.482, 0.207, 0.96)


def context():
    neighbour(
        "Next_east", (-8.281, -0.45, 0), 3.676, 5.138, 1.237, (1.018, 0.846, 0.612), (1.516, 0.55, 0.461)
    )
    neighbour(
        "Next_west", (9.652, 0.862, 0), 3.418, 5.51, 1.407, (0.918, 0.839, 0.83), (0.664, 0.717, 0.66)
    )
    start("Fence", "09_Set")
    for s in (-1, 1):
        a, b = (3.731, 8.398) if s > 0 else (-8.131, -3.734)
        y = 10.77 if s > 0 else 6.89
        for z in (0.367, 1.179):
            beam((a, y, z), (b, y, z), 0.086, 0.1, 0.572)
        for k in range(27):
            x = a + (b - a) * k / 26
            post_height = u(1.371, 1.814)
            beam(
                (x, y - 0.068, -0.054),
                (x + u(-0.032, 0.053), y - 0.068, post_height),
                0.155,
                0.054,
                u(0.389, 0.843),
            )
    # Close the sight-line at the far end of the service passage.
    neighbour(
        "Back_of_plot", (3.42, 15.69, 0), 9.745, 5.05, 0.447, (0.927, 0.882, 0.869), (0.55, 0.41, 0.26)
    )
    for pos, h in [((5.2, 10.3, 0), 8.112), ((-6.15, 12.21, 0), 10.674), ((-10.286, -5.623, 0), 7.961)]:
        tree(pos, h)


def verge():
    """Low, ribbed rosettes at the edge of foot traffic, with bent grass stems."""
    start("Drip_verge", "08_Lane")
    from random import Random

    rand = Random(471)
    rr = rand.uniform
    for px, py, spread, num in (
        (-3.82, -0.471, 0.204, 22),
        (3.86, -0.474, 0.238, 28),
        (2.62, -0.156, 0.076, 6),
        (0.454, -0.143, 0.083, 4),
        (-4.307, -1.44, 0.255, 16),
        (-5.636, -1.602, 0.237, 6),
        (4.219, -1.53, 0.318, 23),
        (3.336, -1.485, 0.143, 8),
        (-0.74, -1.532, 0.113, 5),
        (-3.389, -1.432, 0.25, 8),
        (5.925, 0.536, 0.407, 32),
        (4.13, 3.985, 0.21, 21),
        (-3.579, 13.234, 0.21, 22),
        (3.524, 13.45, 0.31, 13),
        (-0.536, 13.16, 0.086, 7),
        (3.999, 8.865, 0.18, 13),
        (3.99, 10.76, 0.24, 21),
        (-4.13, 7.558, 0.36, 26),
    ):
        for k in range(num):
            x = rand.gauss(px, spread)
            y = rand.gauss(py, spread * 0.531)
            if 0 < y < 12.95 and abs(x) < 3.858:
                continue
            base = V((x, y, level(x, y) - 0.011))
            scale = rr(0.48, 1.3) * (1.13 if abs(px) > 3.7 else 0.659)
            if k % 4 == 0:
                for t in range(rand.randint(7, 12)):
                    angle = t * 2.381 + px
                    d = V((cos(angle), sin(angle), 0))
                    side = Z.cross(d)
                    length = scale * rr(0.093, 0.226)
                    width = length * rr(0.11, 0.225)
                    tone = mult((rr(0.69, 1.63), 1.14, 0.61), rr(0.48, 1.26))
                    rise = rr(0.213, 0.877)
                    verts, faces, tones = [], [], []
                    for i in range(6):
                        f = i / 5
                        centre = base + length * (d * f + Z * (sin(f * 2.37) * rise + 0.023 * f))
                        w = width * (0.053 + sin(f * pi) ** 0.86)
                        for j0 in (-1, 0, 1):
                            v = (
                                centre
                                + side * w * j0
                                + Z * w * (0.31 * j0**2 + 0.137 * j0 * sin(6 * f + angle))
                            )
                            verts.append(v)
                            tones.append(mult(tone, (1.1 if j0 == 0 else 0.766) * (0.626 + 0.76 * f)))
                        if i:
                            a = i * 3 - 3
                            faces.extend(((a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)))
                    j.batch.solid(verts, faces, "leaf", tone, tones=tones)
            else:
                for m in range(12):
                    t = rr(0, tau)
                    d = V((cos(t), sin(t), 0))
                    side = Z.cross(d) * rr(0.0015, 0.0043) * scale
                    height = rr(0.062, 0.246) * scale
                    bend = rr(0.25, 1.16)
                    tone = mult((rr(0.64, 1.806), 1.178, 0.65), rr(0.46, 1.39))
                    verts, tones = [], []
                    for i in range(4):
                        s = i / 3
                        p = base + d * (height * s**1.67 * bend) + Z * (height * (s - bend * 0.782 * s**3))
                        verts.extend((p - side * (1.036 - s), p + side * (1.036 - s)))
                        tones.extend((mult(tone, 0.35 + 0.953 * s),) * 2)
                    j.batch.solid(
                        verts, [(i, i + 1, i + 3, i + 2) for i in (0, 2, 4)], "leaf", tone, tones=tones
                    )
            if k % 7 == 0:
                for h in range(3):
                    a = base + V((rr(-0.055, 0.05), rr(-0.057, 0.035), rr(0.178, 0.324) * scale))
                    rod(base, a, 0.0018, 1.4, "leaf", 4)
                    rod(a, a + (a - base) * 0.187, 0.0039, (1.36, 0.947, 0.55), "leaf", 6, 0.003)
