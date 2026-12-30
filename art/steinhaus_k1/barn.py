"""Амбар госпиталя. Обход с юга против часовой, местный +Y направлен во двор за током."""

import sys, json
from pathlib import Path
from math import sqrt, pi, sin, cos
from random import Random
import numpy as np
from shapely import Polygon, box, union_all, segmentize
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "buergerhaeuser/konstruktor"), str(HERE.parent / "steinhaus_k4")]
import houses
from frame import Mesh, Plane, unit, X, Y, Z, OAK, BOARD, STONE, TILE, IRON
from houses import Joists, Wall, Plot
from joinery import door
from stone import level, cover, front, quoins

ID = "barn_-652_-1387"
row = next(
    r for r in json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"] if r["id"] == ID
)
outline = np.array(row["outline"])[::-1]
joint, eave, peak = 3.70, 5.40, 12.54
houses.EAVE = eave
base = Plot(dict(row, depth=np.linalg.norm(outline[2] - outline[1])), outline)
xy = base.xy
# Меньшая кладка врублена в прежнюю. Внешняя грань отступает на 40 мм, включая углы.
upper = np.array(orient(Polygon(xy).buffer(-0.04, join_style=2)).exterior.coords[:-1])
upper = np.roll(upper, -np.argmin(np.linalg.norm(upper - xy[0], axis=1)), axis=0)
endpoints = np.roll(upper @ base.axes.T + base.origin, -1, axis=0)
roof = Plot(
    dict(
        row,
        width=np.linalg.norm(endpoints[1] - endpoints[0]),
        depth=np.linalg.norm(endpoints[2] - endpoints[1]),
    ),
    endpoints,
)
roof.pitch, roof.jet, roof.rope = 1.04, 0, True
transform = np.eye(3)
transform[:2, :2] = base.axes.T @ roof.axes
offset = np.r_[(roof.origin - base.origin) @ base.axes, 0.0]
mesh = Mesh(0, ID)
mesh.clean_cut = True
rng = Random(row["seed"])
CUT = "Limestone"


def edges(loop):
    d = np.roll(loop, -1, axis=0) - loop
    u = np.c_[unit(d), np.zeros(4)]
    return np.c_[loop + d / 2, np.zeros(4)], u, np.cross(Z, u), np.linalg.norm(d, axis=1)


origin, axes, normals, length = edges(xy)
outer, along, inward, span = edges(upper)


def top(point):
    x, y, _ = (point - offset) @ transform
    return level(roof, eave, peak, y, min(roof.z(x, y, s) for s in (-1, 1)))


def crown(i):
    x, y, _ = (outer[i] - offset) @ transform
    dx, dy, _ = along[i] @ transform
    return (roof.m * y - x) / (dx - roof.m * dy)


# Обмер прежних осей вдоль нижней стены. В верхнем ярусе сохраняем ось на плане.
west = length[3] / 2
openings = [
    [
        ("A", "arch", 2.4 - length[0] / 2, 0.92, 0.65, 2.0, "1290 → 1429", "старый вход"),
        ("B", "gate", 0, 2.4, 0, 2.35, "1429 / 1498", "въезд на ток"),
    ],
    [("C", "air", -1.4, 0.28, 7.2, 7.62, "1489", "тяга над сеном")],
    [("D", "arch", 3.15 - length[2] / 2, 1.9, 0.30, 1.5, "1290 → 1429", "за стеной насыпь")],
    [
        ("E", "slit", 3.10 - west, 0.15, 1.70, 2.52, "1290 → 1429", "свет жилого яруса"),
        ("F", "slit", 8.4 - west, 0.14, 2.05, 3.0, "1290 → 1429", "свет жилого яруса"),
        ("G", "air", 2.15 - west, 0.34, 1.20, 1.54, "1429", "воздух у пола"),
        ("H", "air", 6.05 - west, 0.40, 2.48, 2.88, "1429", "воздух над сеном"),
        ("J", "air", 10.2 - west, 0.36, 1.62, 1.98, "1429", "сушка у ворот"),
        ("K", "hatch", 0.85, 0.9, 5.70, 6.8, "1489", "подача сена"),
    ],
]
post_x = (-3.86, -1.87, 1.92, 3.96)
support = (4.17, 8.94)
deck_z = 5.70
axes_ties = np.linspace(-4.52, 4.28, 13)
axes_ties[2] -= 0.08


