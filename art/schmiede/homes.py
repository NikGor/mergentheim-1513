"""Места 24, 11, 27 и 40. Невысокие дома с деревянным низом и чинеными проёмами."""

import json
import sys
from pathlib import Path
import numpy as np

from workshops import Craft, fit, mapped, passage, portal, source, surfaces, at
from hader import site, passport, volumes
from courts import rotate
from frame_finish import storey, gable
from house import cover
from section import Plane, Frame, X, Y, OAK, STONE, BOARD, IRON, box, wall, door, window, peg, Polygon
from yard_goods import bar, atlas, sprig, turned
from bench_finish import ring

# Участок, ось порога, износ бруса, обжиг, побелка, понижение, подъём конька, число стоек, окна.
LOTS = {
    "Carpenter": ("house_-1583_1590", 1.304, 0.889, 0.883, 0.24, 0.12, 4.95, 7, {1: (162, 131), 3: None}),
    "Midwife": (
        "house_1234_222",
        0.146,
        0.914,
        0.796,
        0.46,
        0.463,
        4.254,
        9,
        {1: None, 2: None, 6: (159, 146)},
    ),
    "Greta": (
        "house_502_775",
        1.447,
        0.842,
        0.898,
        0.34,
        0.213,
        4.341,
        6,
        {1: None, 2: (133, 154), 3: None},
    ),
    "Kin": ("house_-598_1364", -0.377, 0.92, 0.858, 0.28, 0.366, 4.455, 10, {2: (163, 141), 6: None}),
}


def survey(key, out, city):
    lot, off, oak, tile, tone, drop, rise, count, windows = LOTS[key]
    s, axes = site(key, lot, out, city, off)
    s.update(
        layout="homes",
        datum=3.21 - drop,
        eave=6.1 - drop,
        peak=6.1 - drop + rise,
        height=6.48 - drop + rise,
        jetty=0.0,
        house_tone=tone,
        joinery=oak,
        tile_firing=tile,
    )
    if key == "Carpenter":
        s["layout"] = "workshop"
        assert s["drive"]["width"] == 2.8 and s["drive"]["through"] == lot
        line = (np.array(s["drive"]["path"]) - s["origin"][:2]) @ axes
        s["axes"] = line.tolist()
        # Оси в обеих плоскостях проёма, запас на боковой ход длинного воза.
        x, z = np.interp([0, s["depth"]], line[:, 1], line[:, 0])
        s["passage"] = [[x - 1.487, x + 1.487], [z - 1.512, z + 1.512]]
        town = json.loads((Path(__file__).resolve().parents[1] / "haeuser/stadt.json").read_text())
        yard = next(y for y in town["yards"] if y["owner"] == lot)
        work = next(f for f in yard["fixtures"] if f["type"] == "work_carpenter")
        assert work["radius"] >= 1.12
        s["frame_site"] = (np.array(work["at"]) - s["origin"][:2]) @ axes
        # Подоконная обвязка отступает от заднего угла дома на 409 мм.
        s["frame_site"] = (s["frame_site"] + [0, 0.53]).tolist()
    if key == "Greta":
        # Нижняя точка дорожной коллизии даёт 13,6 мм. Поднимаем целиком,
        # оставляя оба подъёма на прежнем камне и 17 проб на новой отметке.
        s["origin"][2] += 0.0016
        s["approach_mm"] = np.round(np.array(s["approach_mm"]) + 1.6, 1).tolist()
    return s


