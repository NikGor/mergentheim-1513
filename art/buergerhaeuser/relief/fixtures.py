"""Щиты в границах проходов старого ряда и товар у кромки прилавка."""

from section import Plane, OAK, IRON, Polygon, np


def screens(m, spec):
    # Координаты уже наклонены как участки. Ставим после переноса дворовых углов.
    m.part = "Lane"
    for j, pair in enumerate(spec.get("screens", ())):
        a, b = sorted(np.array(pair), key=lambda pt: pt[0])
        span = np.linalg.norm(b - a)
        p = Plane(m, "gate" + str(j), np.r_[a, 0], np.r_[(b - a) / span, 0])
        high = 2.12 if span > 0.85 else 2.45
        if m.lod:
            p.block("enclosure", OAK, -0.02, span + 0.02, -0.24, high, 0, None, grain=(0, 1), tone=0.79)
            continue
        rng = np.random.default_rng(spec["seed"] + j)
        n = max(3, round(span / (0.125 if span < 0.57 else 0.17)))
        p.block(
            "shadow", OAK, -0.02, span + 0.02, -0.24, high - 0.087, 0.039, 0.068, grain=(0, 1), tone=0.69
        )
        for i in range(n):
            l = -0.02 + (span + 0.04) * i / n
            h = l + (span + 0.04) / n - 0.006
            top = high + rng.uniform(-0.041, 0.028)
            q = Polygon([(l, -0.24), (h, -0.24), (h, top - 0.026), (h - 0.022, top), (l, top - 0.011)])
            p.solid(
                str(i),
                OAK,
                q,
                rng.uniform(-0.008, 0.002),
                0.039,
                (0, 1),
                bevel=0.004,
                tone=rng.uniform(0.72, 0.99),
            )
        if span > 0.85:
            for i, z in enumerate([0.33, 1.66]):
                p.block("strap" + str(i), IRON, 0, 0.65 * span, z - 0.023, z + 0.023, -0.026, -0.008)
                p.block("eye" + str(i), IRON, 0.015, 0.05, z - 0.072, z + 0.065, -0.042, -0.011)
            p.block("latch", IRON, span - 0.19, span, 0.986, 1.025, -0.03, -0.008)
        else:
            for i, z in enumerate([0.65, high - 0.35]):
                p.block("tie" + str(i), OAK, -0.02, span + 0.02, z - 0.05, z + 0.05, -0.049, -0.008)
            if spec["trade"] == "spinner":
                p.solid(
                    "brace",
                    OAK,
                    Polygon([(0, 0.70), (0.092, 0.70), (span, high - 0.40), (span - 0.092, high - 0.40)]),
                    -0.045,
                    -0.008,
                    (span, high - 1.10),
                )