def arc(x, w, l, h, r):
    # Стрельчатый архивольт из двух дуг радиуса w. Центры на пятах.
    right = x + w / 2
    pts = [(x - w / 2 - r, l)]
    for a in np.linspace(0, np.arccos(0.5 * w / (w + r)), 9):
        pts.append((right - (w + r) * cos(a), h + (w + r) * sin(a)))
    pts[-1] = (x, pts[-1][1])
    return pts + [(2 * x - u, z) for u, z in pts[-2::-1]]


class Bond(Wall):
    def point(self, x, z, d):
        if d < 0:
            for a, k in zip(self.limits, self.slopes):
                if abs(a - x) < 1e-7:
                    x += d * k
        return super().point(x, z, d)


def wall(i, high=False):
    a, u, n, w = (outer, along, inward, span) if high else (origin, axes, normals, length)
    t = 0.84 if high else 0.96
    return Bond(mesh, "wall" + str(i), a[i], u[i]).bind(
        -w[i] / 2, w[i] / 2, [n[i - 1], n[(i + 1) % 4]], t, (t, t)
    )


def dressed(p, key, shape, d=-0.014, t=0.96):
    p.solid(key, CUT, shape, d, t, bevel=0.009, tone=rng.uniform(0.78, 1.04))


def closure(p, key, g):
    prior = mesh.part
    mesh.part = "Infill"
    p.solid(key + "plug", STONE, g, 0.035, 0.96)
    core = g.buffer(-0.026, join_style=2)
    if key == "A":
        rand = Random(1429)
        core = Polygon(
            [
                (x + rand.uniform(-0.017, 0.017), z + rand.uniform(-0.014, 0.014))
                for x, z in list(segmentize(core, 0.113).exterior.coords)[:-1]
            ]
        )
        assert core.is_valid and g.contains(core)
    p.solid(key + "joint", CUT, g.difference(core), 0.032, None, tone=1.12)
    mesh.part = prior


def leaf(p, key, a, b, l, h, left=False, hatch=False):
    start = len(mesh.faces)
    local = Plane(mesh, key, p.point(0, 0, 0.064), p.u)
    door(local, key, a, b, l, h, hatch)
    if left:
        # Разворот западной створки вокруг середины ворот, петли на наружном косяке.
        for j in range(start, len(mesh.faces)):
            rec = list(mesh.faces[j])
            rec[2] = rec[2][::-1].copy()
            rec[2][:, 0] *= -1
            for index in (3, 10):
                rec[index] = rec[index] * [-1, 1, 1]
            rec[9] = rec[9][::-1]
            mesh.faces[j] = tuple(rec)
    elif not hatch:
        for j in range(start, len(mesh.faces)):
            rec = list(mesh.faces[j])
            if rec[1] == BOARD:
                rec[4] = min(1.15, rec[4] + 0.081)
                mesh.faces[j] = tuple(rec)


