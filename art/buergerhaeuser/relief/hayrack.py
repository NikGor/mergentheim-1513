"""Сенник во дворе Haus_335. Подавать сено с рук, проезда через двор нет."""

from section import OAK, BOARD, IRON, Frame, Polygon, box, wall, np

LOW, HIGH = 1.045, 3.396
LEFT, RIGHT = -0.113, 2.658
VENT = -1.05


def tests(s, points):
    del points["frame"], points["sill"]
    points["edge"] = [LEFT + 0.006, 0.73]
    points["core"] = [LEFT + 0.21, 0.73]
    points["rail"] = [0.614, LOW - 0.071]
    points["upper"] = [s["width"] * 0.5 - 0.10, s["eave"] - 0.36]


def relief(p, f, shift=0.0, rod_start=0.546):
    """На краю стойки сползла обмазка. Остались прутья между кольями."""
    if p.lod:
        return
    g = Polygon(
        [
            (-1.558, 0.534),
            (-1.558, 0.748),
            (-1.417, 0.764),
            (-1.332, 0.941),
            (-1.289, 1.237),
            (-1.132, 1.162),
            (-1.096, 1.019),
            (-0.98, 0.986),
            (-0.92, 1.026),
            (-0.786, 0.865),
            (-0.642, 0.794),
            (-0.612, 0.667),
            (-0.445, 0.641),
            (-0.396, 0.534),
        ]
    )
    if shift:
        from shapely.affinity import translate

        g = translate(g, xoff=shift)
    f.add("loss", g, mat=None)
    p.solid("earth", OAK, g, 0.074, 0.206, tone=0.7)
    for i, x in enumerate((-1.4, -1.16, -0.92, -0.68, -0.44)):
        x += shift
        cut = g.intersection(box(x - 0.022, 0.534, x + 0.022, 1.34))
        p.solid("stake" + str(i), OAK, cut, 0.041, 0.068, (0, 1), tone=0.85)
    # Спереди и сзади каждого кола планка идёт в противофазе.
    for j in range(13):
        z = rod_start + j * 0.054
        for i in range(6):
            a = shift - 1.64 + i * 0.24
            b = a + 0.24
            r = 0.014 if (j + i) % 2 else -0.014
            strand = Polygon(
                [(a, z - r * 0.45), (b, z + r * 0.45), (b, z + 0.037 + r * 0.45), (a, z + 0.037 - r * 0.45)]
            )
            shape = g.intersection(strand)
            if shape.area < 0.0002:
                continue
            for k, face in enumerate([shape] if shape.geom_type == "Polygon" else shape.geoms):
                if face.area < 0.0002:
                    continue
                pts = []
                for x, y in list(face.exterior.coords)[:-1]:
                    pts.append(p.point(x, y, 0.042 + 1.6 * r * (1 - 2 * (x - a) / 0.24)))
                if not face.exterior.is_ccw:
                    pts.reverse()
                for n in range(1, len(pts) - 1):
                    tri = [pts[0], pts[n], pts[n + 1]]
                    p.mesh.face(f"rod{j}_{i}_{k}", BOARD, tri, p.u + p.depth * (-3.2 * r / 0.24), tone=0.87)


