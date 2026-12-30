"""Open wood flights with housed treads and head trimmers. Positive local Y ascends."""

from math import pi

from wood import (
    FLOOR,
    GARRET,
    HOLE1,
    HOLE2,
    HOLE3,
    LOFT,
    X,
    cut,
    ground,
    j,
    part,
    peg,
    plank,
    profile,
    stock,
    u,
)

# (opening, bottom, landing, direction, number of rises, run)
FLIGHTS = [
    (HOLE1, ground, FLOOR, 1, 14, 2.966),
    (HOLE2, FLOOR, LOFT, -1, 13, 2.815),
    (HOLE3, LOFT, GARRET, -1, 12, 1.936),
]


def stair(i, flight):
    (a, b, c, d), z0, z1, s, rises, run = flight
    label = f"Flight_{i}"
    x = (a + b) / 2
    y = d if s == 1 else c
    h = (z1 - z0) / rises
    g = run / (rises - 1)
    w = (b - a) / 2 - 0.079
    t = 0.052 if i != 3 else 0.047
    # Lower edge meets the end grain of the header. Each step rests on a horizontal seat.
    socket = []
    with part(label + "_Strings", "01_Stairs"):
        for r in (-1, 1):
            with j.local((x, y, z0), 0 if s == 1 else pi):
                mid = r * w
                profile(
                    [
                        (-run - 0.02, 0),
                        (-run + 0.14, 0),
                        (0, z1 - z0 - 0.213),
                        (0, z1 - z0 - 0.0078),
                        (-g * 0.49, z1 - z0 - 0.0078),
                        (-run - 0.02, h + 0.106),
                    ],
                    X,
                    mid - 0.045,
                    mid + 0.045,
                    (1.93, 1.51, 1.37),
                    grain=(0, run, z1 - z0),
                )
            for k in range(rises - 1):
                socket.append(
                    (
                        (x + r * (w - 0.038), y + s * (-run + (k + 0.5) * g), z0 + (1 + k) * h - t * 0.5),
                        (0.047, g - 0.009, t + 0.001),
                    )
                )
    cut(label + "_Strings", socket)
    with part(label + "_Treads", "01_Stairs"):
        for k in range(rises - 1):
            yy = y + s * (-run + (k + 0.5) * g)
            z = z0 + (1 + k) * h
            plank(
                x - w + 0.017,
                x + w - 0.017,
                yy - g / 2 + 0.005,
                yy + g / 2 - 0.005,
                z - t,
                z,
                (u(1.81, 2.31), u(1.49, 1.89), u(1.21, 1.56)),
                edge=0.0055,
            )
            for r in (-1, 1):
                peg((x + r * (w - 0.028), yy, z - t * 0.55), X, 0.064, 0.0075)
    with part(label + "_Rail", "01_Stairs"):
        rail = 0.793
        for r in (-1, 1):
            xx = x + r * (w + 0.084)
            foot = y - s * (run - 0.084)
            head = y + s * 0.068
            if i < 3 or r == -1:
                plank(
                    xx - 0.039, xx + 0.039, foot - 0.039, foot + 0.039, z0, z0 + h + rail, 1.37, edge=0.005
                )
                stock(
                    (xx, foot, z0 + h + rail - 0.052),
                    (xx, head, z1 + rail - 0.056),
                    0.069,
                    0.06,
                    1.52,
                    X,
                    0.008,
                )
                peg((xx, foot, z0 + h - 0.029), X, 0.078, 0.01)
            plank(
                xx - 0.041, xx + 0.041, head - 0.041, head + 0.041, z1, z1 + rail + 0.055, 1.45, edge=0.005
            )
            low = y - s * (d - c + 0.076)
            plank(xx - 0.041, xx + 0.041, low - 0.041, low + 0.041, z1, z1 + rail + 0.031, 1.24, edge=0.004)
            for z in (z1 + 0.411, z1 + rail - 0.054):
                stock((xx, head - s * 0.041, z), (xx, low + s * 0.041, z), 0.065, 0.069, 1.35, edge=0.006)
        stock(
            (x - w - 0.042, low, z1 + rail - 0.054),
            (x + w + 0.042, low, z1 + rail - 0.054),
            0.072,
            0.066,
            1.21,
            edge=0.005,
        )


def assemble():
    for i, flight in enumerate(FLIGHTS, 1):
        stair(i, flight)