def aperture(p, op, high):
    key, kind, x, w, l, h, *_ = op
    if high:
        i = 3 if key == "K" else 1
        x += (origin[i] - outer[i]) @ axes[i]
    a, b = x - w / 2, x + w / 2
    # Коробка в четверти. В свету должны остаться 2400 × 2350 после упоров.
    if kind == "gate":
        a -= 0.033
        b += 0.033
        h += 0.027
    t = 0.84 if high else 0.96
    if kind == "arch":
        r = 0.185 if key == "A" else 0.21
        ring, wide = [arc(x, w, l, h, q) for q in (0, r)]
        for j in range(1, len(ring) - 2):
            dressed(
                p,
                key + str(j),
                Polygon([ring[j], wide[j], wide[j + 1], ring[j + 1]]),
                rng.uniform(-0.026, -0.009),
            )
        for u in (a - r, b):
            n = 3
            for j in range(n):
                dressed(
                    p,
                    key + str(u) + str(j),
                    box(u, l + (h - l) * j / n, u + r, l + (h - l) * (j + 1) / n),
                )
        plug = Polygon(ring)
        if key == "A":
            # Просевшая середина порога. Обломки трёх хвостов сходят на нет к старой кладке.
            lip = [(a, l), (x - 0.21, l - 0.014), (x + 0.065, l - 0.023), (b - 0.07, l - 0.006), (b, l)]
            plug = plug.union(Polygon(lip))
            sill = Polygon([(a - r, l - 0.15), (a - r, l), *lip, (b + r, l), (b + r, l - 0.15)])
            dressed(p, key + "threshold", sill, 0)
            for i, (dx, z, w1, h1, d) in enumerate(
                [
                    (-0.394, 0.371, 0.282, 0.112, 0.053),
                    (-0.056, 0.226, 0.319, 0.123, 0.082),
                    (0.294, 0.068, 0.241, 0.15, 0.043),
                ]
            ):
                pts = [
                    (x + dx + u * w1, z + v * h1)
                    for u, v in [
                        (-0.51, 0.91),
                        (-0.21, 1),
                        (0.48, 0.92),
                        (0.42, 0.54),
                        (-0.16, 0),
                        (-0.46, 0.21),
                    ]
                ]
                g = Polygon(pts)
                p.solid(
                    "lime",
                    CUT,
                    g.buffer(0.023, join_style=2).intersection(box(a - r, 0.015, b + r, 0.496)),
                    -0.003,
                    None,
                    tone=1.14,
                )
                p.solid("tail", CUT, g, -d, 0.012, tone=0.89)
        else:
            dressed(p, key + "sill", box(a - r, l - 0.15, b + r, l), -0.015)
        closure(p, key, plug)
        return Polygon(wide).union(box(a - r, l - 0.15, b + r, l))
    r = {"slit": 0.089, "air": 0.079, "gate": 0.248, "hatch": 0.141}[kind]
    height = 0.27 if kind == "gate" else r
    for u in (a - r, b):
        n = max(1, round((h - l) / 0.47))
        cuts = [l] + [l + (h - l) * (j + rng.uniform(-0.21, 0.21)) / n for j in range(1, n)] + [h]
        for j, (z, z1) in enumerate(zip(cuts, cuts[1:])):
            dressed(p, key + str(u) + str(j), box(u, z, u + r, z1), rng.uniform(-0.025, -0.008), t)
    dressed(p, key + "lintel", box(a - r, h, b + r, h + height), -0.017, t)
    sill = 0.2 if kind == "gate" else r
    dressed(p, key + "sill", box(a - r, l - sill, b + r, l), -0.091 if kind == "gate" else -0.048, t)
    if kind == "slit":
        closure(p, key, box(a, l, b, h))
    elif kind == "air":
        p.block(key + "shade", "Dark", a, b, l, h, t - 0.004, t + 0.018)
    else:
        prior = mesh.part
        mesh.part = "Gate" if kind == "gate" else "HayDoor"
        if kind == "gate":
            leaf(p, "west", 0.003, b, l, h, True)
            leaf(p, "repair", 0.003, b, l, h)
            # Длинные кованые накладки на тяжёлых двустворчатых воротах.
            for sign in (-1, 1):
                for z in (0.225, h - 0.23):
                    shape = Polygon(
                        [
                            (sign * u, z + v)
                            for u, v in [
                                (1.215, -0.053),
                                (0.46, -0.027),
                                (0.36, 0),
                                (0.46, 0.027),
                                (1.215, 0.053),
                            ]
                        ]
                    )
                    p.solid("iron", IRON, shape, 0.089, 0.096, bevel=0.002)
                    if sign == 1:
                        # Светлую полосу под петлями оставляем в слое доски, восьмой слот нужен канату.
                        p.solid(
                            "shelter",
                            BOARD,
                            shape.buffer(0.007, join_style=2),
                            0.109,
                            None,
                            grain=(0, 1),
                            tone=0.76,
                        )
            p.solid(
                "shelter",
                BOARD,
                box(0.038, h - 0.044, 1.197, h - 0.022),
                0.109,
                None,
                grain=(0, 1),
                tone=0.76,
            )
            # Неровная кромка подсохшей грязи и отдельные брызги на полотнах.
            rand = Random(1513)
            for j in range(63):
                x0 = rand.choice([-0.87, -0.47, 0.31, 0.89]) + rand.uniform(-0.26, 0.26)
                z0 = 0.057 + rand.random() ** 3 * 0.4
                size = rand.uniform(0.003, 0.022)
                g = Polygon(
                    [
                        (x0 + u * size, z0 + v * size)
                        for u, v in [(-1, 0), (-0.1, rand.uniform(0.45, 1.8)), (1, -0.28), (0.12, -0.67)]
                    ]
                )
                p.solid("dung", BOARD, g, 0.108, None, tone=rand.uniform(0.69, 0.78))
            p.block("overlap", OAK, -0.035, 0.035, 0.013, h - 0.01, 0.077, 0.112, grain=(0, 1))
        else:
            leaf(p, "hay", a, b, l, h, hatch=True)
        for u in (a, b - 0.033):
            p.block("stop", OAK, u, u + 0.033, l, h, 0.081, 0.109, grain=(0, 1))
        p.block("stopTop", OAK, a + 0.033, b - 0.033, h - 0.027, h, 0.081, 0.109)
        mesh.part = prior
    return box(a - r, l - sill, b + r, h + height)


