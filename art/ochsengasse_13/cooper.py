"""An invented workday, modelled after Mendel I, fol. 103v (1485)."""

from math import exp

import joinery as j
from joinery import (
    V,
    X,
    Y,
    Z,
    beam,
    box,
    bridge,
    cos,
    hoop,
    local,
    mult,
    panel,
    pi,
    rng,
    rod,
    sin,
    start,
    tau,
    u,
)


def cask(x, y, z, r, h, opened=False, bucket=False, fresh=1.0, angle=0):
    """Split staves with a curved belly, recessed head and paired wooden hoops."""
    with local((x, y, z), angle):
        count = 14 if bucket else 22

        def radius(f):
            return r * (0.839 + 0.161 * f if bucket else 0.854 + 0.146 * sin(pi * f))

        tone = (fresh * 1.94, fresh * 1.65, fresh * 1.27)
        for i in range(count):
            a, b = (i + 0.024) * tau / count, (i + 0.976) * tau / count
            corners = [V((cos(t), sin(t), 0)) for t in (a, b, b, a)]
            verts, uv = [], []
            cut = u(-0.005, 0.005)
            steps = 1 if bucket else 5
            du, dv = u(0, 1), u(0.05, 0.81)
            for k in range(steps + 1):
                f = k / steps
                R = radius(f)
                for q, v in enumerate(corners):
                    verts.append(v * (R if q < 2 else R - 0.018) + Z * ((h + cut) * f))
                    uv.append((du + f * h * 0.68, dv + (0.085 if q in (1, 2) else 0)))
            j.batch.solid(verts, bridge(4, steps + 1), "oak", mult(tone, u(0.78, 1.21)), uv, end_grain=True)
        # Recessed planked end; alternate faces are not painted-on seams.
        head = 0.072 * h if opened else 0.932 * h
        R = radius(head / h) - 0.006
        num = 5 if bucket else 7
        for n in range(num):
            a = -R + 2 * R * n / num + 0.001
            b = -R + 2 * R * (n + 1) / num - 0.001
            va, vb = (max(0.0001, R * R - q * q) ** 0.5 for q in (a, b))
            j.batch.solid(
                [
                    (xx, yy, zz)
                    for zz in (head - 0.019, head)
                    for xx, yy in ((a, -va), (b, -vb), (b, vb), (a, va))
                ],
                bridge(4, 2),
                "oak",
                mult(tone, u(0.86, 1.1)),
                [(yy, xx) for k in range(2) for xx, yy in ((a, -va), (b, -vb), (b, vb), (a, va))],
            )
        bands = (
            (0.092, 0.157, 0.793, 0.86)
            if bucket
            else (0.063, 0.098, 0.208, 0.249, 0.728, 0.765, 0.884, 0.922)
        )
        thick = min(0.014, h * 0.028)
        for i, k in enumerate(bands):
            hoop(
                (0, 0, k * h),
                radius(k) + thick * 0.63,
                thick,
                (1.06, 0.925, 0.78) if i % 2 else (0.95, 0.84, 0.645),
            )
            if i % 2 and not bucket:
                theta = i * 0.7
                for m in (-0.039, 0, 0.039):
                    pt = V((cos(theta + m), sin(theta + m), 0))
                    hoop(
                        pt * (radius(k) + 0.007) + Z * (k * h - 0.015),
                        0.028,
                        0.0046,
                        2.77,
                        "oak",
                        Z.cross(pt),
                        10,
                    )
        if bucket:
            for d in (-1, 1):
                box((r * 0.97 * d, 0, h * 0.956), (0.027, 0.047, h * 0.311), tone)
                rod((r * 1.13 * d, 0, h * 1.038), (r * 0.85 * d, 0, h * 1.038), 0.011, 0.86)
            hoop((0, 0, h * 1.041), r * 1.058, 0.009, 1.45, "iron", -Y, 18, half=True)
        elif not opened:
            rod((0, -r * 0.87, h * 0.5), (0, -r * 1.04, h * 0.5), 0.029, 0.523, "oak", 10, 0.034)


