"""Дома 29, 10, 42, 41 и 38. За ноль принята середина уличной грани."""

import json
from pathlib import Path
import sys
import numpy as np
from workshops import Craft, source, entrance, fit
from hader import site, passport, volumes, lean
from homes import low
from courts import rotate, yard_wall, threshold
from section import X, Y, Plane, Frame, Polygon, wall, box, OAK, BOARD, STONE, IRON, window, door, peg
from frame_finish import storey, gable, braces
from house import cover
from bench_finish import ring
from yard_goods import bar, turned
from hafner import flue

# Участок, ось двери, оттенки дуба, черепицы и извести, конёк без коньковой черепицы.
SITES = {
    "Escort": ("house_442_-1906", 1.22, 0.801, 0.789, 0.345, 9.773),
    "Steam": ("untere-badstube", -1.95, 0.832, 0.859, 0.532, 8.756),
    "Receiver": ("house_1428_966", -0.74, 0.82, 0.824, 0.29, 10.631),
    "Factor": ("house_1941_456", 0.217, 1.02, 1.054, 0.423, 11.419),
    "Suetzel": ("deutschordenplatz-5", -0.25, 0.99, 0.857, 0.62, 14.742),
}


def special(out, key, lot, off):
    _, city, ground = source()
    bath = key == "Steam"
    if bath:
        from art.badstuben.layout import LOWER

        org = np.array(LOWER.origin[:2])
        axis = np.array(LOWER.front, float)
        w, d = LOWER.width, LOWER.depth
        previous = LOWER.plan
        trade = "lower_bath"
        years = dict(base=1349, frame=1456, roof=1481, alteration=1492)
        plot = [-42.9, -105.8]
        width = LOWER.main[1]
    else:
        org = np.array([146.65, -80.45])
        axis = np.array([-0.3, -12.3])
        w, d = np.linalg.norm(axis), 20.80
        previous = lot
        trade = "suetzel_house"
        yearbook = json.loads((Path(__file__).resolve().parents[1] / "haeuser/stadt.json").read_text())
        years = next(row["years"] for row in yearbook["fixed_dates"] if row["id"] == lot)
        plot = [136.5, -79.8]
        width = 1.177
    axis /= np.linalg.norm(axis)
    axes = np.column_stack((axis, [axis[1], -axis[0]]))
    assert city.lookup(np.array(plot)) == "SM_" + previous
    pts = [[-w / 2, 0], [w / 2, 0], [w / 2, d], [-w / 2, d]]
    if not bath:
        pts[2:] = ((np.array([[127.2, -85.4], [126.5, -73.1]]) - org) @ axes).tolist()
        d = np.mean([p[1] for p in pts[2:]])
    s = dict(
        id=lot,
        asset=key,
        scene=key,
        kind="special",
        status="trial",
        freeze=True,
        source=f"art/buergerhaeuser/relief/{key}.blend",
        anchors=["ANCHOR_place__" + trade],
        trade=trade,
        means=2 if bath else 4,
        seed=1191160 if bath else 101401567,
        years=years,
        plot=plot,
        replaces=[plot],
        previous=previous,
        new_plot=True,
        lane=True,
        lane_road=0,
        street_card=3 if bath else 7,
        origin=[*org, float(ground.height(org))],
        street=(org - axes[:, 1] * 1.6).tolist(),
        width=w,
        depth=d,
        corners=pts,
        door=dict(edge=0, width=width, path=[None, None], through=None),
        door_fraction=off / w,
        offset=off,
        entry=[off - width * 0.5, off + width * 0.5],
        floors=1 if bath else 2,
        datum=3.21,
        eave=3.32 if bath else 6.10,
        form="gable",
        front="gable",
        frame_type="storeyed",
        base="stone",
        roof="tile",
        drive=None,
        oak_finish="natural",
    )
    entrance(s, axes, out.parent, ground)
    if bath:
        s["drain"] = LOWER.drain()
        s["well"] = [-2.37, 6.37, 0.0]
        s["flue"] = [1.49, 3.75, 8.913]
        s["anchors"].append("ANCHOR_smoke__hearth")
    return s


