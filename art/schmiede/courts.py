"""Дома 16, 15, 20 и 22. Улица перед домом со стороны -Y."""

import sys
from pathlib import Path
import numpy as np

from workshops import Craft, fit, mapped, portal, passage
from hader import site, passport, volumes, framed_bottom, stage_road
from frame_finish import storey, braces, gable
from house import cover
from section import Plane, Frame, X, Y, OAK, STONE, BOARD, IRON, Polygon, box, wall, door, window, peg
from hafner import flue
from bench_finish import ring
from yard_goods import winery, brewery, drying, dyeing, atlas, hatch

# План, ось двери, морилка, обжиг, тон извести, вынос и высота конька.
LOTS = {
    "Vintner": ("house_-1208_-1840", 2.52, 0.91, 0.814, 0.32, 0, 11.38),
    "Brewer": ("house_-1262_-250", -0.64, 1.04, 0.924, 0.43, 0.239, 10.58),
    "Tanner": ("house_-2151_-351", -0.63, 0.84, 1.043, 0.25, 0, 11.81),
    "Weaver": ("house_-1658_1097", 3.31, 0.98, 0.897, 0.37, 0, 10.69),
}


def survey(key, out, city):
    lot, offset, oak, tile, tone, jet, peak = LOTS[key]
    s, axes = site(key, lot, out, city, offset)
    s.update(
        layout="courts",
        peak=peak,
        height=peak + 0.37,
        jetty=jet,
        house_tone=tone,
        joinery=oak,
        tile_firing=tile,
    )
    if key == "Vintner":
        s["layout"] = "workshop"
        assert s["drive"]["width"] == 2.8 and s["drive"]["through"] == lot
        drive = (np.array(s["drive"]["path"]) - s["origin"][:2]) @ axes
        s["axes"] = drive.tolist()
        # Оставляем запас для ступиц, стоек и косых каменных откосов.
        # Берём пересечение оси с каждой щекой у фактической задней стены.
        slope = np.diff(drive[:2, 0])[0] / np.diff(drive[:2, 1])[0]
        x = drive[0, 0] - slope * drive[0, 1]
        a, b = np.array(s["corners"])[[3, 2]]
        k = (b[1] - a[1]) / (b[0] - a[0])
        rear = (x + slope * (a[1] - k * a[0])) / (1 - k * slope)
        s["passage"] = [[x - 1.49, x + 1.49], [rear - 1.53, rear + 1.53]]
    if key == "Brewer":
        s["anchors"].append("ANCHOR_smoke__hearth")
        s["flue"] = mapped(s, [2.08, 0.94, 10.19]).tolist()
    if key == "Tanner":
        stage_road(out, city, 8)
        s.update(front="eaves", form="gable", eave=7.89)
    return s


def joints(frame, members):
    for member in members:
        for name, (shape, _, _) in frame.pieces.items():
            if (
                name.startswith(("post_", "king"))
                and shape.intersection(frame.pieces[member][0]).area > 1e-8
            ):
                frame.cross(member, name)


