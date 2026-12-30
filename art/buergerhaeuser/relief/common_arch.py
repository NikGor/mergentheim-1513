"""Сквозной ход между каменными щёками. Ось из общей ведомости в метрах дома."""

import numpy as np
from section import Frame, Plane, OAK, BOARD, STONE, X, Y, box, wall, base, door, d, peg

HEAD = 2.49
FLOOR = 0.018
SILL = 0.039


def routes(town):
    result = {}
    for rec in [*town["passages"], *town["drives"].values()]:
        if key := rec.get("through"):
            result.setdefault(key, []).append(rec)
    return result


def require_access(town, building, job):
    paths = routes(town).get(building["id"], [])
    if not paths:
        return None
    if len(paths) == 1:
        path = paths[0]
        if path.get("id") == "common_arch" and job.get("passage_id") == path["id"]:
            return path
        # Оси въездов проверены при приёмке ряда. Обычная широкая
        # дверь на другом участке ещё не означает, что есть проезд.
        if path.get("type") == "arch":
            if building["id"] == "house_-2056_32" and job.get("passage_id") == "timber_drive":
                return path
            if (
                building["id"] in {"house_-1354_395", "house_-1045_443"}
                and job.get("passage_id") == "cart_drive"
            ):
                return path
            if (
                building["id"] == "house_606_-210"
                and job.get("stable")
                and np.ptp(job["stable"]) >= path["width"]
            ):
                return None
    raise ValueError(f"{building['id']}: требуется проход {paths}, глухой низ запрещён")


def survey(s, path, axis, origin, corners):
    local = (np.array(path["path"][:2]) - origin) @ axis
    local = local[np.argsort(local[:, 1])]
    direction = local[1] - local[0]
    normal = np.array([direction[1], -direction[0]]) / np.linalg.norm(direction)
    assert local[0, 1] < 0 and local[1, 1] > corners[2:, 1].max()
    cuts = []
    for a, b in [corners[:2], corners[2:]]:
        ends = []
        for sign in (-1, 1):
            t = (sign * path["width"] * 0.5 - (a - local[0]) @ normal) / ((b - a) @ normal)
            assert 0 < t < 1
            ends.append((a + t * (b - a)).tolist())
        cuts.append(ends)
    s["common_arch"] = dict(
        path=path["path"], width=path["width"], axis=local.tolist(), cuts=cuts, head=HEAD, floor=FLOOR
    )
    assert s["entry"][1] + 0.28 < cuts[0][0][0] or s["entry"][0] > cuts[0][1][0] + 0.28


def upper(p, r, s, rear):
    from bays import dims, opening

    z, t, lo, hi = dims(s, True, "wood")
    f = Frame(wall(p) if not rear and p.lod < 2 else p, box(-r, z, r, t))
    # Две крайние и две внутренние стойки старого остова. Врезка 1495
    # занимает середину пролёта. Короткие стойки только между ригелями.
    a, b = (-1.77, 1.77) if rear else (-1.88, 1.88)
    if rear and s["asset"] == "Dray":
        a, b = -1.69, 1.71
    for i, x in enumerate((-r, a - 0.20, b, r - 0.20)):
        f.beam("post_" + str(i), x, x + 0.20, z, t, True)
    for i, (l, h) in enumerate([(-r + 0.20, a - 0.20), (b + 0.20, r - 0.20)]):
        left, right = (l, h) if i == 0 else (h, l)
        f.brace("lap_" + str(i), box(l, z, h, t), (left, z + 0.115), (right, t - 0.115), 0.178)
        if not p.lod:
            for x, v in [(left, z + 0.115), (right, t - 0.115)]:
                peg(p, x, v, d("lap"))
    f.beam("rail_low", a, b, lo - 0.14, lo)
    f.beam("rail_high", a, b, hi, t)
    last = a
    lights = [(0, 1.26, "grille", 0)] if rear else s["upper"]
    for i, light in enumerate(lights):
        x, w, *_ = light
        l, h = x - w / 2, x + w / 2
        f.beam("stud_" + str(i), last, l, lo, hi, True)
        f.beam("opening" + str(i), l, h, lo, hi, mat=None)
        opening(p, "later" + str(i), light, lo, hi, s["trade"])
        last = h
    f.beam("stud_end", last, b, lo, hi, True)
    f.close()


