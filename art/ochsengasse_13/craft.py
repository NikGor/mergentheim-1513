"""Fittings, stonework and workaday objects near the eye of a passer-by."""

from math import cos, exp, pi, sin, tau
from random import Random

import joinery as j
from joinery import V, X, Y, Z, beam, box, hoop, local, mult, rod

rng = Random(1397)
u = rng.uniform


def tread(x, y, top, width, depth, thick, c=1):
    """Between the jambs most traffic goes over the leaf that has a pull ring."""
    verts, colors, faces = [], [], []
    n = 28
    rows = [
        (0.022, -thick, 0.64),
        (0, -0.041, 0.85),
        (0.006, -0.018, 0.96),
        (0.024, -0.004, 1.04),
        (0.061, 0, 1.08),
        (depth * 0.52, 0, 1.12),
        (depth - 0.01, 0, 1),
        (depth, -0.009, 0.94),
        (depth, -thick, 0.63),
    ]
    m = len(rows)
    for k in range(n + 1):
        a = (k / n - 0.5) * width
        wear = exp(-(((a + 0.261) / 0.31) ** 2)) + 0.32 * exp(-(((a - 0.376) / 0.248) ** 2))
        breakage = u(0, 0.006) + sum(
            h * exp(-(((a - f) / s) ** 2))
            for f, h, s in ((0.721, 0.032, 0.076), (-0.605, 0.013, 0.098), (0.16, 0.021, 0.04))
        )
        for i, (b, h, tone) in enumerate(rows):
            bevel = exp(-(((b - 0.025) / 0.04) ** 2))
            z = (
                top
                + h
                - (0.014 * wear * exp(-(((b - 0.075) / 0.231) ** 2)) + 0.38 * breakage * bevel)
                + u(-0.002, 0.002)
            )
            offset = (0.021 + breakage) * cos(i * 0.21) if k in (0, n) else 0
            verts.append(
                (
                    x + a - offset * (k * 2 / n - 1) + u(-0.002, 0.002),
                    y - depth / 2 + b + (breakage + 0.011 * wear) * bevel + u(-0.004, 0.004),
                    z,
                )
            )
            colors.append(mult(c, tone * (1 + 0.12 * wear) * u(0.93, 1.024)))
    # Profile advances up the nose and towards the rear, clockwise seen from +X.
    faces = [tuple(reversed(f)) for f in j.bridge(m, n + 1)]
    j.batch.solid(verts, faces, "rock", c, tones=colors)


def pebble(p, w, d, h, c, rot):
    """Broken arrises with a flatter bed and a shallow crown. No identical cuts."""
    a = V((cos(rot), sin(rot), 0)) * w * 0.5
    b = V((-sin(rot), cos(rot), 0)) * d * 0.5
    corners = [u(0.08, 0.38) for _ in range(4)]
    contour = []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = corners[i]
        l, r = (x, y * (1 - q)), (x * (1 - q), y)
        if i % 2:
            l, r = r, l
        contour.extend((l, r))
        contour.append((0, y) if not i % 2 else (x, 0))
    n = len(contour)
    verts, tones = [], []
    for scale, z, tone in (
        (0.96, -0.5, 0.68),
        (1, -0.31, 0.79),
        (1, 0.314, 0.95),
        (0.94, 0.448, 1.04),
        (0.807, 0.494, 1.04),
    ):
        for i, (x, y) in enumerate(contour):
            nick = max(0, u(-0.15, 0.134)) if z > 0.3 else 0.0
            verts.append(
                V(p)
                + (a * x + b * y) * (scale + u(-0.045, 0.026) - nick)
                + Z * h * (z + u(-0.035, 0.033) - nick * 0.33)
            )
            tones.append(mult(c, tone * u(0.89, 1.1)))
    j.batch.solid(verts, j.bridge(n, 5), "rock", c, tones=tones)


def stud(x, y, z, r=0.009, tone=1.44):
    axis = V((x, y, z))
    rod(axis + Y * 0.009, axis - Y * 0.002, r * 0.95, tone, "iron", 8, r)
    rod(axis - Y * 0.002, axis - Y * 0.006, r, tone * 1.14, "iron", 8, r * 0.57)


