"""Ochsengasse 13. Restoration study, exterior plates and shutters in metres."""

import itertools

import craft
import infill as fill
from framing import brace, upper_frame
from joinery import (
    X,
    Y,
    Z,
    beam,
    block,
    box,
    hoop,
    local,
    mult,
    panel,
    pi,
    rod,
    start,
    u,
)

W, D, RIDGE, SLOPE = 3.78, 12.95, 12.26, 1.735
GABLE = -0.247
DOOR = 1.62
POST = (-3.681, 0.055, 3.681)
SILLS = (0.45, 3.07, 5.745)
ZONES = (0.1, 4.78, 8.35, D - 0.1)


def peg(x, z, y=-0.04, r=0.013):
    rod((x, y + 0.026, z), (x, y - u(0.002, 0.006), z), r, u(1.05, 1.88), "oak", 9, r * 0.9)


def header(a, b, z, y=0, h=0.155, c=0.93):
    fill.member(a, z, b - a, 0, h)
    beam((a, y + 0.061, z), (b, y + 0.061, z), h, 0.194, c, edge=0.006, bend=u(0.001, 0.006))


def post(x, a, b, y=0, w=0.187, c=0.96):
    fill.member(x, a, 0, b - a, w)
    beam((x, y + 0.061, a), (x, y + 0.061, b), w, 0.198, c, edge=0.009)


def stonework(a, b, base=0):
    for i in range(2):
        x = a
        while x < b - 0.01:
            width = u(0.28, 0.61)
            if b - x < width + 0.21:
                width = b - x
            block(
                (x + width / 2, 0.081, base + 0.051 + i * 0.206),
                width - 0.009,
                0.36,
                0.21,
                mult((0.81, 0.843, 0.85), u(0.66, 1.17)),
                u(-0.016, 0.016),
            )
            x += width
    box(((a + b) / 2, 0.094, 0.147), (b - a, 0.34, 0.421), 1.16, "rock")
    header(a, b, 0.449, h=0.17, c=0.58)


def leaves(name, x, z, w, h, opening, shade=1.3, door=False, sides=2, y=0):
    for k in range(sides):
        d = 1 if k == 0 else -1
        pivot = x - d * w * 0.5
        with local((pivot, y - 0.062, z), -d * opening[k]):
            start(name + ("_L" if not k else "_R"), "03_Shutters", (0, 0, 0))
            size = w / sides
            n = max(3, round(size / 0.17))
            thick = 0.059 if door else 0.038
            weights = [craft.u(0.72, 1.26) for _ in range(n)]
            cumulative = 0.0
            centers = []
            for weight in weights:
                width = size * weight / sum(weights)
                centers.append((d * (cumulative + width * 0.5), width))
                cumulative += width
            for i in range(n):
                b = mult(shade, u(0.74, 1.26))
                if door and i == 1 and k == 1:
                    b = (2.05, 1.91, 1.51)
                xc, width = centers[i]
                beam(
                    (xc, 0.033, 0.006 + u(-0.004, 0.003)),
                    (xc, 0.033, h - 0.006),
                    width - 0.0025,
                    thick,
                    b,
                    edge=0.003,
                )
            for s in (0.135, 0.844):
                zc = h * s
                box((size * 0.5 * d, 0.052 + thick * 0.6, zc), (size - 0.018, 0.04, 0.113), shade)
                craft.hinge(d * size * 0.685, zc, 0.058 if door else 0.034, door)
            if door:
                if not k:
                    box((d * size - 0.015, -0.007, h / 2), (0.049, 0.031, h - 0.02), 0.8)
                    craft.lock(size - 0.145, h * 0.51)
                for q, width in centers:
                    for zc in (0.135, 0.844):
                        if abs(q) > size * 0.759:
                            craft.stud(q, 0.002, h * zc, 0.009)
            elif max(opening) > 2.0:
                anchor = d * size * 0.88
                rod((anchor, 0.045, h * 0.51), (anchor, 0.088, h * 0.51), 0.012, 1.24)
                hoop((anchor, 0.097, h * 0.51), 0.014, 0.005, 1.26, "iron", X, 14)
                hoop((d * size * 0.88, 0.098, h * 0.51 - 0.033), 0.032, 0.006, 1.4, "iron", Y, 12)


