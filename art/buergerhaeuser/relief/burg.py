"""Два обмеренных дома. Ось x направлена вправо на снимке, y от улицы в глубь дома."""

import csv
import json
import os
from pathlib import Path
from math import tan, radians, hypot
import numpy as np
from section import (
    Frame,
    Plane,
    Polygon,
    box,
    X,
    Y,
    Z,
    OAK,
    BOARD,
    STONE,
    LIME,
    TILE,
    wall,
    base,
    door,
    d,
    window,
    peg,
)
from bays import opening
from house import deck
from neighbours import fit
from approach import entrance

# H25. У № 8 граница переднего корпуса у излома восточной стены.
# У № 6 последнюю пядь кривой стены заменяет хорда. Не перестраиваем задний флигель.
EDGES = {
    "BurgAcht": [[73.58, -2.54], [65.71, -1.43], [67.59, 11.07], [75.27, 9.66]],
    "BurgSechs": [[65.72, -1.29], [62.29, -0.49], [64.22, 11.49], [67.59, 11.07]],
}
# Наружная рамка, не световой проём. Имя помещения, ось, ширина, низ, верх, заполнение.
FRONTS = {
    "BurgAcht": [
        [
            ("Stube", -3.1, 1.14, 4.85, 6.057, "glass"),
            ("Stube", -1.025, 1.158, 4.85, 6.043, "glass"),
            ("Saal", 0.955, 0.813, 4.85, 5.975, "grille"),
            ("Stiege", 2.85, 0.794, 4.85, 5.684, "wood"),
        ]
    ],
    "BurgSechs": [
        [
            ("Stube", -1.325, 0.417, 4.08, 5.19, "glass"),
            ("Stube", -0.345, 0.789, 4.08, 5.19, "glass"),
            ("Kammer", 0.84, 0.46, 4.12, 5.012, "grille"),
        ],
        [
            ("Schlafkammer", -1.325, 0.39, 6.99, 7.88, "wood"),
            ("Schlafkammer", -0.345, 0.738, 6.99, 7.88, "grille"),
            ("Stiege", 0.84, 0.488, 7.03, 7.81, "wood"),
        ],
    ],
}
TRUSS = [
    ("Lager", -0.85, 0.547, 7.918, 8.885, "wood"),
    ("Lager", 1.0, 0.51, 7.918, 8.92, "grille"),
    ("Luft", 0.186, 0.222, 10.392, 10.607, "vent"),
]
# Западный возврат № 6. Из общего снимка видны крайний свет и два пояса,
# дальнее окно верхнего этажа. Координаты вглубь переулка менее точны, чем высоты.
ALLEY = [
    [("Kammer", 0.602, 0.528, 4.12, 5.219, "grille")],
    [("Stiege", 0.601, 0.535, 6.99, 7.941, "grille"), ("Kammer", 3.314, 0.827, 6.97, 7.932, "wood")],
]