def masonry(i):
    for high in (False, True):
        mesh.part = "Burg" if not high else "Addition"
        p = wall(i, high)
        half = (span if high else length)[i] / 2
        lo, hi = (joint, eave) if high else (-1.56, joint)
        t = 0.84 if high else 0.96
        face = box(-half, lo, half, hi)
        if high and i % 2:
            face = Polygon([(-half, eave), (crown(i), peak), (half, eave)])
        holes = [aperture(p, op, high) for op in openings[i] if (op[4] > joint) == high]
        if high and i == 3:
            u = 0.85 + (origin[i] - outer[i]) @ axes[i]
            holes.append(box(u - 0.11, 7.04, u + 0.11, 7.27))
        area = face.difference(union_all(holes))
        assert abs(area.area + sum(g.area for g in holes) - face.area) < 1e-6
        quoins(p, i, half, lo, hi, int(high))
        if high:
            if i % 2:
                rise = box(-half, lo, half, hi)
                if i == 3:
                    # Обе струи от концов доски сена, западный скол глубже.
                    for dx, drop in [(-0.48, 1.44), (0.49, 0.81)]:
                        xs = u + dx + np.array([-0.235, -0.102, -0.043, 0.012, 0.072, 0.149, 0.227])
                        zs = np.linspace(hi - drop, hi, 10)
                        rise = rise.difference(box(xs[0], zs[0], xs[-1], hi))
                        mesh.part = "Runoff"
                        for x0, x1 in zip(xs, xs[1:]):
                            for z0, z1 in zip(zs, zs[1:]):
                                p.solid("mark", STONE, box(x0, z0, x1, z1), 0, None)
                        mesh.part = "Addition"
                    p.solid("backing", STONE, box(-half, lo, half, hi), 0.12, t)
                p.solid("rise", STONE, rise, 0, 0.12 if i == 3 else t)
                mesh.part = "Gables"
            p.solid("skin", STONE, area, 0, t)
        else:
            front(p, area, i, half, lo, hi)
            # Уложенные на срезе мелкие клинья и неровный нижний край постели.
            points = [(u, hi - rng.uniform(0.028, 0.074)) for u in np.linspace(-half, half, 29)]
            bed = Polygon(points + [(half, hi), (-half, hi)])
            p.solid("levelling", CUT, bed, -0.004, 0.003, tone=0.875)
            # Торец на уступе виден по всему периметру.
            p.solid("core", STONE, area, 0.12, t)
            mesh.face(
                "bed",
                CUT,
                [p.point(x, hi, d) for x, d in [(-half, 0), (half, 0), (half, 0.12), (-half, 0.12)]],
                p.u,
                tone=0.875,
            )


