"""Двор возчиков и пекарня. Оси Blender в метрах от середины уличной грани."""

import json
from pathlib import Path
import sys
import numpy as np

from workshops import Craft, fit, mapped, source, entrance, roads, LANE_ROADS, HERE
from section import Plane, Frame, X, Y, OAK, STONE, TILE, BOARD, IRON, box, Polygon, wall, door, window, peg
from frame_finish import storey, braces, gable
from house import cover
from hafner import flue
from yardwork import sloping_roof

LOTS = {"Wagoner": "house_173_-2128", "Bakehouse": "house_-336_-1514"}


def stage_road(out, city, card):
    for row, path in zip(
        json.loads((HERE.parent / "strassen" / LANE_ROADS[card] / "city.json").read_text())
        if card in LANE_ROADS
        else [],
        roads(out.parent, card),
        strict=True,
    ):
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            path.symlink_to((city / (row["id"] + ".glb")).resolve(strict=True))


def site(key, lot, out, city, off):
    book, base, surface = source()
    b = book[lot]
    s = {
        k: b[k]
        for k in (
            "id",
            "plot",
            "years",
            "seed",
            "trade",
            "means",
            "roof",
            "base",
            "frame_type",
            "floors",
            "form",
            "street_card",
            "front",
            "door",
            "drive",
        )
    }
    pts = np.array(b["outline"], float)
    org = pts[:2].mean(0)
    x = pts[1] - pts[0]
    x /= np.linalg.norm(x)
    axes = np.column_stack((x, [x[1], -x[0]]))
    if (pts[2] - org) @ axes[:, 1] < 0:
        axes *= -1
        pts = pts[[1, 0, 3, 2]]
    corners = (pts - org) @ axes
    assert base.lookup(pts.mean(0)) == "SM_" + b["label"]
    card = s["street_card"]
    stage_road(out, city, card)
    r, depth = corners[1, 0], corners[2:, 1].mean()
    s.update(
        asset=key,
        scene=key,
        source=f"art/buergerhaeuser/relief/{key}.blend",
        kind="special",
        status="trial",
        freeze=True,
        previous=b["label"],
        new_plot=True,
        anchors=["ANCHOR_place__" + b["trade"]],
        lane=True,
        lane_road=card,
        replaces=[pts.mean(0).tolist()],
        origin=[*org, float(surface.height(org))],
        street=(org - axes[:, 1] * 1.6).tolist(),
        corners=corners.tolist(),
        width=2 * r,
        depth=depth,
        datum=3.21,
        eave=6.10,
        offset=off,
        door_fraction=off / (2 * r),
        entry=[off - 0.47, off + 0.47],
        oak_finish="natural",
    )
    entrance(s, axes, out.parent, surface)
    return s, axes


def survey(key, out, city):
    wagon = key == "Wagoner"
    s, axes = site(key, LOTS[key], out, city, -1.04 if wagon else -1.813)
    peak = 6.10 + s["width"] / 2 * (1.245 if wagon else 1.435)
    s.update(
        layout="hader",
        jetty=0 if wagon else 0.173,
        height=peak + 0.37,
        peak=peak,
        house_tone=0.34 if wagon else 0.30,
    )
    if wagon:
        assert s["drive"]["type"] == "side" and s["drive"]["width"] == 2.8
        s["axes"] = ((np.array(s["drive"]["path"]) - s["origin"][:2]) @ axes).tolist()
    else:
        s["anchors"].append("ANCHOR_smoke__hearth")
        s["flue"] = mapped(s, [0.005, 0.824, peak + 1.132]).tolist()
    return s