def ridge_front(p, r, peak, loom):
    """Два малых ставня ткача или одно высокое окно с подъёмным брусом."""
    f = Frame(wall(p), Polygon([(-r, 6.1), (r, 6.1), (0, peak)]))
    f.beam("plate_base", -r, r, 6.1, 6.279)
    head = 7.992 if loom else 8.19
    f.beam("tie", -r, r, head, head + 0.164)
    axes = [-3.18, -2.16, -1.09, 0, 1.09, 2.16, 3.18] if loom else [-2.7, -1.61, -0.58, 0.58, 1.61, 2.7]
    for j, x in enumerate(axes):
        f.beam("post_" + str(j), x - 0.077, x + 0.077, 6.279, peak, True)
        peg(p, x, 6.39)
    for i, (l, h) in enumerate(zip(axes, axes[1:])):
        a, b = l + 0.077, h - 0.077
        if (loom and i in (1, 4)) or (not loom and i == 2):
            lo = 6.67 if loom else 6.279
            if loom:
                f.beam("sill" + str(i), a, b, lo - 0.138, lo)
            f.beam("light" + str(i), a, b, lo, head, mat=None)
            window(p, "hatch" + str(i), a, b, lo, head, None, 1, False)
            if not p.lod:
                for z in (lo + 0.23, head - 0.22):
                    p.block("hinge", IRON, a + 0.069, b - 0.069, z, z + 0.045, -0.024, 0.027)
                    peg(p, a + 0.105, z + 0.023, -0.026)
        elif i not in (0, len(axes) - 2):
            braces(f, str(i), a, b, 6.279, head, 1 if l < 0 else -1)
        else:
            f.beam("rail" + str(i), a, b, 7.045, 7.19)
    if not loom:
        f.beam("king", -0.079, 0.079, head + 0.164, peak, True)
        f.beam("collar", -1.7, 1.7, 9.3, 9.442)
        for t in [-1, 1]:
            a, b = sorted([0.657 * t, 1.533 * t])
            braces(f, str(t) + "top", a, b, head + 0.164, 9.3, -t)
        if p.lod != 2:
            p.block("lift", OAK, -0.086, 0.086, 8.52, 8.71, -0.89, 0.23, end=True)
            ring(p, "rope", 0, 8.454, 0.073, 0.015, -0.83, 0.022, IRON, 12)
    else:
        f.beam("collar", -2.16, 2.16, 8.846, 8.972)
        for t in [-1, 1]:
            a, b = sorted([0.077 * t, 1.013 * t])
            braces(f, str(t) + "top", a, b, head + 0.164, 8.846, -t)
    joints(f, ["tie"])
    for name, (shape, _, _) in f.pieces.items():
        if name.startswith(("post_", "king")) and shape.intersection(f.pieces["collar"][0]).area > 1e-8:
            f.cross(name, "collar")
    f.close()


def drying_attic(m, w, d, s):
    cap = s["eave"]
    floor = Plane(m, "drying")
    floor.block("deck", BOARD, -w, w, 6.085, 6.14, 0, d)
    floor.block("ceiling", BOARD, -w, w, cap - 0.092, cap, 0.119, d - 0.119)
    for i in [0, 1]:
        p = Plane(m, "loft" + str(i), (0, i * d, 0), -X if i else X)
        p.block("sill", OAK, -w, w, 6.10, 6.25, 0, 0.24)
        p.block("plate", OAK, -w, w, cap - 0.193, cap, -0.028, 0.24)
        posts = np.linspace(-w + 0.085, w - 0.085, 7)
        for k, x in enumerate(posts):
            p.block("post" + str(k), OAK, x - 0.085, x + 0.085, 6.25, cap - 0.193, 0, 0.171, grain=(0, 1))
        # Сместить задний экран глубоко под скат. Свет входит между
        # жалюзи, с улицы не видно неба насквозь до противоположного дома.
        p.block("screen", BOARD, -w, w, 6.09, cap, 0.92, 0.968, tone=0.7)
        if m.lod == 2:
            p.block("shade", OAK, -w, w, 6.25, cap - 0.193, 0.09, None, tone=0.69)
            continue
        p.block("rail", OAK, -w, w, 6.97, 7.083, 0.032, 0.15)
        side = 1 - 2 * i
        for j, (a, b) in enumerate(zip(posts, posts[1:])):
            for t in range(5 if not m.lod else 3):
                z = 7.136 + t * (0.112 if not m.lod else 0.184)
                cross = Plane(m, "vent" + str(t), (a + 0.085, 0, 0) if not i else (-b + 0.085, d, 0), Y)
                cross.solid(
                    "blade" + str(j),
                    BOARD,
                    Polygon(
                        [
                            (side * (-0.034), z),
                            (side * 0.131, z + 0.076),
                            (side * 0.131, z + 0.112),
                            (side * (-0.034), z + 0.036),
                        ]
                    ),
                    -(b - a - 0.17),
                    0,
                    end=True,
                )
            for x, sign in [(a + 0.084, 1), (b - 0.084, -1)]:
                p.solid(
                    "brace",
                    OAK,
                    Polygon([(x, 6.61), (x, 6.761), (x + sign * 0.273, 6.97), (x + sign * 0.427, 6.97)]),
                    -0.01,
                    0.091,
                    (sign, 1),
                )
        if not i:
            drying(p, True)
    h = d / 2
    for side in (-1, 1):
        p = Plane(m, "end" + str(side), (side * w, h, 0), side * Y)
        f = Frame(wall(p), Polygon([(-h, 6.1), (h, 6.1), (h, cap), (0, s["peak"]), (-h, cap)]))
        f.beam("tie", -h, h, cap - 0.192, cap)
        f.beam("bottom", -h, h, 6.1, 6.25)
        f.beam("collar", -h, h, 9.34, 9.5)
        for k, x in enumerate(np.linspace(-h + 0.085, h - 0.085, 9)):
            f.beam("post_" + str(k), x - 0.085, x + 0.085, 6.25, s["peak"], True)
        for k in (-1, 1):
            a, b = sorted((k * 0.085, k * ((h - 0.085) / 4 - 0.085)))
            braces(f, str(k), a, b, cap, 9.34, -k)
        f.beam("waist", -h, h, 6.948, 7.081)
        joints(f, ["waist", "tie", "collar"])
        f.close()
    # X кровли обращён вглубь участка. Конёк идёт вдоль улицы.
    start = len(m.faces)
    cover(m, h, 2 * w, cap, s["peak"], 0, eaves_mm=(394, 215))
    rotate(m, start, np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]), [w, h, 0])