def plan(name):
    from quarter import source

    _, town, soil = source()
    wide = name == "BurgAcht"
    points = np.array(EDGES[name])
    origin = points[:2].mean(0)
    u = points[1] - points[0]
    width = np.linalg.norm(u)
    u /= width
    axis = np.column_stack([u, [u[1], -u[0]]])
    corners = (points - origin) @ axis
    h = 6.907 if wide else 8.90
    ridge = 11.343 if wide else 10.866
    layers = [3.95] if wide else [3.18, 6.05]
    offset = 2.852 if wide else 0.844
    id = "burggasse-" + ("8" if wide else "6")
    assert town.lookup("SM_" + id) == "SM_" + id
    inside = points.mean(0)
    years = dict(base=1494 if wide else 1496, frame=1500, roof=1500, alteration=1508 if wide else 1510)
    if not wide:
        years["lime"] = 1499
    frames = (
        [
            [-width / 2, -width / 2 + 0.18],
            [-2.155, -1.995],
            [-0.03, 0.13],
            [1.75, 1.91],
            [width / 2 - 0.18, width / 2],
        ]
        if wide
        else [[-width / 2, -width / 2 + 0.16], [-1, -0.86], [0.26, 0.42], [width / 2 - 0.16, width / 2]]
    )
    doorwidth = 1.113 if wide else 0.942
    doorpos = [offset - doorwidth / 2, offset + doorwidth / 2]
    s = dict(
        id=id,
        asset=name,
        kind="complex",
        status="trial",
        freeze=True,
        layout="burg",
        new_plot=True,
        street_card=6,
        previous=id,
        plot=inside.tolist(),
        origin=[*origin, float(soil.height(origin))],
        street=(origin - axis[:, 1] * 1.6).tolist(),
        corners=corners.tolist(),
        outline=points.tolist(),
        replaces=["SM_" + id],
        anchors=["ANCHOR_place__tailor"] if wide else [],
        years=years,
        trade="tailor" if wide else "strapmaker",
        means=2,
        seed=3008 if wide else 3006,
        smoke="hood",
        roof="tile",
        base="stone",
        frame_type="storeyed",
        jetty=0.0,
        front="gable",
        floors=1 + len(layers),
        eave=h,
        datum=layers[0],
        floors_at=layers,
        ridge=ridge,
        pitch=(ridge - h) / (width * 0.5),
        hip=0,
        kink=[1.53, 40.0] if wide else [0.45, 38.0],
        posts=frames,
        lights=FRONTS[name],
        loft=TRUSS if wide else [],
        alley=[] if wide else ALLEY,
        offset=offset,
        entry=doorpos,
        entry_type="single",
        door=dict(path=[None, None], width=doorwidth, edge=0),
        oak_finish="natural" if wide else "silver_grey",
        house_tone=0.584 if wide else -0.73,
        finish="broad",
        evidence="H01 PDF 22, H25, обмер 04.01.2023. Около 1500 B, оси C, комнаты, год основания, отделка и товар F.",
        divergence="LAD 101400301 допускает фахверк до основания. Каменный низ принят по H01."
        if wide
        else "Башенка поздняя. Подкосы по фото, их год не установлен.",
    )
    old = json.loads((Path(__file__).parent / "plots.json").read_text())
    if any(p["id"] == id and p["status"] == "accepted" for p in old):
        s["status"] = "accepted"
    entrance(s, axis, Path(os.environ["HOUSE_WORK"]), soil)
    s["rain"] = [
        [x + w * side * 0.5, lo - 0.135, 0.51, 0.12]
        for tier in s["lights"]
        for _, x, w, lo, hi, k in tier
        for side in (-1, 1)
    ]
    return s


def probes(s, out):
    wide = s["asset"] == "BurgAcht"
    x = s["offset"]
    u = -1.944 if wide else 0.162
    r = s["corners"][1][0]
    _, cx, w, lo, hi, _ = s["lights"][0][1]
    a = cx - w * 0.5
    s["relief"] = dict(
        post=[u, 1.53],
        upper=[-2.081 if wide else -0.93, lo + 0.19],
        foot=[-r + 0.18, 0.135],
        plinth=[-r + 0.18, 0.28],
        threshold=[x, s["step"] + 0.033],
        door=[x + 0.109, 1.472],
        doorstop=[s["entry"][1] - 0.012, 1.472],
        edge=[a + 0.009, lo - 0.299],
        core=[a + 0.196, lo - 0.299],
    )
    s["relief"].update(
        {
            "rail.upper": [cx, lo - 0.07],
            "frame.upper": [a + 0.028, lo + 0.37, 0.05],
            "sill.upper": [cx, lo + 0.033],
        }
    )
    with (out / (s["asset"] + "-openings.csv")).open("w") as file:
        writer = csv.writer(file)
        writer.writerow("asset alias role post_x x y z_start side".split())
        writer.writerow([s["asset"], s["id"], "door", u, x + 0.109, 1.472, 0.27, "+Z"])
        for tier in s["lights"]:
            for _, x, w, lo, hi, kind in tier:
                grid = kind in ("vent", "grille")
                point = x - 0.221 * w if not grid else x - w * 0.5 + w * 0.5 / max(1, round(w / 0.205))
                writer.writerow(
                    [
                        s["asset"],
                        s["id"],
                        "grid" if grid else "window",
                        -r + 0.08,
                        point,
                        lo + 0.328,
                        0.042,
                        "+Z",
                    ]
                )