def hoist(p, r, peak):
    """Погрузочный люк под блоком. Косяки доходят до поперечной затяжки."""
    f = Frame(wall(p), Polygon([(-r, 6.1), (r, 6.1), (0, peak)]))
    f.beam("plate_attic", -r, r, 6.10, 6.27)
    f.beam("rail_head", -r, r, 7.85, 8.03)
    f.beam("post_centre", -0.08, 0.08, 8.03, peak, True)
    f.beam("opening", -0.546, 0.546, 6.27, 7.85, mat=None)
    for sign in (-1, 1):
        a, b = sorted((sign * 0.546, sign * 0.714))
        f.beam("post_jamb" + str(sign), a, b, 6.27, 7.85, True)
        a, b = sorted((sign * 0.714, sign * r))
        f.brace(
            "tenon_low" + str(sign),
            box(a, 6.27, b, 7.85),
            (sign * 2.087, 6.27),
            (sign * 0.714, 7.569),
            0.157,
        )
        a, b = sorted((sign * 0.08, sign * r))
        f.brace(
            "tenon_high" + str(sign),
            box(a, 8.03, b, peak),
            (sign * 1.573, 8.03),
            (sign * 0.08, peak - 0.734),
            0.148,
        )
    f.close()
    if p.lod:
        p.block("hatch", BOARD, -0.546, 0.546, 6.27, 7.85, 0.0, None, grain=(0, 1))
        return
    p.block("lining", BOARD, -0.546, 0.546, 6.27, 7.85, 0.088, 0.161, grain=(0, 1))
    for j in range(6):
        x = -0.546 + 0.182 * j
        p.block(
            "board" + str(j),
            BOARD,
            x + 0.002,
            x + 0.18,
            6.282,
            7.844,
            0.034,
            0.087,
            grain=(0, 1),
            bevel=0.004,
        )
    for z in (6.49, 7.626):
        p.block("strap", IRON, -0.661, 0.193, z - 0.023, z + 0.023, 0.011, 0.036)
        for x in (-0.362, -0.143, 0.107):
            peg(p, x, z, 0.01)
    p.block("catch", OAK, 0.331, 0.657, 6.937, 7.015, -0.037, 0.039)
    peg(p, 0.604, 6.978, -0.037)


def top(m, s):
    key = s["asset"]
    _, _, _, _, _, drop, rise, n, windows = LOTS[key]
    r, d = s["width"] / 2, s["depth"]
    front = Plane(m, "front")
    rear = Plane(m, "rear", (0, d, 0), -X)
    poles = np.linspace(-r + 0.09, r - 0.09, n)
    m.part = "Storey"
    storey(front, r, poles, windows, None, True)
    storey(rear, r, np.linspace(-r + 0.09, r - 0.09, n - 1), {2: None}, None, False)
    side = []
    for sign in (-1, 1):
        p = Plane(m, "side" + str(sign), (sign * r, d / 2, 0), sign * Y)
        side.append(p)
        length = d / 2
        lights = {1: None} if sign < 0 else ({3: None, 5: None} if key == "Greta" else {2: None})
        storey(
            p, length, np.linspace(-length + 0.09, length - 0.09, round(d * 0.82) + 1), lights, None, False
        )
    m.part = "Roof"
    peak = 6.10 + rise
    if s["front"] == "gable":
        if key == "Carpenter":
            hoist(front, r, peak)
        else:
            gable(front, r, peak, 0, studs=True)
        gable(rear, r, peak, 0, studs=key == "Greta")
        cover(m, r, d, 6.1, peak, 0, eaves_mm=(105, 105), front_cut=0)
        if key == "Carpenter" and m.lod != 2:
            front.block("lift", OAK, -0.097, 0.097, 8.54, 8.72, -0.657, 0.27, end=True)
            ring(front, "clevis", 0, 8.479, 0.064, 0.013, -0.536, 0.027, IRON, 9)
    else:
        hip = 1.86 if key == "Midwife" else 0
        gable(side[0], d / 2, peak, hip)
        gable(side[1], d / 2, peak, 0)
        start = len(m.faces)
        cover(m, d / 2, 2 * r, 6.1, peak, 0, hip=hip * rise / (d / 2 * 1.53), eaves_mm=(310, 258))
        rotate(m, start, np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]), [r, d / 2, 0])
    rotate(m, 0, np.eye(3), [0, 0, -drop])
    return poles, min(windows)