def survey(out, city, key):
    lot, off, oak, tile, tone, peak = SITES[key]
    if key in ("Steam", "Suetzel"):
        s = special(out, key, lot, off)
    else:
        s, axes = site(key, lot, out, city, off)
    s.update(
        layout="addresses",
        jetty=0.174 if key == "Suetzel" else 0.0,
        height=peak + 0.369,
        peak=peak,
        joinery=oak,
        tile_firing=tile,
        house_tone=tone,
    )
    if key == "Receiver":
        yards = json.loads((Path(__file__).resolve().parents[1] / "haeuser/stadt.json").read_text())[
            "yards"
        ]
        yard = next(y for y in yards if y["id"] == "yard_house_1428_966_1")
        s["wicket"] = ((np.array(yard["openings"][1]) - s["origin"][:2]) @ axes).tolist()
    return s


def timber(m, s):
    key = s["asset"]
    r, d, peak = s["width"] / 2, s["depth"], s["peak"]
    p = Plane(m, "front")
    q = Plane(m, "rear", (0, d, 0), -X)
    n, lights = {
        "Escort": (7, {1: None, 3: (160, 152)}),
        "Receiver": (7, {1: (151, 145), 4: None}),
        "Factor": (10, {2: None, 3: None, 6: (142, 162)}),
    }[key]
    poles = np.linspace(-r + 0.09, r - 0.09, n)
    m.part = "Storey"
    storey(p, r, poles, lights, None, True)
    storey(q, r, np.linspace(-r + 0.09, r - 0.09, 7), {1: None, 4: None}, None, False)
    side = []
    for sign in (-1, 1):
        v = Plane(m, "side" + str(sign), (sign * r, d / 2, 0), sign * Y)
        side.append(v)
        storey(
            v, d / 2, np.linspace(-d / 2 + 0.09, d / 2 - 0.09, round(d * 0.85) + 1), {2: None}, None, False
        )
        low(v, -d / 2, d / 2, 2.89, lights=(1,) if sign > 0 else (3,))
    m.part = "Roof"
    if key == "Escort":
        for v in side:
            gable(v, d / 2, peak, 0)
        start = len(m.faces)
        cover(m, d / 2, 2 * r, 6.1, peak, 0, eaves_mm=(345, 227))
        rotate(m, start, np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]), [r, d / 2, 0])
    else:
        half = 1.33 if key == "Factor" else 2.013
        gable(p, r, peak, half)
        gable(q, r, peak, 0)
        start = len(m.faces)
        cover(m, r, d, 6.1, peak, 0, hip=half * (peak - 6.1) / (r * 1.53), eaves_mm=(157, 175))
        rotate(m, start, np.diag([-1, -1, 1]), [0, d, 0])
    m.part = "Ground"
    if key == "Escort":
        low(p, -r, -2.698, 2.89)
        low(p, -0.757, r, 2.89, s["entry"], (2,), (2,))
        stable(p)
    else:
        low(
            p, -r, r, 2.89, s["entry"], (0, 4) if key == "Factor" else (3,), (1,) if key == "Factor" else ()
        )
    if key == "Receiver":
        low(q, -r, r, 2.89, [-0.428, 0.428], (1,))
        door(q, -0.428, 0.428, 2.073, step=0.063)
        lock(p, s["entry"][0] + 0.144, 1.443)
    else:
        low(q, -r, r, 2.89, lights=(2,))
    door(p, *s["entry"], 2.073, step=s["step"])
    return poles, min(lights)