def facade(p, r, s, rear):
    from bays import dims, opening
    from house import deck

    cart = s.get("passage_id") == "cart_drive"
    datum = s["datum"]
    if s["asset"] == "Dray" and not rear:
        p.block("lining", OAK, -r, r, HEAD + 0.084, s["eave"], 0.183, None)
    cap = datum - 0.286
    # Пересечение границ хода с трапецией участка до подгонки сетки.
    cuts = np.array(s["common_arch"]["cuts"][int(rear)])
    if rear:
        left, right = np.asarray(s["corners"])[2:]
        a, b = sorted(-r + 2 * r * (pt - left)[0] / (right - left)[0] for pt in cuts)
    else:
        a, b = cuts[:, 0]
    if s["asset"] == "Grain" and not rear and p.lod < 2:
        # Изнанка левого простенка между калиткой и верхней обвязкой.
        p.block("lining", OAK, -r, a-.095, .08, s["eave"]-.06, .346, None)
    stone = OAK if p.lod == 2 else STONE
    end = None if p.lod == 2 else 0.32
    start = len(p.mesh.faces)
    gaps = [(a, b)]
    if not rear:
        u, v = s["entry"]
        gaps.append((u - 0.146, v + 0.146))
        door(p, u, v, 2.305, step=s["step"], dutch=True)
        for x in [u - 0.146, v]:
            p.block("jamb", OAK, x, x + 0.146, 0.36, 2.305, 0, end, grain=(0, 1))
        p.block("lintel", OAK, u - 0.146, v + 0.146, 2.305, 2.478, 0 if p.lod == 2 else d("plate"), end)
        p.block("above", stone, u - 0.146, v + 0.146, 2.478, cap, 0, end)
    yard = [(-2.83 if s["asset"] == "Dray" else 2.83, 1.18, "grille", 0)]
    if cart:
        yard = [(-1.36 if s["asset"] == "Carter" else -2.94, .84, "grille", 0)]
    for i, item in enumerate(yard if rear else s["lower"]):
        x, w, kind, _ = item
        l, h = x - w / 2, x + w / 2
        gaps.append((l, h))
        _, _, lo, hi = dims(s, False, kind)
        p.block("breast", stone, l, h, 0.36, lo, 0, end)
        p.block("head", stone, l, h, hi, cap, 0, end)
        opening(p, "light" + str(i), item, lo, hi, s["trade"])
    cursor = -r
    for l, h in sorted(gaps) + [(r, r)]:
        assert cursor < l
        if s["asset"] == "Carter" and l - cursor < .14 and (l == a or cursor == b):
            p.block("corner", OAK, cursor, l, .36, cap, -.014, .20 if p.lod < 2 else None, grain=(0, 1))
        else:
            p.block("pier", stone, cursor, l, 0.36, cap, 0, end)
        cursor = h
    for left, right in (
        [(-r, a), (b, r)] if rear else [(-r, u), (v, a), (b, r)] if v < a else [(-r, a), (b, u), (v, r)]
    ):
        base(p, left, right)
    p.block("beam", OAK, a - 0.012, b + 0.012, HEAD, HEAD + 0.218, 0 if p.lod == 2 else -0.029, end)
    p.block("over", stone, a, b, HEAD + 0.218, cap, 0, end)
    for x in (a - 0.24, b):
        if (not p.lod or (not cart and p.lod == 1)) and x >= -r and x + .24 <= r:
            for j in range(7):
                h = 0.36 + j * 0.304
                p.block("quoin" + str(j), STONE, x, x + 0.24, h, h + 0.3, -0.016 - (j % 2) * 0.012, 0.025)
    if p.lod == 2:
        p.block("over_core", OAK, a - 0.09, b + 0.09, HEAD + 0.09, s["eave"] - 0.06, 0.20, None)
        # Изнанка каждой каменной половины заканчивается за кромкой хода.
        for left, right in [(-r, a - 0.012), (b + 0.012, r)]:
            p.block("core", OAK, left, right, -1.56, s["eave"] - 0.06, 0.20, None)
    else:
        # Косой проход пересекает стену под небольшим углом. Выбираем
        # четверть за лицом косяка, чтобы тыльное ребро не выступало в ход.
        for face in p.mesh.faces[start:]:
            xyz = face[2]
            local = (xyz - p.o) @ p.u
            depth = (xyz - p.o) @ p.depth
            for edge, sign in [(a, -1), (b, 1)]:
                on_edge = (np.abs(local - edge) < 0.002) & (xyz[:, 2] < cap + 0.002)
                xyz[on_edge] += sign * np.abs(depth[on_edge, None]) * 0.062 * p.u
    p.block("plate", OAK, -r, r, cap, datum - 0.11, 0 if p.lod == 2 else d("plate"), end)
    jet = 0 if rear else s["jetty"]
    deck(
        p,
        r,
        datum,
        jet,
        np.linspace(-r + 0.12, r - 0.12, round((2 * r - 0.24) / 0.76) + 1 if cart or s["asset"] == "Dray" else 15),
    )
    if jet:
        p = Plane(p.mesh, p.name + "upper", p.point(0, 0, -jet), p.u)
    p.block("sole", OAK, -r, r, datum + 0.11, datum + 0.282, 0 if p.lod == 2 else d("plate"), end)
    p.block("cap", OAK, -r, r, s["eave"] - 0.18, s["eave"], 0 if p.lod == 2 else d("plate"), end)
    if cart:
        from bays import tier, mosaic

        if p.lod == 2 and s["asset"] == "Grain" and not rear:
            # На дальней мозаике сохраняются все четыре оси и средний раскос.
            z, t, lo, hi = dims(s, True, "wood")
            f = Frame(p, box(-r, z, r, t))
            last = -r
            for i, (centre, width, *_rest) in enumerate(s["upper"]):
                left, right = centre - width / 2, centre + width / 2
                f.beam("stud" + str(i), left - .16, left, z, t, True)
                f.beam("edge" + str(i), right, right + .16, z, t, True)
                f.beam("rail" + str(i), left, right, lo - .14, lo)
                f.beam("shutter" + str(i), left, right, lo, hi, True)
                if i == 2:
                    cell = box(last, z, left - .16, t)
                    f.brace("lap", cell, (last, z+.12), (left-.16, t-.12))
                last = right + .16
            f.close()
        elif p.lod == 2:
            mosaic(p, r, s, True)
        else:
            tier(p, r, s, True, rear)
    else:
        upper(p, r, s, rear)
    return p


