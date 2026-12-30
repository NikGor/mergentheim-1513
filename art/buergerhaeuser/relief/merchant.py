"""Жилой ярус над залом, подъём тюков и прилавки у рынка."""

from section import Frame, Plane, Polygon, box, OAK, BOARD, IRON, X, Y, Z, np, wall, LIME


def storey(m, s, r, depth):
    z = s["eave"]
    h = z + s["attic_storey"]
    front = -s["jetty"]
    # Настил жилого яруса опирается на верхнюю обвязку зала. Чистовая
    # плоскость кончается в толще наружных стен, включая вынос на улицу.
    m.part = "ChamberFloor"
    d = 0.03
    m.face(
        "floor",
        OAK,
        [
            (x, y, z + 0.03)
            for x, y in [(-r + d, front + d), (r - d, front + d), (r - d, depth - d), (-r + d, depth - d)]
        ],
        X,
    )
    for i, (pos, axis, a, b) in enumerate(
        [
            ((0, front, 0), X, -r, r),
            ((0, depth, 0), -X, -r, r),
            ((r, 0, 0), Y, front, depth),
            ((-r, 0, 0), -Y, -depth, -front),
        ]
    ):
        p = Plane(m, "loft" + str(i), pos, axis)
        m.part = "Chamber" + str(i)
        end = None if m.lod else 0.20
        if m.lod == 1 and s["asset"] == "Balance" and i == 1:
            for k in (a, b - 0.164):
                p.block("corner", OAK, k, k + 0.164, z + 0.172, h - 0.163, -0.026, 0.156, grain=(0, 1))
        level = 0 if m.lod else -0.01
        if i or m.lod == 2:
            if not m.lod and i > 1:
                a += 0.20
                b -= 0.20
            if m.lod != 2:
                p.block("plate", OAK, a, b, z - 0.025, z + 0.185, -0.026, 0.156)
                p.block("head", OAK, a, b, h - 0.174, h, -0.026, 0.156)
            start, stop = (
                (z - 0.026, h + 0.021)
                if m.lod == 2
                else (z + 0.167, h - 0.151)
                if m.lod
                else (z + 0.185, h - 0.174)
            )
            if m.lod == 2 and i < 2 and s.get("attic_header"):
                # На дальнем щипце оставляем лицо обвязки между стойками
                # жилого яруса и опорами чердака. Два треугольника на стену.
                stop = h - 0.151
                p.block("header", OAK, a, b, stop, h + 0.004, 0, None)
            if m.lod == 2 and i > 1 and s["asset"] != "Reed":
                p.block("header", OAK, a, b, h - 0.108, h, -0.026, 0.11)
            n = max(2, int(np.ceil((b - a) / (3.13 if m.lod else 2.26))))
            left = a
            for k, x in enumerate(np.linspace(a, b, n + 1)[1:]):
                right = x if k == n - 1 else x - 0.09
                p.block("wash" + str(k), LIME, left, right, start, stop, 0 if m.lod else 0.016, end)
                if k < n - 1:
                    p.block(
                        "post_" + str(k),
                        OAK,
                        right,
                        x + 0.09,
                        start,
                        stop,
                        0 if m.lod else -0.026,
                        end,
                        grain=(0, 1),
                    )
                left = x + 0.09
            continue
        p.block("plate", OAK, a, b, z, z + 0.185, level, end)
        p.block("head", OAK, a, b, h - 0.174, h, level, end)
        low = z + 0.185
        high = h - 0.174
        n = max(3, round((b - a) / 2.21))
        f = Frame(p if m.lod else wall(p), box(a, low, b, high))
        f.plane.keep_back = ("post_", "lap_")
        f.plane.inner_lime = low
        centres = np.linspace(a + 0.09, b - 0.09, n + 1)
        for k, x in enumerate(centres):
            f.beam("post_" + str(k), x - 0.09, x + 0.09, low, high, True)
        for k, (u, v) in enumerate(zip(centres, centres[1:])):
            u += 0.09
            v -= 0.09
            if k in ((0, n - 1) if s["asset"] == "Rein" else (1, n - 2)):
                lo = low + 0.554
                hi = high - 0.132
                f.beam("rail_sill" + str(k), u, v, lo - 0.135, lo)
                f.beam("rail_lintel" + str(k), u, v, hi, high)
                f.beam("void" + str(k), u, v, lo, hi, mat=None)
                p.block(
                    "hatch" + str(k),
                    BOARD if m.lod < 2 else OAK,
                    u,
                    v,
                    lo,
                    hi,
                    0.126 if not m.lod else 0,
                    None,
                    grain=(0, 1),
                )
                if not m.lod:
                    count = round((v - u) / 0.191)
                    for j in range(count):
                        p.block(
                            f"leaf{k}/{j}",
                            BOARD,
                            u + j * (v - u) / count + 0.004,
                            u + (j + 1) * (v - u) / count - 0.004,
                            lo + 0.004,
                            hi - 0.003,
                            0.089,
                            0.126,
                            grain=(0, 1),
                        )
                    p.block(
                        "stop" + str(k),
                        OAK,
                        (u + v) / 2 - 0.049,
                        (u + v) / 2 + 0.049,
                        lo,
                        hi,
                        0,
                        0.088,
                        grain=(0, 1),
                    )
                    for side in (-1, 1):
                        x = u if side == 1 else v
                        p.block(
                            "strap" + str(side),
                            IRON,
                            *sorted([x, x + side * 0.37]),
                            lo + 0.217,
                            lo + 0.25,
                            0.071,
                            0.089,
                        )
            elif not m.lod:
                start, stop = (u, v) if k == 0 else (v, u)
                f.brace(
                    "lap_" + str(k), box(u, low, v, high), (start, low + 0.2), (stop, high - 0.36), 0.141
                )

        f.close()


