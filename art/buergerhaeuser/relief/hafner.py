"""Дома ремесленников к Oberes Tor. Кладка и дымовые трубы."""

import numpy as np
from section import Plane, X, OAK, TILE, STONE, d, Polygon


# Решения F. Устье помещается под прежнюю верхнюю отметку трубы.
CAPS = {
    "Bale": "saddle",
    "Bundle": "open",
    "Truss": "open",
    "Spur": "slab",
    "Thrum": "saddle",
    "Burr": "open",
    "Binding": "saddle",
    "Kindling": "open",
    "Privet": "open",
    "Clasp": "slab",
    "Batten": "open",
    "Brack": "slab",
    "Bough": "slab",
    "Taw": "saddle",
    "Poise": "open",
    "Bore": "saddle",
    "Collar": "slab",
    "Wisp": "slab",
    "Cradle": "saddle",
    "Pack": "open",
    "Peel": "saddle",
    "Vintage": "open",
    "Spline": "saddle",
    "Bulb": "slab",
    "Berry": "saddle",
    "Lace": "slab",
    "Fibre": "open",
    "Clod": "saddle",
    "Arbour": "open",
    "Hop": "slab",
    "Churn": "saddle",
    "Trug": "open",
    "Spoke": "slab",
    "Selvedge": "open",
    "Plane": "slab",
    "Crimp": "saddle",
    "Crate": "open",
    "Vat": "slab",
    "Tannin": "saddle",
    "Rawhide": "open",
    "Buskin": "saddle",
    "Lodger": "slab",
    "Twist": "slab",
    "Darn": "saddle",
    "Yoke": "open",
    "Saline": "open",
    "Quill": "slab",
    "Scullery": "saddle",
    "Oven": "saddle",
    "Rake": "slab",
    "Strap": "open",
    "Currier": "saddle",
    "Tare": "slab",
    "Girdle": "saddle",
    "Spun": "open",
    "Reel": "slab",
    "Nail": "open",
    "Grain": "saddle",
    "Wick": "slab",
    "Steelyard": "open",
    "Carter": "open",
    "Lathe": "saddle",
    "Joiner": "open",
    "Needle": "slab",
    "Salter": "open",
    "Booth": "saddle",
    "Tallow": "open",
    "Broth": "slab",
    "Shuttle": "saddle",
    "Posthof": "open",
    "Skillet": "saddle",
    "Must": "open",
}
CAP_HEIGHT = {"open": 0.132, "slab": 0.391, "saddle": 0.587}


def flue(m, xy, top, roof=TILE, style="slab"):
    """Ствол заканчивается на top. Выше идёт кольцо и, если указан, колпак."""
    m.part = "Flue"
    p = Plane(m, "flue", np.r_[xy, 0], X)
    m.soot_top = top + (0.238 if style == "open" else 0.32)
    # Под открытым венцом канал уходит на глубину 62 см.
    throat = top - 0.49 if style == "open" else top
    p.block("shaft", STONE, -0.242, 0.242, top - 2.28, throat, -0.238, 0.238)
    if style == "open":
        m.throat = np.array(xy)
        for sign in (-1, 1):
            p.block("bed", STONE, -0.242, 0.242, throat, top, *sorted((sign * 0.161, sign * 0.238)))
            p.block("side", STONE, *sorted((sign * 0.161, sign * 0.242)), throat, top, -0.161, 0.161)
            p.block("end", STONE, -0.279, 0.279, top, top + 0.132, *sorted((sign * 0.161, sign * 0.279)))
            p.block("cheek", STONE, *sorted((sign * 0.161, sign * 0.279)), top, top + 0.132, -0.161, 0.161)
        return
    p.block("collar", STONE, -0.288, 0.288, top, top + 0.132, -0.286, 0.286)
    if m.lod:
        p.block("neck", STONE, -0.206, 0.206, top + 0.132, top + 0.318, -0.208, 0.208, tone=0.70)
    else:
        p.block("mouth", STONE, -0.164, 0.164, top + 0.132, top + 0.136, -0.17, 0.17, tone=0.70)
        for x in (-0.188, 0.188):
            for y in (-0.188, 0.188):
                p.block("prop", STONE, x - 0.053, x + 0.053, top + 0.132, top + 0.318, y - 0.053, y + 0.053)
    if style == "slab":
        p.block("slab", roof, -0.359, 0.359, top + 0.318, top + 0.391, -0.354, 0.354)
    else:
        for sign in (-1, 1):
            shape = Polygon(
                [
                    (0, top + 0.516),
                    (sign * 0.348, top + 0.228),
                    (sign * 0.348, top + 0.299),
                    (0, top + 0.587),
                ]
            )
            p.solid("pitch", roof, shape, -0.338, 0.338, end=True)
    if not m.lod:
        for i in range(3):
            z = top - 0.169 * (i + 1)
            p.block("course" + str(i), STONE, -0.246, 0.246, z, z + 0.147, -0.242, 0.242)


