"""Дома ряда. Координаты проёмов от оси участка, раскосы запилены в пределах своего пролёта."""

import csv
from math import hypot
from section import (
    Plane,
    Frame,
    X,
    Y,
    Z,
    OAK,
    IRON,
    STONE,
    box,
    Polygon,
    np,
    wall,
    base,
    door,
    peg,
    window,
    d,
)
from house import deck


def dims(spec, high, kind):
    sole = spec["datum"] + 0.282 if high else 0.534
    top = spec["eave"] - 0.18 if high or spec["floors"] == 1 else spec["datum"] - 0.286
    if high:
        if spec["asset"] == "LederSechs":
            return sole, top, 5.35, 6.95
        return sole, top, sole + (0.96 if not spec["means"] else 0.84), top - 0.11
    lo = {"vent": 1.58, "counter": 1.01}.get(kind, 1.21 if not spec["means"] else 1.12)
    return sole, top, lo, min(2.34 if kind == "counter" else 2.22, top - 0.155)


def probes(s, r, out):
    high = s["floors"] > 1
    gate = s["entry"][1] - s["entry"][0] > 1.4
    x = s["offset"]
    level = 0.73 if s["entry_type"] == "split" else 1.39
    support = -r + 0.1
    role = "gate" if gate else "door"
    group = s["upper"] if high else s["lower"]
    mid, w, kind, _ = group[0]
    z, t, lo, hi = dims(s, high, kind)
    l = mid - w / 2
    side = ".upper" if high else ""
    upper = (
        [support - min(0, s.get("return_step", 0)), s["datum"] + 0.59]
        if high
        else [s["loft"][0] + s["loft"][1] / 2 + 0.076, s["eave"] + 0.55]
    )
    if not high and s["gable"] in ("vents", "slit"):
        upper = [s["loft"][0] + s["loft"][1] / 2 + .068, s["eave"] + .55]
    if not high and s["gable"] == "blind":
        upper = [0.0, s["eave"] + 0.55]
    if not high and (s["front"] == "eaves" or s["gable"] == "planked"):
        # У одноэтажного дома верхом служит угловая стойка под обвязкой.
        upper = [support, t - 0.152]
    points = {
        "post": [support, 1.54],
        "upper": upper,
        "plate": [support, 0.43],
        "plinth": [-r + 0.32, 0.284],
        "foot": [-r + 0.32, 0.143],
        "threshold": [x, min(0.119, s.get("step", 0.068) + 0.044)],
        role: [x + 0.121, level],
        "stop" if gate else "doorstop": [s["entry"][0] + 0.012, level],
        "rail" + side: [mid, lo - 0.064],
        "frame" + side: [l + 0.03, (lo + hi) / 2, 0.049 + int(high) * s["jetty"]],
        "sill" + side: [mid, lo + 0.034],
    }
    # Отсчёт от стойки низа. При каменном заполнении под окном берём поле над ним.
    a, b, _, _ = s["lower"][0]
    level_field = (2.519 if high else 2.482) if s["base"] == "stone" else 0.719
    points["edge"] = [a - b / 2 + (0.011 if s["asset"] in ("Page", "Skein", "Mousehole", "Reedvine", "Oatbag", "Plankstack", "Hoops", "Sawhorse") else 0.003), level_field]
    points["core"] = [a - b / 2 + 0.17, level_field]
    if high and s["frame_type"] != "continuous":
        steps = round((r * 2 - 0.24) / 0.76)
        points["tip.upper"] = [-r + 0.12, s["datum"]]
        points["block"] = [-r + 0.12 + (r - 0.12) / steps, s["datum"]]
    if s.get("stone_ground"):
        support = s["entry"][0] - 0.073
        points["post"] = [support, 1.54]
        if not high and (s["front"] == "eaves" or s["gable"] == "planked"):
            points["upper"] = [support, 2.18]
        points["plate"] = [x, min(s["datum"] - 0.467, 2.476 if gate else 2.305) + 0.085]
        points["edge"] = [a - b / 2 + 0.011, 0.719]
        points["core"] = [a - b / 2 + 0.17, 0.719]
    if s["asset"] == "Carter":
        points["plinth"][0] = points["foot"][0] = r - .245
    if s.get("shore"):
        # Луч справа от подпорки, вне её каменной подкладки.
        points["plinth"][0] = points["foot"][0] = r - 0.39
    if s["asset"] == "Mandrel":
        # Левый конец ригеля и доски подоконника открыт за краем полки токаря.
        points["rail"][0] = points["sill"][0] = l + 0.053
    if s["asset"] in ("Bowl", "Bore"):
        points["edge"] = [a - b / 2 + 0.011, 0.93]
        points["core"] = [a - b / 2 + 0.17, 0.93]
    if (s["front"] == "eaves" and s.get("street_card") != 2 and not s.get("quoins")) or (
        s.get("street_card") == 6 and s["asset"] not in ("Sill", "Page", "Bearer", "Draper")
    ):
        # На трапециевидном участке щека упора уходит вместе с боковой
        # стеной на глубине четверти. Луч проходит через середину этой щеки.
        corners = np.asarray(s["corners"])
        stop = points["stop" if gate else "doorstop"]
        if s["trade"] == "timber":
            stop[0] = s["entry"][1] - 0.012
        t = (stop[0] + r) / (2 * r)
        shift = t * (corners[2, 0] - r) + (1 - t) * (corners[3, 0] + r)
        stop[0] += shift * d("stop" if gate else "doorstop") / s["depth"]
    if s["asset"] == "Hayrack":
        from hayrack import tests

        tests(s, points)
    s["relief"] = points
    s["rain"] = [[r - 0.2, (s["datum"] - 0.286), 0.72, 0.143]]
    with (out / (s["asset"] + "-openings.csv")).open("w") as file:
        writer = csv.writer(file)
        writer.writerow("asset alias role post_x x y z_start side".split())
        writer.writerow([s["asset"], s["id"], role, support, x + 0.121, level, 0.31, "+Z"])
        if s["asset"] == "Hayrack":
            writer.writerow([s["asset"], s["id"], "grid", support, -1.05, 2.701, 0.041, "+Z"])
            writer.writerow([s["asset"], s["id"], "gate", support, 2.01, 1.766, 0.041, "+Z"])
            return
        if "stable" in s:
            writer.writerow(
                [s["asset"], s["id"], "gate", support, sum(s["stable"]) * 0.5 + 0.173, 1.396, 0.31, "+Z"]
            )
        for high, items in enumerate((s["lower"], s["upper"])):
            for mid, w, kind, _ in items:
                z, t, lo, hi = dims(s, high, kind)
                if kind == "counter":
                    continue
                if kind == "glass" and s["means"] < 2:
                    raise ValueError("Стекло только в состоятельном доме")
                if not high:
                    s["rain"].extend([[mid + sign * w / 2, lo - 0.14, 0.39, 0.11] for sign in (-1, 1)])
                writer.writerow(
                    [
                        s["asset"],
                        s["id"],
                        "grid" if kind in ("grille", "vent") else "window",
                        upper[0] if high and s.get("stone_ground") else support,
                        mid - w * 0.209
                        if kind not in ("grille", "vent")
                        else mid - w / 2 + w * 1.5 / round(w / (0.205 if kind == "grille" else 0.295)),
                        lo + 0.361 * (hi - lo),
                        0.045 + s["jetty"] * high,
                        "+Z",
                    ]
                )


def lasts(p, a, b, lo):
    # Две вырезанные колодки на прилавке. Конец у носка слегка поднят.
    for i, (u, v, length) in enumerate(
        (
            (a + 0.026, -0.39, 0.282),
            (b - 0.303, -0.327, 0.243),
            (a + 0.179, 0.44, 0.256),
            (b - 0.406, 0.43, 0.294),
        )
    ):
        q = Plane(p.mesh, "last" + str(i), p.point(u, lo + 0.068 if i < 2 else lo + 0.307, v), p.u)
        side = [
            (0, 0.01),
            (0.052, 0),
            (0.71, 0),
            (0.99, 0.019),
            (1, 0.042),
            (0.862, 0.056),
            (0.657, 0.064),
            (0.421, 0.112),
            (0.342, 0.133),
            (0.068, 0.135),
            (0.011, 0.096),
        ]
        q.solid(
            "blank",
            "Oak_Fresh",
            Polygon([(x * length, z) for x, z in side]),
            -0.047,
            0.047,
            bevel=0.008,
            tone=0.87 + 0.1 * i,
        )
        q.block("stem", OAK, 0.147 * length, 0.256 * length, 0.133, 0.167, -0.018, 0.018, grain=(0, 1))