def low(p, l, h, cap, opening=None, lights=(), extra=()):
    f = Frame(wall(p), box(l, 0.351, h, cap))
    # В узком простенке под проездом две стойки, по длинной стене шаг около 1,3 м.
    refs = [l + 0.09, *([] if opening is None else [opening[0] - 0.09, opening[1] + 0.09]), h - 0.09]
    posts = [refs[0]]
    for a, b in zip(refs, refs[1:]):
        posts.extend(np.linspace(a, b, 1 + max(1, round((b - a) / 1.31)))[1:])
    for j, x in enumerate(posts):
        a, b = x - 0.09, x + 0.09
        if not j:
            a = l
        if j == len(posts) - 1:
            b = h
        f.beam(f"post_{j}", a, b, 0.351, cap, True)
        peg(p, x, 0.48)
    for i, (u, v) in enumerate(zip(posts, posts[1:])):
        a, b = u + 0.09, v - 0.09
        if opening and abs(a - opening[0]) < 0.001:
            f.beam("entry", a, b, 0.351, 2.073, mat=None)
            f.beam("lintel", a, b, 2.073, 2.238)
            continue
        f.beam(f"plate{i}", a, b, 0.351, 0.519)
        if i in lights and b - a > 0.515:
            lo, hi = 1.212 if i in extra else 1.334, 2.184
            f.beam(f"sill_{i}", a, b, lo - 0.143, lo)
            f.beam(f"rail_{i}", a, b, hi, hi + 0.119)
            f.beam(f"light{i}", a, b, lo, hi, mat=None)
            # Откидная створка со стороны стола или косы притворена.
            angles = {"house_Greta": (11, 147), "house_Kin": (161, 9)}.get(p.mesh.seed, (161, 147))
            window(p, "sash" + str(i), a, b, lo, hi, angles if i in extra else None, 2, i in extra)
        elif i in (0, len(posts) - 2) and b - a > 0.457:
            l0, r0 = (a, b) if u < 0 else (b, a)
            f.brace(f"tenon_{i}", box(a, 0.519, b, cap), (l0, 0.935), (r0, cap - 0.238), 0.14)
        elif b - a > 0.31:
            f.beam(f"rail_{i}", a, b, 1.26, 1.394)
    f.close()
    for a, b in [(l, opening[0]), (opening[1], h)] if opening else [(l, h)]:
        p.block("base", STONE, a, b, -1.56, 0.351, -0.025, 0.251)
    return posts


def joiner(m, s, p, q, r, d, cap):
    a, b = portal(s, 0)
    c, e = portal(s, 1)
    for plane, l, h in [(p, a, b), (q, -e, -c)]:
        low(plane, -r, l, cap)
        low(plane, h, r, cap, s["entry"] if plane == p else None)
        plane.block("gate", OAK, l, h, cap - 0.274, cap, 0, 0.273)
        for hand, x in ((1, l), (-1, h)):
            plane.block("reveal", OAK, x - 0.027, x + 0.027, 0.18, cap - 0.215, 0.003, 0.216, grain=(0, 1))
            plane.block("shoe", STONE, x - 0.059, x + 0.059, -0.287, 0.218, -0.122, 0.236)
            if m.lod == 2:
                continue
            plane.solid(
                "knee",
                OAK,
                Polygon(
                    [
                        (x, cap - 0.601),
                        (x, cap - 0.462),
                        (x + 0.239 * hand, cap - 0.274),
                        (x + 0.45 * hand, cap - 0.274),
                    ]
                ),
                0.002,
                0.175,
                grain=(hand, 1),
            )
            peg(plane, x + 0.215 * hand, cap - 0.407)
    passage(m, s, (a, b), (c, e))


def frame_collision(centre):
    # Середину занимают стойки и подкос. Проём для игрока здесь не нужен.
    u, v = centre
    return volumes(
        [([(u - 1.5, v - 1.2), (u + 1.5, v - 1.2), (u + 1.5, v + 1.2), (u - 1.5, v + 1.2)], -0.213, 0.389)]
    )