def stable(p):
    m = p.mesh
    m.part = "Stable"
    a, b = -2.698, -0.757
    p.block("beam", OAK, a, b, 2.307, 2.89, 0, 0.226)
    p.block("sill", STONE, a, b, -1.56, 0.115, -0.04, 0.214)
    if m.lod == 2:
        p.block("fold", OAK, a, b, 0.115, 2.307, 0, None)
        return
    p.block("dark", BOARD, a, b, 0.115, 2.307, 1.136, 1.24, grain=(0, 1), tone=0.38)
    for x in (a, b - 0.084):
        p.block("post", OAK, x, x + 0.084, 0.107, 2.307, 0.028, 1.159, grain=(0, 1))
    for h in (0.115, 2.262):
        p.block("reveal", OAK, a, b, h, h + 0.045, 0.015, 1.164)
    for i in range(12):
        x = a + 0.084 + i * (b - a - 0.168) / 12
        p.block(
            "leaf" + str(i),
            BOARD,
            x + 0.002,
            x + (b - a - 0.168) / 12 - 0.002,
            0.124,
            1.248,
            0.047,
            0.115,
            grain=(0, 1),
            bevel=0.004,
        )
    p.block("back", BOARD, a, b, 0.115, 1.244, 0.113, 0.154)
    for x, y in [(a, (a + b) / 2 - 0.024), ((a + b) / 2 + 0.024, b)]:
        for h in (0.265, 1.035):
            p.block("strap", IRON, x, y, h, h + 0.061, 0.024, 0.049)
        p.block("cap", OAK, x, y, 1.244, 1.306, 0.011, 0.172)
    p.block("latch", OAK, -1.96, -1.454, 0.795, 0.885, -0.038, 0.033)
    lean(p, -4.143, 0.395, 1.19, 0.449, 3.066)
    for x in (-3.504, -0.33):
        p.block("arm", OAK, x - 0.036, x + 0.036, 1.802, 1.861, -0.253, 0.034, end=True)
        bar(m, [x, -0.214, 1.831], [x, -0.214, 1.964], 0.017, IRON)


def lock(p, x, h):
    if p.lod == 2:
        return
    p.mesh.part = "Lock"
    p.block("bolt", IRON, x - 0.237, x + 0.201, h, h + 0.049, -0.043, 0.009)
    for u in (x - 0.163, x + 0.073):
        p.block("hasp", IRON, u - 0.031, u + 0.031, h - 0.052, h + 0.091, -0.064, 0.132)
    ring(p, "loop", x, h - 0.045, 0.047, 0.014, -0.106, 0.054, IRON, 12)
    p.block("lock", IRON, x - 0.067, x + 0.067, h - 0.156, h - 0.054, -0.128, -0.044, bevel=0.008)
    p.block("keyhole", BOARD, x - 0.009, x + 0.009, h - 0.128, h - 0.087, -0.134, -0.126)


FENCE_START, FENCE_END = -4.06, 4.07


def wicket(m, s):
    # Фактический разрыв ограды в плане стоит под углом к задней стене.
    a, b = np.array(s["wicket"])
    length = np.linalg.norm(b - a)
    p = Plane(m, "garden", [*a, 0], np.r_[(b - a) / length, 0])
    m.part = "Wicket"
    for u in (-0.059, length + 0.059):
        p.block("post", OAK, u - 0.059, u + 0.059, -0.278, 1.693, -0.064, 0.062, grain=(0, 1))
    for u, v in ((FENCE_START, -0.117), (length + 0.117, length + FENCE_END)):
        for h in (0.254, 1.082):
            p.block("fence", OAK, u, v, h, h + 0.104, -0.041, 0.051)
        for c in (u + 0.069, (u + v) / 2, v - 0.069):
            p.block("anchor", OAK, c - 0.061, c + 0.061, -0.27, 1.497, 0.041, 0.163, grain=(0, 1))
        for t in np.linspace(u + 0.056, v - 0.056, 29):
            p.block(
                "pale",
                BOARD,
                t - 0.052,
                t + 0.052,
                -0.123,
                1.423 + 0.06 * np.cos(t * 14),
                -0.064,
                -0.037,
                grain=(0, 1),
            )
    for j in range(6):
        p.block(
            "plank",
            BOARD,
            length * j / 6 + 0.006,
            length * (j + 1) / 6 - 0.006,
            0.064,
            1.38 + 0.112 * np.sin((j + 0.5) * np.pi / 6),
            -0.018,
            0.033,
            grain=(0, 1),
        )
    for h in (0.228, 1.168):
        p.block("bar", OAK, 0, length, h, h + 0.109, 0.031, 0.103)
        p.block("hinge", IRON, -0.089, 0.413, h, h + 0.045, -0.045, -0.016)
    p.solid(
        "brace",
        OAK,
        Polygon([(0, 0.337), (0.14, 0.337), (length, 1.168), (length - 0.14, 1.168)]),
        0.031,
        0.109,
        grain=(length - 0.14, 0.831),
    )
    p.block("catch", OAK, length - 0.238, length + 0.081, 0.938, 1.023, -0.067, -0.014)