def loft(p, r, peak):
    """Два ряда клетей под вальмой, посередине парный сенник."""
    cap = peak - 1.48 * (peak - 6.1) / r
    f = Frame(wall(p), Polygon([(-r, 6.1), (r, 6.1), (1.48, cap), (-1.48, cap)]))
    f.beam("plate_b", -r, r, 6.1, 6.285)
    f.beam("plate_t", -r, r, cap - 0.165, cap)
    axes = [-2.87, -1.89, -0.93, 0, 0.93, 1.89, 2.87]
    for i, x in enumerate(axes):
        f.beam(f"post_{i}", x - 0.075, x + 0.075, 6.285, cap - 0.165, True)
    for i, (l, h) in enumerate(zip(axes, axes[1:])):
        a, b = l + 0.075, h - 0.075
        f.beam(f"rail_{i}", a, b, 7.708, 7.854)
        if i in (2, 3):
            f.beam(f"light{i}", a, b, 6.285, 7.708, mat=None)
            window(p, "loft" + str(i), a, b, 6.285, 7.708, None, 1, False)
            if not p.lod:
                for z in (6.56, 7.46):
                    p.block("strap", IRON, a + 0.069, b - 0.069, z, z + 0.044, -0.026, 0.018)
        elif i in (1, 4):
            braces(f, str(i), a, b, 6.285, 7.708, 1 if i == 1 else -1)
    f.close()


def framed_bottom(p, axes, entry=None, light=None, corner=0):
    """Нижние стойки возчика. У порога обвязка прерывается."""
    r = axes[-1] + 0.09
    f = Frame(wall(p), box(-r, 0.344, r, 2.89))
    for j, x in enumerate(axes):
        f.beam(
            "post_" + str(j),
            x - 0.09 - corner * (j == len(axes) - 1),
            x + 0.09 + corner * (j == 0),
            0.344,
            2.89,
            True,
        )
        peg(p, x, 0.538)
    for i, (l, h) in enumerate(zip(axes, axes[1:])):
        a, b = l + 0.09 + corner * (i == 0), h - 0.09 - corner * (i == len(axes) - 2)
        if entry and abs(a - entry[0]) < 0.001:
            f.beam("opening", a, b, 0.344, 2.124, mat=None)
            f.beam("rail_head", a, b, 2.124, 2.305)
            continue
        f.beam(f"plate_{i}", a, b, 0.344, 0.50)
        if i == light:
            f.beam("rail_sill", a, b, 1.225, 1.36)
            f.beam("rail_high", a, b, 2.181, 2.315)
            f.beam("opening_light", a, b, 1.36, 2.181, mat=None)
            window(p, "lower", a, b, 1.36, 2.181, None, 2, False)
        elif i in (0, len(axes) - 2):
            braces(f, str(i), a, b, 0.5, 2.89, 1 if i == 0 else -1)
        else:
            f.beam(f"rail_{i}", a, b, 1.21, 1.35)
    f.close()
    for a, b in [(-r, entry[0]), (entry[1], r)] if entry else [(-r, r)]:
        p.block("foot", STONE, a, b, -1.56, 0.344, -0.039, 0.245)


def attic(p, r, peak):
    g = Frame(wall(p), Polygon([(-r, 6.1), (r, 6.1), (0, peak)]))
    g.beam("post_mid", -0.08, 0.08, 6.10, peak, True)
    level = 7.684
    for sign in (-1, 1):
        a, b = sorted((sign * 0.08, sign * r))
        post = sign * 1.017
        g.beam(f"post_{sign}", post - 0.077, post + 0.077, 6.1, peak, True)
        l, h = sorted((sign * 0.08, sign * 0.94))
        g.beam(f"rail_{sign}", l, h, level, level + 0.141)
        braces(g, str(sign), l, h, 6.1, level, -sign)
        g.brace(
            "tenon" + str(sign),
            box(l, level + 0.141, h, peak),
            (0.94 * sign, level + 0.343),
            (sign * 0.08, peak - 0.60),
            0.126,
        )
    g.close()