def clogs(p, centre, z):
    """Две пары на откидном щите и меньшая пара в глубине лавки."""
    from section import BOARD

    # Пятка, выемка под сводом стопы, подъём и приподнятый круглый нос.
    # Сечения заданы вдоль волокон заготовки в миллиметрах.
    sections = [
        (0, 21, 5, 95),
        (12, 34, 0, 102),
        (34, 46, 0, 94),
        (64, 46, 0, 81),
        (77, 45, 13, 79),
        (118, 47, 14, 91),
        (148, 51, 7, 129),
        (166, 54, 2, 134),
        (201, 60, 0, 109),
        (253, 58, 0, 85),
        (288, 51, 10, 78),
        (309, 37, 22, 69),
        (322, 11, 37, 61),
    ]
    # Каждая пара стоит на своей кромке. Носки слегка разведены.
    previous_part = p.mesh.part
    p.mesh.part = "Clogs"
    for i, (x, y, turn, scale) in enumerate(
        [
            (-0.77, -0.32, -0.07, 1.0),
            (-0.78, -0.135, -0.19, 1.0),
            (0.13, -0.056, -1.59, 0.97),
            (0.29, -0.026, -1.41, 0.97),
            (-0.38, 0.476, 0.06, 0.82),
            (0.18, 0.56, -0.11, 0.82),
        ]
    ):
        q = Plane(
            p.mesh,
            "clog" + str(i),
            p.point(centre + x, z + (0.239 if i >= 4 else 0), y),
            p.u * np.cos(turn) + p.depth * np.sin(turn),
        )

        def point(a, h, b):
            return q.point(a * scale * 0.001, h * scale * 0.001, b * scale * 0.001)

        def face(pts, mat=BOARD, tone=1.22, end=False):
            q.mesh.face(q.name, mat, pts, q.depth if end else q.u, tone=tone - 0.07 * (i // 2))

        rings = []
        for a, w, b, h in sections:
            rings.append(
                [
                    point(a, b, -0.78 * w),
                    point(a, b, 0.78 * w),
                    point(a, b + 7, w),
                    point(a, h * 0.8, w * 0.93),
                    point(a, h, w * 0.79),
                    point(a, h, -w * 0.79),
                    point(a, h * 0.8, -w * 0.93),
                    point(a, b + 7, -w),
                ]
            )
        for k, (left, right) in enumerate(zip(rings, rings[1:])):
            for j in range(8):
                if j == 4 and 1 <= k < 6:
                    continue
                n = (j + 1) % 8
                face([left[j], left[n], right[n], right[j]], tone=0.81 if j in (0, 1, 7) else 1.23)
        face(rings[0][::-1], end=True)
        face(rings[-1], end=True)
        # Горловина выдолблена до стельки. Ближний борт виден наискосок.
        rim = [row[5] for row in rings[1:7]] + [row[4] for row in reversed(rings[1:7])]
        origin = point(80, 35, 0)
        # На пятке и у подъёма край закругляется внутрь.
        inside = []
        for j, v in enumerate(rim):
            width = (0.52, 0.88, 0.90, 0.92, 0.84, 0.42)[min(j, len(rim) - 1 - j)]
            along = q.u * np.dot(v - origin, q.u)
            across = q.depth * np.dot(v - origin, q.depth)
            inside.append(v - 0.097 * along - (1 - width) * across)
        bottom = [origin + (v - origin) * np.array([0.90, 0.90, 0]) for v in inside]
        for j in range(len(rim)):
            n = (j + 1) % len(rim)
            face([rim[j], rim[n], inside[n], inside[j]], end=j in (5, 11))
            face([inside[j], inside[n], bottom[n], bottom[j]], tone=0.72, end=j in (5, 11))
            face([origin, bottom[j], bottom[n]], "Dark", 0.74)
    p.mesh.part = previous_part


def shoes(p, centre, z):
    # Пара открытых низких башмаков. Круглый носок, полая горловина, тёмная подошва.
    for i, angle in enumerate([-0.29, 0.12]):
        u = np.sin(angle) * p.u - np.cos(angle) * p.depth
        q = Plane(p.mesh, "shoe" + str(i), p.point(centre + (i - 0.5) * 0.177, z, -0.139), u)
        profile = [
            (0, 0.026, 0.097),
            (0.038, 0.042, 0.113),
            (0.127, 0.045, 0.099),
            (0.179, 0.053, 0.074),
            (0.237, 0.055, 0.055),
            (0.276, 0.032, 0.046),
            (0.287, 0.009, 0.038),
        ]
        for j, ((x, w, h), (b, v, t)) in enumerate(zip(profile, profile[1:])):
            for sign in (-1, 1):
                bottom = [q.point(x, 0.016, w * sign), q.point(b, 0.016, v * sign)]
                upper = [q.point(x, h, w * 0.85 * sign), q.point(b, t, v * 0.85 * sign)]

                def skin(tag, pts, mat):
                    m = q.mesh
                    m.face(tag, mat, pts[::-sign], q.u, tone=0.74)

                skin("sole", [q.point(x, 0, w * sign), q.point(b, 0, v * sign), *bottom[::-1]], "Dark")
                skin("shoe", [*bottom, *upper[::-1]], OAK)
                inner = 0.59 if j < 2 else 0
                skin(
                    "edge", [*upper, q.point(b, t, v * inner * sign), q.point(x, h, w * inner * sign)], OAK
                )
            if j < 2:
                p.mesh.face(
                    "liner",
                    "Dark",
                    [
                        q.point(x, h - 0.004, w * 0.65),
                        q.point(b, t - 0.004, v * 0.65),
                        q.point(b, t - 0.004, -v * 0.65),
                        q.point(x, h - 0.004, -w * 0.65),
                    ],
                    q.u,
                )
        for x, w, h in [profile[0], profile[-1]]:
            pts = [q.point(x, 0, w), q.point(x, 0, -w), q.point(x, h, -w * 0.85), q.point(x, h, w * 0.85)]
            q.mesh.face("end", OAK, pts[:: -1 if x else 1], q.depth, tone=0.71)


def bowls(p, mid, lo):
    # Наружная полка под решёткой. Наружную и внутреннюю стороны точим одним профилем.
    p.block("bench", OAK, mid - 0.725, mid + 0.725, lo - 0.105, lo - 0.04, -0.472, 0.01)
    for i, dx in enumerate((-0.54, 0.54)):
        t = Plane(p.mesh, "arm" + str(i), p.point(mid + dx, lo - 0.105, 0), p.depth)
        t.solid(
            "knee",
            OAK,
            Polygon([(-0.418, 0), (-0.32, 0), (0, -0.214), (0, -0.314)]),
            -0.032,
            0.032,
            (0.34, -0.26),
        )
    for j, (dx, r, h) in enumerate(
        [(-0.48, 0.154, 0.118), (-0.115, 0.181, 0.159), (0.245, 0.131, 0.102), (0.531, 0.098, 0.143)]
    ):
        profile = [
            (0.48, 0),
            (0.48, 0.16),
            (0.72, 0.31),
            (0.98, 0.78),
            (1, 1),
            (0.89, 1),
            (0.81, 0.63),
            (0.54, 0.32),
            (0.39, 0.27),
        ]

        def point(i, k):
            u, v = profile[k]
            angle = i * np.pi / 7
            return p.point(
                mid + dx + u * r * np.cos(angle), lo - 0.04 + v * h, -0.26 + u * r * np.sin(angle)
            )

        for i in range(14):
            for k in range(len(profile) - 1):
                ring = [point(i, k), point(i, k + 1), point(i + 1, k + 1), point(i + 1, k)]
                p.mesh.face("rim" + str(j), "Oak_Fresh", ring, ring[3] - ring[0], tone=0.82 + 0.04 * j)
        p.mesh.face("bowl" + str(j), "Oak_Fresh", [point(i, -1) for i in reversed(range(14))], p.u)


def coffers(p, mid, lo):
    # Сундуки на прилавке. Замочная накладка на передней доске, крышка на двух петлях.
    for i, (dx, width, h, y) in enumerate(
        [(-0.52, 0.62, 0.34, -0.415), (0.227, 0.46, 0.206, -0.337), (0.538, 0.55, 0.24, 0.419)]
    ):
        a, b = mid + dx - width / 2, mid + dx + width / 2
        z = lo + (0.307 if i == 2 else 0.068)
        for j in range(3):
            p.block(
                "chest" + str(j),
                "Oak_Fresh",
                a,
                b,
                z + j * h / 3,
                z + (j + 1) * h / 3,
                y + 0.003 * (j % 2),
                y + 0.278,
                tone=0.82 + 0.06 * i,
            )
        p.block(
            "lid",
            "Oak_Fresh",
            a - 0.018,
            b + 0.018,
            z + h,
            z + h + 0.032,
            y - 0.019,
            y + 0.298,
            bevel=0.004,
        )
        for x in (a + 0.051, b - 0.051):
            p.block("strap", IRON, x - 0.014, x + 0.014, z, z + h, y - 0.007, y + 0.003, grain=(0, 1))
            p.block(
                "hinge",
                IRON,
                x - 0.014,
                x + 0.014,
                z + h + 0.032,
                z + h + 0.038,
                y - 0.016,
                y + 0.297,
                grain=(0, 1),
            )
        p.block(
            "clasp",
            IRON,
            mid + dx - 0.034,
            mid + dx + 0.034,
            z + h - 0.085,
            z + h + 0.028,
            y - 0.026,
            y + 0.003,
            grain=(0, 1),
        )


def hitch(p, x, segments=16):
    # Две скобы в свободном пролёте у конюшни, дубовый брус на выносе.
    p.block("hitch", OAK, x - 0.95, x + 0.95, 1.023, 1.152, -0.283, -0.153)
    for k in (-1, 1):
        u = x + k * 0.693
        p.block("arm" + str(k), OAK, u - 0.052, u + 0.052, 0.937, 1.023, -0.318, 0.078)
        p.block("peg" + str(k), IRON, u - 0.019, u + 0.019, 0.989, 1.171, -0.238, -0.195)
        p.block("staple" + str(k), IRON, u - 0.025, u + 0.025, 1.048, 1.097, -0.351, -0.274)

        def point(i, j):
            a, b = i * np.pi / (segments / 2), j * np.pi / 2
            r = 0.083 + 0.011 * np.cos(b)
            return p.point(u + r * np.cos(a), 0.988 + r * np.sin(a), -0.338 + 0.011 * np.sin(b))

        for i in range(segments):
            for j in range(4):
                face = [point(i, j), point(i, j + 1), point(i + 1, j + 1), point(i + 1, j)]
                p.mesh.face("iron_ring", IRON, face, face[3] - face[0])


def brooms(p):
    # Под решёткой вязок вбитые в брус крючья. На каждом висит связка прутьев.
    rng = np.random.default_rng(1498)
    p.block("hooks", OAK, -1.47, -0.229, 1.984, 2.079, -0.126, 0.04)
    for k, x in enumerate((-1.20, -0.61) if p.mesh.seed == "house_Twig" else (-1.257, -0.87, -0.47)):
        h = 2.083 + rng.uniform(-0.053, 0.032)
        p.block("hook" + str(k), IRON, x - 0.052, x + 0.052, 1.978, 2.01, -0.214, -0.121)
        p.block("handle" + str(k), OAK, x - 0.023, x + 0.023, 0.745, h, -0.190, -0.145, grain=(0, 1))
        for j in range(13):
            offset = (j - 6) / 6
            reach = offset * rng.uniform(0.093, 0.14)
            end = rng.uniform(0.307, 0.402)
            u = x + offset * 0.04
            y = rng.uniform(-0.217, -0.128)
            shape = Polygon(
                [(u - 0.009, 0.94), (u + 0.009, 0.94), (x + reach + 0.009, end), (x + reach - 0.009, end)]
            )
            p.solid("twig" + str(j), OAK, shape, y, y + 0.017, (-reach, 0.58), tone=rng.uniform(0.84, 1.22))
        for i, z in enumerate([0.781, 0.886]):
            p.block("tie" + str(i), OAK, x - 0.067, x + 0.067, z, z + 0.028, -0.223, -0.105, tone=0.70)


def cellar(p, jamb):
    """Съёмный обруч у входа и закрытая пара створок над скатом бочек."""
    from section import BOARD, STONE, Z

    x = jamb - 0.36
    p.block("staff", OAK, x - 0.038, x + 0.038, 2.52, 2.606, -0.786, 0.07, grain=(0, 1))
    for y in (-0.62, -0.54):
        p.block("hanger", IRON, x - 0.014, x + 0.014, 2.418, 2.564, y - 0.013, y + 0.013, grain=(0, 1))
    # Широкая сторона обруча видна по ходу с рынка.
    axis = 0.55 * p.u + 0.835165 * p.depth
    normal = np.cross(axis, Z)
    centre = p.point(x, 2.143, -0.58)

    def pt(i, j):
        angle = i * np.pi / 16
        radial = np.cos(angle) * axis + np.sin(angle) * Z
        return (
            centre
            + radial * (0.276 if j in (0, 1) else 0.303)
            + normal * (0.033 if j in (1, 2) else -0.033)
        )

    for i in range(32):
        for j in range(4):
            q = [pt(i, j), pt(i + 1, j), pt(i + 1, (j + 1) % 4), pt(i, (j + 1) % 4)]
            p.mesh.face("reiff", BOARD, q[::-1], q[1] - q[0], tone=0.73)
    pos = -0.34
    # Скос каменных щёк. Две створки открываются к внешним краям.
    for u in (pos - 0.88, pos + 0.74):
        side = Plane(p.mesh, "cheek", p.point(u, 0, 0), p.depth)
        side.solid(
            "stone",
            STONE,
            Polygon([(-0.9, -0.22), (0.028, -0.22), (0.028, 0.856), (-0.9, 0.13)]),
            -0.14,
            0.0,
        )
    foot = p.point(pos, 0.154, -0.886)
    length = np.hypot(0.886, 0.695)
    slope = Plane(p.mesh, "drop", foot, p.u, (0.886 * p.depth + 0.695 * Z) / length)
    slope.block("bed", OAK, -0.76, 0.76, 0, length, 0.001, 0.097)
    for i in range(8):
        slope.block(
            "leaf" + str(i),
            BOARD,
            -0.76 + 0.19 * i,
            -0.575 + 0.19 * i,
            0,
            length,
            -0.046,
            0.003,
            grain=(0, 1),
        )
    for side in (-1, 1):
        for z in (0.21, length - 0.24):
            a, b = sorted([side * 0.36, side * 0.807])
            slope.block("strap", IRON, a, b, z, z + 0.034, -0.057, -0.045)
            slope.block(
                "hinge",
                IRON,
                side * 0.781 - 0.024,
                side * 0.781 + 0.024,
                z - 0.027,
                z + 0.061,
                -0.065,
                0.017,
            )
        slope.block(
            "pull",
            IRON,
            side * 0.111 - 0.016,
            side * 0.111 + 0.016,
            0.47,
            0.624,
            -0.093,
            -0.064,
            grain=(0, 1),
        )
        for z in (0.461, 0.62):
            slope.block(
                "eye", IRON, side * 0.111 - 0.023, side * 0.111 + 0.023, z, z + 0.022, -0.093, -0.039
            )


def fleshbench(p, left, right, sill, head):
    """Fleischbank под северным краем навеса. Верхний зацеп обнимает жердь."""
    from section import BOARD, Z

    x = (left + right) * 0.5
    rail = head - 0.172
    p.block("rack", OAK, left + 0.038, right - 0.038, rail - 0.036, rail + 0.036, 0.074, 0.138, tone=0.74)
    # От южного солнца защищает откинутая наружу боковая створка.
    shade = Plane(p.mesh, "shade", p.point(right - 0.009, 0, 0), p.depth)
    count = 1 if p.lod else 5
    for i in range(count):
        a, b = -0.81 + i * 0.81 / count, -0.81 + (i + 1) * 0.81 / count - 0.003
        shade.solid(
            "plank" + str(i),
            BOARD,
            Polygon([(a, sill), (b, sill), (b, head - 0.054 + 0.29 * b), (a, head - 0.054 + 0.29 * a)]),
            -0.052,
            -0.006,
            (0, 1),
        )
    for h in (sill + 0.15, head - 0.42):
        shade.block("cross", OAK, -0.772, 0.024, h, h + 0.079, -0.087, -0.049)
    # Плотная колода поперёк волокна, со сбитой кромкой и обручем.
    n = 10 if p.lod else 18

    def rim(i, z, r):
        angle = i * 2 * np.pi / n
        radius = r * (1 + 0.017 * np.sin(3 * angle) + 0.014 * np.cos(5 * angle))
        return p.point(
            x + 0.44 + 0.475 * radius * np.cos(angle), sill + z, -0.095 + 0.34 * radius * np.sin(angle)
        )

    cuts = (
        [(0, 0.965), (0.235, 1.0)]
        if p.lod
        else [(0, 0.968), (0.055, 0.988), (0.18, 1.0), (0.235, 0.995), (0.252, 0.956)]
    )
    for j, ((z, r), (h, t)) in enumerate(zip(cuts, cuts[1:])):
        for i in range(n):
            p.mesh.face(
                "wood" + str(j),
                BOARD,
                [rim(i, z, r), rim(i + 1, z, r), rim(i + 1, h, t), rim(i, h, t)],
                Z,
                tone=0.91,
            )
    p.mesh.face("end", BOARD, [rim(i, *cuts[-1]) for i in range(n)], Z, tone=1.2)
    if p.lod:
        return
    for i in range(n):
        p.mesh.face(
            "band",
            IRON,
            [
                rim(i, 0.103, 1.008),
                rim(i + 1, 0.103, 1.008),
                rim(i + 1, 0.146, 1.008),
                rim(i, 0.146, 1.008),
            ],
            p.u,
        )
    # Сечение кованого прута уменьшается к острию. Крючья по-разному
    # повёрнуты на стойке, у правого оставлено место для рубки.
    for j, (offset, drop, tilt) in enumerate(
        [(-1.07, 0.39, 0.27), (-0.68, 0.46, -0.38), (-0.18, 0.335, 0.45), (1.05, 0.402, -0.16)]
    ):
        centre = p.point(x + offset, rail, 0.106)
        stem = centre - 0.056 * p.depth
        axis = np.cos(tilt) * p.u + np.sin(tilt) * p.depth
        path = [
            centre + 0.056 * (np.cos(a) * p.depth + np.sin(a) * Z) for a in np.linspace(-0.71, np.pi, 9)
        ]
        path.append(stem - 0.137 * Z)
        path.extend(
            stem - drop * Z + 0.073 * ((1 - np.cos(a)) * axis - np.sin(a) * Z)
            for a in np.linspace(0, np.pi + 0.34, 9)
        )
        path.append(stem + axis * 0.119 - (drop - 0.102) * Z)
        last = None
        cross = p.u
        for k, pos in enumerate(path):
            direction = path[min(k + 1, len(path) - 1)] - path[max(0, k - 1)]
            direction /= np.linalg.norm(direction)
            side = np.cross(direction, cross)
            side /= np.linalg.norm(side)
            cross = np.cross(side, direction)
            r = 0.014 if k < len(path) - 2 else 0.009 if k == len(path) - 2 else 0.002
            ring = [pos + r * (np.cos(a) * cross + np.sin(a) * side) for a in np.arange(5) * 2 * np.pi / 5]
            if last:
                for i in range(5):
                    p.mesh.face(
                        "hook" + str(j), IRON, [last[i - 1], last[i], ring[i], ring[i - 1]], direction
                    )
            last = ring


def church_market(p, trade, a, b, z, head):
    from merchandise import bolt, shop_goods
    from section import BOARD

    # Жердь под ремни из мастерской на Burgstraße опирается на две щеки.
    mid = (a + b) / 2
    if trade == "belt":
        u = mid + 0.69
        shop_goods(Plane(p.mesh, "belts", p.point(u, 0, 0), p.u), {"asset": "Buckle"}, z, head)
        for l, h in [(a + 0.05, u - 1.42), (u + 0.023, b - 0.05)]:
            p.block("rod_end", OAK, l, h, head - 0.138, head - 0.09, 0.154, 0.218)
        return
    assert trade == "cloth"
    p.block("rack", BOARD, a + 0.05, b - 0.05, z + 0.474, z + 0.528, 0.268, 0.72)
    for i, (dx, count, dye) in enumerate([(-1.29, 3, "Woad"), (-0.32, 2, "Madder"), (0.64, 4, "Madder")]):
        for j in range(count):
            x = mid + dx + 0.017 * j
            low = z + j * 0.071
            bolt(p, f"fold{i}_{j}", dye, x, x + 0.652, low, low + 0.071, -0.37 + 0.025 * j, 0.23)
        for j in range(4 - count // 2):
            x = mid + dx - 0.029 * j
            low = z + 0.528 + j * 0.062
            bolt(
                p,
                f"stock{i}_{j}",
                "Madder" if i == 0 else "Woad",
                x,
                x + 0.61,
                low,
                low + 0.062,
                0.254,
                0.671,
            )


def offcuts(p):
    """Справа от ступени Spigot. На 0,8 м у цоколя грунт поднимается на три миллиметра."""
    from section import BOARD
    from math import cos, sin, tau

    def floor(x, out):
        return 0.0071 + (x - 2.41) * 0.0034 - (out - 0.11) * 0.0072

    # Два обрезка косяка и две плашки. Волокна идут вдоль каждого куска.
    for i, (x, y, angle, length, width, height, lift) in enumerate(
        (
            (2.842, 0.157, -0.043, 0.543, 0.142, 0.119, -0.002),
            (2.794, 0.164, 0.106, 0.308, 0.109, 0.073, 0.116),
            (2.501, 0.293, 0.61, 0.184, 0.084, 0.048, -0.001),
            (3.124, 0.315, -0.53, 0.203, 0.087, 0.054, -0.001),
        )
    ):
        q = Plane(
            p.mesh, "offcut" + str(i), p.point(x, floor(x, y) + lift, -y), (cos(angle), sin(angle), 0)
        )
        q.block("end", BOARD, -length * 0.5, length * 0.5, 0, height, -width * 0.5, width * 0.5, tone=1.19)
    # Отдельные ленты от железка рубанка. Каждая касается земли нижней дугой.
    for i, (x, y, angle, radius) in enumerate(
        (
            (2.71, 0.332, 0.79, 0.023),
            (2.848, 0.398, -0.42, 0.019),
            (2.962, 0.288, 0.84, 0.025),
            (2.631, 0.414, -1.02, 0.018),
            (2.816, 0.287, -0.26, 0.023),
            (2.446, 0.188, 0.24, 0.015),
            (2.889, 0.351, 1.63, 0.013),
            (2.981, 0.441, 0.16, 0.017),
            (2.594, 0.265, -0.79, 0.019),
        )
    ):
        q = Plane(
            p.mesh, "curl" + str(i), p.point(x, floor(x, y) + radius, -y), (cos(angle), sin(angle), 0)
        )
        ts = np.linspace(-0.19 * tau, 1.14 * tau, 15)

        def edge(t, side, offset):
            r = radius * (1.0 - t * 0.069) + offset
            return q.point(sin(t) * r, -cos(t) * r, t * 0.006 + side * 0.009)

        for j, (a, b) in enumerate(zip(ts, ts[1:])):
            # Две поверхности стружки, разделённые толщиной в 0,7 мм.
            for sign in (-1, 1):
                thickness = sign * 0.00035
                u, v = edge(a, -1, thickness), edge(b, -1, thickness)
                grain = (v - u) / np.linalg.norm(v - u)
                face = [u, v, edge(b, 1, thickness), edge(a, 1, thickness)]
                p.mesh.face(f"curl{i}.{j}", BOARD, face[::sign], grain, tone=1.21)


def mason(p):
    """Мастерская у стены вдали от дверей и пути воза. Размеры в метрах."""
    from section import BOARD, STONE

    work = Plane(p.mesh, "yard", p.point(5.43, 0, 0), p.u)
    for i, (a, b, base, h, d, back) in enumerate(
        (
            (-1.18, -0.34, -0.16, 0.41, -0.94, -0.24),
            (-0.29, 0.49, -0.16, 0.35, -0.84, -0.16),
            (-1.06, -0.44, 0.41, 0.69, -0.89, -0.31),
            (0.58, 1.15, -0.16, 0.51, -0.78, -0.28),
        )
    ):
        work.block("ashlar" + str(i), STONE, a, b, base, h, d, back, bevel=0.014)
    rng = np.random.default_rng(1087)
    for i in range(13):
        a, d = rng.uniform(-1.36, 1.36), rng.uniform(-1.37, -0.98)
        r = rng.uniform(0.028, 0.103)
        work.solid(
            "chip" + str(i),
            STONE,
            Polygon([(a - r, -0.094), (a + r, -0.094), (a + 0.7 * r, r * 0.46), (a - 0.55 * r, r * 0.79)]),
            d,
            d + r,
        )
    for x in (-1.37, 1.37):
        rib = Plane(p.mesh, "bracket", work.point(x, 0, 0), p.depth)
        rib.solid(
            "tie",
            OAK,
            Polygon([(-1.44, 2.13), (0.14, 2.56), (0.14, 2.69), (-1.44, 2.26)]),
            -0.067,
            0.067,
            (1.58, 0.43),
        )
        rib.solid(
            "arm",
            OAK,
            Polygon([(-0.96, 2.26), (-0.83, 2.296), (0.08, 1.48), (0.08, 1.33)]),
            -0.054,
            0.054,
            (1, -0.9),
        )
    slope = np.array([0, 1.58, 0.43])
    roof = Plane(p.mesh, "lean", work.point(0, 2.238, -1.52), p.u, slope / np.linalg.norm(slope))
    for i in range(8):
        roof.block("cover", BOARD, -1.53, 1.53, i * 0.205, i * 0.205 + 0.203, -0.034, 0)


def collars(p, x, sill, head):
    """Два набитых хомута и открытая заготовка на козлах. Размеры в метрах."""
    from section import BOARD
    # В общей палитре нет отдельной кожи. Тёмная матовая основа и тёплые клещи.
    for u in (x-.925,x+.925):
        p.block("rack",OAK,u-.028,u+.028,head-.155,head-.095,-.253,.088)
    p.block("pole",BOARD,x-.96,x+.96,head-.149,head-.101,-.247,-.194)

    def form(q, scale, open_end=False):
        def point(t,angle,r=.078,front=0):
            # Сужение к нижней супони. Передний валик толще у плеч.
            width=.218+.062*np.cos(t)
            radius=r*(1-.13*np.cos(t))
            return q.point(scale*(width+radius*np.cos(angle))*np.sin(t),
                           scale*(.384+radius*np.cos(angle))*np.cos(t),
                           front+scale*radius*1.14*np.sin(angle))

        def tube(ts, radius, front, material, sides):
            for a,b in zip(ts,ts[1:]):
                for i in range(sides):
                    c,d=np.array([i,i+1])*2*np.pi/sides
                    q.mesh.face("roll",material,
                        [point(a,c,radius,front),point(b,c,radius,front),
                         point(b,d,radius,front),point(a,d,radius,front)],
                        point(b,c,radius,front)-point(a,c,radius,front),tone=.85 if material=="Horn" else 1.18)

        gap=.21 if open_end else 0
        tube(np.linspace(-np.pi+gap,np.pi-gap,25),.086,0,"Horn",12)
        for hand in (-1,1):
            t=np.sort(hand*np.linspace(.24,2.95,11))
            tube(t,.032,-scale*.078,BOARD,6)
            for h in (1.07,2.22):
                pos=point(hand*h,0,0,-scale*.097)
                hook=Plane(q.mesh,"hook",pos,q.u,q.v)
                # Крюк загибается к клещам, короткий носик удерживает гуж.
                bend=Plane(q.mesh,"iron_hook",pos,q.depth,q.v)
                bend.solid("hook",IRON,Polygon([
                    (.024,-.016),(-.052,-.015),(-.079,.004),(-.084,.038),
                    (-.072,.066),(-.055,.072),(-.049,.057),(-.059,.034),
                    (-.054,.015),(.024,.014)]),-.013,.013)
            if open_end:
                end=hand*(np.pi-gap)
                q.mesh.face("stuffing",BOARD,[point(end,j*np.pi/4,.081) for j in range(8)][::hand],q.u)
        if not open_end:
            q.block("tie",IRON,-.065,.065,-.411*scale,-.365*scale,-.118,-.048)

    for u,scale in ((x-.588,.99),(x+.063,.9)):
        p.block("hook",IRON,u-.014,u+.014,head-.307,head-.109,-.278,-.242)
        p.block("hook",IRON,u-.014,u+.014,head-.307,head-.28,-.43,-.246)
        p.block("hook",IRON,u-.014,u+.014,head-.3,head-.241,-.431,-.404)
        form(Plane(p.mesh,"hame",p.point(u,head-.28-.315*scale,-.339),p.u),scale)
    # Козлы на прилавке. Валик лежит плашмя, передние концы ещё не стянуты.
    u=x+.641
    for v in (-.208,.225):
        for j in (-1,1):
            a=u+j*.194
            p.block("foot",OAK,a-.023,a+.023,sill+.068,sill+.21,v-.021,v+.021,grain=(0,1))
        p.block("trestle",BOARD,u-.264,u+.264,sill+.205,sill+.254,v-.041,v+.041)
    form(Plane(p.mesh,"work",p.point(u,sill+.313,.008),p.u,p.depth),.78,True)


def conduits(p):
    """На двух козлах три высверленные колоды. Отверстия имеют внутреннюю стенку."""
    from section import BOARD

    for u in (-2.03, -0.57):
        for y in (-0.58, -0.18):
            p.block("feet", OAK, u - 0.055, u + 0.055, -0.12, 0.33, y - 0.054, y + 0.054, grain=(0, 1))
        p.block("rack", OAK, u - 0.073, u + 0.073, 0.315, 0.402, -0.697, -0.06)
    for k, (y, z) in enumerate([(-0.238, 0.529), (-0.521, 0.529), (-0.379, 0.741)]):
        a, b = -2.563 + 0.08 * k, -0.23 + 0.065 * k

        def pos(u, r, t):
            return p.point(u, z + r * np.cos(t), y + r * np.sin(t))

        for j in range(12):
            t, d = j * np.pi / 6, (j + 1) * np.pi / 6
            for r, sign in [(0.129, -1), (0.043, 1)]:
                p.mesh.face(
                    "conduit",
                    BOARD,
                    [pos(a, r, t), pos(a, r, d), pos(b, r, d), pos(b, r, t)][::sign],
                    p.u,
                    tone=0.92 if sign == 1 else 0.27,
                )
            for u, sign in [(a, 1), (b, -1)]:
                p.mesh.face(
                    "bore",
                    BOARD,
                    [pos(u, 0.129, t), pos(u, 0.129, d), pos(u, 0.043, d), pos(u, 0.043, t)][::sign],
                    p.depth,
                    tone=1.16,
                )