def tier(p, r, peak, foot, lo, hi, poles, openings, sill, head):
    """Трапеция между затяжками, обрезанная по уклону крыши."""
    skin = Polygon([(-r, foot), (r, foot), (0, peak)]).intersection(box(-r, lo, r, hi))
    f = Frame(wall(p), skin)
    f.beam("plate_sole", -r, r, lo, lo + 0.18)
    bottom = lo + 0.18
    top = hi
    if hi < peak:
        top = hi - 0.164
        f.beam("plate_top", -r, r, top, hi)
    for i, x in enumerate(poles):
        f.beam("post_" + str(i), x - 0.09, x + 0.09, bottom, top, True)
        peg(p, x, bottom + 0.085)
    for i, (l, h) in enumerate(zip(poles, poles[1:])):
        a, b = l + 0.09, h - 0.09
        if i in openings:
            f.beam("rail_sill" + str(i), a, b, sill - 0.135, sill)
            f.beam("rail_head" + str(i), a, b, head, head + 0.135)
            f.beam("light" + str(i), a, b, sill, head, mat=None)
            window(p, "loft" + str(i), a, b, sill, head, None, 1 if b - a < 0.73 else 2, True)
        elif b - a > 0.42:
            limit = min(top, peak - (peak - foot) * min(abs(a), abs(b)) / r - 0.158)
            braces(f, str(i), a, b, bottom, limit, 1 if l < 0 else -1)
    f.close()


def stone(m, s):
    bath = s["asset"] == "Steam"
    r, d, peak = s["width"] / 2, s["depth"], s["peak"]
    p = Plane(m, "front")
    q = Plane(m, "rear", (0, d, 0), -X)
    m.part = "Ground"
    left = (
        [(-4.19, -3.51, 1.43, 2.13, "vent")]
        if bath
        else [(-4.65, -3.65, 0.83, 2.21, "pane"), (-3.49, -2.46, 0.83, 2.21, "pane")]
    )
    right = (
        [
            (-0.683, 0.08, 1.483, 2.154, "vent"),
            (1.37, 2.08, 1.483, 2.154, "vent"),
            (2.604, 3.836, 0.068, 2.089, "fold"),
        ]
        if bath
        else [(2.25, 3.32, 0.83, 2.21, "pane"), (3.48, 4.55, 0.83, 2.21, "pane")]
    )
    if bath:
        threshold(p, s)
        yard_wall(p, -r, s["entry"][0] - 0.132, left)
        yard_wall(p, s["entry"][1] + 0.132, r, right)
    else:
        dressed_front(p, s, r, (left, right))
    # На косых углах две стены прежде заходили одна в другую на всю
    # толщину. Внутренние рёбра выпускали тычки наружу после kanten.
    corner = 0 if bath else 0.354
    yard_wall(q, -r + corner, r - corner, [(-2.01, -1.23, 1.19, 2.16, "pane"), (0.57, 1.36, 1.26, 2.16, "pane")])
    if not bath:
        for x in (-r, r - corner):
            q.block("quoin", "Limestone", x, x + corner, -1.56, 2.89, 0, corner)
    sides = []
    for sign in (-1, 1):
        v = Plane(m, "side" + str(sign), (sign * r, d / 2, 0), sign * Y)
        sides.append(v)
        yard_wall(
            v,
            -d / 2 + corner,
            d / 2 - corner,
            [(x, x + 0.61, 1.57, 2.21, "vent") for x in np.arange(-d / 2 + 1.63, d / 2 - 0.93, 3.36)],
        )
    if bath:
        # Замыкаем подполье под моечной. Снизу открытая коробка
        # показывала небо в нижнем углу боковых масок.
        p.block("floor", STONE, -r, r, -0.318, -0.255, 0, d)
        m.part = "Loft"
        poles = [-3.32, -1.926, -0.801, 0.34, 1.476, 3.19]
        for plane in (p, q):
            plane.block("beam", OAK, -r, r, 2.89, 3.32, -0.008, 0.185)
            for x in poles:
                plane.block("end", OAK, x - 0.09, x + 0.09, 3.1, 3.32, -0.065, 0, end=True)
            tier(plane, r, peak, 3.32, 3.32, 6.141, poles, {1, 2} if plane == p else {3}, 4.31, 5.236)
            tier(plane, r, peak, 3.32, 6.141, peak, [-1.32, -0.401, 0.401, 1.32], {1}, 6.62, 7.357)
        for side in sides:
            side.block("beam", OAK, -d / 2, d / 2, 2.89, 3.32, -0.019, 0.203)
        m.part = "Roof"
        cover(m, r, d, 3.32, peak, 0, eaves_mm=(280, 280), front_cut=0)
        flue(m, s["flue"][:2], s["flue"][2] - 0.132, style="open")
        if m.lod != 2:
            bath_goods(p, s, sides[1])
        return poles, 1
    return mansion(m, s, p, q, r, d, peak)