def plate(x, y, z, shape, depth, tone=1):
    """Wrought sheet. Outline is counterclockwise in the XZ elevation."""
    forw = sum(a * d - b * c for (a, b), (c, d) in zip(shape, shape[1:] + shape[:1])) > 0
    if not forw:
        shape = shape[::-1]
    verts = []
    for delta, k in ((depth * 0.5, 1.0), (-depth * 0.27, 1.0), (-depth * 0.5, 0.978)):
        for a, b in shape:
            verts.append((x + a * k, y + delta + u(-0.0004, 0.0004), z + b * k))
    j.batch.solid(verts, j.bridge(len(shape), 3), "iron", tone)


def lock(x, z):
    """Hand ring in a forged staple. A separate pierced escutcheon below."""
    outline = [
        (-0.065, -0.069),
        (-0.051, -0.092),
        (-0.025, -0.094),
        (0, -0.116),
        (0.023, -0.093),
        (0.049, -0.092),
        (0.064, -0.071),
        (0.063, 0.048),
        (0.039, 0.061),
        (0.036, 0.078),
        (0, 0.109),
        (-0.037, 0.078),
        (-0.041, 0.062),
        (-0.064, 0.046),
    ]
    plate(x, -0.003, z, outline, 0.012, 0.876)
    for a, b in ((-0.046, -0.064), (0.046, -0.066), (-0.043, 0.035), (0.044, 0.036), (0, 0.072)):
        stud(x + a, -0.009, z + b, 0.007)
    for r in (0.032, 0.036):
        hoop((x, -0.01, z), r, 0.0026, 1.83, "iron", Y, 32)
    rod((x, 0.024, z), (x, -0.016, z), 0.025, 0.98, "iron", 16, 0.022)
    hoop((x, -0.032, z), 0.021, 0.008, 1.33, "iron", X, 26)
    # Ring's upper edge passes through the staple. The lower grip is polished.
    n, m = 64, 12
    verts, colors, faces = [], [], []
    for i in range(n):
        t = tau * i / n
        f = 0.5 - 0.5 * cos(t)
        r = 0.067 + 0.0016 * sin(t * 3)
        p = V((x + 0.96 * r * sin(t), -0.034 + f * 0.017, z - 0.071 + r * cos(t)))
        for a in range(m):
            phi = tau * a / m
            radius = (0.009 + 0.0048 * f + 0.0014 * cos(t * 4.0)) * u(0.98, 1.02)
            verts.append(p + (V((sin(t), 0, cos(t))) * cos(phi) + Y * sin(phi)) * radius)
            colors.append(mult((1.26, 1.24, 1.18), (1 + 1.85 * f**3) * u(0.92, 1.08)))
            k = i * m + a
            q = i * m + (a + 1) % m
            faces.append((k, (k + m) % (n * m), (q + m) % (n * m), q))
    j.batch.solid(verts, faces, "iron", 1, tones=colors)
    # Match the rim of the hole to the matching outer rim in both layers.
    z -= 0.194
    inside = [(-0.004, -0.007), (-0.008, -0.033), (0.008, -0.033), (0.004, -0.007)]
    for i in range(13):
        t = -1.24 + i * (pi + 2.48) / 12
        inside.append((0.012 * cos(t), 0.005 + 0.012 * sin(t)))
    outside = [(-0.033, -0.032), (-0.021, -0.046), (0.023, -0.046), (0.033, -0.032)]
    outside += [(0.036 * cos((i - 1) * pi / 10), 0.053 * sin((i - 1) * pi / 10)) for i in range(13)]
    n = len(inside)
    verts = [
        (x + a, y, z + b)
        for y, s in ((0.004, outside), (-0.009, outside), (-0.009, inside), (0.004, inside))
        for a, b in s
    ]
    faces = j.bridge(n, 4, False)
    faces.extend((3 * n + i, 3 * n + (i + 1) % n, (i + 1) % n, i) for i in range(n))
    j.batch.solid(verts, faces, "iron", 0.938)
    box((x, 0.002, z), (0.032, 0.003, 0.075), 0.053, "iron", 0.0005)
    for dz in (-0.023, 0.016):
        for dx in (-0.022, 0.022):
            stud(x + dx, -0.01, z + dz, 0.0046)