def rotate(m, start, rotation, shift):
    for i in range(start, len(m.faces)):
        part, mat, v, g, *t = m.faces[i]
        t[-1] = t[-1] @ rotation + shift
        m.faces[i] = (part, mat, v @ rotation + shift, g @ rotation, *t)


def yard_wall(p, a, b, openings):
    """Настоящие откосы до заднего четвертного запила. У торца щели под запасы."""
    if p.lod == 2:
        p.block("wall", STONE, a, b, -1.56, 2.89, 0, 0.354)
        return
    last = a
    for i, (l, h, lo, hi, kind) in enumerate(openings):
        assert last < l < h < b
        p.block(f"pier{i}", STONE, last, l, -1.56, 2.89, 0, 0.354)
        p.block(f"bed{i}", STONE, l, h, -1.56, lo, 0, 0.354)
        p.block(f"head{i}", STONE, l, h, hi, 2.89, 0, 0.354)
        last = h
        if kind == "pane":
            window(p, "yard" + str(i), l, h, lo, hi, None, 2, True)
        elif kind == "vent":
            p.block("back", BOARD, l, h, lo, hi, 0.262, 0.315, grain=(0, 1), tone=0.70)
            for x in np.linspace(l + 0.071, h - 0.071, 4):
                p.block(
                    "iron", IRON, x - 0.014, x + 0.014, lo - 0.012, hi + 0.012, 0.083, 0.11, grain=(0, 1)
                )
            p.block("sill", STONE, l - 0.06, h + 0.06, lo - 0.099, lo + 0.004, -0.073, 0.011)
        elif kind == "fold":
            for x in (l, h - 0.148):
                p.block("jamb", OAK, x, x + 0.148, lo, hi, -0.022, 0.298, grain=(0, 1))
            p.block("lintel", OAK, l - 0.097, h + 0.097, hi, hi + 0.189, -0.062, 0.018)
            p.block("step", STONE, l - 0.087, h + 0.087, -0.127, lo, -0.094, 0)
            p.block("door", BOARD, l + 0.138, h - 0.138, lo, hi, 0.156, 0.23, grain=(0, 1))
            for j in range(10):
                x = l + 0.149 + j * (h - l - 0.298) / 10
                p.block(
                    "leaf" + str(j),
                    BOARD,
                    x + 0.002,
                    x + (h - l - 0.298) / 10 - 0.002,
                    lo + 0.015,
                    hi,
                    0.098,
                    0.16,
                    grain=(0, 1),
                )
            for side in (-1, 1):
                mid = (l + h) / 2
                u, v = sorted((mid + side * 0.056, mid + side * ((h - l) * 0.5 - 0.112)))
                for z in [lo + 0.246, hi - 0.271]:
                    p.block("strap", IRON, u, v, z, z + 0.057, 0.058, 0.103)
                    p.block(
                        "pin",
                        IRON,
                        u if side < 0 else v - 0.051,
                        u + 0.051 if side < 0 else v,
                        z - 0.019,
                        z + 0.075,
                        -0.036,
                        0.061,
                    )
                if not p.lod:
                    ring(p, "ring", mid + side * 0.103, 1.184, 0.079, 0.014, 0.022, 0.021, IRON, 12)
                    p.block(
                        "eye",
                        IRON,
                        mid + side * 0.103 - 0.017,
                        mid + side * 0.103 + 0.017,
                        1.23,
                        1.276,
                        0.004,
                        0.123,
                    )
    p.block("wall", STONE, last, b, -1.56, 2.89, 0, 0.354)


