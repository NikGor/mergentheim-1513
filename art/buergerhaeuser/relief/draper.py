"""Угловая лавка. Три ската над расходящимися стенами, торец к Burgstraße."""

import numpy as np
from section import Plane, X, Z, OAK, TILE, LIME, STONE, base, d
from bays import front, tier, dims


def peak(s, xy):
    # Все три ската исходят от одного карниза. Уличный щипец задаёт
    # наклон боковых плоскостей по сечению вдоль короткой стены.
    edge = np.roll(xy, -1, axis=0) - xy
    n = np.column_stack([-edge[:, 1], edge[:, 0]]) / np.linalg.norm(edge, axis=1)[:, None]
    slope = np.array([0, s["pitch"] / -n[1, 0], 1.21, s["pitch"] / n[3, 0]])
    a = np.column_stack([n * slope[:, None], -np.ones(4)])
    b = slope * (n * xy).sum(1)
    point = np.linalg.solve(a[1:], b[1:])
    return point + s["eave"] * Z


def cover(m, s, xy):
    c = peak(s, xy)
    e = s["eave"]
    # Единое расширение относительно вершины даёт свес без щелей на рёбрах.
    p, q, r, t, g = [
        c + 1.037 * (v - c)
        for v in [*(np.r_[pt, e] for pt in xy), np.array([0.0, 0.0, e + xy[1, 0] * s["pitch"]])]
    ]
    for i, face in enumerate(([q, r, c, g], [r, t, c], [t, p, g, c])):
        u = face[1] - face[0]
        u /= np.linalg.norm(u)
        m.face("tiles" + str(i), TILE, [v + 0.155 * Z for v in face], u)
        m.face("soffit" + str(i), OAK, face[::-1], u)
    for i, (l, h) in enumerate(((p, g), (g, q), (q, r), (r, t), (t, p))):
        m.face(
            "verge" + str(i), TILE, [l, h, h + 0.155 * Z, l + 0.155 * Z], (h - l) / np.linalg.norm(h - l)
        )


def market(p, r, s):
    from merchandise import bolt

    # Узкий вход на торце. В двух крайних пролётах лавки решётка кладовой
    # и стекло горницы. Свет за прилавком перекрывает поднятый щит.
    wall = dict(
        s,
        stall_wall=True,
        lower=[(-4.11, 2.83, "counter", 0), (0.07, 1.35, "wood", 0), (4.62, 1.07, "grille", 0)],
        upper=[(-4.37, 2.75, "glass", 0), (-0.49, 1.55, "wood", -131), (3.48, 1.36, "wood", 0)],
        braces="lrhl/rlhr",
        masonry=[2.19, 1.49, 1.93, 2.26],
    )
    base(p, -r, r)
    p.block("plate", OAK, -r, r, 0.36, 0.534, d("plate"), 0.21)
    for high in (False, True):
        tier(p, r, wall, high, False)
    p.block("tie", OAK, -r + 0.2, r - 0.2, s["datum"] - 0.286, s["datum"] + 0.282, d("plate"), 0.20)
    p.block("head", OAK, -r, r, s["eave"] - 0.18, s["eave"], d("plate"), 0.20)
    if p.lod:
        return
    top = dims(s, False, "counter")[2] + 0.068
    p.block("rack", OAK, -5.45, -2.77, top + 0.517, top + 0.576, 0.281, 0.72)
    for i, x in enumerate((-5.26, -4.54, -3.52)):
        for k in range(3 - i):
            z = top + 0.576 + k * 0.074
            bolt(
                p,
                "stock" + str(i) + str(k),
                "Woad" if i != 1 else "Madder",
                x,
                x + 0.54,
                z,
                z + 0.074,
                0.277,
                0.681,
            )
    for j, x in enumerate((-5.29, -4.55, -3.69)):
        for k in range((2, 4, 3)[j]):
            z = top + 0.077 * k
            a = x + 0.021 * k
            bolt(
                p,
                "bolt" + str(j) + str(k),
                "Woad" if j == 1 else "Madder",
                a,
                a + 0.605,
                z,
                z + 0.077,
                -0.318 - 0.02 * k,
                0.357,
            )