def build(out, s):
    key = s["asset"]
    r, d = s["width"] / 2, s["depth"]
    cap = s["datum"] - 0.32
    np.save(out / (key + ".npy"), s["corners"])
    shapes = [(s["corners"], -1.56, 5.55)]
    if key == "Carpenter":
        a, b = portal(s, 0)
        c, e = portal(s, 1)
        shapes = [
            (mapped(s, outline), z, t)
            for outline, z, t in [
                ([(-r, 0), (a, 0), (c, d), (-r, d)], -1.56, 5.52),
                ([(b, 0), (r, 0), (r, d), (e, d)], -1.56, 5.52),
                ([(a, 0), (b, 0), (e, d), (c, d)], cap - 0.286, 5.44),
            ]
        ]
    props = {
        "Carpenter": [(1.97, 3.76, -1.04, -0.48, 0.91)],
        "Midwife": [(0.91, 2.99, -0.38, 0, 2.21)],
        "Greta": [(-2.81, -2.015, -0.43, 0, 1.52)],
        "Kin": [(-1.68, -1.07, -0.66, -0.16, 0.486)],
    }
    for a, b, y, t, z in props[key]:
        shapes.append(([(a, y), (b, y), (b, t), (a, t)], 0.91 if key == "Midwife" else -0.22, z))
    collision = volumes(shapes)
    if key == "Carpenter":
        collision = np.vstack((collision, frame_collision(s["frame_site"])))
    np.save(out / (key + ".col.npy"), collision)
    skins = surfaces(out.parent, s, source()[2])
    for lod in range(3):
        m = Craft(lod, "house_" + key)
        m.web_uv = []
        m.broad = m.clean_cut = True
        m.omit_hidden = lod == 1
        m.tile_firing = s["tile_firing"]
        m.joinery = s["joinery"]
        poles, i = top(m, s)
        m.rain = [(u, 4.34, 0.72, 0.098) for u in poles[i : i + 2]]
        m.part = "Ground"
        p = Plane(m, "street")
        q = Plane(m, "back", (0, d, 0), -X)
        for sign in (-1, 1):
            side = Plane(m, "low" + str(sign), (sign * r, d / 2, 0), sign * Y)
            low(side, -d / 2, d / 2, cap, lights=(1,) if sign > 0 else (3,))
        if key == "Carpenter":
            joiner(m, s, p, q, r, d, cap)
        else:
            lights = {"Midwife": (1, 2, 6), "Greta": (1,), "Kin": (2, 5)}[key]
            low(p, -r, r, cap, s["entry"], lights, (lights[0],))
            low(q, -r, r, cap, lights=(2,))
        door(p, *s["entry"], 2.073, step=s["step"])
        if key == "Kin" and lod != 2:
            # Притвор поверх нижней трещины. Новая сосна ещё светлее створки.
            l, h = s["entry"]
            p.block("mend", BOARD, l + 0.095, h - 0.087, 0.316, 0.447, 0.064, 0.13, tone=1.27, bevel=0.003)
            for x in (l + 0.167, h - 0.161):
                peg(p, x, 0.383, 0.064)
        fit(m, s)
        if lod != 2:
            goods(p, s, skins)
        path = out / f"{key}{lod}.npz"
        m.save(path, m.weather)
        atlas(path, lod, m.web_uv)
    passport(out, s, poles, i)


