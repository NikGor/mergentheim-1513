"""Принадлежности дворов. Отдельно стоящие предметы берутся из Geraete."""

import numpy as np
from section import Plane, X, Y, Z, OAK, STONE, BOARD, IRON, Polygon
from bench_finish import ring


def bar(m, a, b, radius, material=OAK, n=6, tip=None):
    a, b = np.array(a), np.array(b)
    axis = b - a
    axis = axis / np.linalg.norm(axis)
    u = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    angles = np.arange(n) * np.pi * 2 / n
    offsets = np.cos(angles[:, None]) * u + np.sin(angles[:, None]) * v
    low, high = a + radius * offsets, b + (tip if tip else radius) * offsets
    for j in range(n):
        m.face("rod", material, [low[j - 1], low[j], high[j], high[j - 1]], axis)
    m.face("end", material, low[::-1], axis)
    m.face("end", material, high, axis)


def sprig(m, at, angle, d, cell, turn):
    """Карточка кисти. Угол и разворот независимы, стебель начинается внизу."""
    part = m.part
    m.part = f"Leaf{cell}"
    side = X * np.cos(turn) + Y * np.sin(turn)
    u = side * np.cos(angle) - Z * np.sin(angle)
    v = Z * np.cos(angle) + side * np.sin(angle)
    a = at - u * d / 2
    b = a + u * d
    m.face("shoot", "Foliage", [a, b, b + v * d, a + v * d], u)
    m.part = part