def mallet(p, a=0):
    with local(p, a):
        rod((-0.032, 0, 0.051), (0.36, 0, 0.024), 0.014, 2.77, "oak", 10, 0.019)
        rod((0, -0.116, 0.053), (0, 0.111, 0.053), 0.055, 1.76, "oak", 11, 0.056)
        for y in (-0.089, 0.091):
            hoop((0, y, 0.053), 0.054, 0.005, 0.81, "iron", Y, 14)


def hang(x, y, z, r, n):
    rod((x, y + 0.068, z), (x, y - 0.189, z), 0.023, 1.8, "oak", 8, 0.019)
    rod((x, y - 0.165, z - 0.03), (x, y - 0.18, z + 0.056), 0.013, 1.32, "oak", 8)
    for k in range(n):
        rad = r * u(0.883, 1.11)
        hoop(
            (x + u(-0.039, 0.042), y - 0.041 - k * 0.024, z - rad + 0.015),
            rad,
            0.011,
            (u(1.6, 2.73), 1.41, 0.84),
            "oak",
            (u(-0.05, 0.05), 1, u(-0.04, 0.04)),
        )


def shop():
    start("Workroom", "06_Cooper")
    # Stand and two shelves deliberately close to the window to catch bounced light.
    for i in range(4):
        box((-2.018, 1.27 + 0.172 * i, 0.819), (2.987, 0.17, 0.074), 1.63)
    for x in (-3.29, -0.752):
        for y in (1.29, 1.745):
            box((x, y, 0.408), (0.112, 0.13, 0.845), 0.81)
        post_y = 2.127
        box((x, post_y, 1.279), (0.132, 0.133, 2.57), 0.65)
    for h in (1.586, 2.177):
        box((-2.02, 1.906, h), (2.91, 0.37, 0.056), 1.72)
        for x in (-3.29, -0.752):
            beam((x, 2.137, h - 0.348), (x, 1.794, h - 0.033), 0.071, 0.074, 0.84, n=X)
    panel(-3.59, -0.163, 0.041, 2.74, 2.203, 0.953)
    cask(-2.848, 1.56, 0.86, 0.27, 0.68, True)
    cask(-1.398, 1.52, 0.86, 0.217, 0.42, True, True)
    cask(-2.195, 1.653, 0.86, 0.226, 0.583, False)
    for x in (-2.96, -1.906, -1.409):
        cask(x, 1.922, 1.616, u(0.126, 0.172), u(0.208, 0.302), True, True, 1.2)
    hang(-0.92, 1.822, 2.46, 0.285, 3)
    hang(-2.471, 1.76, 2.36, 0.186, 2)
    # Interior glimpsed between the slats and from the loft.
    for x in (-2.832, -1.19, 1.727, 2.405):
        cask(x, 1.216, 3.051, 0.325, 0.991)
    with local((-3.581, 2.102, 0), -pi / 2):
        panel(0, 1.954, 0.05, 2.695, 0, 1.032)
    with local((-0.144, 0.152, 0), pi / 2):
        panel(0, 2.002, 0.05, 2.697, 0, 1.06)
    for x in (-1.9, -1.12, 1.08):
        box((x, 0.933, 4.608), (0.093, 0.12, 2.4), 1.45)
    for k in range(8):
        box((-0.157, 0.972, 4.19 + 0.106 * k), (2.913, 0.128, 0.096), 1.15)
    start("Outside_bench", "06_Cooper")
    for x in (-2.682, -1.513):
        for s in (-1, 1):
            beam(
                (x + s * 0.065, -0.822 + s * 0.16, 0.018),
                (x, -0.822 + s * 0.102, 0.549),
                0.084,
                0.097,
                1.315,
            )
    box((-2.102, -0.815, 0.278), (1.377, 0.075, 0.081), 0.971)
    for k in range(2):
        box((-2.062, -0.919 + k * 0.213, 0.56), (1.682, 0.209, 0.081), 1.55)
    for x in (-2.682, -1.513):
        rod((x, -0.817, 0.551), (x, -0.817, 0.604), 0.02, 0.58, "oak")
    cask(-2.586, -0.849, 0.606, 0.155, 0.31, True, True, 1.266, 0.23)
    mallet((-2.128, -0.896, 0.601), 0.144)
    # An iron-edged hoop driver with a worn hardwood grip.
    a, b = V((-1.588, -0.966, 0.628)), V((-1.422, -0.72, 0.633))
    v = (b - a).normalized()
    beam(a, b, 0.052, 0.049, 2.54)
    for t in (a + v * 0.018, b - v * 0.018):
        beam(t - v * 0.014, t + v * 0.014, 0.057, 0.054, 1.58, "iron", 0.005)
    beam(a - v * 0.026, a + v * 0.006, 0.054, 0.046, 1.74, "iron")
    cask(-3.304, -0.535, 0.016, 0.371, 0.929, False, False, 0.837, -0.624)
    cask(-0.688, -0.485, 0.006, 0.314, 0.842, True, False, 1.284)
    cask(-1.354, -0.282, 1.127, 0.163, 0.244, True, True, 1.251, -0.544)
    cask(-2.409, -0.23, 1.127, 0.123, 0.225, True, True, 1.65)
    for k in range(3):
        hoop((-1.807, -0.301, 1.139 + 0.021 * k), 0.186, 0.011, (2.21, 1.92, 1.36))
    hang(0.048, -0.027, 1.85, 0.339, 4)
    start("Stacks", "06_Cooper")
    for i in range(9):
        x = 2.817 + i * 0.091
        y = -0.231 - u(0.015, 0.141)
        h = u(0.89, 1.45)
        beam((x, y, 0.012), (x + u(-0.138, 0.086), -0.064, h), 0.085, 0.047, (u(1.34, 2.551), 1.46, 1.02))
    box((3.168, -0.278, 0.577), (1.023, 0.053, 0.078), 0.91)
    for x in (2.663, 3.673):
        box((x, -0.138, 0.577), (0.06, 0.301, 0.067), 0.847)
    with local((0, 12.95, 0), pi):
        hang(0.064, -0.048, 1.751, 0.402, 3)
        cask(1.23, -0.394, 0.423, 0.329, 0.84, True)
        cask(2.07, -0.394, 0.423, 0.287, 0.81)
        for i in range(5):
            beam(
                (-2.79 - i * 0.147, -0.32, 0.018),
                (-2.676 - i * 0.152, -0.071, u(1.24, 2.281)),
                0.132,
                0.061,
                u(0.71, 1.37),
            )
    # Curled offcuts collect next to the stock and underneath the bench.
    start("Shavings", "06_Cooper")
    for i in range(142):
        x, y = rng.choice([(-2.48, -0.92), (-1.37, -0.73), (3.161, -0.482), (-3.09, -0.448)])
        x += rng.gauss(0, 0.271)
        y = min(-0.199, y + rng.gauss(0, 0.206))
        with local((x, y, 0.017), u(0, 6.28)):
            w = u(0.003, 0.012)
            r = u(0.006, 0.021)
            verts = []
            for k in range(8):
                t = k * 0.646
                for dy in (0, w):
                    verts.append((r * sin(t) + t * 0.008, dy, r * (1 - cos(t))))
            j.batch.solid(
                verts,
                [(k, k + 2, k + 3, k + 1) for k in range(0, 14, 2)],
                "oak",
                (3.51, 2.651, 1.675),
                [(k * 0.01, dy * 0.01) for k in range(8) for dy in range(2)],
            )