def top(m, s):
    wagon = s["asset"] == "Wagoner"
    w, d, jet, peak = s["width"] / 2, s["depth"], s["jetty"], s["peak"]
    # У Potash скат уже доходит до границы участка. Фахверк с обеих
    # сторон садится на каменную полку, кромка остаётся под свесом.
    if not wagon:
        w -= 0.14
        peak = 6.1 + 1.435 * w
    front = Plane(m, "front", (0, -jet, 0))
    back = Plane(m, "rear", (0, d, 0), -X)
    m.part = "Storey"
    poles = np.linspace(-w + 0.09, w - 0.09, 9 if wagon else 6)
    i = 2 if wagon else 1
    storey(
        front,
        w,
        poles,
        {i: (166, 154), i + 1: (155, 168)} if wagon else {1: (142, 162), 3: None},
        None,
        True,
    )
    storey(back, w, poles, {4: None} if wagon else {2: None}, None, False)
    for sign in (-1, 1):
        p = Plane(m, "side" + str(sign), (sign * w, (d - jet) / 2, 0), sign * Y)
        half = (d + jet) / 2
        n = 10 if wagon else 11
        axes = np.linspace(-half + 0.09, half - 0.09, n)
        lights = (
            {1: (152, 131), 3: None, 7: None} if wagon and sign > 0 else {n - 3: None} if sign < 0 else {}
        )
        storey(p, half, axes, lights, None, False)
        low = Plane(m, "ground" + str(sign), (sign * s["width"] * 0.5, d / 2, 0), sign * Y)
        if wagon:
            framed_bottom(low, np.linspace(-d / 2 + 0.09, d / 2 - 0.09, 8), light=2 if sign > 0 else None)
        else:
            low.block("wall", STONE, -d / 2 + 0.355, d / 2 - 0.355, -1.56, 2.89, 0, 0.354)
    if wagon:
        framed_bottom(back, np.linspace(-w + 0.09, w - 0.09, 6), light=3)
    else:
        back.block("wall", STONE, -w - 0.14, w + 0.14, -1.56, 2.89, 0, 0.355)
    if not wagon:
        # Плахи под выступом ложатся на каменный низ. Углы закрыты
        # также изнутри, когда у дальних стоек остаётся только лицо.
        floor = Plane(m, "floor")
        floor.block("deck", OAK, -w - 0.14, w + 0.14, 2.882, 2.913, -jet + 0.012, d)
        if m.lod != 2:
            for j, u in enumerate(poles):
                bracket = Plane(m, f"corbel{j}", (u, 0, 0), Y)
                bracket.solid(
                    "oak",
                    OAK,
                    Polygon(
                        [
                            (-0.202, 2.889),
                            (-0.202, 2.813),
                            (-0.144, 2.795),
                            (-0.118, 2.709),
                            (-0.061, 2.676),
                            (-0.047, 2.600),
                            (0.075, 2.60),
                            (0.075, 2.889),
                        ]
                    ),
                    -0.071,
                    0.071,
                    grain=(0.4, -1),
                )
                if not m.lod:
                    floor.block("iron", IRON, u - 0.033, u + 0.033, 2.831, 2.862, -0.219, -0.19)
    m.part = "Roof"
    if wagon:
        loft(front, w, peak)
        gable(back, w, peak, 0)
    else:
        attic(Plane(m, "loft"), w, peak)
        front.block("ledge", OAK, -w, w, 6.085, 6.117, 0.003, jet + 0.032)
        attic(back, w, peak)
    start = len(m.faces)
    if wagon:
        cover(m, w, d, 6.10, peak, 0, hip=1.48 * (peak - 6.1) / (w * 1.53), eaves_mm=(166, 172))
        rot = np.diag([-1, -1, 1])
        for j in range(start, len(m.faces)):
            part, mat, v, g, *t = m.faces[j]
            t[-1] = t[-1] @ rot + [0, d, 0]
            m.faces[j] = (part, mat, v @ rot + [0, d, 0], g @ rot, *t)
    else:
        cover(m, w, d, 6.10, peak, jet, eaves_mm=(265, 76))
        for f in m.faces[start:]:
            points = f[2]
            # Пятки укорачиваются по двору, ветровая доска сохраняет
            # полное сечение впереди крайней стойки.
            if points[:, 1].min() > d + 0.071:
                points[:, 1] -= 0.128
            else:
                points[:, 1] -= 0.128 * (points[:, 1] > d + 0.21)
    return poles, i