def shop(p, s):
    wide = s["asset"] == "BurgAcht"
    r = s["corners"][1][0]
    a, b = s["entry"]
    head = s["datum"] - 0.11
    sill = 0.985 if wide else 1.068
    lintel = 2.434 if wide else 2.295
    start = -3.504 if wide else -1.464
    finish = 1.786 if wide else 0.055
    cols = [(-2.056, -1.838), (-0.232, -0.014)] if wide else []
    mat = STONE if p.lod < 2 else OAK
    for l, h in [(-r, a), (b, r)]:
        base(p, l, h)
    door(p, a, b, lintel, step=s["step"])
    # Глубокие известняковые простенки и сплошное ложе снизу.
    # Снятые кромки портала, четверть в теле каменной стены. Прямой
    # вертикальный угол бута у проёма породил бы выступающие в дверь угловые камни.
    for i, (l, h) in enumerate([(-r, start), (finish if wide else 0.257, a), (b, r)]):
        if p.lod:
            p.block("pier" + str(i), mat, l, h, 0.36, lintel, 0, 0.48)
            continue
        plane = Plane(p.mesh, "stone", (0, 0, 0), X, Y)
        chamfer = 0.021
        for j, (z, t) in enumerate(zip([0.36, 1.04, 1.71], [1.04, 1.71, lintel])):
            f = -0.013 * (j % 2)
            v = 0.48
            outline = Polygon(
                [
                    (l + chamfer, f),
                    (h - chamfer, f),
                    (h, f + chamfer),
                    (h, v - chamfer),
                    (h - chamfer, v),
                    (l + chamfer, v),
                    (l, v - chamfer),
                    (l, f + chamfer),
                ]
            )
            plane.solid(f"course{i}{j}", mat, outline, -t, -z)
    p.block("skirt", mat, start, finish, 0.36, sill - 0.153, 0, 0.48)
    p.block("plate", OAK, start, finish, sill - 0.153, sill, d("plate"), 0.31)
    if wide:
        # Дубовая перемычка только над торговым проёмом. Дверь
        # перекрывает каменная плита с собственной опорой в кладке.
        l, h = start - 0.272, finish + 0.272
        p.block("lintel", OAK, l, h, lintel, lintel + 0.219, -0.024, 0.35)
        p.block("shoulder", STONE, -r, l, lintel, lintel + 0.219, 0.003, 0.48)
        p.block("keystone", STONE, h, r, lintel, lintel + 0.219, 0.003, 0.48)
    else:
        p.block("lintel", OAK, -r, r, lintel, lintel + 0.219, -0.024, 0.35)
    # Известь поверх глухого пояса кладки, в проёмах остаётся открытый бут.
    if wide and not p.lod:
        for i, (l, h) in enumerate(zip([-r, -1.944, -0.121, 1.861], [-1.944, -0.121, 1.861, r])):
            p.block("spandrel" + str(i), STONE, l, h, lintel + 0.219, head - 0.17, 0.003, 0.38)
    else:
        p.block("spandrel", mat, -r, r, lintel + 0.219, head - 0.17, 0, 0.38)
    p.block("bed", OAK, -r, r, head - 0.17, head, d("plate"), 0.22)
    for i, (u, v) in enumerate(cols):
        p.block("post_" + str(i), OAK, u, v, sill, lintel, 0, 0.716, grain=(0, 1))
        if not p.lod:
            peg(p, (u + v) * 0.5, lintel + 0.072)
    if not wide:
        # Правый стояк ременной лавки несёт торец ригеля у косяка.
        p.block("post_end", OAK, finish, 0.257, 0.36, lintel, 0, 0.311, grain=(0, 1))
    openings = list(zip([start] + [v for u, v in cols], [u for u, v in cols] + [finish]))
    for j, (l, h) in enumerate(openings):
        kind = "glass" if wide and j == 2 else "counter"
        opening(p, "shop" + str(j), ((l + h) / 2, h - l, kind, 0), sill, lintel, s["trade"])
    if wide:
        # Общая средняя планка двух прилавков на верхней петле.
        q = Plane(p.mesh, "link", p.point(0, lintel - 0.02, -0.01), p.u, -0.96 * p.depth - 0.28 * Z)
        q.block("flap", OAK, cols[0][0] - 0.002, cols[0][1], 0, 0.81, -0.02, 0.024, grain=(0, 1))
    if not p.lod:
        from merchandise import shop_goods

        shop_goods(p, s, sill + 0.068, lintel)