def opening(p, key, item, lo, hi, trade):
    x, w, kind, angle = item
    a, b = x - w / 2, x + w / 2
    if p.lod == 2:
        p.block(key, OAK, a, b, lo, hi, 0, None, grain=(0, 1))
        return
    if kind == "summer":
        window(p, key, a, b, lo, hi, angle, glass=False, summer=True)
        return
    angles = (angle, None) if angle > 0 else (None, -angle) if angle else None
    if kind in ("wood", "glass"):
        lights = 4 if w > 2.8 else 3 if trade == "school" and w > 2 else 2
        window(p, key, a, b, lo, hi, angles, lights, kind == "glass")
        return
    if kind == "counter":
        from section import BOARD, LIME

        # В лавке за лезвиями крюков видна известкованная стена,
        # открытые щиты и столярные доски не окрашены вместе с остовом.
        street_shop = p.mesh.seed in (
            "house_Butcher",
            "house_Flaxen",
            "house_Bannock", "house_Loaf", "house_Whey",
            "house_Clog",
            "house_Thimble",
            "house_Ladle",
            "house_Pin",
            "house_Spigot",
            "house_Serge",
            "house_Buckle",
        )
        plank = BOARD if street_shop else OAK
        lining = (
            LIME
            if trade == "butcher"
            else plank
            if p.lod or trade in ("cobbler", "stall", "candles", "mender", "wine_seller")
            else "Dark"
        )
        p.block(
            key + "dark",
            lining,
            a,
            b,
            lo,
            hi,
            0.72,
            None,
            grain=(0, 1),
            tone=1.2 if trade in ("cobbler", "stall", "candles", "mender", "wine_seller") else 0.69,
        )
        for j, u in enumerate((a, b - 0.05)):
            p.block(key + str(j), plank, u, u + 0.05, lo, hi, 0, 0.72, grain=(0, 1))
        p.block(
            key + "shelf",
            plank,
            a - 0.052,
            b + 0.052,
            lo,
            lo + 0.068,
            -0.483,
            0.72,
            tone=0.76 if p.mesh.seed == "house_Clog" else None,
        )
        support = BOARD if p.mesh.seed == "house_Clog" else OAK
        p.block(key + "head", support, a, b, hi - 0.05, hi, 0, 0.72)
        if not p.lod and p.mesh.seed in ("house_Flaxen", "house_Curdpan", "house_Rawskin", "house_Bannock", "house_Loaf", "house_Whey"):
            from merchant import wares

            wares(p, x, lo + .068, trade)
        if trade == "rope":
            # Переносим съёмную вешалку с мотками со старой лавки Rope.
            from houses import Plot

            Plot.coils(None, p)
            return
        if (
            not p.lod
            and p.mesh.seed not in ("house_Bowl", "house_Brine")
            and trade
            in (
                "stall",
                "candles",
                "mender",
                "stitch",
                "vines",
                "wine_seller",
                "salt",
                "spinner",
                "cook",
                "garden",
                "scales",
                "weaver",
            )
        ):
            from merchant import wares

            wares(p, x, lo + 0.068, "vines" if trade == "wine_seller" else trade)
        if not p.lod and trade == "joiner":
            from fixtures import coffers

            coffers(p, x, lo)
        if not p.lod and p.mesh.seed == "house_Clog":
            from fixtures import clogs

            clogs(p, x, lo + 0.068)
            for i in range(10):
                u = a + 0.05 + (w - 0.10) * i / 10
                p.block(
                    key + "lining" + str(i),
                    BOARD,
                    u,
                    u + (w - 0.10) / 10 - 0.006,
                    lo + 0.068,
                    hi - 0.05,
                    0.687,
                    0.706,
                    grain=(0, 1),
                    tone=0.75 + 0.058 * (i % 4),
                )
        elif not p.lod and trade == "saddler":
            from fixtures import collars

            collars(p, x, lo, hi)
        elif not p.lod and trade == "cobbler":
            lasts(p, a, b, lo)
            from fixtures import shoes

            shoes(p, x, lo + 0.068)
        q = Plane(p.mesh, key + "canopy", p.point(0, hi - 0.02, -0.01), p.u, -0.96 * p.depth - 0.28 * Z)
        n = 1 if p.lod else round(w / 0.19)
        for i in range(n):
            q.block(
                str(i),
                plank,
                a + i * w / n,
                a + (i + 1) * w / n - 0.002,
                0,
                0.81,
                -0.02,
                0.024,
                grain=(0, 1),
            )
        for i, u in enumerate((a + 0.056, b - 0.056)):
            t = Plane(p.mesh, key + "prop", p.point(u, 0, 0), p.depth)
            t.solid(
                str(i),
                support,
                Polygon([(-0.704, hi - 0.253), (-0.648, hi - 0.235), (0, hi - 0.723), (0, hi - 0.802)]),
                -0.027,
                0.027,
                (0.66, -0.51),
            )
        if p.mesh.seed in ("house_Serge", "house_Buckle", "house_Baldric"):
            if not p.lod:
                from fixtures import church_market

                church_market(p, trade, a, b, lo + 0.068, hi)
        elif trade == "butcher":
            from fixtures import fleshbench

            fleshbench(p, a, b, lo + 0.068, hi)
        elif not p.lod:
            for j in range(3):
                p.block(
                    key + "ledge" + str(j),
                    plank,
                    a + 0.05,
                    b - 0.05,
                    lo + 0.28 + j * 0.312,
                    lo + 0.307 + j * 0.312,
                    0.41,
                    0.72,
                )
        return
    if not p.lod and trade == "turner" and p.name == "front":
        from fixtures import bowls

        bowls(p, x, lo - .247 if p.mesh.seed == "house_Treadle" else lo)
    # Наружная решётка перед затемнённым помещением. Та же четверть, что у стекла.
    p.block(key + "shade", OAK if p.lod else "Dark", a, b, lo, hi, d("pane"), None, tone=0.69)
    for i, u in enumerate((a, b - 0.065)):
        p.block(key + "jamb" + str(i), OAK, u, u + 0.065, lo + 0.068, hi, d("frame"), 0.16, grain=(0, 1))
    p.block(key + "sill", OAK, a - 0.025, b + 0.025, lo, lo + 0.068, d("sill"), 0.174)
    p.block(key + "head", OAK, a + 0.065, b - 0.065, hi - 0.063, hi, d("frame"), 0.16)
    n = round(w / (0.205 if kind == "grille" else 0.295))
    for j in range(1, n):
        u = a + j * w / n
        p.block(
            key + "bar" + str(j),
            OAK,
            u - 0.024,
            u + 0.024,
            lo + 0.068,
            hi - 0.063,
            d("bar"),
            None if p.lod else 0.106,
            grain=(0, 1),
        )
    if not p.lod:
        p.block(
            key + "tie",
            OAK,
            a + 0.065,
            b - 0.065,
            lo + 0.55 * (hi - lo),
            lo + 0.55 * (hi - lo) + 0.036,
            0.106,
            0.145,
        )
    if angles:
        from joinery import shutter

        roll = Plane(p.mesh, key + "leaf", p.point(0, 0, d("shutter") + 0.065), p.u)
        shutter(
            roll,
            "leaf",
            a + 0.065 if angle > 0 else b - 0.065,
            lo + 0.08,
            hi - 0.078,
            (w - 0.135) * 0.5,
            1 if angle > 0 else -1,
            abs(angle),
        )


def tie(f, key, a, b, lo, hi, pattern, compact):
    if b - a < 0.254:
        return
    mid = lo + (hi - lo) * (0.52 if pattern == "h" else 0.42)
    f.beam("rail_" + key, a, b, mid - 0.061, mid + 0.061)
    if b - a < 0.40 or compact:
        return
    start, stop = (a, b) if pattern != "r" else (b, a)
    if pattern == "h":
        f.brace(
            "lap_" + key, box(a, mid + 0.061, b, hi), (a, hi - 0.19), (min(b, a + 0.80), mid + 0.061), 0.124
        )
    else:
        f.brace("lap_" + key, box(a, lo, b, hi), (start, lo + 0.14), (stop, hi - 0.272), 0.14)
        f.cross("lap_" + key, "rail_" + key)


def plank_bay(p, f, key, a, b, lo, hi, upright):
    """Доски входят за стойки. В щелях видна утопленная внутренняя зашивка."""
    from section import BOARD

    f.beam("board_" + key, a, b, lo, hi, mat=None)
    grain = (0, 1) if upright else (1, 0)
    if p.lod:
        p.block("board" + key, BOARD if p.lod == 1 else OAK, a, b, lo, hi, .018, None, grain=grain)
        return
    p.block("inner" + key, OAK, a, b, lo, hi, .071, None, grain=grain, tone=.69)
    start, end = (a, b) if upright else (lo, hi)
    count = max(1, round((end - start) / (.242 if upright else .294)))
    step = (end - start) / count
    for i in range(count):
        u, v = start + i * step + .004, start + (i + 1) * step - .004
        span = (u, v, lo, hi) if upright else (a, b, u, v)
        p.block(f"board{key}_{i}", BOARD, *span, .012 + .004 * (i % 3), .063,
                grain=grain, tone=.84 + .036 * ((7 * i) % 5))


def tool_bay(p, f, key, a, b, lo, hi):
    """Низ забран доской, за бортом углубление до внутреннего ряда стоек."""
    from section import BOARD

    rim = 1.27
    plank_bay(p, f, key, a, b, lo, rim, True)
    f.beam("open_" + key, a, b, rim, hi, mat=None)
    if p.lod:
        p.block("shadow", OAK, a, b, rim, hi, .12, None, grain=(0, 1), tone=.69)
        return
    p.block("recess", OAK, a, b, rim, hi, .77, None, grain=(0, 1), tone=.69)
    for u in (a, b-.046):
        p.block("cheek", BOARD, u, u+.046, rim, hi, .069, .78, grain=(0, 1))
    p.block("cap", BOARD, a, b, hi-.05, hi, .065, .78)
    p.block("rim", BOARD, a, b, rim-.072, rim, -.014, .78)
    for j in range(3):
        x = a + (b-a)*(.28 + j*.19)
        p.block("handle", BOARD, x, x+.049, rim, hi-.45+.114*j, .37, .426, grain=(0, 1))
    p.block("rake", BOARD, x-.21, x+.264, hi-.236, hi-.17, .338, .427)
    for j in range(6):
        u = x-.18+.078*j
        p.block("tooth", OAK, u, u+.022, hi-.341, hi-.225, .348, .372, grain=(0, 1))