def timber(p, s, base):
    """Два размеченных бруса на козлах у входа и место сборки рамы за проездом."""
    m = p.mesh
    m.part = "Bench"
    z = base(2.69, -0.74)
    for i, x in enumerate((2.196, 3.257)):
        p.block("trestle", OAK, x - 0.063, x + 0.063, z + 0.61, z + 0.72, -1.041, -0.482, end=True)
        for side in (-1, 1):
            y = -0.75 + side * 0.272
            bar(m, [x, y, base(x, y) - 0.035], [x, -0.75 + 0.124 * side, z + 0.657], 0.054, BOARD, 5)
        p.block("brace", BOARD, x - 0.038, x + 0.038, z + 0.226, z + 0.288, -0.997, -0.517, end=True)
    for i, y in enumerate((-0.937, -0.688)):
        left, right = 1.974 + 0.166 * i, 3.624 + 0.14 * i
        p.block("timber", "Oak_Fresh", left, right, z + 0.72, z + 0.903, y, y + 0.196, bevel=0.004)
        if m.lod:
            continue
        for offset in (0.197, 0.783, 1.229):
            x = left + offset
            p.block("square", IRON, x, x + 0.005, z + 0.724, z + 0.905, y - 0.002, y + 0.012)
            p.block("line", IRON, x, x + 0.005, z + 0.901, z + 0.905, y - 0.002, y + 0.188)
        for j in range(1 + i):
            x = left + 0.25 + j * 0.052
            for sign in (-1, 1):
                bar(m, [x, y - 0.002, z + 0.854], [x + 0.017 * sign, y - 0.002, z + 0.808], 0.0042, IRON, 4)
        p.block("mortise", IRON, left + 0.845, left + 0.963, z + 0.902, z + 0.904, y + 0.061, y + 0.138)
    # Примерка стены плашмя. Стойки и обвязка лежат на двух поперечных
    # подкладках. Плечи подкоса входят в выбранные гнёзда крайних стоек.
    x, y = s["frame_site"]
    h = base(x, y) + 0.379
    bed = Plane(m, "laid", (x, y, h), X, Y)
    for v in (-0.828, 0.828):
        bed.block("sleeper", OAK, -1.49, 1.49, v - 0.103, v + 0.103, 0.176, 0.366, bevel=0.004)
        for u in (-1.178, 1.178):
            bed.block("pad", OAK, u - 0.13, u + 0.13, v - 0.144, v + 0.144, 0.359, 0.556)
    posts = (-1.329, -0.463, 0.391, 1.329)
    for v in (-1.1, 1.1):
        bed.block("plate", "Oak_Fresh", -1.5, 1.5, v - 0.1, v + 0.1, 0, 0.178, bevel=0.004)
        for j, u in enumerate(posts):
            bed.block("peg", OAK, u - 0.021, u + 0.021, v - 0.02, v + 0.02, -0.014, 0.003)
            if m.lod:
                continue
            for sign in (-1, 1):
                bed.block(
                    "cut",
                    IRON,
                    u + sign * 0.09 - 0.003,
                    u + sign * 0.09 + 0.003,
                    v - 0.093,
                    v + 0.091,
                    -0.002,
                    0.001,
                )
            for k in range(j + 1):
                a = u - 0.053 + 0.029 * k
                bar(
                    m,
                    [x + a, y + v * 0.851, h + 0.003],
                    [x + a + 0.027, y + v * 0.785, h + 0.003],
                    0.005,
                    IRON,
                    4,
                )
        for u in (-0.87, 0.847):
            bed.block("socket", BOARD, u - 0.097, u + 0.097, v - 0.041, v + 0.041, -0.002, 0.002, tone=0.6)
    # Две наклонные кромки, выборка вполдерева в промежуточной стойке.
    brace = Polygon([(-1.329, -0.953), (-1.329, -0.721), (1.329, 0.953), (1.329, 0.721)])
    for u in posts:
        board = box(u - 0.09, -1, u + 0.09, 1)
        bed.solid("tenon", "Oak_Fresh", board, 0.087, 0.178, grain=(0, 1))
        bed.solid("upright", "Oak_Fresh", board.difference(brace), 0, 0.087, grain=(0, 1), bevel=0.003)
    bed.solid("brace", BOARD, brace, -0.004, 0.087, grain=(2.658, 1.674), bevel=0.003)
    for u in posts:
        v = u * 1.674 / 2.658
        bar(m, [x + u, y + v, h - 0.012], [x + u, y + v, h + 0.017], 0.022, OAK, 9)