def awning(p, left, right, reach, drop, height):
    """Обрешётка лежит на крайних и промежуточных стропилах."""
    length = np.hypot(reach, drop)
    sloping_roof(p, left, right, height, reach, drop, True, rafters=False)
    if p.lod == 2:
        return
    q = Plane(p.mesh, "shelter", p.point(0, height, 0.045), p.u, (-reach * p.depth - drop * p.v) / length)
    for x in np.linspace(left + 0.132, right - 0.132, 1 + int(np.ceil((right - left) / 0.73))):
        q.block("rafter", OAK, x - 0.056, x + 0.056, 0, length - 0.059, -0.184, -0.071, grain=(0, 1))
    for a in np.linspace(0.07, length - 0.111, 9):
        q.block("lat", OAK, left + 0.042, right - 0.042, a, a + 0.061, -0.078, -0.021)
    if p.lod:
        return
    # Вразбежку, с полукруглым низом и без прямого светлого ребра.
    for j in range(9):
        edges = np.linspace(left, right, round((right - left) / 0.173) + 1)
        if j % 2:
            edges = np.r_[left, 0.5 * (edges[1:] + edges[:-1]), right]
        for i, (a, b) in enumerate(zip(edges, edges[1:])):
            u = (j + 1) * length / 9
            q.solid(
                f"scale_{j}_{i}",
                TILE,
                Polygon(
                    [
                        (a + 0.002, u - length / 9),
                        (b - 0.002, u - length / 9),
                        (b - 0.002, u),
                        (b - 0.033, u + 0.025),
                        (a + 0.032, u + 0.025),
                        (a + 0.002, u),
                    ]
                ),
                0.065,
                0.082 + 0.003 * ((i + 3 * j) % 4),
                (0, 1),
            )


def lean(p, a, b, reach, drop, height):
    d = reach - 0.285
    seat = height - (d + 0.045) * drop / reach - 0.184 * np.hypot(1, drop / reach)
    for x, sign in ((a + 0.20, 1), (b - 0.20, -1)):
        p.block(
            "support", OAK, x - 0.078, x + 0.078, -0.26, seat - 0.148, -d - 0.078, -d + 0.078, grain=(0, 1)
        )
        if p.lod != 2:
            p.solid(
                "knee",
                OAK,
                Polygon(
                    [
                        (x, seat - 0.873),
                        (x + 0.65 * sign, seat - 0.158),
                        (x + 0.405 * sign, seat - 0.158),
                        (x, seat - 0.648),
                    ]
                ),
                -d - 0.057,
                -d + 0.057,
                (sign, 0.96),
            )
            p.block("shoe", STONE, x - 0.11, x + 0.11, -0.28, 0.19, -d - 0.11, -d + 0.11)
    p.block("tie", OAK, a + 0.069, b - 0.069, seat - 0.167, seat, -d - 0.086, -d + 0.086)
    p.block("sleeper", OAK, a + 0.084, b - 0.084, height - 0.444, height - 0.227, -0.146, 0.053)
    awning(p, a, b, reach, drop, height)


def stable(m, s):
    p = Plane(m, "front")
    w = s["width"] / 2
    m.part = "Stable"
    lo, hi = s["entry"]
    axes = [-w + 0.09, -2.62, lo - 0.09, hi + 0.09, 0.604, 1.651, 2.73, w - 0.09]
    framed_bottom(p, axes, (lo, hi), 1)
    door(p, lo, hi, 2.124, step=s["step"])
    m.part = "Shelter"
    lean(p, 0.012, w + 0.076, 1.734, 0.612, 3.027)
    if not m.lod:
        # Сборочные клинья и головки нагелей на опорах навеса.
        for x in (0.212, w - 0.124):
            for z in (0.308, 1.467, 2.071):
                p.block("pin", OAK, x - 0.026, x + 0.026, z, z + 0.034, -1.558, -1.51, end=True)
        for x in (-2.62, -1.60, -0.48):
            p.block("brace", IRON, x - 0.039, x + 0.039, 0.248, 0.635, -0.056, -0.009)
    if m.lod != 2:
        p.block("harness", OAK, 0.30, w - 0.15, 1.828, 1.975, -0.123, 0.013)
        for x in (0.805, 1.541, 2.28, 3.009):
            p.block("hook", IRON, x - 0.018, x + 0.018, 1.871, 1.919, -0.243, -0.07)
            p.block("lip", IRON, x - 0.019, x + 0.019, 1.916, 1.972, -0.243, -0.21)


