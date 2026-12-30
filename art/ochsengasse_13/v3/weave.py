"""An embedded wattle sample beneath the upper street light, and the wet work corner."""

from math import cos, pi, sin, tau

from wood import V, cut, ground, j, part, plank, stock, u

import cooper
import framing

STAKES = [-2.846 + i * 0.148 for i in range(15)]
LOW = framing.LOW
TOP = framing.RAIL - 0.061


def weaving():
    # A deep head mortise lets a short stake be lifted into its lower seat.
    for name, z, d in (("North_Rail_0", TOP, 0.043), ("North_Sill", LOW, -0.019)):
        cut(
            name,
            [
                ((x, 0.060, z + d * 0.5 + (-0.006 if d > 0 else 0.006)), (0.046, 0.037, abs(d) + 0.016))
                for x in STAKES
            ],
        )
    with part("Wattle_staves", "05_Weave"):
        for x in STAKES:
            w = u(0.016, 0.020)
            plank(x - w, x + w, 0.045, 0.075, LOW - 0.016, TOP + 0.021, (1.38, 1.21, 0.965), edge=0.005)
    with part("Wattle_rods", "05_Weave"):
        for row in range(22):
            z = LOW + 0.022 + 0.03625 * row
            r = u(0.0077, 0.0104)
            amp = 0.0165 + r
            left = framing.axis_x(z, -framing.END) + 0.107
            right = framing.axis_x(z, direction=-1) - 0.113
            if z >= 3.782:
                left = max(-3.56, left)
                right = min(-0.065, right)
            verts = []
            uv = []
            n = 121
            for i in range(n):
                x = left + (right - left) * i / (n - 1)
                k = (x - STAKES[0]) / 0.148
                y = 0.060 + amp * cos(pi * (k + row))
                y += 0.008 * sin(12 * x + row) if k < -0.6 or k > 14.6 else 0
                height = z + 0.005 * sin(x * 10.15 + row) + 0.0027 * cos(28 * x + row)
                for side in range(6):
                    a = tau * side / 6
                    verts.append((x, y + r * cos(a), height + r * sin(a)))
                    uv.append((x * 0.65 + row * 0.16, row * 0.051 + side * 0.012))
            j.batch.solid(verts, j.bridge(6, n), "oak", (u(1.47, 2.4), u(1.13, 1.81), u(0.93, 1.37)), uv)
    # A cracked face would expose this straw. The intact v2 exterior stays flush.
    with part("Wattle_temper", "05_Weave"):
        for k in range(490):
            x = u(-2.861, -0.738)
            z = u(LOW + 0.034, TOP - 0.042)
            p = V((x, u(-0.009, 0.122), z))
            j.rod(
                p,
                p + V((u(-0.056, 0.061), u(-0.008, 0.014), u(-0.032, 0.034))),
                u(0.0008, 0.0021),
                (2.14, 1.95, 1.19),
                "oak",
                4,
            )


def wet_corner():
    # A low stave tub gets wet on purpose. The threshold falls away from the work floor.
    with part("Rinsing", "06_Cooper"):
        for y in (9.184, 9.513):
            plank(2.526, 3.456, y - 0.059, y + 0.059, ground, 0.106, 0.73, edge=0.005)
        cooper.cask(3.017, 9.355, 0.106, 0.38, 0.48, True, False, 0.71, 0.12)
        j.rod((3.017, 9.355, 0.414), (3.017, 9.355, 0.423), 0.337, 0.828, "water", 32)
        cooper.cask(2.485, 9.736, ground, 0.151, 0.252, True, True, 1.05)
        for n in range(5):
            x = 2.864 + n * 0.082
            stock(
                (x, 9.12, 0.153),
                (x + 0.109, 9.58, 1.05 + u(-0.05, 0.11)),
                0.076,
                0.042,
                (1.76, 1.51, 1.29),
                edge=0.003,
            )
    with part("Gate_pitch", "01_Bases"):
        for i in range(12):
            with j.local((0, 5.04 + 0.276 * i, 0)):
                j.block((3.611, 0, -0.071), 0.373, 0.27, 0.173, u(0.62, 0.85), u(-0.016, 0.016))
                j.block((3.882, 0, -0.083), 0.167, 0.271, 0.156, u(0.46, 0.79), u(-0.025, 0.025))