def earthenware(x, y, z):
    # Wheel-thrown jug. A thick lip, recessed foot and bent handle in profile.
    with local((x, y, z), -0.38):
        profile = [
            (0.062, 0),
            (0.066, 0.012),
            (0.064, 0.021),
            (0.094, 0.071),
            (0.101, 0.112),
            (0.099, 0.144),
            (0.089, 0.168),
            (0.055, 0.218),
            (0.049, 0.247),
            (0.051, 0.258),
            (0.056, 0.261),
            (0.055, 0.269),
            (0.045, 0.273),
            (0.041, 0.26),
            (0.038, 0.229),
            (0.045, 0.215),
        ]
        n = 32
        verts = [(r * cos(t * tau / n), r * sin(t * tau / n), h) for r, h in profile for t in range(n)]
        j.batch.solid(verts, bridge(n, len(profile)), "tile", (1.438, 1.08, 0.842))
        for i in (0.057, 0.061, 0.16, 0.17, 0.176, 0.244):
            hoop(
                (0, 0, i),
                0.087 if i < 0.17 else (0.085 if i < 0.18 else 0.049),
                0.002,
                (0.79, 0.65, 0.51),
                "tile",
                N=28,
            )
        last = V((0.042, 0, 0.236))
        for i in range(13):
            phi = 0.5 * pi - i * pi / 12
            p = V((0.072 + 0.065 * cos(phi), 0, 0.168 + 0.073 * sin(phi)))
            rod(last, p, 0.013, (1.316, 1.12, 0.876), "tile", 9)
            last = p