def upper(m, s):
    key = s["asset"]
    w, d, jet, peak = s["width"] / 2, s["depth"], s["jetty"], s["peak"]
    m.part = "Storey"
    front = Plane(m, "front", (0, -jet, 0))
    rear = Plane(m, "rear", (0, d, 0), -X)
    n, i, windows = {
        "Vintner": (9, 2, {2: (153, 161), 5: (161, 143)}),
        "Brewer": (8, 1, {1: (152, 167), 3: None, 5: (163, 142)}),
        "Tanner": (8, 2, {2: (161, 151), 3: None, 4: None}),
        "Weaver": (10, 3, {1: None, 3: (143, 162), 6: (154, 125), 7: None}),
    }[key]
    poles = np.linspace(-w + 0.09, w - 0.09, n)
    storey(front, w, poles, windows, None, True)
    storey(
        rear,
        w,
        np.linspace(-w + 0.09, w - 0.09, 7),
        {1: None, 4: None} if key == "Weaver" else {3: None},
        None,
        False,
    )
    for sign in (-1, 1):
        p = Plane(m, "side" + str(sign), (sign * w, (d - jet) / 2, 0), sign * Y)
        half = (d + jet) / 2
        axes = np.linspace(-half + 0.09, half - 0.09, round(half * 1.72) + 1)
        lights = {
            "Vintner": {},
            "Brewer": {1: None, 5: None},
            "Tanner": {2: None, 4: None},
            "Weaver": {4: None},
        }[key]
        storey(p, half, axes, lights if sign > 0 else {len(axes) - 3: None}, None, False)
        low = Plane(m, "ground" + str(sign), (sign * w, d / 2, 0), sign * Y)
        if key == "Weaver":
            framed_bottom(
                low, np.linspace(-d / 2 + 0.09, d / 2 - 0.09, 9), light=3 if sign > 0 else None, corner=0.04
            )
        else:
            openings = []
            if key == "Brewer":
                openings = (
                    [(-2.586, -1.49, 1.34, 2.207, "pane"), (1.206, 1.793, 0.58, 1.037, "vent")]
                    if sign > 0
                    else [(-4.329, -3.591, 0.612, 1.048, "vent"), (-2.846, -2.116, 0.612, 1.048, "vent")]
                )
            elif key == "Tanner":
                openings = (
                    [(-0.671, 0.719, 0.141, 2.139, "fold")]
                    if sign > 0
                    else [(-2.416, -1.969, 1.937, 2.412, "vent"), (0.715, 1.18, 1.937, 2.412, "vent")]
                )
            yard_wall(low, -d / 2 + 0.353, d / 2 - 0.353, openings)
    if key == "Weaver":
        framed_bottom(
            Plane(m, "yardbase", (0, d, 0), -X), np.linspace(-w + 0.09, w - 0.09, 7), light=1, corner=0.04
        )
    elif key == "Tanner":
        yard_wall(
            rear,
            -w,
            w,
            [
                (-2.487, -1.707, 1.726, 2.338, "vent"),
                (-0.398, 0.387, 1.726, 2.338, "vent"),
                (1.674, 2.458, 1.726, 2.338, "vent"),
            ],
        )
    elif key == "Brewer":
        yard_wall(
            rear,
            -w,
            w,
            [
                (-2.971, -1.832, 1.275, 2.316, "pane"),
                (-0.972, 0.359, 0.131, 2.128, "fold"),
                (1.763, 2.418, 1.579, 2.174, "vent"),
            ],
        )
        hatch(rear, 2.089, 1.739, 1.245)
        m.part = "Storey"
    if jet:
        front.block("deck", OAK, -w, w, 2.88, 2.912, 0.006, d)
        for x in poles if m.lod != 2 else []:
            corbel = Plane(m, "knee", (x, 0, 0), Y)
            corbel.solid(
                "arm",
                OAK,
                Polygon(
                    [
                        (-jet - 0.05, 2.881),
                        (0.105, 2.881),
                        (0.105, 2.576),
                        (-0.082, 2.576),
                        (-0.082, 2.647),
                        (-0.184, 2.708),
                        (-0.184, 2.778),
                        (-jet - 0.05, 2.807),
                    ]
                ),
                -0.075,
                0.075,
                grain=(1, -1),
            )
    m.part = "Roof"
    if key == "Tanner":
        drying_attic(m, w, d, s)
    else:
        gable(rear, w, peak, 0)
        if key == "Brewer":
            half = 2.38
            gable(Plane(m, "loft"), w, peak, half)
            front.block("ledge", OAK, -w, w, 6.085, 6.117, 0.003, jet + 0.032)
            start = len(m.faces)
            cover(m, w, d + jet, 6.1, peak, 0, hip=half * (peak - 6.1) / (w * 1.53), eaves_mm=(301, 313))
            rotate(m, start, np.diag([-1, -1, 1]), [0, d, 0])
        else:
            ridge_front(front, w, peak, key == "Weaver")
            cover(
                m, w, d, 6.1, peak, jet, eaves_mm=(92, 92) if key == "Vintner" else (128, 218), front_cut=0
            )
    return poles, i