def light(f, p, key, light, z, t, bay=None):
    _, u, w, b, h, kind = light
    a, c = u - w * 0.5, u + w * 0.5
    if bay:
        # От стойки до стойки проходит ригель, торец подкоса
        # доходит до горизонтальной постели. Короткий косяк только
        # между ригелями. Узкая щека целиком выбирается из дерева.
        left, right = bay
        f.beam("rail_low" + key, left, right, b - 0.133, b)
        f.beam("rail_high" + key, left, right, h, h + 0.127)
        f.beam("stud_" + key + "a", max(left, a - 0.094) if a - left > 0.281 else left, a, b, h, True)
        f.beam("stud_" + key + "b", c, min(right, c + 0.094) if right - c > 0.281 else right, b, h, True)
    else:
        f.beam("stud_" + key + "a", a - 0.084, a, z, t, True)
        f.beam("stud_" + key + "b", c, c + 0.084, z, t, True)
        f.beam("rail_low" + key, a, c, b - 0.133, b)
        f.beam("rail_high" + key, a, c, h, h + 0.127)
    f.beam("clear" + key, a, c, b, h, mat=None)
    if p.lod:
        p.block(
            "light" + key,
            BOARD if p.lod == 1 else OAK,
            a,
            c,
            b,
            h,
            0.145 if p.lod == 1 else 0,
            None,
            grain=(0, 1),
            tone=0.73,
        )
        if p.lod == 1 and p.name == "front":
            p.block("sill", OAK, a - 0.035, c + 0.035, b, b + 0.062, d("sill"), 0.145)
            for x in (a, c - 0.067):
                p.block("case", OAK, x, x + 0.067, b + 0.062, h, d("frame"), 0.15, grain=(0, 1))
            p.block("crown", OAK, a + 0.067, c - 0.067, h - 0.069, h, d("frame"), 0.15)
            if w > 0.63:
                p.block(
                    "bar", OAK, u - 0.024, u + 0.024, b + 0.062, h - 0.069, d("bar"), 0.145, grain=(0, 1)
                )
    elif kind == "glass":
        window(p, key, a, c, b, h, None, 2 if w > 0.66 else 1, True)
    else:
        opening(p, key, (u, w, kind, 0), b, h, "")
    return a - 0.084, c + 0.084


def floor_front(p, s, index):
    wide = s["asset"] == "BurgAcht"
    r = s["corners"][1][0]
    z0 = s["floors_at"][index]
    z1 = s["floors_at"][index + 1] - 0.11 if index + 1 < len(s["floors_at"]) else s["eave"]
    deck(p, r, z0, 0, np.linspace(-r + 0.117, r - 0.117, 11 if wide else 6))
    p.block("sole", OAK, -r, r, z0 + 0.11, z0 + 0.265, d("plate"), 0.2)
    p.block("head", OAK, -r, r, z1 - 0.184, z1, d("plate"), 0.2)
    z, t = z0 + 0.265, z1 - 0.184
    f = Frame(p if p.lod == 2 else wall(p), box(-r, z, r, t))
    f.plane.inner_lime = z
    f.plane.keep_back = ("post_", "lap_")
    for j, (a, b) in enumerate(s["posts"]):
        f.beam("post_" + str(j), a, b, z, t, True)
        if not p.lod:
            for y in [z - 0.069, t + 0.081]:
                peg(p, (a + b) * 0.5, y)
    for j, spec in enumerate(s["lights"][index]):
        a, b = s["posts"][j][1], s["posts"][j + 1][0]
        light(f, p, str(j), spec, z, t, (a, b))
        lo, hi = spec[3:5]
        if not wide and j in (0, 2):
            sign = 1 if j == 0 else -1
            base_x = a if j == 0 else b
            for k, (bottom, top) in enumerate([(z, lo - 0.133), (hi + 0.127, t)]):
                if top - bottom < 0.18:
                    continue
                cell = box(a, bottom, b, top)
                arm = min((b - a) * 0.52, 0.357)
                f.brace(
                    f"lap_{j}{k}",
                    cell,
                    (base_x, bottom if k == 0 else top),
                    (base_x + arm * sign, top if k == 0 else bottom),
                    0.109,
                )
        if wide and j in (0, 1, 3):
            start, end = (a, a + 0.642) if j == 0 else (b, b - 0.771)
            f.brace(
                "lap_sill" + str(j), box(a, z, b, lo - 0.133), (start, z + 0.04), (end, lo - 0.133), 0.126
            )
    f.close()