def herbs(p):
    from yard_goods import web

    m = p.mesh
    m.part = "Drying"
    for x in (0.873, 3.115):
        p.block("cantilever", OAK, x - 0.035, x + 0.035, 2.079, 2.148, -0.392, 0.09, end=True)
        bar(m, [x, -0.02, 1.932], [x, -0.266, 2.082], 0.023, BOARD)
    bar(m, [0.791, -0.287, 2.191], [3.183, -0.287, 2.191], 0.046, BOARD, 10)
    web(m, "Linen", 0.941, 1.974, -0.287, 2.191, 1.21, 6.53, "Sackcloth")
    m.part = "Drying"
    for i, x in enumerate((2.206, 2.497, 2.847)):
        z = 2.094 - 0.049 * (i % 2)
        bar(m, [x, -0.287, z], [x, -0.287, 2.236], 0.012, "Sackcloth")
        for j in range(3 if m.lod else 8):
            angle = 2.4 * j + i
            tip = np.array([x + 0.065 * np.sin(angle), -0.287 + 0.05 * np.cos(angle), z - 0.155])
            bar(m, [x, -0.287, z], tip, 0.007, OAK, 4)
            sprig(m, tip, np.pi + 0.36 * np.sin(angle), 0.265 + 0.048 * np.cos(angle), [0, 6, 1][i], angle)
        for dz in (0.008, 0.023):
            turned(m, x, -0.287, [(0.033, z - dz), (0.034, z - dz + 0.012)], "Sackcloth", 8)


def table(p, z):
    m = p.mesh
    m.part = "Table"
    start = len(m.faces)
    for j in range(4):
        x = -0.397 + j * 0.199
        p.block("plank" + str(j), BOARD, x, x + 0.196, 0, 1.548, -0.042, 0, grain=(0, 1), bevel=0.003)
    for sign in (-1, 1):
        high = sign == 1
        h = 1.405 if high else 0.157
        p.block("cross", OAK, -0.368, 0.368, h - 0.033, h + 0.033, -0.105, -0.042)
        for x in (-0.274, 0.274):
            lo, hi = sorted((h, h - 0.652 * sign))
            p.block("foot", OAK, x - 0.03, x + 0.03, lo, hi, -0.163, -0.105, grain=(0, 1))
            if m.lod:
                continue
            bar(m, [x - 0.051, -0.125, h], [x + 0.051, -0.125, h], 0.016, IRON)
            p.block("hinge", IRON, x - 0.018, x + 0.018, h - 0.047, h + 0.047, -0.166, -0.162)
        p.block(
            "tie", BOARD, -0.27, 0.27, h - 0.595 * sign - 0.024, h - 0.595 * sign + 0.024, -0.144, -0.116
        )
    # Верх столешницы упирается в стойку, нижний торец на земле.
    angle = 0.182
    c, t = np.cos(angle), np.sin(angle)
    rotate(m, start, np.array([[1, 0, 0], [0, c, -t], [0, t, c]]), [-2.413, -0.302, z - 0.017])