def rings(s):
    q = np.array(s["corners"])
    ends = np.array(s["common_arch"]["cuts"])
    for edge, cut, h in zip([q[:2], q[3:1:-1]], ends, [SILL, FLOOR]):
        yield np.array(
            [
                [*u, z]
                for poly, lo, hi in [(edge, -1.56, 5.75), (cut, h, HEAD)]
                for u, z in zip(poly[[0, 1, 1, 0]], [lo, lo, hi, hi])
            ]
        )


def collision(s):
    # Две рамы, четыре внешние и четыре внутренние грани. Нормали
    # внутри коридора обращены к идущему. Порог переходит в земляной пол.
    front, rear = rings(s)
    faces = []

    def quad(a, b, c, d):
        faces.extend([[a, b, c], [c, d, a]])

    for i in range(4):
        j = (i + 1) % 4
        quad(front[i], front[j], front[j + 4], front[i + 4])
        quad(rear[j], rear[i], rear[i + 4], rear[j + 4])
        quad(front[j], front[i], rear[i], rear[j])
        if i == 2:
            quad(front[6], front[7], rear[7], rear[6])
    for side in range(2):
        top = 7 - side
        cheek = [[front[4 + side], front[top], rear[top]]]
        cheek.extend([rear[top], b[side], a[side]] for a, b in zip(beds(s), beds(s)[1:]))
        faces.extend(t if side else t[::-1] for t in cheek)
    for a, b in zip(beds(s), beds(s)[1:]):
        quad(a[0], a[1], b[1], b[0])
    # Разбиваем щёки в тех же точках, что и пол.
    return np.array(faces)