def workshop():
    """Leave a clear handling aisle from the double gates to the work trestles."""
    from wood import FLOOR, LOFT, obj, rng

    ob = obj("Tamped_floor")
    uv = ob.data.uv_layers.active
    for loop in ob.data.loops:
        p = ob.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (0.437 * p.x + 0.071 * p.y, 0.384 * p.y - 0.092 * p.x)
    with part("Stave_bench", "06_Cooper"):
        for y in (5.652, 7.834):
            for d in (-1, 1):
                stock((-2.948 + d * 0.344, y, ground), (-2.948 + d * 0.245, y, 0.672), 0.08, 0.099, 1.52)
            plank(-3.286, -2.613, y - 0.076, y + 0.076, 0.646, 0.747, 1.44)
        plank(-2.997, -2.905, 5.51, 7.963, 0.242, 0.335, 1.49)
        for k in range(3):
            x = -3.193 + k * 0.244
            plank(x - 0.121, x + 0.121, 5.378, 8.084, 0.747, 0.818, u(1.47, 1.87))
        for k in range(4):
            y = 5.56 + k * 0.139
            stock((-3.25, y, 0.834), (-2.645, y + u(-0.016, 0.009), 0.834), 0.032, 0.121, (2.3, 1.81, 1.45))
        cooper.mallet((-2.98, 7.61, 0.822), -0.73)
        cooper.cask(-2.942, 6.775, 0.818, 0.203, 0.441, True, True)
        with j.local((-3.611, 0, 0), pi / 2):
            cooper.hang(6.48, 0, 1.893, 0.417, 4)
            cooper.hang(7.496, 0, 1.899, 0.31, 3)
        cooper.cask(-3.022, 8.728, ground, 0.391, 1.031, True, False, 0.81)
        cooper.cask(-2.802, 9.638, ground, 0.382, 0.968, False, False, 1.16)
        cooper.cask(-1.413, 10.864, ground, 0.339, 0.898, True, False, 0.83)
        for n in range(116):
            x, y = rng.gauss(-2.52, 0.213), u(5.338, 8.15)
            p = V((x, y, ground + 0.002))
            j.rod(
                p,
                p + V((u(-0.035, 0.051), u(-0.09, 0.1), u(0.005, 0.019))),
                u(0.0018, 0.005),
                (2.14, 1.72, 1.28),
                "oak",
                4,
                0.0014,
            )
    with part("Dry_racks", "06_Cooper"):
        for level, x, y, count in [
            (ground, -2.943, 11.685, 6),
            (FLOOR, 2.978, 7.773, 7),
            (LOFT, -2.653, 3.71, 4),
            (LOFT, 2.655, 6.897, 5),
        ]:
            z = level
            for n in range(count):
                for offset in (-0.678, 0.678):
                    plank(x - 0.43, x + 0.43, y + offset - 0.043, y + offset + 0.043, z, z + 0.034, 1.07)
                for k in range(4):
                    a = x - 0.371 + 0.189 * k
                    plank(
                        a,
                        a + 0.176,
                        y - u(0.895, 1.059),
                        y + u(0.92, 1.11),
                        z + 0.034,
                        z + 0.082,
                        (u(1.773, 2.577), u(1.45, 1.86), u(1.14, 1.437)),
                        edge=0.004,
                    )
                z += 0.082
        for x, y, r, h in [
            (2.933, 5.574, 0.36, 0.95),
            (2.973, 4.717, 0.328, 0.894),
            (-2.941, 6.651, 0.447, 1.081),
            (-2.824, 5.719, 0.319, 0.73),
        ]:
            cooper.cask(x, y, FLOOR, r, h, False, False, 0.867)