def hinge(length, z, w, door):
    y = -0.002 if door else 0.009
    d = 1 if length > 0 else -1
    t = w / 2
    pts = [
        (0, t * 1.18),
        (length * 0.51, t * 0.821),
        (length * 0.89, t * 0.54),
        (length * 0.922, t * 0.93),
        (length * 0.96, t * 0.69),
        (length, t * 1.24),
        (length + d * w * 0.57, t * 0.46),
        (length + d * w * 0.79, 0),
    ]
    plate(0, y, z, pts + [(a, -b) for a, b in reversed(pts[:-1])], 0.012, 1.03)
    for k in (0.12, 0.43, 0.786, 1.0):
        stud(length * k, y - 0.007, z, w * 0.177)
    rod((0, y, z - w * 1.08), (0, y, z + w * 0.73), w * 0.474, 1.17, "iron", 14)
    for offset in (-1.0, 0.6):
        hoop((0, y, z + w * offset), w * 0.457, 0.0038, 1.79, "iron", Z, 14)
    rod((0, y, z - w * 1.284), (0, y, z + w * 0.941), w * 0.284, 1.68, "iron", 12)
    rod((0, 0.128, z - w * 1.214), (0, y, z - w * 1.214), w * 0.297, 1.24)


def wicker():
    """Stakes with successive weavers alternating over and under, bound rim."""
    with local((0.116, -0.422, 0.008), -0.42):
        j.start("Kindling_basket", "06_Cooper")
        color = (2.51, 2.1, 1.52)
        # Reuse the wood atlas at the scale of a split rod.
        n = 24

        def radial(t):
            return V((cos(t), sin(t), 0))

        def width(h):
            return 0.175 + h * 0.277 + 0.013 * sin(h * 10.83)

        for k in range(n):
            v = radial(k * tau / n)
            rod(
                v * width(0),
                v * width(0.262) + Z * 0.262,
                0.0058,
                mult(color, u(0.64, 0.916)),
                "oak",
                6,
                0.0045,
            )
        rod((0, 0, 0), (0, 0, 0.016), 0.178, 1.23, "oak", 24)
        for h in (0.008, 0.241, 0.257):
            hoop((0, 0, h), width(h), 0.0105, mult(color, 0.84), "oak", Z, 40)
        segments = 3 * n
        profile = [(-0.005, -0.0051), (0.004, -0.0053), (0.005, 0.0038), (0, 0.0056), (-0.005, 0.005)]
        for row in range(20):
            verts, uv, colors, faces = [], [], [], []
            m = len(profile)
            for i in range(segments):
                a = tau * i / segments
                h = 0.022 + row * 0.0109 + 0.0016 * sin(a * 5 + row * 0.35) + 0.002 * cos(a * 3 + 0.24)
                r = width(h) + 0.0097 * cos(a * n / 2 + row * pi)
                for k, (dr, dz) in enumerate(profile):
                    verts.append(radial(a) * (r + dr) + Z * (h + dz))
                    colors.append(mult(color, 0.826 + 0.105 * sin(row * 2.35) + 0.11 * cos(a + row * 0.97)))
                    uv.append((a * 0.122, 0.01 * k + h * 2.7))
                    q, p = i * m + k, i * m + (k + 1) % m
                    faces.append((q, (q + m) % (segments * m), (p + m) % (segments * m), p))
            j.batch.solid(verts, faces, "oak", color, uv, colors)
        for s in (-1, 1):
            hoop((0, s * 0.004, 0.25), 0.247, 0.0095, mult(color, 0.72), "oak", -Y, 34, 0.836, True)
            for h in (0.216, 0.23, 0.246, 0.259):
                hoop((s * 0.248, 0, h), 0.018, 0.003, 2.25, "oak", Z, 10)
        for k in range(12):
            hoop((-0.043 + k * 0.008, 0, 0.455), 0.015, 0.0038, 1.94, "oak", X, 10)
        # Short waste ends of cleft boards saved for the hearth.
        for k in range(15):
            x = (k % 5 - 2) * 0.061
            y = (k // 5 - 1) * 0.065
            beam(
                (x * 0.79, y * 0.64, 0.014),
                (x * 1.22 + u(-0.05, 0.05), y * 1.72, u(0.228, 0.369)),
                u(0.025, 0.058),
                u(0.019, 0.041),
                mult(color, u(0.67, 1.48)),
                edge=0.003,
            )


def upper_room():
    """Side-lit glimpse of the rooms, with stored hoops and a linen hanging."""
    j.start("Shutter_room", "06_Cooper")
    for x in (-2.46, -1.213):
        box((x, 0.666, 4.228), (0.09, 0.113, 2.273), 1.2)
    box((-1.87, 0.645, 4.829), (1.524, 0.105, 0.089), 1.28)
    import cooper

    cooper.hang(-2.163, 0.611, 4.815, 0.254, 3)
    cooper.hang(-2.324, 0.651, 4.851, 0.177, 2)
    for k in range(5):
        h = u(0.723, 1.104)
        beam((1.13 + 0.112 * k, 0.476, 4.108), (1.17 + 0.112 * k, 0.665, 4.108 + h), 0.109, 0.05, 1.226)
    box((1.421, 0.563, 4.055), (0.771, 0.371, 0.115), 0.93)
    for x in (1.143, 1.725):
        for y in (0.434, 0.693):
            box((x, y, 3.529), (0.081, 0.081, 0.939), 1.27)
    # Backstop and pivot rod behind the fixed light.
    rod((1.055, 0.225, 5.067), (2.681, 0.225, 5.067), 0.018, 1.37, "oak", 10)
    j.start("Room_linen", "06_Cooper")
    verts, colors, faces = [], [], []
    n, m = 42, 19
    for i in range(n + 1):
        for k in range(m + 1):
            t, s = i / n, k / m
            x = 2.166 + t * 0.48 - 0.061 * sin(pi * s) + 0.062 * sin(3.2 * s + t)
            y = (
                0.219
                + 0.026 * sin(31 * t + 0.842 * s)
                + 0.016 * cos(t * 61 - s)
                - 0.011 * s
                + 0.072 * sin(s * 3 + t)
            )
            z = 5.069 - s * (1.021 + 0.065 * sin(t * 4.74))
            verts.append((x, y, z))
            colors.append(mult((0.624, 0.517, 0.414), 0.417 if k == m - 1 else 1))
            p = i * (m + 1) + k
            if i and k:
                faces.append((p - m - 2, p - m - 1, p, p - 1))
    j.batch.solid(verts, faces, "linen", 1, tones=colors)


def yard():
    """Racked spare battens, tucked into the lee of the rear shutters."""
    j.start("Yard_stock", "06_Cooper")
    with local((0, 12.95, 0), pi):
        for x in (0.613, 2.954):
            beam((x, -0.164, 0.008), (x, -0.646, 0.008), 0.123, 0.126, 0.63, n=X)
        for i in range(5):
            for k in range(2):
                y = -0.271 - k * 0.187
                if i % 2:
                    y -= 0.02
                beam(
                    (0.338 + u(-0.079, 0.06), y, 0.102 + i * 0.072),
                    (3.312 + u(-0.15, 0.15), y, 0.102 + i * 0.072),
                    0.066,
                    0.169,
                    u(1.151, 1.775),
                )


def loft():
    """Stave stock stored on the dry side of the hatches, just inside the light."""
    j.start("Drying_stock", "06_Cooper")
    for x in (0.742, 1.609, 1.866):
        box((x, 0.739, 6.802), (0.115, 0.114, 2.234), 0.971)
    for i in range(6):
        x = 0.864 + i * 0.134
        beam(
            (x, 0.379, 5.699), (x + u(-0.065, 0.085), 0.667, u(7.042, 7.834)), 0.113, 0.041, u(0.86, 1.561)
        )
    box((1.328, 0.491, 6.793), (1.173, 0.081, 0.117), 0.96)
    with local((0, 12.95, 0), pi):
        for x in (0.942, 2.611):
            box((x, 0.874, 2.79), (0.112, 0.117, 5.542), 1.25)
        for z in (1.395, 2.307, 4.094, 4.893):
            box((1.791, 0.736, z), (1.816, 0.341, 0.081), 1.15)
        import cooper

        for z in (1.437, 4.137):
            cooper.cask(1.544, 0.716, z, 0.141, 0.319, True, True)
            for i in range(4):
                x = 2.051 + i * 0.095
                beam((x, 0.611, z), (x + 0.094, 0.858, z + u(0.5, 0.784)), 0.078, 0.054, 1.655)