def bath_goods(p, s, side):
    m = p.mesh
    m.part = "Well"
    x, y, z = s["well"]
    turned(
        m,
        x,
        y,
        [(0.657, -0.24), (0.657, 0.66), (0.704, 0.66), (0.704, 0.789), (0.496, 0.789), (0.496, -1.2)],
        STONE,
        24,
    )
    for u in (-0.738, 0.738):
        p.block(
            "fork", OAK, x + u - 0.056, x + u + 0.056, -0.127, 2.265, y - 0.065, y + 0.065, grain=(0, 1)
        )
    bar(m, [x - 0.973, y, 2.105], [x + 0.97, y, 2.105], 0.088, OAK, 12)
    bar(m, [x + 0.93, y, 2.105], [x + 0.93, y, 1.809], 0.034, OAK, 8)
    bar(m, [x + 0.93, y, 1.809], [x + 1.148, y, 1.809], 0.036, OAK, 8)
    for i in range(-4, 5):
        bar(m, [x + i * 0.023 - 0.011, y, 2.105], [x + i * 0.023 + 0.011, y, 2.105], 0.101, BOARD, 12)
    bar(m, [x, y - 0.087, 2.105], [x, y - 0.087, -0.193], 0.012, BOARD, 8)
    m.part = "Drain"
    # Наружная щека лотка и выпуск в цоколе на оси подземного канала.
    reach = s["drain"][-1][0] - s["width"] / 2
    t = s["drain"][-1][1] - s["depth"] / 2
    for u in (t - 0.218, t + 0.14):
        side.block("lip", STONE, u, u + 0.078, -0.209, 0.208, -reach, 0.01)
    side.block("bed", STONE, t - 0.14, t + 0.14, -0.27, 0.064, -reach, 0.012)
    side.block("dark", BOARD, t - 0.14, t + 0.14, 0.059, 0.257, -0.018, 0.006, tone=0.54)
    side.block("cap", STONE, t - 0.251, t + 0.251, 0.257, 0.363, -0.111, 0.012)
    for u in np.linspace(t - 0.1, t + 0.1, 4):
        side.block("bars", IRON, u - 0.008, u + 0.008, 0.06, 0.261, -0.044, -0.017)
    m.part = "Hook"
    p.block("hook", IRON, -1.979, -1.921, 2.872, 2.925, -0.244, 0.031)
    bar(m, [-1.95, -0.2, 2.88], [-1.95, -0.2, 2.826], 0.016, IRON)


def build(out, s):
    key = s["asset"]
    np.save(out / (key + ".npy"), s["corners"])
    shapes = [(s["corners"], -1.56, 3.32 if key == "Steam" else 5.55)]
    if key == "Receiver":
        a, b = np.array(s["wicket"])
        t = (b - a) / np.linalg.norm(b - a)
        n = t[::-1] * [-0.095, 0.095]
        u, v = a + t * FENCE_START, b + t * FENCE_END
        shapes.append(([u - n, v - n, v + n, u + n], -0.24, 1.446))
    if key == "Escort":
        for u in (-3.943, 0.195):
            shapes.append(
                (
                    [(u - 0.078, -0.983), (u + 0.078, -0.983), (u + 0.078, -0.827), (u - 0.078, -0.827)],
                    -0.26,
                    2.647,
                )
            )
    np.save(out / (key + ".col.npy"), volumes(shapes))
    for lod in range(3):
        m = Craft(lod, "house_" + key)
        m.web_uv = []
        m.broad = m.clean_cut = True
        m.omit_hidden = lod == 1
        m.tile_firing = s["tile_firing"]
        m.joinery = s["joinery"]
        poles, i = (stone if key in ("Steam", "Suetzel") else timber)(m, s)
        m.rain = [(u, 4.34, 0.72, 0.098) for u in poles[i : i + 2]]
        fit(m, s)
        if key == "Receiver" and lod != 2:
            wicket(m, s)
        m.save(out / f"{key}{lod}.npz", m.weather)
    passport(out, s, poles, i)