def oven(m, s):
    p = Plane(m, "front")
    w = s["width"] / 2
    lo, hi = s["entry"]
    m.part = "Bakery"
    # Простенок до угла уже длины тычка. Тёсаный камень заканчивается у косяка.
    p.block("corner", "Limestone", -w, lo - 0.113, -1.56, 2.89, 0, 0.355)
    for a, b in ((hi + 0.113, -0.642), (0.652, 0.70), (2.444, w)):
        p.block("pier", STONE, a, b, -1.56, 2.89, 0, 0.355)
    p.block("lintel", STONE, lo - 0.113, hi + 0.113, 2.075, 2.89, 0, 0.355)
    door(p, lo, hi, 2.075, step=s["step"], shoulder=0.113)
    for a in (lo - 0.113, hi):
        p.block("foot", "Limestone", a, a + 0.113, -1.56, 0.108, -0.155, 0.355)
        p.block("case", OAK, a, a + 0.113, 0.108, 2.075, 0, 0.355, grain=(0, 1))
    p.block("timber", OAK, lo - 0.13, hi + 0.13, 2.075, 2.248, -0.045, 0.079)
    if not m.lod:
        for x in (lo - 0.06, hi + 0.06):
            p.block("stud", IRON, x - 0.024, x + 0.024, 2.139, 2.185, -0.064, -0.04)
    # Глухая ниша за откидным прилавком. Утварь подставляется из Geraete.
    p.block("shop", STONE, 0.70, 2.444, -1.56, 0.881, 0, 0.355)
    p.block("shop", STONE, 0.70, 2.444, 2.158, 2.89, 0, 0.355)
    p.block("back", BOARD, 0.70, 2.444, 0.881, 2.158, 0.587, 0.632, grain=(0, 1), tone=0.72)
    for x in (0.70, 2.325):
        p.block("jamb", OAK, x, x + 0.119, 0.881, 2.158, -0.03, 0.587, grain=(0, 1))
    for z in (0.881, 2.046):
        p.block("shelf", OAK, 0.70, 2.444, z, z + 0.112, -0.03, 0.587)
    if m.lod != 2:
        for i in range(10):
            x = 0.83 + i * 0.147
            p.block("slat" + str(i), BOARD, x, x + 0.144, 1, 2.034, 0.559, 0.591, grain=(0, 1), tone=0.73)
        p.block("shelf", BOARD, 0.80, 2.37, 1.438, 1.501, 0.183, 0.575)
    m.part = "Oven"
    center = 0.005
    p.block("bed", STONE, -0.642, 0.652, -1.56, 0.891, 0, 1.306)
    p.block("slab", "Limestone", -0.652, 0.668, 0.801, 0.891, -0.19, 0)
    # Под клинья в своде выбраны четверти. Глубина устья 1,24 м.
    rad = 0.477
    z = 0.891 + 0.295
    for a, b in ((-0.642, center - rad), (center + rad, 0.652)):
        p.block("cheek", STONE, a, b, 0.891, z, 0, 1.306)
    angles = np.linspace(0, np.pi, 6 if m.lod == 2 else 12)
    for i, (a, b) in enumerate(zip(angles, angles[1:])):

        def pt(v, r):
            return (center + np.cos(v) * r, z + np.sin(v) * r)

        u, v, w1, x = pt(a, rad), pt(b, rad), pt(b, 0.647), pt(a, 0.647)
        p.solid(
            "arch" + str(i),
            "Limestone",
            Polygon([u, x, w1, v]),
            -0.047 - (i % 3) * 0.012,
            0.335,
            tone=0.76 + 0.12 * ((i * 7) % 4),
        )
        if m.lod != 2:
            p.solid("vault" + str(i), STONE, Polygon([u, x, w1, v]), 0.335, 1.273, tone=0.71)
        p.solid("haunch" + str(i), STONE, Polygon([x, (x[0], 2.038), (w1[0], 2.038), w1]), 0, 0.354)
    p.block("back", STONE, -0.642, 0.652, 0.891, 1.98, 0.341 if m.lod == 2 else 1.241, 1.341, tone=0.72)
    # Под дымосборником камень у центра устья чернее. Разбивка на
    # мелкие участки даёт градиент без отдельной карты.
    for i, (l, h) in enumerate(zip([-0.642, -0.31, -0.02, 0.274], [-0.31, -0.02, 0.274, 0.652])):
        p.block(f"hood{i}", STONE, l, h, 2.038, 2.89, 0, 0.354)
    if not m.lod:
        for j in range(5):
            p.block(
                "course" + str(j),
                STONE,
                -0.445,
                0.455,
                0.898 + 0.122 * j,
                1.015 + 0.122 * j,
                1.18 + 0.006 * (j % 3),
                1.25,
                tone=0.72,
            )
        for i in range(10):
            # Мелкий уголь и зола у заднего борта.
            a = -0.331 + 0.068 * i
            p.block(
                "ember" + str(i),
                "Dark",
                a,
                a + 0.057,
                0.891,
                0.909 + 0.011 * (i % 3),
                0.82 + 0.045 * (i % 4),
                1.145,
            )
        for side in (-1, 1):
            x = 0.005 + 0.553 * side
            for i in range(2):
                p.block(
                    f"foot{side}{i}",
                    "Limestone",
                    x - 0.08,
                    x + 0.08,
                    0.893 + 0.148 * i,
                    1.036 + 0.148 * i,
                    -0.058 - 0.013 * i,
                    0.034,
                )
    # Кладка поднимается строго над сводом до венца.
    flue(m, [0.005, 0.824], s["peak"] + 1, style="open")
    p.block("channel", STONE, -0.237, 0.247, 1.832, s["peak"] - 1.28, 0.586, 1.062)
    m.part = "Woodstore"
    q = Plane(m, "wood", (-w, 1.68, 0), -Y)
    lean(q, -1.193, 1.193, 1.086, 0.416, 2.884)