def beds(s):
    a, b = np.array(s["common_arch"]["cuts"])
    return [
        np.c_[a + t * (b - a), [z, z]] for t, z in [(0, SILL), (0.032, SILL), (0.046, FLOOR), (1, FLOOR)]
    ]


def leaves(m, a, b, side):
    # Обе створки распахнуты в четверти щёк. Лицевая плоскость полос
    # совпадает с краем проезда. За ней плахи, за плахами гнездо.
    from section import IRON

    length = np.linalg.norm(b - a)
    direction = (b - a) / length
    unit = np.r_[direction, 0]
    p = Plane(m, "leaf" + str(side), [*a, 0], unit if not side else -unit)
    lo, hi = (.39, 1.79) if not side else (-1.79, -.39)
    start, end = (0, length) if not side else (-length, 0)
    for x, y, z, t in [
        (start, lo, -.015, HEAD + .17), (hi, end, -.015, HEAD + .17),
        (lo, hi, -.015, .068), (lo, hi, 2.45, HEAD + .17),
    ]:
        p.block("cheek", STONE, x, y, z, t, 0, None)
    if m.lod:
        p.block("boards", BOARD, lo, hi, .068, 2.45, 0, None, grain=(0, 1))
        return
    p.block("recess", OAK, lo, hi, .068, 2.45, .046, .061)
    # Полосы врезаны заподлицо. Плахи и железо не делят одну поверхность.
    for j in range(7):
        x = lo + .2 * j
        for z, top in ((.081, .40), (.472, 2.07), (2.142, 2.439)):
            p.block("plank", BOARD, x, x + .2, z, top, 0, None,
                    grain=(0, 1), tone=.91 + .045 * ((j + side) % 4))
    for z in (.40, 2.07):
        p.block("strap", IRON, lo, hi, z, z+.072, 0, .018)


def interior(m, s):
    if s.get("passage_id") in ("timber_drive", "cart_drive"):
        # После подгонки к косой задней стене обрезаем тыльные кромки
        # цоколя и косяков плоскостями сквозного пути для брёвен.
        a, b = np.array(s["common_arch"]["axis"])
        n = np.array([b[1] - a[1], a[0] - b[0]]) / np.linalg.norm(b - a)
        half = s["common_arch"]["width"] / 2
        for face in m.faces:
            xyz = face[2]
            side = (xyz[:, :2] - a) @ n
            margin = half - np.abs(side)
            trim = (margin > 0) & (margin < 0.14) & (xyz[:, 2] < s["datum"])
            xyz[trim, :2] += (np.sign(side[trim]) * margin[trim])[:, None] * n
    m.part = "Arch"
    floor = beds(s)
    stone = STONE if m.lod < 2 else OAK
    for i, (a, b) in enumerate(zip(floor, floor[1:])):
        mat = "Earth" if i == 2 and not m.lod and s.get("passage_id") != "cart_drive" else stone
        m.face("paving" + str(i), mat, [a[0], a[1], b[1], b[0]], X)
    for i in range(2):
        a, b = floor[0][i], floor[-1][i]
        if s.get("passage_id") == "cart_drive" and m.lod < 2:
            leaves(m, a[:2], b[:2], i)
        else:
            pts = [[*a[:2], -0.015], [*b[:2], -0.015], [*b[:2], HEAD + 0.17], [*a[:2], HEAD + 0.17]]
            m.face("jamb" + str(i), stone, pts[::-1] if i else pts, Y)
    a, b = np.array(s["common_arch"]["cuts"])
    cap = HEAD + 0.165
    m.face("soffit", BOARD, [[*v, cap] for v in [a[0], b[0], b[1], a[1]]], Y)
    if m.lod != 2:
        for i, k in enumerate(np.linspace(0.094, 0.93, 10)):
            u, v = a + k * (b - a)
            p = Plane(m, "joist" + str(i), [0, u[1], 0], X)
            p.block("beam", OAK, u[0] - 0.053, v[0] + 0.053, HEAD, cap + 0.018, -0.079, 0.079)