def stone_ground(p, r, s, cap):
    from bays import dims, opening

    a, b = s["entry"]
    hi = min(cap - 0.181, 2.476 if b - a > 1.4 else 2.305)
    gaps = [(a - 0.146, b + 0.146)]
    for x in (a - 0.146, b):
        p.block("jamb", OAK, x, x + 0.146, 0.36, hi, 0, 0.26, grain=(0, 1))
    p.block("beam", OAK, a - 0.146, b + 0.146, hi, hi + 0.173, d("plate"), 0.36)
    p.block("over", STONE, a - 0.146, b + 0.146, hi + 0.173, cap, 0, 0.366)
    for i, light in enumerate(s["lower"]):
        x, w, kind, _ = light
        l, h = x - w / 2, x + w / 2
        gaps.append((l, h))
        _, _, lo, t = dims(s, False, kind)
        bed = lo
        if s["floors"] == 1:
            bed -= 0.134
            p.block("rail" + str(i), OAK, l, h, bed, lo, d("rail"), 0.366)
        p.block("breast" + str(i), STONE, l, h, 0.36, bed, 0, 0.366)
        p.block("lintel" + str(i), STONE, l, h, t, cap, 0, 0.366)
        opening(p, "light" + str(i), light, lo, t, s["trade"])
    edges = [(-r, -r), *sorted(gaps), (r, r)]
    spans = [(l[1], h[0]) for l, h in zip(edges, edges[1:])]
    former = max(spans, key=lambda span: span[1] - span[0])
    for i, (left, l) in enumerate(spans):
        assert l > left, (left, l)
        if s.get("former_door") and (left, l) == former:
            from former import sealed

            sealed(p, left, l, cap, s["former_door"])
        else:
            p.block("wall" + str(i), STONE, left, l, 0.36, cap, 0, 0.366)
    if s["frame_type"] == "continuous" and s["floors"] > 1:
        for x in (-r, r - 0.2):
            p.block("post", OAK, x, x + 0.20, cap, s["eave"] - 0.18, 0, 0.20, grain=(0, 1))


def shelf(s, axis, work, ground):
    # Ровная доска контрприлавка. Высота черепков по поверхности улицы.
    from approach import surfaces, at

    x, _, _, _ = next(item for item in s["lower"] if item[2] == "counter")
    old = s["asset"] == "Brine"
    place = -2.72 if old else 3.97
    skins = surfaces(work, s, ground)
    origin = np.array(s["origin"])
    height = at(skins, origin[:2] + axis @ [place, -0.365]) - origin[2]
    s["pottery"] = [
        ["Pots", x - 0.47 if old else x + 0.51, -0.188, 1.078, 180 if old else 0],
        ["Sherds", place, -0.365, round(height - 0.004, 5), -11 if old else 17],
    ]