def casement(label, x, z, w, h, y, angles, shade=1.4, divisions=2):
    fill.hole(x - w / 2 - 0.021, x + w / 2 + 0.021, z - 0.019, z + h + 0.023)
    start(label + "_Frame", "02_Openings")
    for s in (-1, 1):
        post(x + s * (w / 2 + 0.047), z - 0.07, z + h + 0.067, y, 0.101, 1.11)
        peg(x + s * (w / 2 + 0.047), z - 0.012, y - 0.044, 0.013)
    header(x - 0.125 - w / 2, x + 0.125 + w / 2, z + h + 0.041, y, 0.094, 1.15)
    box((x, y + 0.022, z - 0.049), (w + 0.29, 0.305, 0.11), 0.95)
    box((x, y - 0.124, z - 0.071), (w + 0.248, 0.042, 0.044), 1.44)
    for i in range(1, divisions):
        xm = x - w / 2 + w * i / divisions
        box((xm, y + 0.051, z + h / 2), (0.068, 0.107, h), 1.27)
    # A deep opening. Wooden security bars, a sill and visible internal reveals.
    if divisions > 1:
        box((x, y + 0.083, z + h * 0.66), (w, 0.066, 0.046), 1.14)
    leaves(label, x, z, w, h, angles, shade, y=y)


def entry(label, x, w):
    fill.hole(x - w / 2 - 0.034, x + w / 2 + 0.034, 0.12, 2.392)
    start(label + "_Jambs", "02_Openings")
    for k in (-1, 1):
        a = x + k * (w / 2 + 0.093)
        post(a, 0.143, 2.694, w=0.19, c=0.83)
        block((a, 0.081, 0.071), 0.25, 0.36, 0.195, 0.84)
        # Short chamfered head brackets
        beam((a, 0.068, 2.025), (a - 0.365 * k, 0.068, 2.455), 0.147, 0.162, 1.24)
        peg(a, 2.118)
        peg(a - 0.318 * k, 2.43)
    header(x - w / 2 - 0.224, x + w / 2 + 0.224, 2.457, -0.013, 0.191, 0.8)
    craft.tread(x, 0.021, 0.159, w + 0.026, 0.426, 0.237, 0.96)
    craft.tread(x - 0.017, -0.395, 0.086, w + 0.235, 0.429, 0.193, 1.064)
    leaves(label, x, 0.161, w, 2.205, (0, 0.015), (0.97, 0.91, 0.85), True, y=0.165)


def street():
    fill.begin(fill.rectangle(-3.684, 3.682, 0.45, 2.8))
    fill.hole(-3.004, -0.774, 1.05, 2.428)
    start("Street_bed", "01_Frame")
    for a, b in ((-W, 0.81), (2.43, W)):
        stonework(a, b)
    for x in POST:
        post(x, 0.506, 2.716, w=0.215)
        peg(x, 0.472)
    header(-W, W, 2.79, h=0.2, c=0.72)
    # Opening on the left, pedestrian double door on the right.
    for a, b in ((-3.573, -3.075), (-0.702, -0.052), (0.162, 0.635), (2.605, 3.574)):
        header(a, b, 1.335, h=0.101)
    for d, x in ((1, POST[0]), (-1, POST[-1]), (1, POST[1]), (-1, POST[1])):
        brace(x, 1.335, d * 0.411, -0.886, half=0.1075, w=0.123)
        brace(x, 1.335, d * 0.444, 1.455, half=0.1075, bed=0.10, gap=0.297, w=0.117)
    entry("Entrance", DOOR, 1.594)
    start("Hatch", "02_Openings")
    for a in (-3.005, -0.774):
        post(a, 0.497, 2.707, w=0.143)
        peg(a, 1.007)
        peg(a, 2.411)
    header(-3.093, -0.695, 2.431, h=0.15)
    header(-3.094, -0.676, 1.024, h=0.152)
    for s in (-1, 1):
        x = -1.89 + s * 0.848
        beam((x, 0.052, 0.556), (x, -0.531, 1.011), 0.086, 0.096, 0.99, n=X)
        beam((x, 0.14, 1.005), (x, -0.58, 1.005), 0.115, 0.11, 0.73)
    for k in range(3):
        box((-1.89, -0.06 - 0.221 * k, 1.092), (2.532, 0.22, 0.07), 1.29 + k * 0.27)
    with local((-1.89, -0.065, 2.366), 0.31, "X"):
        start("Lifted_counter_shutter", "03_Shutters", (0, 0, 0))
        for i in range(13):
            box((0.165 * (i - 6), -0.641, 0), (0.163, 1.28, 0.04), (0.94 * u(0.7, 1.28), 0.93, 0.89))
        for x in (-0.87, 0.85):
            box((x, -0.65, -0.033), (0.103, 1.245, 0.044), 1.37)
            rod((x - 0.079, 0, 0), (x + 0.079, 0, 0), 0.028, 1.1)
            box((x, -0.144, 0.032), (0.06, 0.301, 0.02), 1.23, "iron")
            for k in range(4):
                rod((x, -0.19 - 0.31 * k, 0.012), (x, -0.19 - 0.31 * k, 0.039), 0.012, 1.14)
    start("Shutter_props", "02_Openings")
    for s in (-1, 1):
        x = -1.89 + s * 0.87
        beam((x + s * 0.203, -0.073, 1.473), (x, -1.152, 1.98), 0.047, 0.048, 1.9)
        box((x + s * 0.203, -0.078, 1.436), (0.094, 0.094, 0.069), 0.75)
        rod((x + s * 0.203, -0.029, 1.437), (x + s * 0.203, -0.13, 1.437), 0.009, 1.3)

    fill.build("North_0", 0.9)