class House(Craft):
    def weather(self, mat, p, wear):
        super().weather(mat, p, wear)
        if self.seed == "house_Bakehouse":
            x, y, z = p.transpose(2, 0, 1)
            oven = np.array([f[0] == "Oven" for f in self.faces])
            inside = oven[:, None] & (y > 0.09) & (z > 0.88) & (z < 2.04)
            # Дым цепляется за весь замок свода, выше сужается в струю.
            axis = 0.04 + 0.055 * np.sin(7 * z + 4 * x)
            width = np.interp(z, [0.8, 1.4, 1.72, 2.04, 2.89], [0.49, 0.69, 0.75, 0.59, 0.24])
            dark = np.clip((width - abs(x - axis)) / 0.29, 0, 1) * np.interp(
                z, [0.76, 0.91, 1.35, 1.67, 1.84, 2.04, 2.9], [0, 0.31, 0.52, 0.94, 0.88, 0.72, 0]
            )
            wear[oven, :, 1] = np.maximum(dark, inside * 0.94)[oven]


def volumes(shapes):
    result = []

    def volume(plan, low, high):
        a = np.column_stack([plan, np.full(4, low)])
        b = a.copy()
        b[:, 2] = high
        v = np.vstack([a, b])
        for i, j, k, l in (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ):
            result.extend(v[[[i, j, k], [k, l, i]]])

    for plan, lo, hi in shapes:
        volume(plan, lo, hi)
    return np.array(result)