def threshold(p, s):
    a, b = s["entry"]
    if s["asset"] == "Weaver":
        door(p, a, b, 2.124, step=s["step"])
        return
    door(p, a, b, 2.124, step=s["step"], shoulder=0.132)
    # Дубовая колода во всю глубину откоса. Узкий столбик бута за
    # ней kanten принимал за свободный угол и выпускал камни в дверь.
    for x in (a - 0.132, b):
        p.block("post", OAK, x, x + 0.132, 0.068, 2.124, 0, 0.355, grain=(0, 1))
        peg(p, x + 0.066, 1.966)
        p.block("foot", STONE, x, x + 0.132, -1.56, 0.068, -0.155, 0.355)
    p.block("head", OAK, a - 0.132, b + 0.132, 2.124, 2.32, -0.012, 0.355)
    p.block("headwall", STONE, a - 0.132, b + 0.132, 2.32, 2.89, 0, 0.355)


def arcade(p, a, b):
    # Непрерывная стена над дугой, клинья в первой четверти толщины.
    mid = (a + b) / 2
    r = (b - a) / 2
    z = 2.24
    rise = 0.395
    n = 5 if p.lod == 2 else 13
    for i, (l, h) in enumerate(zip(np.linspace(0, np.pi, n + 1), np.linspace(0, np.pi, n + 1)[1:])):

        def point(angle, j):
            return mid + (r + j) * np.cos(angle), z + (rise + j) * np.sin(angle)

        left, right = point(h, 0), point(l, 0)
        p.solid("wall" + str(i), STONE, Polygon([left, right, (right[0], 2.89), (left[0], 2.89)]), 0, 0.365)
        if p.lod == 2:
            continue
        p.solid(
            "wedge" + str(i),
            "Limestone",
            Polygon([left, right, point(l, 0.202), point(h, 0.202)]),
            -0.071 - 0.014 * (i % 3),
            0.028,
            grain=(np.cos(l), np.sin(l)),
        )
    if p.lod != 2:
        for x in (a - 0.213, b):
            for j in range(7):
                p.block(
                    "jamb" + str(j),
                    "Limestone",
                    x,
                    x + 0.213,
                    j * 0.32 - 0.004,
                    j * 0.32 + 0.31,
                    -0.057 - (j % 3) * 0.008,
                    0.027,
                )
            p.block("foot", "Limestone", x - 0.004, x + 0.217, -0.18, 0.19, -0.108, -0.009)
            p.block("cap", "Limestone", x - 0.017, x + 0.231, 2.137, 2.237, -0.113, 0.021)