def pair(x):
    # Нога повторяет скос затяжки. Конёк пересекается с её осью один раз.
    k = base.m + (base.k[1] - base.k[-1]) * x / (2 * base.r)
    a = np.r_[x, 0.0, 0.0]
    b = np.r_[base.rear(k, x), 0.0]
    axis = unit(b - a)
    a += axis * ((0.04 - a[1]) / axis[1])
    b -= axis * (0.04 / abs(inward[2] @ axis))
    u, v, _ = (a - offset) @ transform
    du, dv, _ = axis @ transform
    mid = (roof.m * v - u) / (du - roof.m * dv)
    return a, b, axis, mid, np.linalg.norm(b - a)


def framing():
    mesh.part = "Threshing"
    deck = Plane(mesh, "deck", right=X, up=Y)
    p = Plane(mesh, "posts")
    clear = Polygon(xy).buffer(-0.96, join_style=2)
    for a, b, h in [(-7, -1.59, 0.18), (-1.59, 1.59, 0), (1.59, 7, 0.18)]:
        deck.solid("floor", BOARD, clear.intersection(box(a, 0, b, 16)), -h, 0.20)
    mesh.part = "Posts"
    for y in support:
        deck.solid("carrier", OAK, base.carrier(y), -5.4, -5.12)
        for x in post_x:
            p.block("foot", CUT, x - 0.22, x + 0.22, -1.56, 0.36, y - 0.22, y + 0.22)
            p.block("post", OAK, x - 0.1, x + 0.1, 0.36, 5.12, y - 0.1, y + 0.1, grain=(0, 1))
            for s in (-1, 1):
                shape = Polygon(
                    [(x + s * u, z) for u, z in [(0.10, 4.14), (0.1, 4.39), (0.83, 5.12), (1.08, 5.12)]]
                )
                p.solid("brace", OAK, shape, y - 0.08, y + 0.08, grain=(s, 1))
    # Приставная лестница в продольной прорези, обход тока с запада.
    for x in (-2.85, -2.31):
        p.block("rail", OAK, x - 0.044, x + 0.044, 0.18, 6.39, 6.67, 6.77, grain=(0, 1))
    for z in np.arange(0.47, 5.64, 0.302):
        p.block("rung", OAK, -2.83, -2.33, z, z + 0.048, 6.68, 6.76)
    mesh.part = "Loft"
    joist = Joists(mesh, base)
    floor = Polygon(upper).buffer(-0.84, join_style=2)
    deck.solid("hayloft", BOARD, floor.difference(box(-3.04, 6.49, -2.005, 7.53)), -deck_z, -5.648)
    for i in [0, 2]:
        wall(i, True).block("plate", OAK, -span[i] / 2 + 0.45, span[i] / 2 - 0.45, 5.18, 5.40, 0.23, 0.49)
    for x in [-3.08, -1.965]:
        p.block("rim", OAK, x - 0.04, x + 0.04, 5.40, 5.648, 4.17, 8.94, grain=(0, 1), end=True)
    for y in [6.395, 7.625]:
        p.block("header", OAK, -3.04, -2.005, 5.4, 5.648, y - 0.094, y + 0.094)
    for x in axes_ties:
        a, b, v, mid, width = pair(x)
        mesh.part = "Loft"
        k = v[0] / v[1]
        q = x + k * 7.0
        spans = [(0.38, b[1] - 0.34)]
        if -3.04 < q < -2.07:
            spans = [(0.38, 6.301), (7.719, b[1] - 0.34)]
        for lo, hi in spans:
            joist.block(str(x), OAK, x - 0.10, x + 0.1, 5.4, 5.648, lo, hi, end=True)
        mesh.part = "Couples"
        plane = Plane(mesh, str(x), a, v)
        for side, run, y in [(1, mid, 0), (-1, width - mid, width)]:
            slope = (peak - eave) / run
            shape = Polygon([(y, eave), (mid, peak), (mid, peak - 0.22), (y + side * 0.22 / slope, eave)])
            plane.solid("rafter", OAK, shape, -0.072, 0.072, grain=(side, slope))

        def collar(z):
            t = (z + 0.22 - eave) / (peak - eave)
            return mid * t, width - (width - mid) * t

        l, r = collar(9.03)
        lt, rt = collar(9.22)
        plane.solid("collar", OAK, Polygon([(l, 9.03), (r, 9.03), (rt, 9.22), (lt, 9.22)]), -0.071, 0.071)
    mesh.part = "Runners"
    for y in support:
        deck.solid("foot", OAK, base.carrier(y), -5.89, -5.70)
        deck.solid("run", OAK, base.carrier(y), -9.03, -8.80)
        for x in post_x:
            p.block("king", OAK, x - 0.093, x + 0.093, 5.89, 8.80, y - 0.095, y + 0.095, grain=(0, 1))
            for s in (-1, 1):
                shape = Polygon(
                    [
                        (x + s * u, z)
                        for u, z in [(0.093, 7.93), (0.093, 8.18), (0.713, 8.8), (0.963, 8.8)]
                    ]
                )
                p.solid("brace", OAK, shape, y - 0.065, y + 0.065, grain=(s, 1))
    # Блок подвешен у конца выносной балки. Внутренний конец зажат поперечиной на двух стойках.
    mesh.part = "Winch"
    w = wall(3, True)
    u = 0.85 + (origin[3] - outer[3]) @ axes[3]
    w.block("boom", OAK, u - 0.11, u + 0.11, 7.04, 7.27, -1.23, 1.99, end=True)
    w.block("cross", OAK, u - 1.11, u + 1.11, 7.27, 7.45, 1.65, 1.83)
    for d in (-1, 1):
        w.block("leg", OAK, u + d - 0.084, u + d + 0.084, 5.7, 7.27, 1.65, 1.83, grain=(0, 1))
        w.block(
            "cheek",
            OAK,
            u + d * 0.067 - 0.024,
            u + d * 0.067 + 0.024,
            6.79,
            7.04,
            -1.14,
            -0.94,
            grain=(0, 1),
        )
        w.block(
            "cord",
            "Rope",
            u - 0.014,
            u + 0.014,
            6.06,
            6.89,
            -1.04 + d * 0.092 - 0.014,
            -1.04 + d * 0.092 + 0.014,
            grain=(0, 1),
        )
    q = Plane(mesh, "pulley", w.point(u, 6.91, -1.04), w.depth)
    q.solid(
        "wheel",
        OAK,
        Polygon([(0.09 * cos(t), 0.09 * sin(t)) for t in np.arange(14) * pi / 7]),
        -0.043,
        0.043,
        end=True,
    )
    q.block("pin", IRON, -0.017, 0.017, -0.017, 0.017, -0.11, 0.11)
    q.block("loop", BOARD, -0.103, 0.103, -0.868, -0.842, -0.014, 0.014)