def journey(p, z):
    m = p.mesh
    m.part = "Scythe"
    a = np.array([-2.016, -0.405, z - 0.04])
    b = np.array([-1.355, -0.162, z + 1.782])
    bar(m, a, b, 0.027, BOARD, 9, 0.023)
    for t in (0.365, 0.705):
        pos = a + (b - a) * t
        bar(m, pos, pos + [0.18, -0.086, -0.041], 0.022, BOARD, 7, 0.029)
    x, y, h = b
    bar(m, b - 0.051 * (b - a), b + 0.019 * (b - a), 0.032, IRON, 8)
    # Лезвие утончается к обращённому к стене концу.
    path = np.linspace(0, 1, 16 if not m.lod else 6)
    spine = [(x - 0.848 * t, h + 0.12 * t - 0.309 * t * t) for t in path]
    edge = [(u, v - 0.089 * (1 - 0.96 * t * t)) for (u, v), t in zip(spine, path)]
    p.solid("blade", IRON, Polygon(spine + edge[::-1]), y - 0.007, y + 0.006)
    p.block("cleat", OAK, x - 0.111, x + 0.11, h - 0.199, h - 0.141, -0.248, 0.031, end=True)
    m.part = "Bundle"
    x, y = -1.37, -0.411
    n = 48 if not m.lod else 16
    theta = np.arange(n) * 2 * np.pi / n
    prev = None
    # Мягкие складки сходятся к перевязи. Дуги кубического сплайна
    # сохраняют касательные на боках и сглаживают переход к донцу.
    profile = np.array(
        [
            (0.113, -0.043),
            (0.225, -0.021),
            (0.298, 0.047),
            (0.327, 0.153),
            (0.309, 0.236),
            (0.234, 0.309),
            (0.133, 0.388),
            (0.069, 0.439),
            (0.097, 0.482),
        ]
    )
    pad = np.vstack((profile[0], profile, profile[-1]))
    rows = []
    for j in range(len(profile) - 1):
        a, b, c, d = pad[j : j + 4]
        for t in np.arange(3 if not m.lod else 1) / (3 if not m.lod else 1):
            rows.append(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))))
    for radius, dz in [*rows, profile[-1]]:
        pleat = 0.031 + 0.078 * np.exp(-(((dz - 0.38) / 0.117) ** 2))
        r = radius * (
            1
            + pleat * np.sin(7 * theta + dz * 3)
            + 0.038 * np.sin(3 * theta)
            + 0.017 * np.cos(11 * theta - 3 * dz)
        )
        loop = np.column_stack(
            [
                x + r * np.cos(theta) + 0.061 * dz,
                y + 0.86 * r * np.sin(theta),
                z + dz + 0.012 * np.sin(5 * theta),
            ]
        )
        if prev is not None:
            for j in range(n):
                m.face(
                    "bag", "Sackcloth", [prev[j - 1], prev[j], loop[j], loop[j - 1]], prev[j] - prev[j - 1]
                )
        prev = loop
    m.face("knot", "Sackcloth", loop, X)
    x += 0.027
    for sign in (-1, 1):
        # Два мягких конца затянутой ткани. Соседние сечения делят
        # один контур без крышек и швов поперёк складок.
        phase = np.arange(18 if not m.lod else 9) * 2 * np.pi / (18 if not m.lod else 9)
        prev = None
        for t in np.linspace(0, 1, 19 if not m.lod else 8):
            pos = [
                x + sign * 0.214 * t,
                y - 0.062 * t + 0.018 * np.sin(4 * t),
                z + 0.448 + 0.124 * np.sin(3.21 * t),
            ]
            normal = np.array([-0.398 * np.cos(3.21 * t), 0, sign * 0.214])
            normal /= np.linalg.norm(normal)
            width = 0.009 + 0.049 * np.sin(np.pi * t) + 0.012 * (1 - t)
            loop = pos + width * (np.outer(np.cos(phase), Y) * 0.63 + np.outer(np.sin(phase), normal))
            if prev is not None:
                for j in range(len(phase)):
                    m.face(
                        "cloth",
                        "Sackcloth",
                        [prev[j - 1], prev[j], loop[j], loop[j - 1]],
                        loop[j] - prev[j],
                    )
            prev = loop
        m.face("hem", "Sackcloth", loop, Y)
    turned(m, x, y, [(0.085, z + 0.417), (0.079, z + 0.444)], BOARD, 16)


def goods(p, s, skins):
    org = np.array(s["origin"])
    u, v = (s["street"] - org[:2]) / 1.6

    def base(x, y):
        return at(skins, org[:2] + [x * v - y * u, -x * u - y * v]) - org[2]

    key = s["asset"]
    if key == "Carpenter":
        timber(p, s, base)
    if key == "Midwife":
        herbs(p)
    if key == "Greta":
        table(p, base(-2.413, -0.302))
    if key == "Kin":
        journey(p, base(-1.37, -0.411))


if __name__ == "__main__":
    out, city = map(Path, sys.argv[1:3])
    for key in sys.argv[3:]:
        build(out, survey(key, out, city))