def collision(s):
    shapes = [(s["corners"], -1.56, 5.75)]
    w = s["width"] / 2
    posts = (
        [(0.212, -1.449), (w - 0.124, -1.449)]
        if s["asset"] == "Wagoner"
        else [(-w - 0.801, 1.68 + t * 0.993) for t in (-1, 1)]
    )
    for x, y in posts:
        q = np.array(
            [[x - 0.09, y - 0.09], [x + 0.09, y - 0.09], [x + 0.09, y + 0.09], [x - 0.09, y + 0.09]]
        )
        shapes.append((mapped(s, q), -0.28, 2.10))
    return volumes(shapes)


def build(out, s):
    key = s["asset"]
    wagon = key == "Wagoner"
    np.save(out / (key + ".npy"), s["corners"])
    np.save(out / (key + ".col.npy"), collision(s))
    for lod in range(3):
        m = House(lod, "house_" + key)
        m.broad = True
        m.clean_cut = True
        m.omit_hidden = lod == 1
        m.tile_firing = 0.86 if wagon else 1.04
        m.joinery = 0.994 if wagon else 0.921
        m.rain = (
            [(u, 4.34, 0.66, 0.114) for u in (-1.6, -0.62)]
            if wagon
            else [(-0.96, 4.34, 0.61, 0.082), (0.96, 4.34, 0.61, 0.085)]
        )
        poles, i = top(m, s)
        (stable if wagon else oven)(m, s)
        fit(m, s)
        m.save(out / f"{key}{lod}.npz", m.weather)
    passport(out, s, poles, i)


def passport(out, s, poles, i):
    key = s["asset"]
    a, b = poles[i : i + 2]
    x = (a + b) / 2
    s["relief"] = {
        "post": [poles[0], 3.71],
        "upper": [poles[0], 5.49],
        "edge.upper": [a + 0.092, 4.063],
        "core.upper": [x, 4.063],
        "edge": [a + 0.092, 4.063],
        "core": [x, 4.063],
        "rail.upper": [x, 4.24],
        "plate.upper": [a, 3.421],
        "tip.upper": [a, 3.21],
        "frame.upper": [a + 0.123, 4.78, 0.039],
        "sill.upper": [x, 4.324],
        "door": [s["offset"] + 0.133, 1.31, 0.2],
    }
    if key in ("Bakehouse", "Brewer"):
        # У каменного этажа нет обмазки. Измеряем поле фронтона
        # на той же отвесной оси, что косяк нижней двери.
        s["relief"].update(
            post=[s["entry"][0] - 0.061, 1.415],
            upper=[a, 5.49, 0.18 if key == "Bakehouse" else s["jetty"] + 0.007],
            edge=[0.082, 6.542] if key == "Bakehouse" else [0.076, 6.391],
            core=[0.321, 6.542] if key == "Bakehouse" else [0.431, 6.391],
        )
        s["relief"]["frame.upper"][2] += s["jetty"]
    if key in ("Suetzel","Steam","Escort"):
        points=s["relief"]
        points["edge.upper"][0]=a+.098
        points["edge"][0]=a+.098
        points["upper"]=[a,5.49]
        if key in ("Suetzel","Steam"):
            points["post"]=[s["entry"][0]-.061,1.415]
            points["frame.upper"][2]+=s["jetty"]
        if key == "Suetzel":
            # Обмазка только на верхнем этаже, оба луча уже в edge.upper и core.upper.
            del points["edge"], points["core"]
    drop = 3.21 - s["datum"]
    if s["layout"] in ("homes","workshop") and drop:
        for role, point in s["relief"].items():
            if role!="door":
                point[1] -= drop
    rays = [
        "asset,alias,role,post_x,x,y,z_start,side",
        f"{key},{s['id']},door,{s['entry'][0] - 0.06},{s['offset'] + 0.133},1.31,.2,+Z",
        f"{key},{s['id']},window,{a},{x + 0.195},{4.813-drop},{s['jetty'] + 0.039},+Z",
    ]
    (out / (key + "-openings.csv")).write_text("\n".join(rays) + "\n")
    for ext in (".pose", ".json"):
        (out / (key + ext)).write_text(json.dumps(s, indent=2) + "\n")


if __name__ == "__main__":
    out, city = map(Path, sys.argv[1:3])
    for key in LOTS:
        build(out, survey(key, out, city))
