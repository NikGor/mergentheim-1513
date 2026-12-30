"""Два пробных ряда D40. Верх коньковой черепицы в местных метрах."""

import numpy as np


def head_plan(s, corners):
    """На востоке Herbs и западе Sliver уже есть свес соседа.
    Уступ на венце, цоколь и дверная ось остаются на прежних местах.
    """
    step = s.get("return_step", 0)
    if not step:
        return corners
    upper = corners.copy()
    upper[[1, 2] if step > 0 else [0, 3], 0] -= step
    return upper


def rebate(m, s, r):
    # Верхние стойки опираются на внутренний край венца. Укорачиваем только
    # крайнее поле до первого окна, не меняя осей остальных проёмов.
    step = s["return_step"]
    sign = np.sign(step)
    seat = s["datum"] - (0.286 if step < 0 else 0.11)
    for face in m.faces:
        if step < 0 and face[2][:, 2].max() < seat + 0.0001:
            continue
        for array in (face[2], face[-1].reshape(1, 3)):
            dist = r - sign * array[:, 0]
            cut = np.clip((0.59 - dist) / 0.31, 0, 1)
            array[:, 0] -= step * cut * (array[:, 2] >= seat - 0.0001)


def locate(s, corners):
    from eaves import LongRoof

    s["eave"] = s["wall_top"]
    roof = LongRoof(dict(s, pitch=1.0), head_plan(s, corners))
    run = max(roof.elevation(pt) for _, points in roof.slopes() for pt in points) - s["eave"]
    s["pitch"] = (s["peak"] - 0.164 - s["eave"]) / run


def cheek(p, a, b, s):
    """Глухой торец. Упрощённая изнанка за соседней стеной."""
    from section import OAK, STONE, LIME

    if s["asset"] == "Sliver" and p.lod:
        # За уступом каменная подушка, углы перевязаны с боком.
        p.block("bed", OAK, a - 0.17, b + 0.17, -1.56, 2.19, 0.022, 0.27)
        p.block("shoulder", OAK, a - 0.19, b + 0.17, 2.484, 3.37, 0.024, 0.302)
    if s.get("return_step"):
        # Обшивка между угловой стойкой и торцом сквозь венец.
        for start, end in ((a - 0.18, a + 0.34), (b - 0.34, b + 0.18)):
            p.block("lining", OAK, start, end, 0.26, s["datum"] - 0.286, 0.155, None)
            p.block("lining", OAK, start, end, s["datum"] - 0.286, s["eave"] + 0.06, 0.164, None)
    if p.lod == 2 and s["asset"] in ("Chisel", "Herbs", "Sliver", "Cradle"):
        p.block("dark", OAK, a - 0.16, b + 0.16, -1.56, s["eave"], 0.045, None)
        return
    thick = 0.18 if not p.lod else None
    p.block("ground", STONE if p.lod != 2 else OAK, a, b, -1.56, 0.36, 0, thick)
    ties = [0.36, s["eave"] - 0.18]
    if s["floors"] == 2:
        ties.insert(1, s["datum"] - 0.09)
    for z in ties:
        p.block("tie", OAK, a, b, z, z + 0.18, -0.012, thick)
    for i, (z, t) in enumerate(zip(ties, ties[1:])):
        u = a - (s["jetty"] if p.u[1] > 0 and i else 0)
        v = b + (s["jetty"] if p.u[1] < 0 and i else 0)
        # На косом торце кухни короткие стойки под частые стропила.
        span = 0.79 if s["asset"] in ("Scullery", "Platter") else 2.66
        xs = np.linspace(u + 0.081, v - 0.081, max(3, int(np.ceil((v - u) / span)) + 1))
        for x in xs:
            p.block("post", OAK, x - 0.081, x + 0.081, z + 0.18, t, -0.009, thick, grain=(0, 1))
        for x, y in zip(xs, xs[1:]):
            if s["asset"] in ("Scullery", "Platter", "Chisel", "Herbs", "Cradle", "Sliver"):
                # У одноэтажной кухни поле в рост человека. Ригель
                # между стойками делит его на две плетёные забирки.
                mid = (z + 0.18 + t) / 2
                p.block("rail", OAK, x + 0.081, y - 0.081, mid - 0.073, mid + 0.073, -0.006, thick)
                for lo, hi in ((z + 0.18, mid - 0.073), (mid + 0.073, t)):
                    p.block("wash", LIME, x + 0.081, y - 0.081, lo, hi, 0.003, thick)
            else:
                p.block("wash", LIME, x + 0.081, y - 0.081, z + 0.18, t, 0.003, thick)
    if p.lod:
        p.block("inside", OAK, a, b, -1.56, s["eave"], 0.075, None)
        if s["asset"] == "Quill":
            p.block("lining", OAK, a - 0.19, b + 0.19, -1.56, s["eave"] + 0.044, 0.16, None)