def cellar_house(m, s):
    r = s["width"] / 2
    m.part = "Arcade"
    lo, hi = s["entry"]
    a, b = portal(s, 0)
    c, e = portal(s, 1)
    p = Plane(m, "front")
    q = Plane(m, "yard", (0, s["depth"], 0), -X)
    for plane, l, h, spans in [
        (p, a, b, [(-r, -3.38), (-2.368, a), (b, lo - 0.132), (hi + 0.132, r)]),
        (q, -e, -c, [(-r, -e), (-c, r)]),
    ]:
        for x, y in spans:
            plane.block("pier", STONE, x, y, -1.56, 2.89, 0, 0.355)
        arcade(plane, l, h)
    threshold(p, s)
    p.block("low", STONE, -3.38, -2.368, -1.56, 1.31, 0, 0.355)
    p.block("head", STONE, -3.38, -2.368, 2.144, 2.89, 0, 0.355)
    # Длинная постель под ставнями связывает оба откоса с цоколем.
    p.block("bed", STONE, -3.519, -2.262, 0.731, 1.31, 0.353, 0.437)
    for x in (-3.38, -2.368):
        p.block("case", OAK, x - 0.058, x + 0.058, 1.294, 2.184, 0.208, 0.387, grain=(0, 1))
    window(p, "cellar", -3.38, -2.368, 1.31, 2.144, (155, 165))
    passage(m, s, (a, b), (c, e))
    winery(p)


def hearth_house(m, s):
    brewer = s["asset"] == "Brewer"
    w = s["width"] / 2
    a, b = s["entry"]
    p = Plane(m, "front")
    m.part = "Ground"
    x, h = (-3.23, -2.022) if brewer else (-2.966, -1.866)
    p.block("wall", STONE, -w, x, -1.56, 2.89, 0, 0.355)
    p.block("left", STONE, h, a - 0.132, -1.56, 2.89, 0, 0.355)
    p.block("windowlow", STONE, x, h, -1.56, 1.243, 0, 0.355)
    p.block("windowhead", STONE, x, h, 2.246, 2.89, 0, 0.355)
    p.block("sill", STONE if brewer else "Limestone", x - 0.075, h + 0.075, 1.127, 1.241, -0.109, 0.064)
    window(p, "lower", x, h, 1.243, 2.246, (163, 145) if brewer else None)
    threshold(p, s)
    if brewer:
        p.block("pier", STONE, b + 0.132, 0.965, -1.56, 2.89, 0, 0.355)
        p.block("right", STONE, 3.124, w, -1.56, 2.89, 0, 0.355)
        p.block("lintel", OAK, 0.894, 3.194, 2.38, 2.624, -0.09, 0.355)
        p.block("crown", STONE, 0.965, 3.124, 2.624, 2.89, 0, 0.355)
        p.block("alcove", STONE, 0.965, 3.124, -1.56, 2.38, 1.637, 1.998)
        for u in [0.965, 2.925]:
            p.block("cheek", STONE, u, u + 0.199, -1.56, 2.38, 0, 1.64)
        brewery(p)
        flue(m, [2.08, 0.94], 10.058, style="open")
        p.block("chimney", STONE, 1.838, 2.322, 2.13, 7.782, 0.702, 1.178)
    else:
        p.block("wall", STONE, b + 0.132, w, -1.56, 2.89, 0, 0.355)
        drying(p, False)