def rear():
    fill.begin(fill.rectangle(-3.68, 3.68, 0.45, 2.8))
    start("Yard_bed", "01_Frame")
    for a, b in ((-W, -2.328), (-0.964, W)):
        stonework(a, b)
    for x in POST:
        post(x, 0.5, 2.7, w=0.21)
    for a, b in ((-3.64, -2.358), (-0.92, 0), (0.08, 1.157), (2.46, 3.69)):
        header(a, b, 1.44, h=0.126)
    for x, d in ((POST[0], 1), (POST[1], 1), (POST[-1], -1)):
        brace(x, 1.44, d * 0.746, -0.991, half=0.105)
        brace(x, 1.44, d * 0.71, 1.35, half=0.105, bed=0.10)
    header(-W, W, 2.79, h=0.2)
    entry("Yard_door", -1.645, 1.346)
    casement("Yard_light", 1.8, 1.45, 1.21, 0.911, 0, (2.98, 2.81), 1.43)

    fill.build("South_0", 0.84)


def upper(label, front):
    fill.begin(fill.rectangle(-3.68, 3.68, 3.08, 5.43))
    upper_frame(label, POST)
    for i, (l, r) in enumerate(itertools.pairwise(POST)):
        center = (l + r) / 2
        w = (1.61 if not i else 1.425) if front else 1.225
        angles = (
            ((3.036, 2.64) if not i else (0.006, 2.968)) if front else ((0, 0) if not i else (2.59, 2.95))
        )
        casement(
            label + "_Light_" + str(i),
            center,
            4.119,
            w,
            0.953,
            0,
            angles,
            (1.27, 1.13, 0.97),
            3 if not i else 2,
        )

    fill.build(label + "_1")


def gable(label, front):
    y = GABLE if front else 0
    start(label + "_Overhang", "01_Frame")
    if front:
        for x in POST:
            for i in range(3):
                box((x, -0.072 - i * 0.046, 5.153 + i * 0.132), (0.18, 0.187 + 0.102 * i, 0.137), 0.98)
            beam((x, -0.035, 4.989), (x, -0.331, 5.496), 0.107, 0.162, 1.24, n=X)
            rod((x - 0.093, -0.21, 5.341), (x + 0.093, -0.21, 5.341), 0.017, 1.36, "oak")
        box((0, -0.062, 5.558), (W * 2 - 0.094, 0.548, 0.135), 0.81)
    with local((0, y, 0)):
        start(label + "_Gable", "01_Frame")
        boundary = [(-3.68, 5.762), (3.68, 5.762)]
        if front:
            boundary.append((0, 12.129))
        else:
            boundary.extend([(1.335, 9.854), (-1.335, 9.854)])
        fill.begin(boundary)
        header(-W, W, 5.754, h=0.174)
        for lo, hi in [(-3.11, -2.086), (-1.94, -0.047), (0.097, 1.94), (2.086, 3.11)]:
            header(lo, hi, 6.747, h=0.121)
        header(-2.282, 2.282, 8.192, h=0.192)
        post(0.025, 5.841, 8.096, w=0.143)
        for s in (-1, 1):
            x = s * 2.013
            post(x, 5.841, 8.096, w=0.147)
            brace(0.025, 6.747, s * 0.494, -0.993, w=0.131, half=0.0715, bed=0.087)
            brace(0.025, 6.747, s * 0.593, 1.445, w=0.13, half=0.0715, bed=0.096, gap=0.36)
            brace(x, 6.747, -s * 0.547, -0.993, w=0.134, half=0.0735, bed=0.087)
            brace(x, 6.747, s * 1.168, -0.993, w=0.136, half=0.0735, bed=0.087, gap=0.18)
        ztop = 12.122 if front else 9.84
        for s in (-1, 1):
            hh = (RIDGE - ztop) / SLOPE
            fill.member(s * 3.695, 5.772, s * (hh - 3.695), ztop - 0.101 - 5.772, 0.158)
            beam((s * 3.695, 0.055, 5.772), (s * hh, 0.055, ztop - 0.101), 0.158, 0.205, 1.08)
        if front:
            header(-1.688, 1.688, 9.324, h=0.129, c=1.51)
            header(-1.03, 1.03, 10.438, h=0.135, c=1.66)
            post(0.018, 8.229, 9.281, w=0.137, c=1.4)
            post(0.018, 10.49, 11.913, w=0.11, c=1.48)
            casement("Peak", 0, 9.416, 0.861, 0.922, 0, (2.827, 3.037), 1.91)
        else:
            post(0.026, 8.209, 9.87, w=0.142)
            header(-1.36, 1.36, 9.835)
        for s in (-1, 1):
            casement(
                label + ("_Loft_left" if s < 0 else "_Loft_right"),
                s * 1.24,
                6.835,
                0.836,
                1.074,
                0,
                ((0, 0) if s < 0 else (2.775, 0)) if front else (0, 0),
                1.26,
                1,
            )

        fill.build(label + "_gable", 1.01)