def yard(p, r, s, count):
    # Более редкий остов на дворовой и межевой стенах.
    e = s["eave"]
    bar = s["datum"]
    solid = None if p.lod else 0.19
    p.block("foundation", STONE if p.lod != 2 else OAK, -r, r, -1.56, bar - 0.2, 0, solid)
    p.block("plate", OAK, -r, r, bar - 0.216, bar + 0.162, -0.012, 0.11)
    p.block("cap", OAK, -r, r, e - 0.18, e, 0, solid)
    posts = np.linspace(-r + 0.093, r - 0.093, count + 1)
    for i, x in enumerate(posts):
        p.block("post" + str(i), OAK, x - 0.093, x + 0.093, bar + 0.144, e - 0.18, 0, solid, grain=(0, 1))
        if i:
            a, b = posts[i - 1] + 0.093, x - 0.093
            lo, hi = bar + 0.144, e - 0.18
            key = str(i)
            if i in (2, count - 1) and not p.lod:
                from bays import opening

                h = (a + b) * 0.5
                opening(p, "yard" + key, (h, 0.84, "wood", 0), lo + 0.8, hi - 0.22, s["trade"])
                for j, (l, t) in enumerate(((a, h - 0.42), (h + 0.42, b))):
                    p.block("side" + key + str(j), OAK, l, t, lo, hi, 0, 0.2, grain=(0, 1))
                p.block("under" + key, LIME, h - 0.42, h + 0.42, lo, lo + 0.8, 0, 0.2)
                p.block("over" + key, OAK, h - 0.42, h + 0.42, hi - 0.22, hi, 0, 0.2)
            else:
                p.block("lime" + key, LIME, a, b, lo, hi, 0, solid)


def build(m, s, xy, gable):
    r = xy[1, 0]
    m.part = "Front"
    p = Plane(m, "front", (0, 0, 0), X)
    if m.lod != 2:
        up = front(p, r, s, 0, False)
    else:
        a, b = s["entry"]
        p.block("base", OAK, -r, r, -1.56, 0.534, 0, None)
        p.block("gate", OAK, a, b, 0.534, 2.305, 0, None, grain=(0, 1))
        tier(p, r, s, False, False)
        p.block("tie", OAK, -r, r, s["datum"] - 0.286, s["datum"] + 0.282, 0, None)
        tier(p, r, s, True, False)
        p.block("cap", OAK, -r, r, s["eave"] - 0.18, s["eave"], 0, None)
        up = p
    gable(up, False)
    for i, key in enumerate(("Market", "Yard", "LaneWall"), 1):
        m.part = key
        a, b = xy[i], xy[(i + 1) % 4]
        length = np.linalg.norm(b - a)
        side = Plane(m, key, np.r_[(a + b) * 0.5, 0], np.r_[(b - a) / length, 0])
        start = len(m.faces)
        if i == 1 and m.lod != 2:
            market(side, length / 2, s)
        else:
            yard(side, length / 2, s, 7 if i == 3 else 6)
        # На остром углу внутренняя пласть простенка не должна выйти
        # наружу через соседнюю стену. Торец доходит до середины опоры.
        for _, _, pts, *_ in m.faces[start:]:
            depth = (pts - side.o) @ side.depth
            for sign, origin, neighbor in ((1, a, xy[i - 1]), (-1, b, xy[(i + 2) % 4])):
                inward = (neighbor - origin) @ side.u[:2] * sign
                if inward <= 0:
                    continue
                slope = inward / ((neighbor - origin) @ side.depth[:2])
                distance = sign * ((pts[:, :2] - origin) @ side.u[:2])
                ends = (np.abs(distance) < 1.0e-6) & (depth > 0)
                pts[ends] += sign * side.u * (depth[ends, None] * slope + 0.024)
    m.part = "Roof"
    cover(m, s, xy)