def stop_ends(m, s, corners):
    """Заделка по поперечнику межи D40 с выходом воды в сторону двора.

    Знак стороны, конец общей длины (от уличного угла вдоль бока),
    ширина щели, высота нижнего карниза в местных метрах. У Saline две
    межи. У Poise нет старой уличной нащельной доски, нужны оба конца.
    """
    from section import Plane, Z, OAK, BOARD, STONE

    joints = {
        "Saline": [(1, 8.525, .110, 5.05), (-1, 6.113, .100, 5.05)],
        "Scullery": [(1, 6.763, .100, 3.35)],
        "Platter": [(1, 4.919, .101, 3.60)],
        "Herbs": [(1, 6.811, .100, 6.125)],
        "Wisp": [(1, 5.767, .101, 5.25)],
        "Poise": [(1, 7.979, .100, 6.10)],
        # На дворовой стороне доску нужно завести под оба слоя отлива.
        # В начале капельника верх черепицы на высоте 2,907 м.
        "Sliver": [(-1, 5.482, .100, 2.891)],
        "Chisel": [(1, 6.578, .101, 5.475)],
    }
    m.part = "Seam"
    for sign, length, gap, top in joints.get(s["asset"], []):
        a, b = corners[[1, 2]] if sign > 0 else corners[[0, 3]]
        along = (b - a) / np.linalg.norm(b - a)
        across = np.r_[along[1], -along[0], 0]
        ends = [(length - .223, -1)]
        if s["asset"] == "Poise":
            ends.append((.654 + .118, 1))
        for at, facing in ends:
            p = Plane(m, "street" if facing > 0 else "court", np.r_[a + along * at, 0], facing * across)
            # Уступы венцов расширяют щель только выше нижнего яруса.
            step = abs(s.get("return_step", 0))
            lo, hi = -.094, gap + .027
            joint = min(1.05, s["datum"] - .42)
            if sign * facing < 0:
                lo, hi = -hi, -lo
            if m.lod != 2:
                p.block("packing", STONE, lo, hi, -.40, joint, .007, .112)
            else:
                joint = -.40
            wood = BOARD if m.lod != 2 else OAK
            if s.get("head_step"):
                top = 6.40 if facing > 0 else 6.10
            # Вторая доска накрывает кромку первой и стык с углом.
            p.block("joint", wood, lo, hi, joint, top + .033, 0, .04, grain=(0, 1), tone=.79)
            if not m.lod:
                p.block("lap", wood, lo+.064, hi+.011, joint-.045, top+.021, -.021, .002, grain=(0, 1))
            if step:
                x, y = (lo-step, lo+.01) if facing*sign > 0 else (hi-.01, hi+step)
                p.block("rebate", wood, x, y, s["datum"]-.31, top+.03, .012, .044, grain=(0, 1))
                lo, hi = min(x, lo), max(y, hi)
            if s.get("head_step"):
                # Под разнесёнными коньками Poise и Dray отлив непрерывен.
                # Промеры по нижней кромке черепицы в сечении межи. Два
                # наклонных спуска от водораздела до края свеса.
                start, z = (.296, 5.787) if facing > 0 else (8.153, 5.676)
                slope = (4.013-start)*np.r_[along, 0] + (10.91-z)*Z
                run = np.linalg.norm(slope)
                apron = Plane(m, "valley", np.r_[a+along*start, z], p.u, slope/run)
                apron.block("drip", wood, -.155, .155, 0, run, 0, .044, grain=(0, 1))
                continue
            # Скос под нижней черепицей с капельником над лицом доски.
            slope = .264*p.depth + .162*Z
            run = np.linalg.norm(slope)
            apron = Plane(m, "apron", p.point(0, top-.026, -.158), p.u, slope/run)
            apron.block("drip", wood, lo-.012, hi+.012, 0, run, 0, None if m.lod == 2 else .036, grain=(0, 1))