def loom_house(m, s):
    m.part = "Loom"
    r = s["width"] / 2
    p = Plane(m, "front")
    lo, hi = s["entry"]
    poles = [-r + 0.09, -3.625, -2.584, -1.528, -0.483, 0.561, 1.626, lo - 0.09, hi + 0.09, r - 0.09]
    f = Frame(wall(p), box(-r, 0.391, r, 2.89))
    for j, x in enumerate(poles):
        f.beam(
            "post_" + str(j),
            x - 0.09 - 0.04 * (j == len(poles) - 1),
            x + 0.09 + 0.04 * (j == 0),
            0.391,
            2.89,
            True,
        )
        peg(p, x, 2.722)
    for j, (u, v) in enumerate(zip(poles, poles[1:])):
        a, b = u + 0.09 + 0.04 * (j == 0), v - 0.09 - 0.04 * (j == len(poles) - 2)
        if j == 7:
            f.beam("entry", a, b, 0.391, 2.124, mat=None)
            f.beam("head", a, b, 2.124, 2.324)
            continue
        f.beam("foot" + str(j), a, b, 0.391, 0.544)
        if 1 <= j <= 5:
            f.beam("sill" + str(j), a, b, 1.122, 1.278)
            f.beam("lintel" + str(j), a, b, 2.578, 2.759)
            f.beam("light" + str(j), a, b, 1.278, 2.578, mat=None)
            window(p, "loom" + str(j), a, b, 1.278, 2.578, None, 2, True)
            braces(f, str(j), a, b, 0.544, 1.122, 1 if j < 4 else -1)
        else:
            braces(f, str(j), a, b, 0.544, 2.89, 1 if j == 0 else -1)
    f.close()
    for a, b in [(-r, lo), (hi, r)]:
        p.block("foot", STONE, a, b, -1.56, 0.391, -0.039, 0.245)
    threshold(p, s)
    dyeing(p)


def collision(s):
    d = s["depth"]
    w = s["width"] / 2
    shapes = []

    def volume(plan, low, high):
        shapes.append((mapped(s, np.asarray(plan)), low, high))

    def box_at(x0, x1, y0, y1, h):
        volume([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -0.16, h)

    if s["asset"] == "Vintner":
        a, b = portal(s, 0)
        c, e = portal(s, 1)
        volume([(-w, 0), (a, 0), (c, d), (-w, d)], -1.56, 5.75)
        volume([(b, 0), (w, 0), (w, d), (e, d)], -1.56, 5.75)
        volume([(a, 0), (b, 0), (e, d), (c, d)], 2.24, 5.61)
        box_at(-3.63, -2.089, -1.153, 0, 1.093)
    else:
        shapes.append((s["corners"], -1.56, 5.75))
        if s["asset"] == "Brewer":
            box_at(0.11, 0.803, -0.703, 0, 0.725)
            box_at(-2.96, -1.22, d, d + 1.245, 1.075)
        if s["asset"] == "Tanner":
            box_at(0.33, 3.28, -0.48, 0, 2.03)
        if s["asset"] == "Weaver":
            box_at(-3.93, -0.7, -0.703, 0, 1.927)
    return volumes(shapes)


def build(out, s):
    key = s["asset"]
    np.save(out / (key + ".npy"), s["corners"])
    np.save(out / (key + ".col.npy"), collision(s))
    for lod in range(3):
        m = Craft(lod, "house_" + key)
        m.web_uv = []
        m.broad = m.clean_cut = True
        m.omit_hidden = lod == 1
        m.joinery = s["joinery"]
        m.tile_firing = s["tile_firing"]
        poles, i = upper(m, s)
        m.rain = [(u, 4.34, 0.72, 0.098) for u in poles[i : i + 2]]
        {"Vintner": cellar_house, "Brewer": hearth_house, "Tanner": hearth_house, "Weaver": loom_house}[
            key
        ](m, s)
        fit(m, s)
        path = out / f"{key}{lod}.npz"
        m.save(path, m.weather)
        atlas(path, lod, m.web_uv)
    passport(out, s, poles, i)


if __name__ == "__main__":
    out, city = map(Path, sys.argv[1:3])
    for key in sys.argv[3:]:
        build(out, survey(key, out, city))