def tier(p, r, s, high, rear):
    if s["asset"] == "Hayrack" and not rear:
        import hayrack

        return hayrack.front(p, r, s)
    inside = (rear or s["asset"] == "CourtEast" or (s["asset"] == "Tanpit" and not high)) and p.lod
    z, t, *_ = dims(s, high, "wood")
    f = Frame(p if inside or p.lod == 2 else wall(p), box(-r, z, r, t))
    if s.get("new_plot") and not rear and (s["base"] == "stone" or s["asset"] == "Bearer"):
        f.plane.keep_back = ("plate_bed", "post_", "lap_pier")
        f.plane.inner_lime = z
    if not rear and s["gable"] == "double":
        f.plane.keep_back = ("plate_bed", "post_")
    if s["asset"] == "Whorl" and high and not rear and p.lod == 1:
        f.plane.keep_back = ("post_", "lap_", "stud_")
    if s["asset"] in ("CourtWest", "Tanpit", "Brad") and high and p.lod == 1 and not rear:
        from courtyard import Hall

        f.plane = Hall(p.mesh, p.name, p.o, p.u)
        if s["asset"] in ("Tanpit", "Brad"):
            p.block("lining", OAK, -r, r, z-.015, t+.015, .194, None)
    if s["asset"] == "Rein" and high and p.lod == 1 and not rear:
        f.plane.keep_back = ("through", "post_", "lap_", "stud_")
    pattern = s["braces"].split("/")[int(high)]
    lights = s["upper" if high else "lower"]
    if rear:
        lights = [(x, min(w, 0.92), "wood", 0) for x, w, kind, _ in lights[:1]]
    gaps = []
    for i, item in enumerate(lights):
        mid, w, kind, angle = item
        a, b = mid - w / 2, mid + w / 2
        _, _, lo, hi = dims(s, high, kind)
        key = str(i)
        f.beam("rail_sill" + key, a, b, lo - 0.14, lo)
        f.beam("light" + key, a, b, lo, hi, mat=None)
        f.beam("rail_head" + key, a, b, hi, hi + min(0.138, t - hi))
        if not high and s["base"] == "stone":
            f.beam("masonry_" + key, a, b, z, lo - 0.14, mat=STONE if p.lod != 2 else OAK)
        elif high and i and s["apron"] and not p.lod and not rear:
            f.brace(
                "lap_breast" + key,
                box(a, z, b, lo - 0.14),
                (a, z + 0.064),
                (min(b, a + 0.74), lo - 0.14),
                0.125,
            )
        opening(p, "light" + key, item, lo, hi, s["trade"])
        gaps.append((a, b, 0.132, "stud"))
    if not high and not s.get("stall_wall"):
        a, b = s["entry"]
        double = b - a > 1.4
        hi = min(t - 0.181, 2.476 if double else 2.305)
        f.beam("door", a, b, z, hi, mat=None)
        role = "jamb" if double else "post"
        f.beam(role + "_header", a, b, hi, hi + 0.173)
        gaps.append((a, b, 0.18, role))
    if not high and not rear and "stable" in s:
        from posthof import passage

        l, h = s["stable"]
        passage(p, f, l, h, z, t)
        gaps.append((l, h, 0.222, "jamb"))
    ends = [(-r, -r + 0.20, "post"), (r - 0.20, r, "post")]
    for a, b, w, role in gaps:
        ends.extend([(a - w, a, role), (b, b + w, role)])
    ends.sort()
    for i, (l, h, role) in enumerate(ends):
        if s["asset"] == "Sliver" and i == (len(ends) - 1 if rear else 0):
            f.beam(role + "_" + str(i), l, h, z, t, True)
        elif s["frame_type"] == "continuous" and p.lod != 2 and i in (0, len(ends) - 1):
            f.reserve_corner("through" + str(i), box(l, z, h, t))
            if not high:
                p.block("through" + str(i), OAK, l, h, z, s["eave"] - 0.18, 0, 0.2, grain=(0, 1))
        else:
            f.beam(role + "_" + str(i), l, h, z, t, True)
        if not rear and i % 2 == 0:
            peg(p, (l + h) / 2, t - 0.137, d(role))
    for j, ((_, a, _), (b, _, _)) in enumerate(zip(ends[::2], ends[1::2])):
        assert a <= b, (s["asset"], a, b)
        count = max(1, int(np.ceil((b - a) / 2.3)))
        if (
            high
            and s.get("return_step")
            and not rear
            and ((s["return_step"] < 0 and not j) or (s["return_step"] > 0 and j == len(ends) // 2 - 1))
        ):
            count = 1 if b - a < 2.6 else count
        if s["frame_type"] == "close_stud" and high and b - a > 0.89:
            count += 1
        span = np.linspace(a - 0.083, b + 0.083, count + 1)
        for k, (u, v) in enumerate(zip(span, span[1:])):
            key = f"{j}_{k}"
            if k:
                f.beam("post_extra" + key, u - 0.083, u + 0.083, z, t, True)
            leg = pattern[(j + k) % len(pattern)]
            left, right = u + 0.083, v - 0.083
            if s["asset"] == "Prune" and high and not rear and right > r-.201 and not p.lod:
                # У правой стойки живая кромка поднимает верх ригеля на 11 мм.
                # Изнутри сруб зашит досками на всю ширину последней ячейки.
                for index in range(7):
                    a,b=np.linspace(left-.043,right+.043,8)[index:index+2]
                    p.block("lining"+str(index),OAK,a,b,z,t,.202,.232,grain=(0,1))
            if not high and s["base"] == "stone":
                # Старые каменные простенки между дубовыми опорами. Плотник
                # поднимает ригель над кладкой, не продолжает раскос в камне.
                height = s["masonry"][j % len(s["masonry"])]
                f.beam("masonry_pier" + key, left, right, z, height, mat=STONE if p.lod != 2 else OAK)
                if height < t - 0.25:
                    f.beam("plate_bed" + key, left, right, height, height + 0.132)
                    if (
                        right - left > 0.46
                        and t - height > 0.74
                        and not rear
                        and (p.lod != 2 or s["front"] == "eaves")
                    ):
                        begin, end = (left, right) if leg != "r" else (right, left)
                        f.brace(
                            "lap_pier" + key,
                            box(left, height + 0.132, right, t),
                            (begin, height + 0.257),
                            (end, t - 0.18),
                            0.138,
                        )
            elif not high and not rear and j == s.get("wattle_bay") and k == 0:
                from hayrack import relief

                assert right - left > 1.17
                relief(p, f, left + 1.558, s.get("rod_start", .546))
                f.beam("rail_" + key, left, right, 1.46, 1.59)
                f.brace("lap_" + key, box(left, 1.59, right, t), (left, 1.72), (right, t - .16), .14)
            elif not rear and leg == "o" and s.get("use") in ("tool_shelter", "tools"):
                tool_bay(p, f, key, left, right, z, t)
            elif not rear and leg in ("p", "u") and s.get("yard_cladding") and right - left > .24:
                plank_bay(p, f, key, left, right, z, t, leg == "u")
            elif s["asset"] == "Bast" and not rear and j == 1:
                # Поле с выпученной стеной удерживает наружная подпорка.
                f.beam("rail_" + key, left, right, 1.732, 1.864)
            elif not rear and high == (s["base"] == "stone") and j == s.get("lime_bay") and not k:
                # После замены нижнего ригеля заново затёрли поле до него.
                cut = z + .78 if high else min(1.48, .98 + (right-left)*.26)
                f.beam("rail_repair", left, right, cut, cut+.138)
                f.beam("relime", left, right, z, cut, mat=None)
                from section import LIME

                f.plane.solid("relime", LIME, box(left, z, right, cut), .006, .20)
                if right-left > .54:
                    f.brace("lap_" + key, box(left, cut+.138, right, t),
                            (right, cut+.261), (left, t-.17), .135)
            elif not rear and not high and not k and (
                (s["asset"] == "Bast" and j == 4) or (p.lod < 2 and j == s.get("board_patch"))
            ):
                # Низ подгнившего поля забран тремя дубовыми плахами.
                f.beam("rail_repair", left, right, 1.175, 1.317)
                f.beam("patch", left, right, z, 1.175, mat=None)
                for i in range(3):
                    lo = z + (1.175 - z) * i / 3
                    f.plane.block(
                        "board" + str(i),
                        OAK,
                        left,
                        right,
                        lo,
                        lo + (1.175 - z) / 3,
                        -0.016 + i * 0.012,
                        0.16,
                        tone=1.16 - i * 0.17,
                    )
                f.brace("lap_" + key, box(left, 1.317, right, t), (left, 1.45), (right, t - 0.19), 0.14)
            else:
                tie(
                    f,
                    key,
                    left,
                    right,
                    z,
                    t,
                    leg,
                    rear
                    or (p.lod == 1 and s["asset"] == "Parcel" and not high)
                    or (high and "return_step" in s and (j == 0 or j == len(ends) // 2 - 1))
                    or (p.lod == 2 and s["asset"] not in ("Tenon", "CourtEast", "Thimble", "Pin", "Clout", "Flitch")),
                )
    start = len(p.mesh.faces)
    f.close()
    if s["asset"] == "Bast" and not rear:
        for face in p.mesh.faces[start:]:
            xyz = face[2]
            x, y, h = xyz.T
            bend = np.clip(np.minimum((x + 7.415) / 0.28, (-5.32 - x) / 0.26), 0, 1)
            y -= bend * 0.059 * np.clip((h - z) / (t - z), 0, 1)


def attic_ends(p, r, s):
    # Через одну пару стропил. До дальнего плана включительно остаётся
    # торцевой распил уличной балки, на двух ближних видны и щёки.
    h = s["eave"]
    n = max(3, round(2 * r / 1.76))
    for k in range(n):
        x = (2 * k + 1 - n) * r / n
        p.block(
            f"attic_end{k}",
            OAK,
            x - 0.094,
            x + 0.094,
            h - 0.167,
            h - 0.012,
            -0.071,
            None if p.lod == 2 else 0.094,
            end=True,
            tone=1.16,
        )


def front(p, r, s, jet, rear):
    if s["asset"] in ("Nailshop", "Tendril") and p.lod == 1 and not rear:
        p.block("lining", OAK, -r-.074, -r+.68, .26, s["datum"]+.07, .192, None)
    if s["asset"] == "Kersey" and not rear and not p.lod:
        # Изнанка стыка ставни с прилавком на узком фасаде.
        p.block("lining", OAK, -.59, .54, .24, s["datum"]+.18, .278, None)
    if s["asset"] in ("Thread", "Foal") and not rear and p.lod < 2:
        p.block("lining", OAK, -r, r, -1.56, s["datum"], .194, None)
    if s["asset"] == "Hopper" and not rear and p.lod < 2:
        # Изнанка у левого косяка широких ворот над кладкой.
        p.block("lining", OAK, -.45, .45, .22, s["datum"]+.35, .262, None)
    if s["asset"] == "PomaceRack" and not rear and p.lod == 1:
        p.block("lining", OAK, -r, -r+.71, s["datum"], s["eave"], .182, None)
    if s["asset"] == "BeamScale" and rear and not p.lod:
        p.block("lining", OAK, -.29, .29, .36, s["datum"], .194, None)
    if s["asset"] == "Groom" and not rear and not p.lod:
        # Изнанка за косяками ворот и стойками зарешеченных окон.
        p.block("lining", OAK, -r, r, .36, 2.64, .273, None)
    if s.get("head_step") and not rear:
        # Под уступом венца видна изнанка угловой стойки.
        p.block("lining", OAK, r-.42, r-.046, s["datum"]+.12, s["eave"]-.03, .157, None)
    if s["asset"] == "Crust" and not p.lod:
        p.block("lining", OAK, -r, r, .26, s["eave"] + .04, .193, None)
    if s["asset"] == "Picket" and p.lod:
        p.block("lining", OAK, -r-.18, r+.18, .16, s["eave"]+.06, .171, None)
    if s["asset"] == "Spur" and rear and p.lod == 1:
        p.block("corner", OAK, -r - 0.02, -r + 0.16, s["datum"], s["eave"], -0.015, 0.225, grain=(0, 1))
    if s["asset"] == "Brack" and not rear:
        p.block("lining", OAK, s["entry"][0] - 0.21, s["entry"][1] + 0.21, 0.11, s["datum"], 0.418, None)
    if (s["asset"] == "Bough" and p.lod) or (s["asset"] == "Kindling" and rear and not p.lod):
        p.block("lining", OAK, -r - 0.066, r + 0.066, -1.56, s["eave"] + 0.045, 0.175, None)
    if "common_arch" in s:
        from common_arch import facade

        return facade(p, r, s, rear)
    if rear and s.get("return_step"):
        p.block("lining", OAK, -r, r, -1.56, s["datum"] - 0.286, 0.148, None)
        p.block("lining", OAK, -r, r, s["datum"] - 0.286, s["eave"], 0.152, None)
    if rear and s["asset"] in ("Rein", "Skillet"):
        from returns import courtyard

        return courtyard(p, r, s)
    if rear and s.get("solid_walls"):
        from former import rubble_wall

        rubble_wall(p, -r, r, s, True)
        return p
    if rear and s.get("yard_opening"):
        from returns import side

        side(p, -r, r, dict(s, jetty=0, square_side=s["yard_opening"]))
        return p
    if rear and s["asset"] == "Scullery":
        from returns import side

        # Задняя стена легче каменного фасада, дворовая ставня между связями.
        side(p, -r, r, dict(s, base="timber", square_side=(0, 0.137, 0.89, "hatch", 0, -1, 0)))
        return p
    datum = s["datum"]
    a, b = s["entry"]
    single = s["floors"] == 1
    cap = s["eave"] - 0.18 if single else datum - 0.286
    if (
        s.get("new_plot")
        and rear
        and (
            p.lod
            or s["asset"]
            in (
                "Parcel",
                "Candle",
                "Herbs",
                "Press",
                "Girdle",
                "Reel",
                "Lath",
                "Nail",
                "Saline",
                "Heddle",
                "Chisel",
                "Poise",
                "Clasp",
            )
        )
    ):
        p.block("base", STONE, -r, r, -1.56, 0.534, 0, 0.2)
        p.block(
            "door",
            OAK,
            a,
            b,
            0.534,
            min(cap - 0.181, 2.476 if b - a > 1.4 else 2.305),
            0,
            0.20 if not p.lod else None,
            grain=(0, 1),
        )
        mosaic(p, r, s, False)
        if not single:
            p.block("tie", OAK, -r, r, datum - 0.286, datum + 0.282, 0, 0.20)
            mosaic(p, r, s, True)
        # На короткой косой стене оставляем две опоры под стропилами.
        inset = .20 if p.lod == 1 and s["asset"] in ("Wickend", "Cleatpin", "Propvine") else 0
        if inset:
            for x in (-r, r-inset):
                p.block("post_end", OAK, x, x+inset, s["eave"]-.18, s["eave"], -.006, .20, grain=(0, 1))
        p.block("cap", OAK, -r+inset, r-inset, s["eave"]-.18, s["eave"], 0, .20)
        return p
    if "stable" in s and not rear:
        l, h = s["stable"]
        widths = [(-r, l), (h, a), (b, r)]
    else:
        widths = [(-r, a), (b, r)]
    for i, (l, h) in enumerate(widths):
        base(p, l, h)
        if rear or not s.get("stone_ground"):
            p.block("plate" + str(i), OAK, l, h, 0.36, 0.534, d("plate"), 0.20)
    if not rear:
        door(
            p,
            a,
            b,
            min(cap - 0.181, 2.476 if b - a > 1.4 else 2.305),
            b - a > 1.4,
            step=s.get("step", 0.068),
            dutch=s["entry_type"] == "split",
            pivot=s.get("gate_pivot", False),
        )
    else:
        p.block("threshold", STONE, a, b, -1.56, 0.156, d("threshold"), 0.2)
        p.block(
            "board",
            OAK,
            a,
            b,
            0.156,
            min(cap - 0.181, 2.476 if b - a > 1.4 else 2.305),
            0.11,
            0.20,
            grain=(0, 1),
            tone=0.69,
        )
    if s.get("stone_ground") and not rear:
        from hafner import stone_ground

        stone_ground(p, r, s, cap)
    else:
        tier(p, r, s, False, rear)
    if not rear and not p.lod:
        from fixtures import hitch, brooms

        if "stable" in s:
            from posthof import tether

            tether(p)
        if s["asset"] in ("Bast", "Stitch") or s.get("shore"):
            # Короткая опора у входа слуги стоит на каменной подкладке.
            foot = Plane(
                p.mesh,
                "shore",
                p.point(-5.96 if s["asset"] == "Bast" else s.get("shore", -3.76), 0, 0),
                p.depth,
            )
            foot.block("stone", STONE, -0.94, -0.53, -0.154, 0.162, -0.18, 0.18)
            foot.solid(
                "prop",
                OAK,
                Polygon(
                    [(-0.807, 0.162), (-0.662, 0.162), (-0.04, 2.715), (-0.04, 2.974), (-0.157, 2.974)]
                ),
                -0.067,
                0.067,
                (0.7, 2.81),
            )
        if s["asset"] == "Bore":
            from fixtures import conduits

            conduits(p)
        if s["asset"] == "Chisel":
            from fixtures import mason

            mason(p)
        if s["asset"] == "Spigot":
            from fixtures import offcuts

            offcuts(p)
        if s["asset"] == "Reiff":
            from fixtures import cellar

            cellar(p, a)
        if s["asset"] == "Rein":
            hitch(p, 2.31, 12)
        if s["trade"] == "groom" and not s.get("new_plot"):
            hitch(p, 1.16)
        elif s["trade"] == "brooms":
            brooms(Plane(p.mesh, "rack", p.point(-0.92, 0, 0), p.u) if s["asset"] == "Twig" else p)
    span = r - 0.2 if s["frame_type"] == "continuous" else r
    p.block("cap", OAK, -span, span, cap, s["eave"] if single else datum - 0.11, d("plate"), 0.20)
    if single:
        if s.get("attic_ends") and not rear:
            attic_ends(p, r, s)
        return p
    deck(p, span, datum, jet, np.linspace(-span + 0.12, span - 0.12, round((span * 2 - 0.24) / 0.76) + 1))
    up = Plane(p.mesh, p.name + "upper", p.point(0, 0, -jet), p.u)
    up.block("sole", OAK, -span, span, datum + 0.11, datum + 0.282, d("plate"), 0.20)
    up.block("head", OAK, -r, r, s["eave"] - 0.18, s["eave"], d("plate"), 0.2)
    if s.get("attic_ends") and not rear:
        attic_ends(up, r, s)
    tier(up, r, s, True, rear)
    if "stable" in s and not rear:
        from merchant import winch

        winch(up, sum(s["stable"]) * 0.5, s["eave"] - 0.084)
    return up


def flank(p, a, b, s):
    if s["asset"] in ("Nailshop", "Tendril") and p.lod == 1 and p.u[1] < 0:
        p.block("lining", OAK, b-1.42, b+.15, .26, s["datum"]+.07, .165, None)
    if s["asset"] == "Hidework" and p.lod == 2 and p.u[1] < 0:
        p.block("lining", OAK, a-.15, b+.15, -1.56, .82, .182, None)
    if (s["asset"] == "Footman" and p.lod == 2 or s["asset"] == "Seedling" and p.lod != 1) and p.u[1] > 0:
        # Изнутри закрываем стык косого щипца и верхней обвязки.
        p.block("lining", OAK, a-.11, b+.11, s["eave"]-.61, s["eave"]+.08, .162, None)
    if s["asset"] == "Kersey" and p.lod == 2:
        p.block("lining", OAK, a-.174, b+.174, -1.56, s["eave"]+.135, .166, None)
    if s["asset"] in ("Kersey", "Patchwork") and p.u[1] > 0:
        # Входящий угол над обвязкой со стороны косого торца.
        p.block("lining", OAK, a-.156, b+.156, s["datum"]-.27, s["datum"]+.35, .168, None)
    if s.get("yard_cladding") and (p.lod == 2 or (p.lod == 1 and s["asset"] == "Foal")):
        p.block("lining", OAK, a-.054, b+.054, -1.56, s["eave"]+.061, .167, None)
    if s["asset"] == "Winepress" and p.lod == 2 and p.u[1] > 0:
        p.block("lining", OAK, a-.096, b+.096, .34, s["eave"]+.16, .175, None)
    if s["asset"] in ("Cleft", "Foal", "Quince") and p.lod == 2:
        p.block("lining", OAK, a-.15, b+.15, s["eave"]-.42, s["eave"]+.12, .164, None)
    if (s.get("head_step") or s["asset"] == "Grist") and p.u[1] > 0 and p.lod == 2:
        p.block("lining", OAK, a-.12, b+.12, s["datum"]-.32, s["eave"]+.19, .174, None)
    if s["asset"] in ("Tanpit", "Lintel") and p.u[1] < 0:
        p.block("lining", OAK, a - 0.1, b + 0.1, 0.29, s["eave"] + 0.02, 0.164, None)
    if s["asset"] in ("Chaff", "Sprig"):
        p.block("lining", OAK, a - 0.18, b + 0.18, -1.56, s["eave"] + 0.01, 0.167, None)
    if (s["asset"] == "Trellis" and p.lod == 2) or (s["asset"] in ("Batten", "Curd") and p.lod == 1):
        p.block("lining", OAK, a - 0.18, b + 0.18, -1.56, s["eave"] + 0.01, 0.167, None)
    if s.get("solid_walls"):
        from former import rubble_wall

        return rubble_wall(p, a, b, s)
    from neighbours import long_wall

    if (
        (s["asset"] in ("Dray", "Kindling") and p.u[1] < 0)
        or (s["asset"] == "Collar" and p.lod == 2)
        or (s["asset"] == "Bough" and p.lod)
    ):
        # За обвязкой срезанного торца остаётся сплошная внутренняя доска.
        p.block("lining", OAK, a - 0.18, b + 0.18, 0.29, s["eave"] + 0.032, 0.163, None)

    if s["asset"] == "Platter" and p.lod:
        p.block("lining", OAK, a - 0.211, b + 0.211, -1.56, s["eave"] + 0.109, 0.157, None)
    if s.get("abut") and s["abut"][int(p.u[1] > 0)] < 0.1:
        from close_row import cheek

        return cheek(p, a, b, s)
    if s["asset"] == "Oven" and p.lod == 2 and p.u[1] > 0:
        # Изнанка продольного пояса на остром углу. При взгляде
        # изнутри сквозь два уступа виден торец перекрытия.
        p.block("lining", OAK, a - 0.09, b, s["datum"] - 0.45, s["datum"] + 0.56, 0.173, None)
    if s["asset"] in ("Trug", "Churn", "Chisel", "Spoke", "Spline") and p.lod == 2:
        # Изнанка цоколя под косой обвязкой. На длинной стене нет
        # отдельных торцов заполнения у дальнего уровня.
        p.block("lining", OAK, a - 0.18, b + 0.18, -1.56, s["eave"] + 0.06, 0.167, None)
    if s["asset"] == "Quill" and p.lod:
        p.block("lining", OAK, a - 0.18, b + 0.18, -1.56, s["eave"] + 0.06, 0.167, None)
    if (
        p.lod < 2
        and "square_side" in s
        and not (
            s["asset"]
            in ("Plane", "Churn", "Chisel", "Spoke", "Trug", "Runner", "Batten", "Curd", "Clasp", "Spill", "Tanpit", "Brad")
            and p.lod
        )
        and not (s["asset"] == "Quill" and p.lod)
        and not (s["asset"] == "Girdle" and p.lod and p.u[1] < 0)
        and not (s["asset"] == "Winepress" and p.lod and p.u[1] > 0)
    ):
        from returns import on_wall, side

        if plan := on_wall(s, int(p.u[1])):
            return side(p, a, b, plan)
    if not p.lod and s.get("return_wall", {}).get("side") == int(p.u[1]):
        from alley import side_wall

        return side_wall(p, a, b, s)
    if p.lod and not (s["frame_type"] == "continuous" and p.lod == 1 and s["asset"] != "Mortise"):
        # Издали видна мозаика стены и вынос, закрытые торцы не строим.
        if s["asset"] in ("Tow", "Whorl", "Candle", "Tenant", "Curry", "Girdle") and p.lod == 1:
            # Завести торцы поля за щёку угловой стойки при скосе двора.
            if p.u[1] > 0:
                a -= 0.025
            else:
                b += 0.025
        lap = (
            0.026
            if (p.lod == 2 or s["asset"] == "Curry")
            and (s.get("street_card") == 2 or s.get("quoins"))
            and s["asset"] != "Bowl"
            else 0.0
        )
        if s["asset"] in ("Pear", "Girdle", "Rushlight", "Cleft", "Cordwood") and p.lod == 2:
            lap = 0.119
        end_depth = (
            0.20 if s["front"] == "eaves" or s["asset"] in ("Pomace", "Awl", "Mandrel", "Cress") else None
        )
        simple = p.lod == 2 and (
            s["asset"]
            in (
                "Churn",
                "Chisel",
                "Trug",
                "Reiff",
                "Pullet",
                "Pail",
                "Parcel",
                "Candle",
                "Ladle",
                "Butcher",
                "Axle",
                "Nail",
                "Spun",
                "Dray",
                "Clout",
                "Poise",
                "Tanpit",
                "Curd",
                "Clasp",
                "Spelt",
                "Lath",
            )
            or (s["asset"] == "Pin" and p.u[1] > 0)
        )
        # На длинном косом торце Cress завести цоколь за нижний венец.
        seat = 0.378 if s["asset"] == "Cress" else 0.36
        p.block("base", STONE if p.lod == 1 else OAK, a, b, -1.56, seat, 0, None if simple else end_depth)
        p.block(
            "plate",
            OAK,
            a,
            b,
            0.36,
            0.534 if simple else 0.534 + lap,
            d("plate") if (p.lod == 1 or lap) and not simple else 0,
            0.20 if (p.lod == 1 or lap) and not simple else None,
        )
        t = s["eave"] - 0.18
        levels = [(0.534, s["datum"] - 0.23), (s["datum"] + 0.11, t)] if s["floors"] >= 2 else [(0.534, t)]
        for idx, (lo, hi) in enumerate(levels):
            u, v = (a - s["jetty"] * idx, b) if p.u[1] > 0 else (a, b + s["jetty"] * idx)
            field_plane = Plane(p.mesh, p.name + str(idx), p.o, p.u) if s.get("attic_ends") else p
            f = Frame(field_plane, box(u, lo, v, hi))
            for j, x in enumerate(
                np.linspace(
                    u,
                    v,
                    max(
                        4,
                        int(
                            np.ceil(
                                (v - u)
                                / (
                                    2.48 if s["asset"] == "LederSechs" else
                                    2.3
                                    if s["asset"]
                                    in (
                                        "Shears",
                                        "Footman",
                                        "Oven",
                                        "Hayrack",
                                        "Hayrick", "Longroom", "Drawknife",
                                        "Rick",
                                        "Rushlight",
                                        "Runner",
                                        "Vintage",
                                        "Chaff",
                                        "Sprig",
                                    )
                                    else 2.85
                                    if s["asset"] == "Coil"
                                    else 3.2
                                )
                            )
                        )
                        + 1,
                    )
                    if p.lod == 2 and s.get("new_plot")
                    else max(6, round((v - u) / 2.5) + 1),
                )[1:-1]
            ):
                f.beam("post_" + str(j), x - 0.09, x + 0.09, lo, hi, True)
            f.close()
        if len(levels) == 2:
            p.block(
                "belt",
                OAK,
                a,
                b,
                s["datum"] - 0.23 - lap,
                s["datum"] + 0.11 + lap,
                d("plate") if p.lod == 1 or lap else 0,
                0.20
                if p.lod == 1 or s.get("attic_storey") or s.get("street_card") in (2, 6) or s.get("quoins")
                else None,
            )
        # Длинная обвязка закрывает верх кладки. На дальней мозаике
        # оставляем нахлёст на непараллельных боковых сторонах амбара.
        lip = (
            0.024
            if (end_depth or s.get("new_plot"))
            and p.lod == 2
            and (len(levels) == 2 or s["asset"] in ("Host", "Awl", "Brine", "Mandrel", "Hayrack", "Taper", "Stitchery"))
            else 0
        )
        if s["asset"] in ("Rive", "Chaff") and p.lod == 2:
            lip = 0.061
        if s["asset"] in ("Pear", "Girdle", "Rushlight", "Cleft", "Cordwood") and p.lod == 2:
            lip = 0.16
        if lip and s.get("new_plot"):
            end_depth = 0.12
        p.block(
            "cap",
            OAK,
            u,
            v,
            t - lip,
            s["eave"],
            d("plate") if p.lod == 1 or lip else 0,
            0.20 if p.lod == 1 else end_depth,
        )
        return
    if (
        s.get("attic_storey")
        or s["asset"]
        in (
            "Cane", "Windfall", "Mortise", "Celery", "Muslin", "Herbpot", "Longroom", "Oatbag", "Parlour",
            "Dustpan",
            "Bantam",
            "Parcel",
            "Sill",
            "Broth",
            "Page",
            "Bearer",
            "Shuttle",
            "Distaff",
            "Herbs",
            "Adze",
            "Tow",
            "Hod",
            "Twig",
            "Heddle",
            "Rushlight",
            "Churn",
            "Chisel",
            "Bore",
            "Clasp",
            "Chaff",
            "Quintal",
            "Tanpit",
        )
        or (s.get("new_plot") and s["trade"] in ("scales", "weaver") and s["front"] == "eaves")
        or s["asset"] in ("Spoke", "Spline")
    ) and not p.lod:
        # Невидимая из тесного прохода стена под жилым ярусом.
        from section import LIME

        base(p, a, b)
        posts = np.linspace(a + 0.09, b - 0.09, max(7, int(np.ceil((b - a) / 3.18)) + 1))
        for k, (u, v) in enumerate(zip(posts, posts[1:])):
            for j, (low, high) in enumerate(
                [(0.54, s["datum"] - 0.09), (s["datum"] + 0.09, s["eave"] - 0.18)]
            ):
                p.block(f"wash{k}/{j}", LIME, u + 0.09, v - 0.09, low, high, 0.016, 0.194)
        for k, x in enumerate(posts):
            p.block("post_" + str(k), OAK, x - 0.09, x + 0.09, 0.36, s["eave"], -0.019, 0.194, grain=(0, 1))
        for k, y in enumerate((0.36, s["datum"] - 0.09, s["eave"] - 0.18)):
            p.block("tie" + str(k), OAK, a, b, y, y + 0.18, -0.026, 0.194)
        if s["jetty"]:
            u, v = (a - s["jetty"], a) if p.u[1] > 0 else (b, b + s["jetty"])
            p.block("jetty", OAK, u, v, s["datum"] - 0.12, s["eave"], 0, 0.194, grain=(0, 1))
        return
    if s["floors"] >= 2:
        return long_wall(
            p.mesh,
            p,
            a,
            b,
            s["datum"],
            s["eave"],
            s["jetty"],
            s["frame_type"] == "continuous",
            0.126 if s["trade"] == "rope" else 0.118,
        )
    base(p, a, b)
    p.block("plate", OAK, a, b, 0.36, 0.534, d("plate"), 0.2)
    p.block("head", OAK, a, b, s["eave"] - 0.18, s["eave"], d("plate"), 0.2)
    frame = Frame(p if p.lod else wall(p), box(a, 0.534, b, s["eave"] - 0.18))
    for i, x in enumerate(np.linspace(a, b, 7)[1:-1]):
        frame.beam("post_" + str(i), x - 0.09, x + 0.09, 0.534, s["eave"] - 0.18, True)
    frame.close()


def sheathe(f, p, key, shape):
    f.add("reserve" + key, shape, mat=None)
    p.solid(
        key,
        OAK,
        shape,
        0.032 if p.lod != 2 else 0,
        0.156
        if p.lod == 2
        and (
            p.mesh.seed in ("house_Cart", "house_Rive", "house_Pressing", "house_Spade")
            or (p.mesh.seed == "house_Pin" and key == "crown")
        )
        else None,
        (0, 1),
        tone=0.74,
    )
    if p.lod:
        return
    left, low, right, top = shape.bounds
    edges = np.linspace(left, right, round((right - left) / 0.214) + 1)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        board = shape.intersection(box(a + 0.003, low, b - 0.003, top))
        if board.area > 0.002:
            p.solid(key + str(i), OAK, board, -0.007, 0.032, (0, 1))


def attic(p, r, eave, top, clip, s, rear):
    slope = (top - eave) / r
    apex = top - 0.151 * hypot(1, slope)
    shape = Polygon([(-r, eave), (r, eave), (0, top)]).intersection(box(-r, eave, r, clip))
    if s.get("outskirts") and not rear and s["gable"] == "planked":
        # Сплошная зашивка неотапливаемого чердака, без двери и наличников.
        sheathe(Frame(p, shape), p, "boarding", shape)
        return
    if s["asset"] == "PomaceRack" and not rear and p.lod < 2:
        p.block("lining", OAK, -.79, .79, eave-.07, eave+1.97, .175, None)
    if s["asset"] == "LederSechs" and rear and not p.lod:
        # Изнанка стойки на стыке с известковой набивкой у заднего конька.
        p.block("lining", OAK, -.64, .64, top-2.37, top-1.28, .187, None, grain=(0, 1))
    if (
        (s["asset"] in ("Cleft", "Spade", "Wickend", "Medlar") and not rear and p.lod == 2)
        or (s["asset"] in ("Daywork", "Cleatpin", "Baldric", "Hireling", "Pageboy") and rear and not p.lod)
    ):
        p.solid("lining", OAK, shape, .177, None, (0, 1))
    if s["asset"] in ("Crust", "Picket", "Foal", "Quince") and (rear or p.lod == 2):
        p.solid("lining", OAK, shape, .177, None, (0, 1))
    if s["asset"] == "Arbour" and not rear and p.lod == 1:
        # Т-стык затяжки со стойкой над сдвинутым чердачным окном.
        z = eave + s["loft"][3] + .15
        p.block("lining", OAK, -1.55, 1.55, z-.38, z+.38, .187, None)
    if s["asset"] == "Chaff" and not rear and p.lod == 2:
        # Изнанка досок до стропил над люком у полувальмы.
        p.solid("lining", OAK, shape.intersection(box(-r, eave + 1.82, r, clip)), 0.145, None, (0, 1))
    if s["asset"] in ("Skep", "Rushwick") and not rear and not p.lod:
        # Изнанка центральной стойки глухого щипца до затяжки.
        p.block("lining", OAK, -0.19, 0.19, eave - 0.04, eave + 1.52, 0.185, None, grain=(0, 1))
    if s["asset"] in ("Heddle", "Rushlight", "Clout", "Quince", "Winepress", "Feedbin") and rear and p.lod < 2:
        # Поле сзади вдвое шире уличного. Доски до стропил.
        sheathe(Frame(p, shape), p, "backboards", shape)
        return
    if (rear or s["asset"] == "Page") and p.lod == 2 and s.get("new_plot"):
        p.solid("planks", OAK, shape, 0, None, (0, 1))
        return
    f = Frame(
        p
        if p.lod == 2 or (p.lod and (rear or s.get("new_plot") or (r > 3.5 and s["gable"] != "split")))
        else wall(p),
        shape,
    )

    if s["asset"] == "Mandrel" and rear and not p.lod:
        f.plane.inner_lime = eave
        f.plane.keep_back = ("post_", "lap_", "plate_")
    if (
        (s.get("solid_walls") or s["asset"] in ("Skillet", "Taper", "Buckle", "Cress", "Stitch"))
        and not rear
        and p.lod == 1
    ):
        f.plane = wall(p)
    if s["asset"] == "Bearer" and not rear and not p.lod:
        f.plane.inner_lime = eave
        f.plane.keep_back = ("post_", "lap_")

    def x(h):
        return (apex - h) / slope

    for sign in (-1, 1):
        nose = [(0, top), (0, apex)]
        if (s["gable"] == "hay" or s["asset"] in ("Pressing", "Keg")) and not rear and clip < apex:
            # Точки запила стропила общие с краем обшивки до среза полувальмы.
            h = eave + s["loft"][3]
            nose = [(sign * (top - clip) / slope, clip), *((sign * x(t), t) for t in (clip, h + 0.15, h))]
        f.add(
            f"post_rafter{sign}",
            Polygon([(sign * r, eave), *nose, (sign * x(eave), eave)]),
            (-sign, slope),
        )
    mid, width, offset, rise = s["loft"]
    lo = eave + offset
    hi = eave + rise

    def rail(label, t):
        f.add(label, Polygon([(-x(t), t), (x(t), t), (x(t + 0.15), t + 0.15), (-x(t + 0.15), t + 0.15)]))

    style = s["gable"]
    if style in ("boards", "hay") and not rear:
        # Дощатый щипец в четвертях стропил. Стойки и воротина остаются открытыми.
        ends = (mid - width / 2 - 0.152, mid + width / 2 + 0.152) if style == "boards" else ()
        for side, edge in enumerate(ends):
            sign = 1 if side else -1
            g = Polygon([(edge, eave), (sign * x(eave), eave), (sign * x(hi), hi), (edge, hi)])
            sheathe(f, p, "lower" + str(side), g)
        peak = min(clip, apex)
        tip = [(0, apex)] if peak == apex else [(x(peak), peak), (-x(peak), peak)]
        sheathe(f, p, "crown", Polygon([(-x(hi + 0.15), hi + 0.15), (x(hi + 0.15), hi + 0.15), *tip]))
    rail("plate_collar", hi)
    if not rear and s.get("attic_lights"):
        # Три небольших света под одной затяжкой и широкий срез полувальмы.
        for i, (centre, span) in enumerate(s["attic_lights"]):
            a, b = centre-span/2, centre+span/2
            f.beam(f"post_left{i}", a-.143, a, eave, hi, True)
            f.beam(f"post_right{i}", b, b+.143, eave, hi, True)
            f.beam(f"rail_foot{i}", a, b, lo-.134, lo)
            f.beam(f"light{i}", a, b, lo, hi, mat=None)
            opening(p, f"loft{i}", (centre, span, "wood" if i == 1 else "grille", 0), lo, hi, s["trade"])
        f.beam("post_centre", -.085, .085, hi+.15, clip, True)
        f.close()
        return
    if not rear and style in ("vents", "slit"):
        # Один продух или два глаза с разделительной стойкой под затяжкой.
        # Откосы доходят до внутреннего теневого щита на всех расстояниях.
        a, b = mid-width/2, mid+width/2
        f.beam("post_left", a-.136, a, eave, hi, True)
        f.beam("post_right", b, b+.136, eave, hi, True)
        f.beam("rail_foot", a, b, lo-.133, lo)
        holes = [(a, b)]
        if style == "vents":
            f.beam("post_divider", mid-.061, mid+.061, lo, hi, True)
            holes = [(a, mid-.061), (mid+.061, b)]
        for i, (u, v) in enumerate(holes):
            f.beam(f"vent{i}", u, v, lo, hi, mat=None)
            p.block("shadow", OAK if p.lod else "Dark", u, v, lo, hi,
                    .155 if p.lod < 2 else 0, None, grain=(0, 1), tone=.70)
            if p.lod < 2:
                for left in (u, v-.032):
                    p.block("jamb", OAK, left, left+.032, lo, hi, .01, .156, grain=(0, 1))
        edges = [a-.136, b+.136]
    elif not rear and s["asset"] in ("Portage", "Bundle", "Lintel"):
        # Для неотапливаемой клети узкий продух вместо погрузочного люка.
        a,b = (.107,.338) if s["asset"] == "Portage" else (-.376,-.101)
        bottom = hi-.67
        f.beam("post_caseL",a-.127,a,eave,hi,True)
        f.beam("post_caseR",b,b+.127,eave,hi,True)
        f.beam("rail_foot",a,b,bottom-.13,bottom)
        f.beam("vent",a,b,bottom,hi,mat=None)
        p.block("vent",OAK,a,b,bottom,hi,.123 if p.lod<2 else 0,None,tone=.69)
        if p.lod<2:
            for u in (a,b-.034):
                p.block("jamb",OAK,u,u+.034,bottom,hi,.012,.135,grain=(0,1))
        edges=[a-.127,b+.127]
    elif rear or style == "blind":
        f.beam("post_centre", -0.085, 0.085, eave, hi, True)
        edges = [-0.085, 0.085]
    else:
        a, b = mid - width / 2, mid + width / 2
        f.beam("post_caseL", a - 0.152, a, eave, hi, True)
        f.beam("post_caseR", b, b + 0.152, eave, hi, True)
        f.beam("rail_foot", a, b, eave if offset < 0.164 else lo - 0.138, lo)
        if style == "twin":
            # Второй просвет на общей нижней обвязке. Один закрыт ставней.
            c = mid + 0.061
            f.beam("post_divider", mid - 0.061, c, lo, hi, True)
            f.beam("hatch_grille", c, b, lo, hi, mat=None)
            p.block("shade", OAK, c, b, lo, hi, 0.164 if p.lod != 2 else 0, None, grain=(0, 1), tone=0.70)
            if p.lod != 2:
                for k in (1, 2):
                    u = c + (b - c) * k / 3
                    p.block(
                        "rod" + str(k),
                        OAK,
                        u - 0.024,
                        u + 0.024,
                        lo,
                        hi,
                        0.045,
                        0.112 if not p.lod else None,
                        grain=(0, 1),
                    )
            edges = [a - 0.152, b + 0.152]
            b = mid - 0.061
            width = b - a
        f.beam("hatch", a, b, lo, hi, mat=None)
        p.block("hatch", OAK, a, b, lo, hi, 0.138 if p.lod != 2 else 0, None, grain=(0, 1), tone=0.69)
        if not p.lod:
            n = round(width / 0.183)
            for i in range(n):
                p.block(
                    "loft" + str(i),
                    OAK,
                    a + i * width / n + 0.004,
                    a + (i + 1) * width / n - 0.004,
                    lo + 0.006,
                    hi - 0.005,
                    0.101,
                    0.136,
                    grain=(0, 1),
                )
            for i, h in enumerate([lo + 0.162, hi - 0.197]):
                p.block("hinge" + str(i), IRON, a, a + width * 0.62, h - 0.018, h + 0.018, 0.086, 0.102)
            p.block(
                "catch", IRON, b - 0.118, b - 0.06, (lo + hi) / 2 - 0.046, (lo + hi) / 2 + 0.041, 0.06, 0.10
            )
        if style in ("split", "hay", "boards"):
            p.block(
                "meeting",
                OAK,
                mid - 0.036,
                mid + 0.036,
                lo,
                hi,
                0.067 if p.lod < 2 else -0.005,
                None if p.lod else 0.107,
                grain=(0, 1),
            )
        if style != "twin":
            edges = [a - 0.152, b + 0.152]
    if not rear and style == "boards":
        f.close()
        return
    for i, edge in enumerate(edges):
        side = -1 if not i else 1
        if r > 5:
            # Промежуточная пара под грузовым настилом.
            pos = side * (min(3.21, x(hi) - .21) if s["asset"] == "Dustpan" else x(hi) - .21)
            f.beam("post_inner" + str(i), pos - 0.076, pos + 0.076, eave, hi, True)
            f.beam("rail_inner" + str(i), *sorted((edge, pos - side * 0.076)), eave + 0.92, eave + 1.062)
            edge = pos + side * 0.076
        length = x(eave) - side * edge
        if length > 2.65 or (s["frame_type"] == "close_stud" and length > 1.28):
            pos = edge + side * min(length * 0.45, 0.64)
            if side * pos + 0.08 < x(hi):
                f.beam("post_extra" + str(i), pos - 0.076, pos + 0.076, eave, hi, True)
                edge = pos + side * 0.076
        if not rear and (p.lod != 2 or s["asset"] in ("Twist", "Vintage", "Grape")):
            leg = min(1.37, (x(eave) - side * edge) * 0.74)
            high = eave + min(hi - eave - 0.14, leg * slope * 0.92)
            if i == (s["seed"] % 2):
                start, stop = (edge, high), (edge + side * leg, eave)
            else:
                # На широком щипце оставляем обмазку под пяткой раскоса.
                foot = .205 if s["asset"] in ("BeamScale", "Rennet") else .14
                start, stop = (edge, eave + foot), (edge + side * leg * 0.56, high - 0.146)
            cell = Polygon([(edge, eave), (side * x(eave), eave), (side * x(hi), hi), (edge, hi)])
            f.brace("lap_gable" + str(i), cell, start, stop, 0.136)
    if not rear and style == "hay":
        f.close()
        return
    z = hi + 0.15
    end = min(clip, apex)
    if style == "double" and not rear:
        # Два этажа загрузки над каменными простенками. Ширина верхней створки меньше.
        cap = z + 1.82
        rail("plate_winch", cap)
        for i, k in enumerate((-1, 1)):
            f.beam("post_jack" + str(i), *sorted((k * 0.56, k * 0.713)), z, cap, True)
            f.add(
                "rail_jack" + str(i),
                Polygon(
                    [
                        (k * 0.713, z + 0.81),
                        (k * x(z + 0.81), z + 0.81),
                        (k * x(z + 0.96), z + 0.96),
                        (k * 0.713, z + 0.96),
                    ]
                ),
            )
        f.beam("upper_door", -0.56, 0.56, z, cap, mat=None)
        p.block("door", OAK, -0.56, 0.56, z, cap, 0.119 if p.lod != 2 else 0, None, grain=(0, 1), tone=0.72)
        if not p.lod:
            for j in range(6):
                p.block(
                    "door" + str(j),
                    OAK,
                    -0.558 + j * 1.12 / 6,
                    -0.562 + (j + 1) * 1.12 / 6,
                    z + 0.004,
                    cap - 0.003,
                    0.084,
                    0.119,
                    grain=(0, 1),
                )
            for j, t in enumerate([z + 0.18, cap - 0.22]):
                p.block("iron" + str(j), IRON, -0.56, 0.27, t, t + 0.044, 0.071, 0.084)
        z = cap + 0.15
    if end > z + 0.16:
        if (
            s.get("new_plot") or style == "double" or (s["vent"] and style == "side" and not s["hip"])
        ) and not rear:
            f.plane.keep_back = ("post_peak",)
            f.plane.inner_lime = z
        post = 0.095 if style == "double" else 0.078
        f.add(
            "post_peak",
            box(-post, z, post, end).intersection(Polygon([(-x(z), z), (x(z), z), (0, apex)])),
            (0, 1),
        )
        if end > z + 2:
            rail("plate_peak", z + 1.57)
            f.cross("post_peak", "plate_peak")
            if s["asset"] in ("Lath", "Dustpan") and end > z + 3.68:
                rail("plate_top_cross", z + 3.15)
                f.cross("post_peak", "plate_top_cross")
            if s["asset"] in ("Taper", "Prune", "Lath", "Potash", "Dustpan"):
                for k in (-1, 1):
                    f.beam("post_support" + str(k), *sorted([k * 1.72, k * 1.882]), z, z + 1.57, True)
        if not rear and s["vent"] and not p.lod and x(z + 0.36) > 0.55 and end > z + 0.44:
            f.beam("vent", 0.078, 0.46, z, z + 0.295, mat=None)
            p.block("cheek", OAK, 0.432, 0.46, z, z + 0.295, 0.006, 0.152)
            p.block("lintel", OAK, 0.078, 0.432, z + 0.262, z + 0.295, 0.006, 0.152)
            p.block(
                "back",
                "Dark",
                0.066 if style == "side" and not s["hip"] else 0.078,
                0.432,
                z,
                z + 0.262,
                0.125,
                None,
            )
            for i in range(3):
                p.block("vent" + str(i), OAK, 0.078, 0.432, z + 0.06 * i, z + 0.06 * i + 0.029, 0.04, 0.11)
    f.close()


def smoke(m, s, r, depth, top):
    if not s["chimney"] or m.lod == 2:
        return
    from hafner import CAPS, CAP_HEIGHT, flue

    style = CAPS.get(s["asset"], "slab")
    rise = 1.344 - CAP_HEIGHT[style] if s["asset"] in CAPS else 1.23
    flue(m, [s["chimney"] * 0.76, depth * 0.34], top - s["pitch"] * 0.76 + rise, style=style)


def distant(m, s, r, depth, gable):
    upper = s["floors"] >= 2
    original = s
    for sign in (-1, 1):
        s = original
        rear = sign < 0
        over = 0 if rear else s["jetty"]
        p = Plane(m, "back" if rear else "front", (0, depth if rear else 0, 0), sign * X)
        if s.get("yard_cladding") or s["asset"] == "LederSechs":
            # На дальней мозаике длинных стен за стыками плах и венца
            # оставляем сплошную изнанку. Снаружи её закрывает обшивка.
            p.block("lining", OAK, -r-.041, r+.041, -1.56, s["eave"]+.045, .169, None)
        if (s["asset"] == "Malt" and not rear) or (s["asset"] in ("Bran", "Roomer", "Hostler", "Hidework") and rear):
            p.block("lining", OAK, -r-.12, r+.12, -1.56, .68, .196, None)
        if s["asset"] in ("Picket", "Grape", "Quince", "Kersey"):
            p.block("lining", OAK, -r-.05, r+.05, .16, s["eave"]+.045, .184, None)
        if s["asset"] in ("Chaff", "Sprig"):
            p.block("lining", OAK, -r, r, 0.1, s["eave"] + 0.12, 0.167, None)
        if s["asset"] == "Bough" and not rear:
            p.block("lining", OAK, -r, r, 0.36, s["eave"] + 0.24, 0.147, None)
        if "common_arch" in s:
            front(p, r, s, over, rear)
            gable(p, rear)
            side = Plane(m, "flank" + str(sign), (sign * r, 0, 0), sign * Y)
            flank(side, *sorted([0, depth * sign]), s)
            continue
        if s.get("solid_walls"):
            if rear:
                front(p, r, s, 0, True)
            else:
                p.block("stone", OAK, -r, r, -1.56, s["eave"], 0, None)
                if s["asset"] == "Cruse":
                    p.block("lining", OAK, -r, r, -1.56, s["eave"], 0.14, None)
                for x, w in [
                    (s["offset"], s["entry"][1] - s["entry"][0]),
                    *[item[:2] for item in s["lower"]],
                ]:
                    p.block(
                        "opening",
                        OAK,
                        x - w * 0.5,
                        x + w * 0.5,
                        0.14 if x == s["offset"] else 1.21,
                        2.22,
                        -0.016,
                        None,
                        grain=(0, 1),
                        tone=0.69,
                    )
            gable(p, rear)
            flank(Plane(m, "flank" + str(sign), (sign * r, 0, 0), sign * Y), *sorted([0, depth * sign]), s)
            continue
        if rear and s["asset"] in ("Rein", "Skillet"):
            x, w = (0.145, 2.26) if s["asset"] == "Rein" else (-0.203, 1.65)
            s = dict(
                s,
                entry=[x * 2 * r - w / 2, x * 2 * r + w / 2],
                lower=[(-1.73 if rear and s["asset"] == "Rein" else 1.12, 0.78)],
            )
        a, b = s["entry"]
        p.block(
            "base",
            OAK,
            -r,
            r,
            -1.56,
            0.534,
            -0.005
            if s["asset"]
            in ("Pomace", "Hide", "Mandrel", "Prune", "Hayrack", "Apron", "Vinegar", "Bast", "Coppice")
            else 0,
            0.20
            if s["asset"]
            in ("Pomace", "Hide", "Mandrel", "Prune", "Hayrack", "Apron", "Vinegar", "Bast", "Coppice")
            else None,
        )
        p.block(
            "gate",
            OAK,
            a,
            b,
            0.497 if s["asset"] in ("Pomace", "Taper", "Bast", "Coppice") else 0.534,
            min(dims(s, False, "wood")[1] - 0.181, 2.476 if b - a > 1.4 else 2.305),
            0,
            None,
            grain=(0, 1),
        )
        if rear:
            if s["asset"] in ("Sliver", "Herbs", "Scullery", "Spoke", "Spline", "Bough", "Spelt"):
                p.block("lining", OAK, -r, r, -1.56, s["eave"], 0.144, None)
            mosaic(p, r, s, False)
        else:
            tier(p, r, s, False, rear)
        if upper:
            if (
                s["asset"]
                in (
                    "Guest",
                    "Picket",
                    "Runner",
                    "Distaff",
                    "Stirrup",
                    "Tow",
                    "Whorl",
                    "Apron",
                    "Pin",
                    "Cleat",
                    "Girdle",
                    "Quill",
                    "Collar",
                    "Curd",
                    "Clasp",
                    "Rushlight",
                    "Clout",
                    "Thread",
                    "Breeching",
                    "PomaceRack",
                    "Shoelast", "Rennet", "Quince", "Cask",
                    "Larder", "Winepress", "Hopper", "Skein", "Shears",
                    "Vinepole", "Tendril", "Turnbench", "Floss", "Patchwork", "Nailshop", "Shank", "Cleatpin", "Blanketer", "Straightedge",
                    "Trivet", "Hireling", "Lathebed", "Dado", "Shoulder", "Manservant", "Drawknife", "Parlour", "Backroom", "Loaf", "Quinceyard",
                )
                and not rear
            ):
                p.block("cap", OAK, -r, r, s["datum"] - 0.286, s["datum"] - 0.109, 0, 0.2)
                p.block("tie", OAK, -r, r, s["datum"] - 0.11, s["datum"] + 0.282, -over, 0.2)
            else:
                p.block(
                    "tie",
                    OAK,
                    -r,
                    r,
                    s["datum"] - 0.286,
                    s["datum"] + 0.282,
                    -over,
                    None if rear and s.get("new_plot") else 0.20,
                )
            p = Plane(m, p.name + "up", p.point(0, 0, -over), p.u)
            if rear or (
                s.get("new_plot")
                and s["asset"] not in ("Tenon", "Rive", "Pressing", "Thimble", "Pin", "Oven", "Clout", "Larder", "Muslin")
            ):
                mosaic(p, r, s, True)
            else:
                tier(p, r, s, True, rear)
        if s.get("attic_ends") and not rear:
            attic_ends(p, r, s)
        if (s.get("attic_ends") and not (s["asset"] == "Pin" and rear)) or s["asset"] in (
            "Cleft",
            "Crust",
            "Picket",
            "Grape",
            "Twist",
            "Vintage",
            "Tenon",
            "Page",
            "Pomace",
            "Awl",
            "Whorl",
            "Apron",
            "Pressing",
        ):
            p.block("cap", OAK, -r, r, s["eave"] - 0.205, s["eave"] + 0.015, -0.006, 0.13)
        else:
            p.block("cap", OAK, -r, r, s["eave"] - 0.18, s["eave"], 0, None)
        gable(p, rear)
        side = Plane(m, "flank" + str(sign), (sign * r, 0, 0), sign * Y)
        flank(side, *sorted([0, depth * sign]), s)


def mosaic(p, r, s, high):
    if s.get("attic_ends"):
        p = Plane(p.mesh, p.name + str(int(high)), p.o, p.u)
    z, t, *_ = dims(s, high, "wood")
    f = Frame(p, box(-r, z, r, t))
    if (p.lod == 1 and s["asset"] == "Keg") or (p.lod < 2 and s["asset"] == "Heddle"):
        # У дворовой стены оставляем объём угловых стоек до торца бока.
        for i, x in enumerate((-r, r - 0.19)):
            f.reserve_corner("corner" + str(i), box(x, z, x + 0.19, t))
            p.block("corner" + str(i), OAK, x, x + 0.19, z, t, 0, 0.202, grain=(0, 1))
    if not high:
        a, b = s["entry"]
        f.beam("gate", a, b, z, min(t - 0.181, 2.476 if b - a > 1.4 else 2.305), mat=None)
    mid, w, *_ = s["upper" if high else "lower"][0]
    if not p.lod:
        # Во дворе сохранить проём и коробку на прежней оси. Закрытая
        # створка обходится без стекла, переплёта и внутренней рамы.
        from section import BOARD

        _, _, sill, head = dims(s, high, "wood")
        half = min(w, 0.92) / 2
        l, h = mid - half, mid + half
        f.beam("post_left", l - 0.132, l, z, t, True)
        f.beam("post_right", h, h + 0.132, z, t, True)
        f.beam("rail", l, h, sill - 0.14, sill)
        f.beam("lintel_window", l, h, head, t)
        f.beam("window", l, h, sill, head, mat=None)
        p.block("lining", BOARD, l, h, sill, head, 0.12, None, grain=(0, 1))
        for j in range(5):
            x = l + (h - l) * j / 5
            p.block(
                "board" + str(j), BOARD, x, x + (h - l) / 5 - 0.003, sill, head, 0.064, None, grain=(0, 1)
            )
        for j, y in enumerate([sill + 0.18, head - 0.22]):
            p.block("strap" + str(j), IRON, l - 0.049, mid + 0.12, y, y + 0.034, 0.045, 0.065)
    else:
        f.beam("light", mid - 0.39, mid + 0.39, z, t, True)
    if not high:
        f.beam("lintel", a, b, min(t - 0.181, 2.476 if b - a > 1.4 else 2.305), t)
    for i, x in enumerate(
        np.linspace(
            -r,
            r,
            11
            if s["asset"] in ("Chisel", "Longroom") and p.lod
            else 10
            if s["asset"] == "Coppice"
            else 8
            if s["asset"] in ("Candle", "Heddle", "Herbs", "Drawknife")
            else 9
            if s["asset"] == "Dayman"
            else 6,
        )[1:-1]
    ):
        if abs(x - mid) > (0.5 if p.lod else 0.69) and (high or x < a - 0.1 or x > b + 0.1):
            f.beam("post_" + str(i), x - 0.09, x + 0.09, z, t, True)
    f.close()