def seams(m, s, corners):
    """Одна вертикальная доска от наиболее заглублённого угла каждого стыка."""
    from section import Plane, X, BOARD, OAK

    m.part = "Seam"
    # Положение в плане задаёт уступ соседних фасадов. Ширину считаем
    # в сечении доски, оставляя концы в четвертях угловых стоек.
    for sign, offset, width in {
        "Saline": [(1, 0.119, 0.110), (-1, 0.103, 0.100)],
        "Scullery": [(1, 0.112, 0.101)],
        "Platter": [(1, 0.04, 0.101)],
        "Chisel": [(1, 0.03, 0.101)],
        "Herbs": [(1, 0.045, 0.10)],
        "Wisp": [(1, 0.354, 0.102)],
        "Sliver": [(-1, 0.034, 0.102)],
    }.get(s["asset"], []):
        a, b = corners[[1, 2]] if sign > 0 else corners[[0, 3]]
        x = a[0] + (b[0] - a[0]) * offset / b[1]
        p = Plane(m, "board", [x, offset, 0], X)
        u, v = sorted([-sign * 0.018, sign * (width + 0.018)])
        from section import LIME, STONE

        top = min(s["eave"], {"Chisel": 5.21, "Herbs": 5.58, "Sliver": 2.54}.get(s["asset"], 99)) - 0.044
        if s.get("return_step"):
            meet = s["datum"] - (0.286 if sign < 0 else 0.11)
            if sign < 0 and m.lod:
                # На дальних планах сохраняется полный каменный угол.
                p.block("butt", OAK, u, v + 0.168, -0.25, meet, -0.031, 0.199)
            p.block("lower", BOARD if m.lod != 2 else OAK, u, v, -0.28, meet, 0, 0.033, grain=(0, 1))
            if sign > 0:
                u -= s["return_step"]
            else:
                v -= s["return_step"]
            p.block("return", BOARD if m.lod != 2 else OAK, u, v, meet, top, 0, 0.033, grain=(0, 1))
            if sign > 0 or m.lod:
                continue
        if s["asset"] == "Platter":
            for lo, hi in zip((-0.28, top / 2), (top / 2, top)):
                p.block("joint", LIME, u, v, lo, hi, 0, 0.048)
            continue
        if s["asset"] == "Wisp" or (s["asset"] == "Chisel" and m.lod == 2):
            if s["asset"] == "Chisel":
                p.block("lining", OAK, u, v, -0.28, top, 0.048, None, grain=(1, 0))
            # Подмазка под венцами. На каждом ярусе свой уступ.
            for i, (lo, hi) in enumerate(zip((-0.28, 1.72, 3.37), (1.72, 3.37, top))):
                p.block("joint" + str(i), LIME, u, v, lo, hi, 0.008 * i, 0.048 if m.lod != 2 else None)
            continue
        if s["asset"] in ("Chisel", "Sliver") and not m.lod:
            for i, lo in enumerate(np.arange(-0.21, 2.24 if sign < 0 else 2.64, 0.31)):
                p.block(
                    "corner",
                    STONE,
                    u - (0.18 if sign > 0 and i % 2 else 0),
                    v + (0.18 if sign < 0 and i % 2 else 0),
                    lo,
                    lo + 0.301,
                    -offset - 0.055,
                    0.02,
                )
        if s.get("return_step"):
            continue
        p.block(
            "joint",
            BOARD if m.lod != 2 else OAK,
            u,
            v,
            -0.28,
            top,
            0,
            0.033,
            grain=(0, 1),
            tone=0.86,
        )