def plain(p, a, b, s, alley=False):
    """Перекрытия проходят с одной и той же отметкой на все четыре стены."""
    levels = s["floors_at"]
    lod = p.lod
    mat = STONE if lod < 2 else OAK
    back = 0.20
    # В переулке каменная стена остаётся только под первым из двух открытых каркасов.
    p.block("ground", mat, a, b, -1.56, levels[0] - 0.086, 0.001, back)
    if alley and not lod:
        p.block("base", STONE, a, b, -0.064, 0.316, -0.057, 0)
        for i in range(5):
            p.block(
                "bond" + str(i),
                STONE,
                0.05,
                0.51 + 0.212 * (i % 2),
                0.34 + i * 0.493,
                0.827 + i * 0.493,
                -0.038,
                -0.002,
            )
    for j, floor in enumerate(levels):
        z = floor + 0.256
        end = levels[j + 1] - 0.11 if j + 1 < len(levels) else s["eave"]
        t = end - 0.178
        p.block("tie" + str(j), OAK, a - 0.002, b + 0.002, floor - 0.119, z + 0.013, -0.024, back)
        p.block("wallplate" + str(j), OAK, a - 0.002, b + 0.002, t - 0.013, end + 0.009, -0.02, back)
        if alley and lod < 2:
            f = Frame(p if lod else wall(p), box(a, z, b, t))
            f.plane.inner_lime = z
            f.plane.keep_back = ("post_", "lap_")
            posts = [
                (a, 0.236),
                (0.986, 1.166),
                (2.556, 2.702),
                (4.16, 4.32),
                (6.34, 6.53),
                (8.64, 8.805),
                (10.58, 10.741),
                (b - 0.18, b),
            ]
            for k, (l, h) in enumerate(posts):
                f.beam(f"post_{k}", l, h, z, t, True)
            for k, light_info in enumerate(s["alley"][j]):
                jbay = 0 if k == 0 else 2
                light(f, p, str(k), light_info, z, t, (posts[jbay][1], posts[jbay + 1][0]))
            for k, ((_, u), (v, _)) in enumerate(zip(posts, posts[1:])):
                if k == 0 or k == 2 and j:
                    continue
                center = z + 0.686
                f.beam(f"rail_{k}", u, v, center - 0.061, center + 0.061)
                if k in (1, 6):
                    f.brace(
                        f"lap_{k}",
                        box(u, z, v, t),
                        (u if k == 1 else v, z + 0.11),
                        (v if k == 1 else u, t - 0.11),
                        0.143,
                    )
                    f.cross(f"lap_{k}", f"rail_{k}")
            f.close()
            continue
        n = max(2, int(np.ceil((b - a) / 3.31)))
        # На длинном косом возврате задняя грань головного бруса
        # заходит за верх поля. Его низ закрывает саму четверть.
        if lod and s["asset"] == "BurgSechs" and p.name != "yard":
            p.block("seat", OAK, a, b, t - 0.136, t + 0.082, 0.104, None)
        left = a
        for k, x in enumerate(np.linspace(a, b, n + 1)[1:]):
            right = x if k == n - 1 else x - 0.082
            p.block(
                "wash" + str(k),
                LIME,
                left,
                right if k == n - 1 else x - 0.007,
                z - 0.018,
                t + 0.018,
                0.014,
                None,
            )
            left = x + 0.007
            if k < n - 1:
                p.block(
                    "post_" + str(k),
                    OAK,
                    right,
                    x + 0.082,
                    z - 0.004,
                    t + 0.004,
                    0,
                    0.065 if not lod else None,
                    grain=(0, 1),
                )


def profile(s):
    """Нижняя грань кровли. Грани перелома общие для стропила, заполнения и свеса."""
    radius = s["corners"][1][0]
    distance, angle = s["kink"]
    x = radius - distance
    lo = s["eave"]
    knee = lo + distance * tan(radians(angle))
    return [(0, s["ridge"] - 0.142), (x, knee), (radius, lo)]


