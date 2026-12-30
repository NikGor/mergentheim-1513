"""Hand moulded clay cover, with the older half-hip retained over the yard."""

from math import ceil, cos, pi, sin, sqrt

import joinery as j
from house import GABLE, RIDGE, SLOPE, D, W
from joinery import V, X, Y, Z, beam, bridge, start, u

FRONT = GABLE - 0.255
BACK = D + 0.292
HEEL = W + 0.309
HIP = 1.53
CLIP = 9.84
END = BACK - (RIDGE - CLIP) / HIP


def cut(poly, fn):
    result = []
    prev = poly[-1]
    a = fn(prev)
    for p in poly:
        b = fn(p)
        if (a < 0) != (b < 0):
            result.append(prev.lerp(p, a / (a - b)))
        if b >= 0:
            result.append(p)
        prev, a = p, b
    return result


def slate(poly, n, tone, delta=0.025):
    """Convex roof fragment, points CCW viewed from outside."""
    if len(poly) < 3:
        return
    if (poly[1] - poly[0]).cross(poly[-1] - poly[0]).dot(n) < 0:
        poly = poly[::-1]
    j.batch.solid(poly + [v + n * delta for v in poly], bridge(len(poly), 2), "tile", tone)


def cover(name, origin, across, down, n, length, width, clipper):
    start(name, "04_Roof")
    rows = ceil(length / 0.168)
    pitch = length / rows
    columns = ceil(width / 0.182)
    span = width / columns
    for row in range(rows):
        bottom = (row + 1) * pitch
        for col in range(columns + row % 2):
            mid = (col + 0.5 - (row % 2) * 0.5) * span
            a = max(0, mid - span * 0.496)
            b = min(width, mid + span * 0.496)
            tip = u(0.018, 0.035)
            v = bottom + u(-0.008, 0.009)
            h = u(0.027, 0.041)
            # Corners knocked off the toe. Lap concealed under the previous course.
            poly = [
                (a, bottom - 0.255),
                (b, bottom - 0.255),
                (b, v - tip),
                (b - tip, v),
                (a + tip, v),
                (a, v - tip),
            ]
            poly = [origin + across * x + down * t + n * (h + (t - bottom) * 0.134) for x, t in poly]
            for f in clipper:
                poly = cut(poly, f)
                if len(poly) < 3:
                    break
            if len(poly) < 3:
                continue
            p = poly[0]
            stain = 0.83 + 0.11 * sin(p.y * 1.76 + p.z * 0.921) + 0.07 * sin(3 * p.y - 2 * p.z)
            if p.y < 0.5 and p.z > 9.45:
                stain = 1.09
            value = stain * u(0.712, 1.23)
            slate(poly, n, (value, value * u(0.925, 1.123), value * u(0.959, 1.239)), u(0.019, 0.027))


def cap(a, b):
    # Short tapering half-round sections bedded over the crest.
    a, b = V(a), V(b)
    d = (b - a).normalized()
    x = d.cross(Z).normalized()
    y = x.cross(d)
    m = ceil((b - a).length / 0.339)
    for i in range(m):
        p = a.lerp(b, i / m)
        q = a.lerp(b, (i + 1) / m) + d * 0.031
        profile = [
            (r * cos(t * pi / 10), r * sin(t * pi / 10))
            for r, it in ((0.129, range(11)), (0.102, range(10, -1, -1)))
            for t in it
        ]
        verts = [
            point + k * (x * xx + y * yy) for point, k in ((p, 0.94), (q, 1.085)) for xx, yy in profile
        ]
        j.batch.solid(verts, bridge(len(profile), 2), "tile", u(0.64, 1.03))


def roof():
    start("Rafter_pairs", "04_Roof")
    for s in (-1, 1):
        for i in range(19):
            y = (D + 0.231) * i / 18 - 0.206
            x = max(0, (y - END) * HIP / SLOPE)
            beam(
                (s * x, y, RIDGE - SLOPE * x - 0.142),
                (s * (HEEL - 0.082), y, RIDGE - (HEEL - 0.082) * SLOPE - 0.142),
                0.15,
                0.146,
                0.76,
            )
        for y in (FRONT + 0.046, BACK - 0.048):
            x = 0 if y < 0 else (RIDGE - CLIP) / SLOPE
            beam(
                (s * x, y, RIDGE - SLOPE * x - 0.105),
                (s * (HEEL + 0.034), y, RIDGE - (HEEL + 0.034) * SLOPE - 0.105),
                0.199,
                0.081,
                0.679,
                edge=0.009,
                bend=0.021,
            )
            beam(
                (s * x, y, RIDGE - SLOPE * x - 0.067),
                (s * HEEL, y, RIDGE - HEEL * SLOPE - 0.067),
                0.062,
                0.122,
                1.18,
            )
        for k in range(25):
            x = (k + 0.5) * HEEL / 25
            end = min(BACK, END + x * SLOPE / HIP)
            beam(
                (s * x, FRONT + 0.055, RIDGE - SLOPE * x - 0.061),
                (s * x, end, RIDGE - SLOPE * x - 0.061),
                0.337,
                0.039,
                0.672,
                n=(s * SLOPE, 0, 1),
                edge=0.002,
                facets=1,
            )
        beam(
            (s * (HEEL - 0.05), FRONT, RIDGE - HEEL * SLOPE - 0.065),
            (s * (HEEL - 0.05), BACK, RIDGE - HEEL * SLOPE - 0.065),
            0.128,
            0.162,
            0.713,
            n=Z,
        )
    for s in (-1, 1):
        n = V((s * SLOPE, 0, 1)).normalized()
        down = V((s, 0, -SLOPE)).normalized()
        cover(
            "Slope_" + str(s),
            V((0, FRONT, RIDGE)),
            Y,
            down,
            n,
            HEEL * sqrt(1 + SLOPE**2),
            BACK - FRONT,
            [lambda p, s=s: END + p.x * s * SLOPE / HIP - p.y, lambda p: RIDGE + 0.012 - p.z],
        )
    r = (RIDGE - CLIP) / SLOPE
    cover(
        "Half_hip",
        V((-r, END, RIDGE)),
        X,
        V((0, 1, -HIP)).normalized(),
        V((0, HIP, 1)).normalized(),
        (BACK - END) * sqrt(1 + HIP**2),
        2 * r,
        [lambda p: p.y - END - abs(p.x) * SLOPE / HIP],
    )
    start("Crown", "04_Roof")
    for s in (-1, 1):
        beam((0, END, RIDGE - 0.181), (s * r, BACK, CLIP - 0.151), 0.202, 0.189, 0.65)
        cap((0, END, RIDGE + 0.031), (s * r, BACK, CLIP + 0.046))
    beam((-r, BACK - 0.034, CLIP - 0.078), (r, BACK - 0.034, CLIP - 0.078), 0.181, 0.119, 0.69)
    cap((0, FRONT - 0.057, RIDGE + 0.042), (0, END + 0.157, RIDGE + 0.042))