def winch(p, x, z):
    # Брус над створкой. Под свободным концом две щеки блока и деревянный шкив.
    if p.lod == 2:
        return
    q = Plane(p.mesh, "hoist", p.point(x, z, 0), p.depth)
    q.block("spar", OAK, -0.974, 0.31, -0.014, 0.146, -0.075, 0.075)
    if p.lod:
        return
    for side in (-1, 1):
        a, b = sorted([side * 0.031, side * 0.063])
        q.solid(
            "pin" + str(side),
            OAK,
            Polygon(
                [
                    (-0.934, -0.023),
                    (-0.785, -0.023),
                    (-0.74, -0.24),
                    (-0.82, -0.327),
                    (-0.934, -0.304),
                    (-0.96, -0.164),
                ]
            ),
            a,
            b,
            (0, 1),
        )
    q.block("band", IRON, -0.91, -0.812, -0.063, 0.151, -0.083, 0.083)
    for i, rad in enumerate([0.088, 0.023]):
        coords = [(-0.856 + rad * np.cos(t), -0.207 + rad * np.sin(t)) for t in np.arange(12) * np.pi / 6]
        width = 0.031 if not i else 0.086
        q.solid("wheel" + str(i), IRON if i else BOARD, Polygon(coords), -width, width, end=True)