def build(out):
    for i in range(4):
        masonry(i)
    framing()
    uv = cover(mesh, roof, eave, peak, transform, offset)
    path = out / "barn.npz"
    mesh.save(path)
    with np.load(path) as arrays:
        data = dict(arrays)
    for j, coords in uv.items():
        data["Metres"][j] = coords
    mat, part = data["mat"], data["part"]
    for i, rec in enumerate(mesh.faces):
        if mat[i] == CUT:
            data["Piece"][i] = [rec[4], 2 + rec[5]]
            data["Metres"][i] += rec[7:9]
    x, y, z = data["xyz"].transpose(2, 0, 1)
    stone = mat == STONE
    for name, tone, age, scale in [
        ("Burg", 0.93, 0.74, 1.0),
        ("Addition", 1.01, 0.57, 1.32),
        ("Gables", 1.01, 0.57, 1.32),
        ("Infill", 1.19, 0.19, 1.82),
        ("Runoff", 1.01, 0.57, 1.32),
    ]:
        k = stone & (part == name)
        data["Piece"][k] = [tone, 2.1]
        data["Metres"][k] *= scale
        data["Wear"][k, :, 3] = age
    data["Metres"][stone & (part == "Infill")] += [0.71, 1.43]
    runoff = part == "Runoff"
    u = (data["xyz"][runoff] - origin[3]) @ axes[3] - 0.85
    h = eave - z[runoff]
    flow = np.clip(1.0 - h / np.where(u < 0, 1.44, 0.81), 0, 1)
    center = np.abs(u) - 0.48 + 0.034 * np.sin(16 * h + u * 5)
    streak = flow**0.61 * np.exp(-((center / (0.05 + 0.064 * flow)) ** 2))
    data["Wear"][runoff, :, 2] = 0.79 * streak
    data["Wear"][runoff, :, 0] = 0.27 * streak
    wet = np.clip((0.65 + 0.13 * np.sin(3 * x + y) + 0.10 * np.cos(4 * x - 5 * y) - z) * 1.8, 0, 1)
    for j, c in [(0, 0.75), (2, 0.68)]:
        data["Wear"][stone, :, j] = np.maximum(data["Wear"][stone, :, j], wet[stone] * c)
    repaired = (part == "Gate") & (mat == BOARD) & (x.mean(axis=1) > 0)
    data["Wear"][repaired, :, 3] = 0.605
    gate = (part == "Gate") & (mat == BOARD)
    data["Wear"][gate, :, 0] = np.clip(0.82 - 0.69 * z[gate] + 0.15 * np.sin(x[gate] * 7), 0, 1)
    data["Wear"][gate, :, 2] = np.clip(0.56 - 0.6 * z[gate], 0, 1)
    jamb = (mat == CUT) & (np.abs(x.mean(axis=1)) < 1.53) & (y.mean(axis=1) < 0.25)
    rub = np.clip(1.0 - np.abs(z[jamb] - 0.685) * 2.1, 0.0, 1.0)
    data["Wear"][jamb] *= 1.0 - rub[..., None] * 0.91
    data["Piece"][jamb, :, 0] += 0.16 * rub
    threshold = (
        (mat == CUT)
        & (np.abs(x.mean(axis=1) + 3.26) < 0.64)
        & (z.mean(axis=1) > 0.49)
        & (z.mean(axis=1) < 0.66)
        & (y.mean(axis=1) < 0.5)
    )
    data["Wear"][threshold] = [0.02, 0, 0.03, 0.19]
    data["Piece"][threshold, :, 0] = 1.06
    assert np.isfinite(data["xyz"]).all() and len(mat) < 33750 and len(set(mat)) <= 8
    np.savez(path, **data)
    np.save(out / "xy.npy", xy)
    for lod in (1, 2):
        distance(out, lod)