def gable(p, s, rear=False):
    wide = s["asset"] == "BurgAcht"
    (_, peak), (k, h), (r, e) = profile(s)
    shape = Polygon([(-r, e), (-k, h), (0, peak), (k, h), (r, e)])
    if rear:
        p.solid("boards", OAK if p.lod else BOARD, shape, 0, 0.166, (0, 1))
        return
    f = Frame(p if p.lod == 2 or p.lod and not wide else wall(p), shape)
    slope = (peak - h) / k
    apex = peak - 0.123 * hypot(1, slope)
    v = (h - e) / (r - k)
    foot = r - 0.123 * hypot(1, v) / v
    joint = (apex - e - v * foot) / (slope - v)
    knee = apex - joint * slope
    for sign in (-1, 1):
        f.add(
            "post_rafter" + str(sign),
            Polygon(
                [(sign * r, e), (sign * k, h), (0, peak), (0, apex), (sign * joint, knee), (sign * foot, e)]
            ),
            (sign, -slope),
        )
    inside = Polygon([(-foot, e), (-joint, knee), (0, apex), (joint, knee), (foot, e)])

    def beam(key, lo, hi):
        f.add("plate_" + key, inside.intersection(box(-r, lo, r, hi)))

    if wide:
        # Два малых складских окна над плитой, над ними одиночный продух.
        for key, z in enumerate([7.634, 9.174, 10.237]):
            beam(str(key), z, z + 0.131)
        for j, (z, t) in enumerate([(e, 7.634), (7.765, 9.174), (9.305, 10.237)]):
            f.beam("post_centre" + str(j), -0.076, 0.076, z, t, True)
            low = inside.intersection(box(-r, z, r, t))
            if j == 1:
                for idx, w in enumerate(s["loft"][:2]):
                    light(f, p, str(idx), w, z, t)
            else:
                for sign in (-1, 1):
                    work = low.intersection(box(0.076 if sign > 0 else -r, z, r if sign > 0 else -0.076, t))
                    l, h0 = (2.91, 1.977) if not j else (0.943, 0.18)
                    f.brace(
                        f"lap_{sign}_{j}", work, (sign * l, z), (sign * h0, t), 0.119 if not j else 0.097
                    )
        _, x, w, lo, hi, kind = s["loft"][2]
        a, b = x - w / 2, x + w / 2
        f.beam("vent", a, b, lo, hi, mat=None)
        opening(p, "air", (x, w, kind, 0), lo, hi, "")
    else:
        beam("high", e + 0.693, e + 0.833)
        f.beam("post_peak", -0.069, 0.069, e, e + 0.693, True)
        for i in (-1, 1):
            work = inside.intersection(box(0.069 if i > 0 else -r, e, r if i > 0 else -0.069, e + 0.693))
            f.brace("lap_peak" + str(i), work, (i * 0.97, e), (i * 0.266, e + 0.693), 0.113)
    f.close()