def cloth():
    # A folded linen apron breaks at the plank edge. Two bands woven into the hem.
    start("Work_linen", "06_Cooper")
    verts, colors, faces = [], [], []
    n, m = 46, 61
    for i in range(n + 1):
        for k in range(m + 1):
            t = i / n
            s = k / m
            x = -2.812 + t * 0.473 - 0.039 * s
            fold = (
                0.015 * sin(t * 19 + 2.3 * s)
                + 0.009 * sin(t * 42 + 0.78 * s)
                + 0.0026 * sin(t * 67 - 3.1 * s)
            )
            q = 0.742 * s
            lip = 0.403 + 0.015 * sin(t * 3.1 + 0.61)
            if q <= lip:
                y = -0.61 - q
                free = max(0, 1 - ((x + 2.586) ** 2 + (y + 0.849) ** 2) / 0.033)
                z = 0.605 + (0.008 + fold * 0.377) * (1 - min(1, free * 9))
            else:
                g = (q - lip) / 0.339
                y = (
                    -0.61
                    - lip
                    - 0.032 * (1 - exp(-27 * g))
                    - 0.021 * sin(g * 2.7)
                    - fold * (0.39 + 0.88 * g)
                )
                z = 0.61 - (q - lip) * (0.957 + 0.074 * sin(t * 5.2 + 0.12)) + 0.006 * sin(t * 16 + 1.6 * g)
                x += 0.017 * sin(g * 1.1) * sin(t * 3.4) + g**2 * 0.032 * (t - 0.4)
            verts.append((x, y, z))
            colors.append((0.093, 0.201, 0.253) if k in (3, 4, 50, 51, 55) else (0.616, 0.551, 0.45))
            p = i * (m + 1) + k
            if i and k:
                faces.append((p - m - 2, p - m - 1, p, p - 1))
    j.batch.solid(verts, faces, "linen", 1, tones=colors)
    for i in range(n):
        p = V(verts[i * (m + 1) + m])
        rod(p, p + V((u(-0.006, 0.006), -0.005, -u(0.014, 0.029))), 0.0019, 0.93, "linen", 4)


def details():
    start("Last_order", "06_Cooper")
    earthenware(-0.996, -0.329, 1.128)
    earthenware(-2.528, 1.992, 1.62)
    cloth()

    import craft

    craft.wicker()
    craft.upper_room()
    craft.yard()