def under_twig(folder):
    """Точный вертикальный просвет на пересечении проекций двух скатов.
    Разность высот на двух треугольниках линейна, минимум в вершине
    общего многоугольника. Считаем отдельно по уличной и дворовой половинам.
    """
    from roof_clearance import HERE, load, axes
    import json
    import shapely as sh

    def triangles(name, path):
        s = json.loads(path.with_name(name + ".json").read_text())
        roof = next(load(s, path))[0].faces
        matrix = np.concatenate((roof[:, :, :2], np.ones((*roof.shape[:2], 1))), axis=2)
        nz = abs(np.linalg.det(matrix)) > 1.0e-10
        planes = np.linalg.solve(matrix[nz], roof[nz, :, 2, None]).squeeze(-1)
        return sh.polygons(roof[nz, :, :2]), planes, s

    high, h, _ = triangles("Twig", HERE / "Twig.glb")
    low, l, s = triangles("Saline", folder / "Saline.glb")
    a, b = sh.STRtree(low).query(high, predicate="intersects")
    xy, idx = sh.get_coordinates(sh.intersection(high[a], low[b]), return_index=True)
    heights = (np.c_[xy, np.ones(len(xy))] * (h[a[idx]] - l[b[idx]])).sum(1)
    origin = np.array(s["origin"][:2])
    front = np.array(s["street"]) - origin
    front /= np.linalg.norm(front)
    depth = -((xy - origin) @ axes(front))[:, 1]
    margins = [heights[side].min() for side in (depth < s["depth"] / 2, depth >= s["depth"] / 2)]
    print("Twig–Saline, минимум в мм, улица / двор", np.round(np.array(margins) * 1000, 1))
    assert min(margins) > 0.05


def drip_test(folder):
    """Вертикальный луч с кромки старого ската. Первой на пути должна
    оказаться черепица новой постройки, а не дерево или каменная кладка.
    """
    from roof_clearance import HERE, load, axes
    import json
    from shapely import Polygon, STRtree, points

    def highest(triangles, samples):
        shape = [Polygon(tri[:, :2]) for tri in triangles]
        tree = STRtree(shape)
        i, j = tree.query(points(samples), predicate="intersects")
        matrix = np.concatenate((triangles[j, :, :2], np.ones((len(j), 3, 1))), axis=2)
        good = abs(np.linalg.det(matrix)) > 1.0e-10
        planes = np.linalg.solve(matrix[good], triangles[j[good], :, 2, None]).squeeze(-1)
        hits = np.full(len(samples), -np.inf)
        np.maximum.at(hits, i[good], (planes[:, :2] * samples[i[good]]).sum(1) + planes[:, 2])
        return hits

    for name, old, edge in (("Herbs", "Darn", 1), ("Sliver", "Lodger", 3)):
        house = json.loads((folder / (name + ".json")).read_text())
        previous = json.loads((HERE / (old + ".json")).read_text())
        a, b = np.array(house["corners"])[[edge, (edge + 1) % 4]]
        axis = (b - a) / np.linalg.norm(b - a)
        origin = np.array(house["origin"][:2])
        normal = axes(np.array(house["street"]) - origin) @ np.diag([1, -1])
        frame = normal @ np.array([axis, [-axis[1], axis[0]]]).T
        start = origin + normal @ a
        new = list(load(house, folder / "game" / (name + ".glb")))
        margins = []
        for cover, _ in load(previous, HERE / (old + ".glb")):
            verts = cover.faces.reshape(-1, 3)
            xy = (verts[:, :2] - start) @ frame
            # Из треугольников старого ската на 81 поперечнике берём
            # крайнюю к соседу точку. От края внутрь черепицы 1 мм.
            end = xy[xy[:, 1] > 0.04, 0]
            line = np.linspace(end.min() + 0.01, end.max() - 0.01, 81)
            left, right = xy.reshape(-1, 3, 2), np.roll(xy.reshape(-1, 3, 2), 1, axis=1)
            lo = left.reshape(-1, 2)
            step = (right - left).reshape(-1, 2)
            t = (line[:, None] - lo[:, 0]) / np.where(abs(step[:, 0]) > 1.0e-8, step[:, 0], np.nan)
            lip = np.nanmax(np.where((t >= 0) & (t <= 1), lo[:, 1] + step[:, 1] * t, np.nan), axis=1)
            sample = np.stack([line, lip - 0.001], axis=1) @ frame.T + start
            source = highest(cover.faces, sample)
            assert np.isfinite(source).all()
            for roof, wall in new:
                tile = highest(roof.faces, sample)
                timber = highest(wall.faces, sample)
                assert np.all((source > tile) & (tile > timber)), (
                    name,
                    line[~((source > tile) & (tile > timber))],
                )
                top = tile.argmax()
                assert np.all(np.diff(tile[: top + 1]) > 0) and np.all(np.diff(tile[top:]) < 0)
                margins.extend(source - tile)
        print(
            old,
            name,
            len(margins),
            "лучей на черепицу, перепад мм",
            np.round(np.array([min(margins), max(margins)]) * 1000, 1),
        )


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if "--drip" in sys.argv:
        drip_test(Path(sys.argv[1]))
    else:
        under_twig(Path(sys.argv[1]))