def aperture(p):
    # Две створки. Правая на месте, левая открыта внутрь.
    mid = 1.36
    if p.lod == 2:
        p.block("hatch", OAK, LEFT, RIGHT, LOW, HIGH, 0.001, None, grain=(0, 1), tone=0.7)
        return
    p.block("shadow", OAK if p.lod else "Dark", LEFT, RIGHT, LOW, HIGH, 1.23, None)
    for a, b in [(LEFT - 0.018, LEFT), (RIGHT, RIGHT + 0.018)]:
        p.block("return", OAK, a, b, LOW, HIGH, 0.167, 1.23, grain=(0, 1))
    for z in [LOW - 0.014, HIGH]:
        p.block("return", OAK, LEFT, RIGHT, z, z + 0.014, 0.167, 1.23)
    p.block("leaf", BOARD, mid, RIGHT, LOW, HIGH, 0.133, 0.188, grain=(0, 1))
    p.block("ledge", OAK, LEFT - 0.061, RIGHT + 0.061, LOW - 0.058, LOW, -0.113, 0.23)
    if p.lod:
        p.block("bales", BOARD, LEFT, mid, LOW, LOW + 0.394, 0.529, 0.919)
        return
    for i, x in enumerate(np.linspace(mid, RIGHT, 8)[:-1]):
        p.block(
            "board" + str(i),
            BOARD,
            x + 0.004,
            x + (RIGHT - mid) / 7 - 0.004,
            LOW + 0.009,
            HIGH - 0.009,
            0.107,
            0.136,
            grain=(0, 1),
        )
    for z in (LOW + 0.232, HIGH - 0.241):
        p.block("strap", IRON, mid + 0.32, RIGHT + 0.088, z - 0.022, z + 0.022, 0.09, 0.11)
        p.block("pin", IRON, RIGHT - 0.04, RIGHT + 0.061, z - 0.052, z + 0.052, -0.023, 0.095, grain=(0, 1))
    p.block("wall", BOARD, LEFT + 0.021, LEFT + 0.081, LOW + 0.03, HIGH - 0.017, 0.167, 1.212, grain=(0, 1))
    # Рыхлый край, за ним тёмное пространство сарая.
    outline = [
        (LEFT, LOW),
        (mid, LOW),
        (mid, 1.62),
        (1.205, 1.72),
        (0.873, 1.66),
        (0.41, 1.451),
        (0.149, 1.49),
        (LEFT, 1.401),
    ]
    p.solid("hay", "Straw", Polygon(outline), 0.452, 0.94)
    rng = np.random.default_rng(576)
    for j in range(32):
        x = rng.uniform(0.035, 1.18)
        z = rng.uniform(1.09, 1.296)
        p.solid(
            "strand" + str(j),
            "Straw",
            Polygon([(x, z), (x + 0.016, z + 0.051), (x + rng.uniform(0.085, 0.18), z + 0.238)]),
            rng.uniform(0.181, 0.438),
            None,
        )
    # Сено осыпается прямо под открытой половиной люка. Улица здесь
    # поднимается наружу на 3,4 мм/м и опускается вправо на 3 мм/м.
    for bundle in range(18):
        ledge = bundle < 3
        x0 = (.026, .419, .528)[bundle] if ledge else rng.normal(.61, .38)
        d0 = .045 if ledge else .24 + abs(rng.normal(.128, .189))
        aim = .012 if ledge else rng.uniform(-np.pi, np.pi)
        for j in range(rng.integers(5, 10)):
            angle = aim + rng.normal(0, .036 if ledge else .21)
            dx, dy = np.cos(angle), np.sin(angle)
            length = rng.uniform(.097, .191 if ledge else .281)
            x = x0 + rng.normal(0, .017)
            d = d0 + rng.normal(0, .004 if ledge else .028)
            curve = rng.uniform(-.009, .014) * (.4 if ledge else 1)
            width = rng.uniform(.0015, .0031)
            tone = rng.uniform(.87, 1.21)
            arch = rng.uniform(.003, .009 if ledge else .024)
            for k in range(5):
                t = k / 4
                bend = 4 * t * (1 - t)
                pair = []
                for sign in (-1, 1):
                    v = curve * bend + sign * width * (1 - .63 * t)
                    a = x + dx * t * length - dy * v
                    b = d + dy * t * length + dx * v
                    if ledge:
                        b = np.clip(b, .041, .061)
                        h = .356 - .76 * (b - .04)
                    else:
                        b = max(.109, b)
                        h = .0034 * b - .003 * a
                    pair.append(p.point(a, h + arch * bend + .002 + j * .0004, -b))
                if k:
                    grain = pair[0] - last[0]
                    p.mesh.face(f"spill{bundle}_{j}", "Straw", [*last, *reversed(pair)],
                                grain / np.linalg.norm(grain), tone=tone)
                last = pair
    for x in (-0.122, 2.649):
        p.block("stop", OAK, x - 0.044, x + 0.044, HIGH - 0.28, HIGH, -0.082, 0.041, grain=(0, 1))


def front(p, r, s):
    z, t = 0.534, s["eave"] - 0.18
    a, b = s["entry"]
    f = Frame(p if p.lod == 2 else wall(p), box(-r, z, r, t))
    f.plane.inner_lime = z
    f.plane.keep_back = ("post_", "lap_")
    for j, (u, v) in enumerate(
        [
            (-r, -r + 0.20),
            (a - 0.172, a),
            (b, b + 0.172),
            (LEFT - 0.19, LEFT),
            (RIGHT, RIGHT + 0.21),
            (r - 0.2, r),
        ]
    ):
        f.beam("post_" + str(j), u, v, z, t, True)
    f.beam("door", a, b, z, 2.305, mat=None)
    f.beam("jamb_rail", a, b, 2.305, 2.478)
    f.beam("rail_sill", LEFT, RIGHT, LOW - 0.173, LOW)
    f.beam("bay", LEFT, RIGHT, LOW, HIGH, mat=None)
    f.beam("jamb_rail2", LEFT, RIGHT, HIGH, t)
    f.beam("post_low", 1.14, 1.30, z, LOW - 0.173, True)
    f.beam("rail_tie", b + 0.172, LEFT - 0.19, 1.511, 1.669)
    f.beam("rail_far", RIGHT + 0.21, r - 0.2, 1.122, 1.268)
    f.brace(
        "lap_far", box(RIGHT + 0.21, 1.268, r - 0.2, t), (RIGHT + 0.21, 1.356), (r - 0.2, t - 0.245), 0.142
    )
    f.brace("lap_top", box(a, 2.478, b, t), (a, 2.62), (b, t - 0.192), 0.157)
    for j, x in enumerate([VENT - 0.273, VENT, VENT + 0.283]):
        if p.lod == 2:
            continue
        lo, hi = 2.383, 3.091 - 0.058 * j
        f.beam("slit" + str(j), x - 0.049, x + 0.049, lo, hi, mat=None)
        p.block(
            "air" + str(j),
            "Dark" if not p.lod else OAK,
            x - 0.049,
            x + 0.049,
            lo,
            hi,
            0.157 if p.lod != 2 else 0,
            None,
            grain=(0, 1),
        )
        if p.lod != 2:
            for u in (x - 0.049, x + 0.049):
                p.block("cheek", OAK, u - 0.006, u + 0.006, lo, hi, 0.016, 0.18, grain=(0, 1))
    relief(p, f)
    f.close()
    aperture(p)