def distance(out, lod):
    target = Mesh(lod, ID)
    target.clean_cut = True
    far = lod == 2
    for i, ops in enumerate(openings):
        p = Plane(target, "low" + str(i), origin[i], axes[i])
        half = length[i] / 2
        ridge = [(crown(i) + (outer[i] - origin[i]) @ axes[i], peak)] if i % 2 else []
        skin = Polygon([(-half, -1.56), (half, -1.56), (half, eave), *ridge, (-half, eave)])
        for k, kind, x, w, l, h, *_ in ops:
            if far and kind == "slit":
                continue
            a, b = x - w / 2, x + w / 2
            r = {"gate": 0.248, "hatch": 0.141, "slit": 0.089, "air": 0.079, "arch": 0.185}[kind]
            hole = box(a, l, b, h)
            frame = box(a - r, l - r, b + r, h + r)
            if kind == "arch":
                hole = Polygon(arc(x, w, l, h, 0)).simplify(0.051)
                frame = Polygon(arc(x, w, l, h, r)).simplify(0.051).union(box(a - r, l - 0.15, b + r, l))
            skin = skin.difference(hole if far and kind != "arch" else frame)
            if not far or kind == "arch":
                p.solid(
                    k + "frame",
                    STONE if far else CUT,
                    frame.difference(hole),
                    0 if far else -0.013,
                    None if far else 0.122,
                )
            board = kind in ("gate", "hatch")
            infill = kind in ("arch", "slit")
            mat = STONE if infill else BOARD if board or far else "Dark"
            target.part = "Infill" if infill else "Joinery"
            p.solid(
                k,
                mat,
                hole,
                0 if far else 0.035 if infill else 0.112,
                None,
                grain=(1, 0) if infill else (0, 1),
                tone=0.91 if board else 0.69,
            )
            if not far and kind == "gate":
                p.block("overlap", BOARD, -0.042, 0.042, 0, h, 0.077, 0.112, grain=(0, 1))
                for sign in (-1, 1):
                    for z in (0.22, 2.14):
                        p.solid(
                            "strap", "Dark", box(0.38 * sign, z - 0.04, 1.2 * sign, z + 0.04), 0.084, None
                        )
        target.part = "Wall"
        p.solid("skin", STONE, skin, 0, None)
    p = Plane(target, "low", origin[3], axes[3])
    p.block("boom", BOARD, 0.74, 0.96, 7.04, 7.27, -1.19, 0.13, end=True)
    if not far:
        p.block("pulley", BOARD, 0.75, 0.95, 6.79, 7.04, -1.1, -0.9)
        for t in (0.91, 1.09):
            p.block("cord", BOARD, 0.834, 0.866, 6.06, 6.9, -t - 0.013, -t + 0.013, grain=(0, 1))
    uv = cover(target, roof, eave, peak, transform, offset)
    path = out / f"barn_{lod}.npz"
    target.save(path)
    with np.load(path) as raw:
        data = dict(raw)
    for j, coords in uv.items():
        data["Metres"][j] = coords
    stone = data["mat"] == STONE
    data["Piece"][stone] = [0.945, 2.1]
    wet = np.clip((0.65 - data["xyz"][:, :, 2]) * 1.8, 0, 1)
    data["Wear"][stone, :, 0] = 0.75 * wet[stone]
    data["Wear"][stone, :, 2] = 0.68 * wet[stone]
    data["Wear"][stone, :, 3] = 0.71
    plug = data["part"] == "Infill"
    data["Piece"][plug] = [1.19, 2.1]
    data["Metres"][plug] = data["Metres"][plug] * 1.82 + [0.71, 1.43]
    data["Wear"][plug] = [0, 0, 0.03, 0.19]
    if far:
        data["Wear"][(data["mat"] == BOARD) & (data["Piece"][:, 0, 0] < 0.70)] = [0.7, 0.95, 0.6, 1.0]
    np.savez(path, **data)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