def wares(p, x, z, trade):
    """Меры и инструмент на откидном прилавке. Небольшие токарные тела."""

    def turned(key, u, y, profile, mat, n=10):
        rings = [
            [p.point(x + u + r * np.cos(t), z + h, y + r * np.sin(t)) for t in np.arange(n) * np.pi * 2 / n]
            for r, h in profile
        ]
        for j, (a, b) in enumerate(zip(rings, rings[1:])):
            for i in range(n):
                p.mesh.face(key + str(j), mat, [a[i - 1], a[i], b[i], b[i - 1]], Z)
        p.mesh.face(key + "top", mat, rings[-1], X)

    if trade == "bread_stall":
        # Как у хлебов из geraete/trades.py, на корке видны парные надрезы.
        before = p.mesh.part
        p.mesh.part = "Bread"
        narrow = p.mesh.seed == "house_Loaf"
        loaves = ([(-.4, -.16, .17), (.03, -.24, .151), (.42, -.14, .137)] if narrow else
                  [(-.54, -.24, .162), (-.18, -.19, .134), (.13, -.09, .166), (.49, -.25, .143)])
        for j, (u, y, r) in enumerate(loaves):
            turned(f"loaf{j}", u, y, [(r*q, r*h) for q,h in (
                (.83, 0), (.97, .087), (1., .32), (.95, .51), (.78, .68), (.51, .77)
            )], "Oak_Fresh", 16)
            for dx in (-.033, .033):
                p.block(f"score{j}", "Oak_Fresh", x+u+dx-.008, x+u+dx+.008, z+.67*r, z+.78*r,
                        y-.42*r, y+.42*r, tone=1.23)
        # За прилавком две полки на 239 и 551 мм выше доски выдачи.
        racks = ([(-.49, -.16, .17, .51), (-.38, -.08)] if narrow else
                 [(-.69, -.39, -.1, .43, .73), (-.16, .14, .44)])
        for level, row in enumerate(racks):
            for j, u in enumerate(row):
                h = .239 + level*.312
                turned(f"rack{level}_{j}", u, .55+.015*(j%2),
                       [(.104, h), (.133, h+.036), (.12, h+.085), (.062, h+.113)],
                       "Oak_Fresh", 10)
        p.mesh.part = before
    elif trade == "cheese":
        for j, (u, y, r) in enumerate([(-.48, -.19, .158), (-.18, -.03, .14), (.31, -.18, .19)]):
            turned(f"curd{j}", u, y, [(r-.014, 0), (r, .016), (r, .099), (r-.016, .115)], LIME, 12)
    elif trade in ("linen", "leather"):
        # Сложенные вдвое отрезы и свёрнутые кожи с открытым торцом.
        if trade == "linen":
            for j in range(5):
                mid = x + (-.42 if j < 3 else .37) + .019 * j
                h = z + (j % 3) * .075
                p.block(f"bolt{j}", LIME, mid-.31, mid+.31, h, h+.075, -.39+.031*j, .12, tone=.85+.07*j)
                p.block(f"fold{j}", LIME, mid-.27, mid+.29, h+.019, h+.069, -.405+.031*j, -.38+.031*j)
        else:
            for j, (u, h) in enumerate([(-.42, .11), (-.18, .11), (-.30, .30), (.32, .11)]):
                for i in range(9):
                    a, b = np.array([i, i+1]) * 2*np.pi / 9
                    p.mesh.face(f"hide{j}", BOARD, [
                        p.point(x+u+.11*np.sin(t), z+h+.11*np.cos(t), y)
                        for t, y in ((a,-.42),(b,-.42),(b,.29),(a,.29))], Y)
            p.block("strap", OAK, x-.57, x-.07, z, z+.028, -.45, -.41)
    elif trade == "candles":
        for j in range(7):
            u = -0.65 + 0.139 * j + 0.059 * (j // 3)
            h = 0.256 + 0.065 * (j % 3)
            turned("wax" + str(j), u, -0.191, [(0.052, 0), (0.049, h), (0.039, h + 0.018)], LIME, 7)
            p.block(
                "wick", IRON, x + u - 0.005, x + u + 0.005, z + h + 0.018, z + h + 0.046, -0.195, -0.187
            )
    elif trade in ("stitch", "spinner", "weaver", "mender"):
        # Катушки у пряхи и портного. У последнего лежит раскройная мерка.
        for j, u in enumerate(
            [-0.56, -0.39, -0.21] if trade == "stitch" else [-0.48, -0.29, 0.19, 0.38, 0.55]
        ):
            y = -0.22 + 0.087 * (j % 2)
            h = 0.18 + 0.042 * (j % 3)
            turned(
                "spool" + str(j),
                u,
                y,
                [
                    (0.071, 0),
                    (0.071, 0.018),
                    (0.049, 0.024),
                    (0.046, h - 0.022),
                    (0.071, h - 0.016),
                    (0.071, h),
                ],
                BOARD,
                8,
            )
            turned(
                "thread" + str(j),
                u,
                y,
                [(0.052, 0.024), (0.065, 0.037), (0.065, h - 0.032), (0.052, h - 0.021)],
                LIME if j % 2 == 0 else BOARD,
                8,
            )
        if trade != "spinner":
            p.block("rule", BOARD, x - 0.04, x + 0.88, z, z + 0.034, -0.348, -0.293)
            for i in range(7):
                u = x + 0.04 + i * 0.12
                p.block("mark", IRON, u, u + 0.006, z + 0.034, z + 0.035, -0.348, -0.321)
    elif trade in ("vines", "cook"):
        for j, u in enumerate([-0.54, 0.13, 0.47]):
            k = [1.0, 0.72, 0.59][j]
            turned(
                "jug" + str(j),
                u,
                -0.15,
                [
                    (r * k, h * k)
                    for r, h in [
                        (0.115, 0),
                        (0.15, 0.193),
                        (0.146, 0.246),
                        (0.072, 0.317),
                        (0.064, 0.41),
                        (0.079, 0.424),
                        (0.079, 0.443),
                        (0.053, 0.44),
                        (0.052, 0.37),
                    ]
                ],
                BOARD if j == 0 else IRON,
            )
        if trade == "cook":
            p.block("handle", IRON, x + 0.52, x + 0.94, z + 0.09, z + 0.12, -0.17, -0.135)
    elif trade in ("salt", "garden", "scales", "stall"):
        for i, u in enumerate([-0.5, 0.2, 0.61]):
            k = 1 if i == 0 else 0.63
            turned(
                "measure" + str(i),
                u,
                -0.151,
                [(r * k, h * k) for r, h in [(0.166, 0), (0.223, 0.282), (0.196, 0.282), (0.185, 0.222)]],
                BOARD,
            )
            for h in (0.06, 0.225):
                r = (0.169 + h * 0.20) * k
                turned("hoop", u, -0.151, [(r, h * k), (r + 0.004, (h + 0.022) * k)], IRON)
            if trade == "salt":
                turned(
                    "pile",
                    u,
                    -0.151,
                    [(0.184 * k, 0.223 * k), (0.181 * k, 0.28 * k), (0.063 * k, 0.354 * k)],
                    LIME,
                )