def dressed_front(p, s, r, pairs):
    """Тёсаные откосы до задней грани стены. Перевязка уходит в простенки."""
    a, b = s["entry"]
    cut = "Limestone"
    door(p, a, b, 2.124, step=s["step"], shoulder=0.335)
    if p.lod == 2:
        for x, y in ((-r, a), (b, r)):
            p.block("pier", STONE, x, y, -1.56, 2.89, 0, 0.354)
        p.block("head", STONE, a, b, 2.124, 2.89, 0, 0.354)
        return
    # Непрерывная опора под двумя дубовыми косяками на уровне порога.
    for x in (a - 0.132, b):
        p.block("shoe", cut, x, x + 0.132, -0.21, 0.156, -0.155, 0.354)
        p.block("post", OAK, x, x + 0.132, 0.156, 2.124, 0, 0.354, grain=(0, 1))
        peg(p, x + 0.066, 1.966)
    p.block("head", OAK, a - 0.132, b + 0.132, 2.124, 2.32, -0.012, 0.354)
    for x, y in ((a - 0.335, a - 0.132), (b + 0.132, b + 0.335)):
        p.block("foot", cut, x, y, -0.21, 0.342, -0.155, 0.354)
        p.block("capital", cut, x, y, 2.139, 2.32, -0.134, 0.354)
    p.block("lintel", cut, a - 0.335, b + 0.335, 2.32, 2.513, -0.102, 0.354)
    p.block("drip", cut, a - 0.421, b + 0.421, 2.513, 2.58, -0.164, 0.354)
    p.block("header", STONE, a - 0.421, b + 0.421, 2.58, 2.89, 0, 0.354)
    p.block("foundation", STONE, a - 0.335, b + 0.335, -1.56, -0.21, 0, 0.354)

    def course(edge, sign, width, lo, hi, depth, mark):
        x = edge + sign * width
        p.block(mark, cut, *sorted((edge, x)), lo, hi, depth, 0.354)
        return x

    for side, pair in zip((-1, 1), pairs):
        outer = pair[0][0] if side < 0 else pair[1][1]
        inner = pair[1][1] if side < 0 else pair[0][0]
        portal = (a if side < 0 else b) + side * 0.132
        for l, h, lo, hi, _ in pair:
            window(p, "casement", l, h, lo, hi, None, 2, True)
        u, v = sorted((outer, inner))
        p.block("bed", STONE, u, v, -1.56, 0.693, 0, 0.354)
        p.block("sill", cut, u, v, 0.693, 0.83, -0.114, 0.354)
        p.block("mullion", cut, pair[0][1], pair[1][0], 0.83, 2.21, -0.038, 0.354)
        p.block("lintel", cut, u, v, 2.21, 2.417, -0.078, 0.354)
        p.block("wall", STONE, u, v, 2.417, 2.89, 0, 0.354)

        # Одно ребро от постели до перемычки. За торцом каждого
        # короткого камня остаётся место под длинный камень следующего ряда.
        rows = [0.83, 1.097, 1.393, 1.654, 1.94, 2.21]
        joints = [0.342, 0.649, 0.951, 1.26, 1.532, 1.852, 2.139]
        if p.lod:
            rows = [rows[0], rows[-1]]
            joints = [joints[0], joints[-1]]
        limits = sorted({-1.56, 0.693, 2.417, 2.513, 2.58, 2.89, *rows, *joints})
        jamb = []
        for i, (lo, hi) in enumerate(zip(joints, joints[1:])):
            jamb.append(course(portal, side, 0.303 if i % 2 else 0.203, lo, hi, -0.092 - 0.005 * (i % 2), f"post{i}"))
        casings = []
        for i, (lo, hi) in enumerate(zip(rows, rows[1:])):
            width = 0.226 if i % 2 else 0.148
            depth = -0.066 - 0.005 * (i % 2)
            casings.append((course(inner, -side, width, lo, hi, depth, f"inner{i}"),
                            course(outer, side, width, lo, hi, depth, f"outer{i}")))
        for i, (lo, hi) in enumerate(zip(limits, limits[1:])):
            k = np.searchsorted(joints, lo, side="right") - 1
            j = np.searchsorted(rows, lo, side="right") - 1
            x = jamb[k] if 0 <= k < len(jamb) else portal + side * (0.289 if lo >= 2.513 else 0.203)
            near, far = casings[j] if 0 <= j < len(casings) else (inner, outer)
            p.block(f"bay{i}", STONE, *sorted((x, near)), lo, hi, 0, 0.354)
            p.block(f"end{i}", STONE, *sorted((far, side * r)), lo, hi, 0, 0.354)