def flashing(m, s, corners):
    """Дорожка из черепицы под торцом старого ската. Обмеры крайних
    черепиц Darn и Lodger в плоскости межи от начала ребра к концу.
    Оба спуска заканчиваются снаружи стены.
    """
    from section import Plane, TILE, OAK

    if not s.get("return_step"):
        return
    m.part = "Apron"
    east = s["return_step"] > 0
    j = 1 if east else 3
    a, b = corners[[j, (j + 1) % 4]]
    u = (b - a) / np.linalg.norm(b - a)
    v = np.r_[-u[1], u[0], 0.0]
    edges, crown, width = (
        (((-0.529, 5.16), (7.41, 5.16)), (3.45, 10.73), 0.222)
        if east
        else (((1.68, 2.355), (8.03, 2.17)), (4.81, 5.88), 0.245)
    )
    for k, (x, z) in enumerate(edges):
        slope = np.r_[(crown[0] - x) * u, crown[1] - z]
        length = np.linalg.norm(slope)
        # В обеих половинах нормаль Plane.depth направлена вниз.
        p = Plane(m, "apron" + str(k), np.r_[a + x * u, z], -v if not k else v, slope / length)
        left, right = (-width, -0.044) if not k else (0.044, width)
        p.block("tile", TILE, left, right, 0, length, 0, None if m.lod == 2 else 0.033, grain=(0, 1))
        if not m.lod:
            p.block(
                "bed", OAK, left + 0.018, right - 0.018, 0.039, length - 0.105, 0.033, 0.076, grain=(0, 1)
            )


def cladding(m, s, corners):
    """Изнутри за косым примыканием. Уступ закрыт венцом между ярусами."""
    from section import Plane, OAK

    edges = {
        ("Herbs", 0): (0,),
        ("Herbs", 1): (0, 1),
        ("Cradle", 1): (0, 3),
        ("Sliver", 2): (2, 3),
    }.get((s["asset"], m.lod), ())
    if not edges:
        return
    m.part = "Lining"
    # Верхние доски идут от настила до верхней обвязки.
    for i, plan in enumerate((corners, head_plan(s, corners))):
        for j in edges:
            a, b = plan[[j, (j + 1) % 4]]
            u = (b - a) / np.linalg.norm(b - a)
            panel = Plane(m, "inner", np.r_[a, 0], np.r_[u, 0])
            lo, hi = (s["datum"] - 0.32, s["eave"] + 0.16) if i else (-1.47, s["datum"] + 0.07)
            if s["asset"] == "Herbs" and not i and j == 1:
                hi = s["datum"] - 0.1
            if s["asset"] == "Sliver" and not i:
                hi = s["datum"] - 0.30
            panel.block("lining", OAK, -0.02, np.linalg.norm(b - a) + 0.02, lo, hi, 0.286, None)