def atlas(path, lod, web_uv):
    if lod == 2:
        return
    data = dict(np.load(path))
    part = data["part"]
    mat = data["mat"]
    for cell in [0, 1, 6, 8, 9]:
        mask = part == f"Leaf{cell}"
        if not mask.any():
            continue
        # Смежные треугольники одной ветви делят одну ячейку, без повторов текстуры.
        assert mask.sum() % 2 == 0
        x = (cell % 4) / 4 + 0.005
        if cell == 9:
            x += 1.0
        y = 1 - (cell // 4 + 1) / 4 + 0.005
        data["Metres"][mask] = np.tile(
            np.array([[[0, 0], [1, 0], [1, 1]], [[0, 0], [1, 1], [0, 1]]]) * 0.24 + [x, y],
            (mask.sum() // 2, 1, 1),
        )
        data["Wear"][mask] = [0, 0, 0, 0.24]
        # Летний тон зелени из общего шейдера прибрежных растений.
        # После экспорта Blender отражает вторую координату Piece.
        data["Piece"][mask] = [0.83 if cell != 9 else 1.17, 4.41]
        if path.stem.startswith("Midwife"):
            # Предельная сухость летней шкалы. Разные связки сушатся разное время.
            data["Piece"][mask] = {0: (.704, 4.96), 1: (.69, 4.99), 6: (.743, 4.875)}[cell]
    if web_uv:
        data["Metres"][mat == "Sign"] = np.asarray(web_uv)
    for dye, start, soot in [("Woad", 48, 0.28), ("Madder", 304, 0.57)]:
        pick = part == dye
        if not np.any(pick):
            continue
        # У ткача отдельная пара выцветших красок, сдвинутая
        # в атласе на 512 пикселей. Остальные два квадрата не трогаем.
        if path.stem.startswith("Weaver"):
            start += 512
        uv = data["Metres"][pick]
        data["Metres"][pick] = ([start + 2, 1906] + 124 * uv) / 2048
        x, y, z = data["xyz"][pick].transpose(2, 0, 1)
        bath = 0.052 * np.sin(12*x + 3*z) + 0.048*np.cos(23*x - 4*z) + 0.038*np.sin(26*z + 7*x)
        data["Wear"][pick, :, 1] = np.clip(soot + bath + 0.215*np.tanh(21*(y+.554)),.02,.918)
        data["Wear"][pick, :, 3] = 0.40 + 0.22*np.sin(6*x-z)
    heat = part == "Copper"
    if np.any(heat):
        z = data["xyz"][heat, :, 2]
        data["Wear"][heat, :, 1] = np.interp(z, [0.76, 0.94, 1.235, 1.51], [0.72, 0.35, 0.08, 0.19])
    data["Wear"][part == "Ash", :, 1] = 0.90
    # Волокна рога идут вдоль хребта. У каждого бока отдельная
    # метрическая развёртка от середины, без скачка через границу полосы.
    for index, name in enumerate(("LeftSkin", "RightSkin")):
        pick = part == name
        if not np.any(pick):
            continue
        regions = data["xyz"][pick]
        center = [1.019, 2.508][index]
        sign = np.where(regions[:, :, 0].mean(1) < center, -1.0, 1.0)
        uv = data["Metres"][pick]
        uv[:, :, 0] = (uv[:, :, 0] - center) * sign[:, None] + [0.349, 0.208][index]
        data["Metres"][pick] = uv
        data["Wear"][pick, :, 1] = [0.092, 0.173][index]
    data["Metres"][part == "DrySkin", :, 0] += 0.475
    data["Wear"][part == "DrySkin", :, 1] = 0.49
    np.savez(path, **data)


def hatch(p, x, width, reach):
    m = p.mesh
    m.part = "Cellar"
    a, b = x - width * 0.5, x + width * 0.5
    for k in (a, b - 0.106):
        q = Plane(m, "kerb", p.point(k + 0.106, 0, 0), p.depth)
        q.solid(
            "wall",
            STONE,
            Polygon([(-reach, -0.186), (0.012, -0.186), (0.012, 1.053), (-reach, 0.169)]),
            0,
            0.106,
        )
    p.block("low", STONE, a, b, -0.172, 0.152, -reach, -reach + 0.123)
    run = p.depth * reach + Z * 0.884
    span = np.linalg.norm(run)
    lid = Plane(m, "lid", p.point(x, 0.161, -reach), p.u, run / span)
    lid.block("back", BOARD, -width / 2, width / 2, 0, span, 0.012, 0.082, grain=(0, 1))
    if m.lod == 2:
        return
    for j in range(8):
        u = (j / 8 - 0.5) * width
        lid.block(
            "board" + str(j),
            BOARD,
            u + 0.003,
            u + width / 8 - 0.003,
            -0.014,
            span,
            -0.023 - (j % 3) * 0.003,
            0.014,
            grain=(0, 1),
        )
    for sign in (-1, 1):
        for z in (0.229, span - 0.236):
            u, v = sorted([sign * (width / 2 - 0.022), sign * 0.129])
            lid.block("strap", IRON, u, v, z, z + 0.056, -0.045, -0.022)
            if not m.lod:
                for pos in np.linspace(u + 0.056, v - 0.056, 4):
                    lid.block("clout", IRON, pos - 0.011, pos + 0.011, z + 0.018, z + 0.039, -0.057, -0.044)
        ring(lid, "handle", sign * 0.126, span / 2, 0.081, 0.014, -0.079, 0.024, IRON, 12)
        lid.block(
            "hold",
            IRON,
            sign * 0.126 - 0.021,
            sign * 0.126 + 0.021,
            span / 2 + 0.055,
            span / 2 + 0.123,
            -0.087,
            -0.017,
        )


def winery(p):
    m = p.mesh
    hatch(p, -2.86, 1.544, 1.153)
    if m.lod == 2:
        return
    m.part = "Vine"
    # По нижним сучкам старой лозы набраны молодые боковые побеги.
    rng = np.random.default_rng(237)
    for z in (2.43, 2.833):
        bar(m, [1.554, -0.108, z], [3.96, -0.108, z], 0.024, BOARD)
    points = [
        [1.658, -0.295, -0.35],
        [1.726, -0.269, 0.64],
        [1.633, -0.236, 1.087],
        [1.794, -0.211, 1.49],
        [1.803, -0.155, 1.969],
        [1.874, -0.142, 2.32],
        [2.358, -0.155, 2.59],
        [3.051, -0.169, 2.713],
        [3.77, -0.188, 2.706],
    ]
    for j, (a, b) in enumerate(zip(points, points[1:])):
        bar(m, a, b, 0.073 - 0.0061 * j, OAK, 7, tip=0.067 - 0.0061 * j)
    for j in range(19 if not m.lod else 11):
        t = j / (18 if not m.lod else 10)
        root = np.array([1.832 + 1.89 * t, -0.175, 2.315 + min(t * 1.12, 0.393)])
        stem = root + [rng.uniform(-0.305, 0.23), rng.uniform(-0.29, -0.073), rng.uniform(-0.19, 0.33)]
        bar(m, root, stem, 0.014, BOARD, 4, tip=0.007)
        sprig(m, stem, rng.uniform(-1.54, 1.65), rng.uniform(0.327, 0.515), 9, rng.uniform(-0.91, 0.84))
        if not m.lod:
            for k in range(1):
                sprig(
                    m,
                    stem + [0.061 * k, -0.045 * k, -0.05 * k],
                    rng.uniform(-3.1, 3.1),
                    rng.uniform(0.135, 0.34),
                    8,
                    rng.uniform(-1.2, 1.21),
                )


def turned(m, x, y, profile, mat, n):
    t = np.arange(n) * 2 * np.pi / n
    rings = [np.column_stack((x + r * np.cos(t), y + r * np.sin(t), np.full(n, z))) for r, z in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            m.face("hoop", mat, [a[i - 1], a[i], b[i], b[i - 1]], a[i] - a[i - 1])
    return rings[-1]


def brewery(p):
    m = p.mesh
    m.part = "Stove"
    p.block("plinth", STONE, 1.164, 2.925, -1.56, 0.099, 0.009, 1.654)
    for a, b in [(1.168, 1.836), (2.324, 2.922)]:
        p.block("bed", STONE, a, b, 0.099, 0.871, 0.009, 1.638)
    p.block("bed", STONE, 1.836, 2.324, 0.57, 0.871, 0.009, 1.638)
    p.block("stop", STONE, 1.836, 2.324, 0.099, 0.57, 0.739, 1.63)
    if m.lod == 2:
        return
    m.part = "Ash"
    p.block("arch", IRON, 1.778, 2.382, 0.51, 0.624, -0.035, 0.112)
    p.block("soot", STONE, 1.834, 2.328, 0.099, 0.57, 0.689, 0.739)
    for j in range(7):
        x = 1.899 + 0.056 * j
        bar(m, [x, 0.098 + (j % 3) * 0.12, 0.134], [x - 0.014, 0.699, 0.176], 0.032, BOARD, 5)
    m.part = "Copper"
    # Открытый варочный котёл. Завальцованный край и заклёпки удерживают обечайку.
    n = 36 if not m.lod else 14
    lip = turned(
        m,
        2.08,
        0.731,
        [
            (0.506, 0.861),
            (0.615, 0.918),
            (0.668, 1.107),
            (0.69, 1.438),
            (0.721, 1.461),
            (0.72, 1.509),
            (0.672, 1.514),
            (0.656, 1.473),
            (0.635, 1.109),
            (0.601, 1.073),
        ],
        "Brass",
        n,
    )
    m.face("wort", "Brass", lip, X)
    for z, r in [(1.085, 0.662), (1.392, 0.687)]:
        turned(
            m,
            2.08,
            0.731,
            [(r, z), (r + 0.018, z + 0.006), (r + 0.02, z + 0.027), (r, z + 0.031)],
            "Brass",
            n,
        )
    if not m.lod:
        for t in np.linspace(np.pi, 2 * np.pi, 22):
            v = np.array([np.cos(t), np.sin(t), 0])
            c = np.array([2.08, 0.731, 1.406])
            bar(m, c + v * 0.697, c + v * 0.721, 0.013, "Brass")
    for x in (1.358, 2.802):
        ring(p, "ear", x, 1.282, 0.137, 0.03, 0.585, 0.042, IRON, 14)
    # Тёмный дымосборник уходит в основание дымохода.
    m.part = "Ash"
    for j in range(3):
        q = 0.137 * j
        p.block(
            "hood" + str(j),
            STONE,
            1.243 + q,
            2.916 - q,
            1.987 + j * 0.135,
            2.122 + j * 0.135,
            0.069 + q,
            1.607 - q,
        )
    m.part = "Bucket"
    turned(
        m, 0.457, -0.377, [(0.255, -0.043), (0.306, 0.672), (0.278, 0.674), (0.254, 0.093)], BOARD, n // 2
    )
    for z, r in [(0.107, 0.273), (0.538, 0.309)]:
        turned(m, 0.457, -0.377, [(r, z), (r, z + 0.046)], IRON, n // 2)
    water = turned(m, 0.457, -0.377, [(0.284, 0.555)], "Water", n // 2)
    m.face("water", "Water" if not m.lod else IRON, water, X)
    bar(m, [0.169, -0.377, 0.669], [0.745, -0.377, 0.669], 0.019, BOARD)
    # Венок на косяках под выносом. Пучок на конце шеста из той же приглушённой зелени.
    m.part = "Garland"
    bar(m, [-.64,.01,2.731], [-.64,-1.236,2.84], .036, BOARD, 7)
    for j in range(15 if not m.lod else 7):
        a = j * 2.39
        stem = np.array([-.64+.056*np.sin(a), -1.145+.063*np.cos(a), 2.723])
        bar(m, [-.64,-1.145,2.84], stem, .009, OAK, 4)
        sprig(m,stem, np.pi+.31*np.sin(a), .322+.031*(j%4), (0,1,6)[j%3], a)
    ring(p, "withe", -0.64, 2.479, 0.343, 0.061, -0.22, 0.058, BOARD, n)
    for j in range(n):
        t = j * 2 * np.pi / n
        center = np.array([-0.64 + 0.291 * np.cos(t), -0.224 - 0.032 * (j % 3), 2.479 + 0.291 * np.sin(t)])
        sprig(
            m,
            center,
            np.pi / 2 - t + 0.395,
            0.272 + (j % 4) * 0.025,
            [1, 6, 0][j % 3],
            0.38 * np.sin(2.31 * j),
        )
    if not m.lod:
        m.part = "Stack"
        rng = np.random.default_rng(166)
        for k in range(7):
            for j in range(5 - (k % 2)):
                x = 3.244 + j * 0.143 + (k % 2) * 0.064
                upper = 0.051 + k * 0.119
                bar(
                    m,
                    [x, -rng.uniform(0.39, 0.65), upper],
                    [x, 0.007, upper],
                    rng.uniform(0.066, 0.082),
                    "SplitWood",
                    5,
                )


def skin(p, index, loft):
    m = p.mesh
    m.part = "DrySkin" if loft else ["LeftSkin", "RightSkin"][index]
    # Сырая шкура натянута за лапы, плечи и огузок. Два контура
    # различаются пропорциями и положением мест крепления.
    w = 0.405 if loft else [0.558, 0.528][index]
    h = 0.328 if loft else [0.771, 0.827][index]
    left = [
        (0.192, 1),
        (0.24, 0.918),
        (0.219, 0.797),
        (0.417, 0.718),
        (0.909, 0.953),
        (0.938, 0.81),
        (0.706, 0.58),
        (0.692, 0.48),
        (0.829, 0.28),
        (0.896, 0.109),
        (0.862, -0.18),
        (0.723, -0.41),
        (0.773, -0.611),
        (0.966, -0.913),
        (0.871, -0.948),
        (0.49, -0.766),
        (0.264, -0.803),
        (0.161, -0.889),
        (0.065, -0.848),
    ]
    points = []
    rng = np.random.default_rng(349 + index + int(loft) * 42)
    for sign in (-1, 1):
        for j, (x, z) in enumerate(left if sign < 0 else reversed(left)):
            points.append((sign * w * x * rng.uniform(0.935, 1.04), h * z * rng.uniform(0.963, 1.009)))
    poly = Polygon(points)
    # Оба бока расходятся от хребта. До рамы остаётся место под шнур.
    from shapely import box

    for side in (-1, 1):
        half = poly.intersection(box(min(0, side), -1, max(0, side), 1))
        p.solid("vellum", "Horn", half, -0.022, 0.0, grain=(1, 0))
    if m.lod or loft:
        return
    m.part = "Cord"
    for k in (0, 4, 6, 9, 10, 13, 16, 18):
        for sign in [-1, 1]:
            x, z = points[k if sign < 0 else -k - 1]
            endx, endz = sign * 0.669, z * 1.04
            if k in [0, 4, 13, 16, 18]:
                endx = x * 1.098
                endz = 0.941 if k <= 4 else -0.919
            a = p.point(x * 0.968, z * 0.976, -0.031)
            b = p.point(endx, endz, -0.055)
            c = p.point(endx, endz, 0.049)
            bar(m, a, b, 0.009, "Rope", 5)
            bar(m, b, c, 0.011, "Rope", 5)
            bar(m, c, p.point(x * 0.973, z * 0.966, -0.012), 0.008, "Rope", 4)
            bar(m, a, p.point(x * 0.965, z * 0.968, -0.002), 0.014, "Rope", 6)


def drying(p, loft):
    m = p.mesh
    if m.lod == 2:
        return
    if loft:
        bar(m, [-3.423, 0.291, 6.937], [3.423, 0.291, 6.937], 0.035, BOARD)
        for i, x in enumerate(np.linspace(-2.862, 2.862, 6)):
            if i == 2:
                continue
            q = Plane(m, "air" + str(i), (x, 0.286, 6.591), [X, Y * 0.12 + X][i % 2])
            skin(q, i, True)
        return
    for i, x in enumerate([1.019, 2.508]):
        # Малая рама прислонена к стене, нижние концовки входят в землю.
        up = np.array([0, 0.156 + 0.026 * i, 0.987])
        up /= np.linalg.norm(up)
        q = Plane(m, "rack" + str(i), (x, -0.278, 1.027), X, up)
        m.part = "Rack"
        for t in [-1, 1]:
            a, b = q.point(t * 0.669, -1.105, 0), q.point(t * 0.669, 1.027, 0)
            bar(m, a, b, 0.046, OAK, 7)
        for z in [-0.919, 0.941]:
            bar(m, q.point(-0.725, z, -0.012), q.point(0.725, z, -0.012), 0.043, BOARD, 7)
        skin(q, i, False)
    # Кора для дубления у отдельной жерди, вынесенной из Geraete.
    m.part = "Bark"
    rng = np.random.default_rng(360)
    for j in range(19 if not m.lod else 6):
        x = rng.uniform(-3.13, -1.887)
        y = rng.uniform(-0.635, -0.432)
        h = rng.uniform(0.473, 1.12)
        bar(
            m,
            [x, y, -0.022],
            [x + rng.uniform(-0.081, 0.093), y + 0.219, h],
            0.048,
            "Bark" if not m.lod else OAK,
            5,
            tip=0.038,
        )


def web(m, dye, left, right, y, z, drop, seed, material="Sign"):
    # Две юбки одного полотнища и изгиб на круглой жерди.
    # Координаты атласа непрерывны через гребень каждого сгиба.
    m.part = dye
    n = 48 if not m.lod else 16
    k = 10 if not m.lod else 4
    theta = np.linspace(0, np.pi, 9 if not m.lod else 5)
    fall = np.linspace(0, 1, k + 1)[1:]
    path = (
        [(0.064, t * (drop - 0.164), t) for t in fall[::-1]]
        + [(0.064 * np.cos(a), -0.064 * np.sin(a), 0) for a in theta]
        + [(-0.064, t * drop, t) for t in fall]
    )
    rows = []
    for i, (off, h, t) in enumerate(path):
        row = []
        for u in np.linspace(0, 1, n + 1):
            # Мягкие складки от двух точек опоры. Вдоль кромки
            # меняется глубина, высота меняется лишь от веса ткани.
            phase = (13.7 + .28*seed)*u + seed + .44*t + .39*np.sin(7*u+seed)
            fold = np.sin(phase) + .21*np.sin(2*phase+.3) + .36*np.sin(7*u-seed)
            length = h + .028*np.sin(np.pi*u)**2 + .012*u*np.sin(seed)
            sweep = off + (.009+.066*np.sqrt(t))*fold - .022*t
            x = left + (right-left)*u + t*(.019*np.sin(seed)+.014*np.cos(8*u+seed))
            row.append((np.array([x, y+sweep, z-length]), [u, i/(len(path)-1)]))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(n):
            quad = [a[j], a[j + 1], b[j + 1], b[j]]
            for face in (quad[::-1], quad):
                xyz, uv = zip(*face)
                # Оборот лежит на изнанке основы. Тонкий слой даёт
                # собственную тень на сгибе и отдельную нормаль.
                xyz = np.array(xyz)
                if face is quad:
                    # Толщина направлена внутрь сгиба и не пересекает лицевую юбку.
                    xyz[:, 1] -= .004 * np.clip((np.array(uv)[:, 1] * -2 + 1) * 4, -1, 1)
                    xyz[:, 2] -= .004 * np.maximum(0, 1-abs(np.array(uv)[:, 1]-.5)*8)
                m.face("web", material, xyz, X)
                if material == "Sign":
                    m.web_uv.extend(np.array(uv)[[[0, 1, 2], [0, 2, 3]]])


def dyeing(p):
    m = p.mesh
    if m.lod == 2:
        return
    m.part = "Warp"
    for x in [-3.776, -0.848]:
        bar(m, [x, -0.59, -0.068], [x, -0.47, 1.995], 0.052, OAK, 8)
        bar(m, [x, -0.505, 1.664], [x, -0.637, 1.946], 0.026, BOARD)
    bar(m, [-3.948, -0.544, 1.867], [-0.642, -0.544, 1.867], 0.043, BOARD, 8)
    for seed, (dye, x, h, d) in enumerate(
        [
            ("Woad", -3.693, -2.841, 0.971),
            ("Woad", -2.794, -1.938, 1.126),
            ("Madder", -1.889, -0.982, 0.848),
            ("Madder", -0.169, 0.532, 1.086),
            ("Woad", 0.586, 1.231, 0.812),
        ]
    ):
        web(m, dye, x, h, -0.544 if seed < 3 else -0.527, 1.867 if seed < 3 else 1.858, d, seed + 1)