def mansion(m, s, p, q, r, d, peak):
    m.part = "Rings"
    if m.lod != 2:
        for x in (-1.682, 1.432):
            p.block("anchor", IRON, x - 0.052, x + 0.052, 1.247, 1.419, -0.097, 0.13)
            ring(p, "eye", x, 1.341, 0.056, 0.015, -0.143, 0.053, IRON, 8 if m.lod else 13)
            ring(p, "tether", x, 1.208, 0.133, 0.018, -0.17, 0.039, IRON, 12 if m.lod else 21)
    m.part = "Storey"
    jet = s["jetty"]
    upper = Plane(m, "front", (0, -jet, 0))
    poles = [
        -r + 0.09,
        *[x - r for x in (0.535, 1.896, 3.3, 4.675, 6.075, 7.475, 8.875, 10.3, 11.685)],
        r - 0.09,
    ]
    storey(upper, r, poles, {i: None for i in range(1, 9)}, None, True)
    p.block("deck", OAK, -r, r, 2.89, 2.913, -jet, 0.354)
    for sign in (-1, 1):
        radius = (d + jet) / 2
        v = Plane(m, "flank" + str(sign), (sign * r, (d - jet) / 2, 0), sign * Y)
        storey(
            v,
            radius,
            np.linspace(-radius + 0.09, radius - 0.09, 15),
            {3: None, 8: None, 9: None},
            None,
            False,
        )
    storey(q, r, np.linspace(-r + 0.09, r - 0.09, 10), {2: None, 6: None}, None, False)
    m.part = "Roof"
    tier(q, r, peak, 6.1, 6.1, 9, [-4.3, -3, -1.69, -0.47, 0.47, 1.69, 3, 4.3], {3}, 7.19, 8.17)
    tier(q, r, peak, 6.1, 9, 11.7, [-2.8, -1.467, -0.447, 0.447, 1.467, 2.8], {2}, 10.13, 11.03)
    tier(q, r, peak, 6.1, 11.7, peak, [-1.18, 0, 1.18], set(), 12.77, 13.4)
    # От каждого ряда балочных торцов поднимается свой короткий ярус.
    layers = [
        (
            6.1,
            9,
            [-4.37, -3.45, -2.45, -1.45, -0.76, 0.244, 0.946, 1.946, 2.946, 4.16],
            {1, 2, 4, 6, 7},
            7.18,
            8.468,
        ),
        (9, 11.7, [-2.65, -1.65, -0.65, 0.35, 1.35, 2.407], {1, 2, 3}, 10.1, 11),
        (11.7, peak, [-1.177, -0.78, -0.056, 0.668, 1.083], {1, 2}, 12.793, 13.43),
    ]
    for lo, hi, axes, lights, sill, head in layers:
        jet += 0.138
        plane = Plane(m, "tier" + str(lo), (0, -jet, 0))
        tier(plane, r, peak, 6.1, lo, hi, axes, lights, sill, head)
        width = r * (peak - lo) / (peak - 6.1)
        plane.block("sole", OAK, -width, width, lo - 0.079, lo, -0.006, 0.41)
        if m.lod != 2:
            for x in axes:
                plane.block("end", OAK, x - 0.082, x + 0.082, lo - 0.17, lo, -0.063, 0.17, end=True)
    cover(m, r, d, 6.10, peak, jet, eaves_mm=(189, 189), front_cut=0)
    return poles, 2


if __name__ == "__main__":
    out, city = map(Path, sys.argv[1:3])
    for key in sys.argv[3:]:
        build(out, survey(out, city, key))