def side(label, gate):
    fill.begin(fill.rectangle(0.08, D - 0.08, 0.45, 5.701))
    if gate:
        fill.hole(4.78, 8.35, 0.2, 2.76)
    fill.member(0.03, 2.93, D - 0.06, 0, 0.167)
    start(label + "_Posts", "01_Frame")
    for z in (2.783, 3.081, 5.42, 5.71):
        header(0, D, z, y=0.114 if z > 5.6 else 0, h=0.162)
    for x in ZONES[1:3]:
        post(x, 0.45, 2.707, w=0.201)
        post(x, 3.129, 5.352, w=0.186)
    for i, (a, b) in enumerate(itertools.pairwise(ZONES)):
        mid = (a + b) * 0.5
        for level, (bottom, top, rail) in enumerate(((0.467, 2.786, 1.491), (3.082, 5.42, 4.106))):
            if gate and i == 1 and not level:
                continue
            if not level:
                stonework(a, b)
            post(mid, bottom, top, w=0.121)
            header(a + 0.095, mid - 0.0605, rail, h=0.12)
            header(mid + 0.0605, b - 0.095, rail, h=0.12)
            for p, d in ((a, 1), (b, -1)):
                brace(
                    p,
                    rail,
                    d * 0.664,
                    (0.449 if not level else bottom) - rail,
                    half=0.095,
                    bed=0.085 if not level else 0.081,
                )
                brace(p, rail, d * 0.724, top - rail, half=0.095, bed=0.081)
    if gate:
        leaves(label + "_Gate", 6.565, 0.046, 3.37, 2.655, (0.002, 0.01), 0.98, True, y=0.137)
        start("Gate_bolts", "02_Openings")
        for s in (-1, 1):
            block((6.565 + s * 1.781, 0.017, 0.182), 0.36, 0.41, 0.536, 0.77)
            beam((6.565 + s * 1.707, 0.023, 2.27), (6.565 + s * 1.293, 0.023, 2.785), 0.158, 0.171, 0.9)

    fill.build(label, 0.917)


def shell():
    street()
    upper("North", True)
    gable("North", True)
    with local((0, D, 0), pi):
        rear()
        upper("South", False)
        gable("South", False)
    with local((W, 0, 0), pi / 2):
        side("West", True)
    with local((-W, D, 0), -pi / 2):
        side("East", False)
    start("Joists", "01_Frame")
    for z in (2.933, 5.561):
        for y in (0.072, D - 0.072):
            box((0, y, z), (7.52, 0.144, 0.171), 0.574)
        for x in (-3.667, 3.667):
            box((x, D * 0.5, z), (0.154, D, 0.162), 0.664)
    for i in range(11):
        x = -3.665 + i * 0.732
        for z, y in ((2.93, 0), (5.562, GABLE)):
            beam((x, y - 0.085, z), (x, D + 0.051, z), 0.164, 0.158, u(0.63, 1.08), n=Z, bend=0.027)
    for z in (3.007, 5.631, 8.19):
        box((0, D * 0.5, z), (4.38 if z > 8 else 7.397, D - 0.25, 0.106), 0.65)
    for y in ZONES[1:-1]:
        post(0.041, 0.02, 5.66, y, 0.218)
        for z in (2.7, 5.344):
            header(-W, W, z, y, 0.238)
    start("Loft_frames", "01_Frame")
    for y in (0, 4.78, 8.35, D - 0.44):
        header(-2.23, 2.23, 8.15, y + 0.093, 0.175)
        header(-1.036, 1.036, 10.227, y + 0.093, 0.147)
        for x in (-1.909, 0.04, 1.909):
            post(x, 5.711, 8.141, y + 0.106, 0.16)
        post(0.025, 8.149, 10.25, y + 0.106, 0.143)
    for x in (-1.913, 0.04, 1.913):
        beam((x, -0.221, 7.994), (x, D, 7.994), 0.156, 0.171, 0.73)
    beam((0.029, 0, 10.093), (0.029, D - 1.19, 10.093), 0.172, 0.174, 0.72)
    # Screen behind the open bay and the first domestic light.
    panel(-3.63, 3.63, 3.01, 5.42, 4.69, 0.55)
    panel(-3.63, 3.63, 0.02, 2.747, 4.65, 0.53)