def roof(m, s, depth):
    run = profile(s)
    first, last = -0.347, depth + 0.193
    wide = s["asset"] == "BurgAcht"
    for sign in (-1, 1):
        # Впритык к соседу короткий край черепицы, у переулка длиннее.
        drip = -0.086 if (wide and sign > 0) else 0.012 if (not wide and sign < 0) else 0.247
        for j, ((x, h), (u, z)) in enumerate(zip(run, run[1:])):
            slope = (h - z) / (u - x)
            end = u + drip if j else u
            low = h - slope * (end - x)
            coords = np.array(
                [
                    (sign * x, first, h),
                    (sign * end, first, low),
                    (sign * end, last, low),
                    (sign * x, last, h),
                ]
            )[::sign]
            if j and drip < 0:
                # На общей стене нижняя черепица упирается в дубовый
                # пристенный брус. Толщина бруса закрывает край ската.
                Plane(m, "abutment", (0, 0, 0), Y).block(
                    "plate", OAK, first, last, z - 0.032, low + 0.031, -u + 0.004, -end + 0.052
                )
            skin = coords + 0.142 * Z
            m.face("tiles", TILE, skin, sign * Y)
            m.face("underside", OAK, coords[::-1], sign * Y)
            for a, b, c, d1 in zip(coords, np.roll(coords, -1, axis=0), skin, np.roll(skin, -1, axis=0)):
                if a[1] == b[1] or a[0] == b[0] == sign * end and j:
                    m.face("fold", TILE, [a, b, d1, c], sign * Y)
            if m.lod == 2:
                continue
            for y in (first + 0.079, last - 0.054):
                p = Plane(m, "verge", (0, y, 0), X)
                p.solid(
                    str(j),
                    OAK,
                    Polygon(
                        [(sign * x, h), (sign * end, low), (sign * end, low - 0.146), (sign * x, h - 0.146)]
                    ),
                    -0.048,
                    0.048,
                    (sign, -slope),
                )
            if not m.lod and j and drip > 0.2:
                for y in np.arange(0.23, depth - 0.08, 0.79):
                    p = Plane(m, "heel", (0, y, 0), X)
                    p.solid(
                        "heel",
                        OAK,
                        Polygon(
                            [
                                (sign * u, z),
                                (sign * end, low),
                                (sign * end, low - 0.134),
                                (sign * u, z - 0.134),
                            ]
                        ),
                        -0.068,
                        0.068,
                        (sign, -slope),
                    )
    if m.lod < 2:
        # Колпак дымника на наружной стороне ската над печью.
        sign = 1 if wide else -1
        y = 3.4 if wide else 3.2
        p = Plane(m, "hood", (0, y, 0), X)
        x = sign * (0.984 if wide else 0.569)
        z = s["ridge"] - (0.536 if wide else 0.076)
        p.block("shaft", BOARD, x - 0.18, x + 0.18, z - 1.42, z + 0.38, -0.246, 0.246, grain=(0, 1))
        p.block("throat", OAK, x - 0.212, x + 0.212, z + 0.38, z + 0.55, -0.261, 0.261, tone=0.71)
        p.solid(
            "hood",
            BOARD,
            Polygon([(x - 0.32, z + 0.544), (x, z + 0.787), (x + 0.32, z + 0.544)]),
            -0.351,
            0.351,
        )


def far_front(p, s):
    r = s["corners"][1][0]
    a, b = s["entry"]
    z = s["datum"]
    p.block("stone", OAK, -r, r, -1.56, z - 0.105, 0, 0.2)
    for i, lights in enumerate(s["lights"]):
        low = s["floors_at"][i] - 0.11
        high = s["floors_at"][i + 1] - 0.11 if i + 1 < len(s["floors_at"]) else s["eave"]
        p.block("tie", OAK, -r, r, low, low + 0.385, -0.004, None)
        p.block("cap", OAK, -r, r, high - 0.19, high + 0.006, -0.007, None)

        p.block("inner", LIME, -r, r, low, high, 0.106, None)
        f = Frame(p, box(-r, low + 0.38, r, high - 0.186))
        for j, (x, u) in enumerate(s["posts"]):
            f.beam("post_" + str(j), x, u, low + 0.38, high - 0.186, True)
        for j, (_, x, w, lo, hi, kind) in enumerate(lights):
            f.beam("window" + str(j), x - w * 0.5, x + w * 0.5, lo, hi)
        # Окна остаются в тех же осях и на дальнем плане.
        f.close()


def build_pair(m, s, corners):
    m.joinery = 1.106
    m.broad = True
    m.rain = s["rain"]
    m.lime_age = (1513 - s["years"].get("lime", s["years"]["alteration"])) * 0.019
    r, depth = corners[1, 0], corners[2:, 1].mean()
    p = Plane(m, "front", (0, 0, 0), X)
    m.quoin_radius = r
    m.part = "Shop"
    if m.lod == 2:
        far_front(p, s)
    else:
        shop(p, s)
        m.part = "Rooms"
        for i in range(len(s["lights"])):
            floor_front(p, s, i)
    m.part = "Gable"
    m.omit_hidden = False
    gable(p, s)
    m.omit_hidden = m.lod == 1
    m.part = "Yard"
    y = Plane(m, "yard", (0, depth, 0), -X)
    plain(y, -r, r, s)
    gable(y, s, True)
    m.part = "Return"
    plain(Plane(m, "east", (-r, 0, 0), -Y), -depth, 0.0 if m.lod == 2 else -0.159, s)
    m.part = "West"
    plain(
        Plane(m, "alley", (r, 0, 0), Y), 0.0 if m.lod == 2 else 0.147, depth, s, s["asset"] == "BurgSechs"
    )
    m.part = "Roof"
    roof(m, s, depth)
    fit(m, corners, False, "straight" if m.lod and s["asset"] == "BurgSechs" else "stone_portal")