def verify(h, s, collision_primitive):
    """Проверяем сам GLB, включая все видимые уровни после фасок."""
    data = s["common_arch"]
    a, b = np.array(data["axis"][:2])
    axis = (b - a) / np.linalg.norm(b - a)
    across = np.r_[axis[1], 0, axis[0]]
    cuts = np.array(data["cuts"]).mean(axis=1)
    mid = np.linspace(*cuts, 103)[1:-1]
    if s.get("passage_id") in ("timber_drive", "cart_drive"):
        # В косом срезе один косяк заканчивается раньше другого. Промер поперёк
        # пути имеет обе границы на общем отрезке двух щёк.
        ends = (np.array(data["cuts"]) - a) @ axis
        mid = a + np.linspace(ends[0].max(), ends[1].min(), 103)[1:-1, None] * axis
    points = np.column_stack([mid[:, 0], np.zeros(len(mid)), -mid[:, 1]])

    def triangles(part):
        return h.array(part["attributes"]["POSITION"])[h.array(part["indices"]).reshape(-1, 3)].astype(
            float
        )

    def distances(tris, origin, direction):
        x, y, z = tris.transpose(1, 0, 2)
        u, v = y - x, z - x
        cross = np.cross(direction, v)
        dot = (u * cross).sum(1)
        ids = abs(dot) > 1e-8
        u, v, cross, dot, x = [f[ids] for f in [u, v, cross, dot, x]]
        result = []
        for pt in origin:
            delta = pt - x
            q = np.cross(delta, u)
            i = (delta * cross).sum(1) / dot
            j = q @ direction / dot
            t = (q * v).sum(1) / dot
            result.append(
                t[(i >= -1.0e-6) & (j >= -1.0e-6) & (i + j <= 1.000001) & (t > 0)].min(initial=np.inf)
            )
        return np.array(result)

    proxy = triangles(collision_primitive)
    assert len(proxy) == len(collision(s))
    for lod in [-1, 0, 1, 2]:
        tri = (
            proxy
            if lod < 0
            else np.concatenate([triangles(p) for p in h.batches(f"SM_{s['asset']}_LOD{lod}")])
        )
        for height in (0.21, 1.46, 2.37):
            start = points + [0, height, 0]
            widths = sum(distances(tri, start, sign * across) for sign in (-1, 1))
            assert np.max(abs(widths - data["width"])) < 0.001, (lod, height, widths.min(), widths.max())
        ceiling = distances(tri, points + [0, 1, 0], np.array([0, 1, 0])) + 1
        floor = 1 - distances(tri, points + [0, 1, 0], np.array([0, -1, 0]))
        assert (
            (floor > 0.015).all()
            and (floor < 0.042).all()
            and (ceiling > 2.475).all()
            and (ceiling < 2.67).all()
        ), (lod, floor.min(), floor.max(), ceiling.min(), ceiling.max())
        print("common_arch", lod, len(points), widths.min(), widths.max(), (ceiling - floor).min())
