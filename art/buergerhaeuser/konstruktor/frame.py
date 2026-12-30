"""Локальная плоскость стены (u, z). Положительная глубина направлена внутрь."""

from math import sin, tau
from random import Random

import numpy as np
from shapely import (
    constrained_delaunay_triangles,
    get_coordinates,
    set_coordinates,
    set_precision,
    Polygon,
    box,
    get_parts,
    union_all,
)
from shapely.geometry.polygon import orient

OAK, LIME, BOARD = "Oak_Old", "Lime", "Board"
STONE, TILE, IRON, GLASS = "Rubble", "Tile", "Iron", "Glass"
X, Y, Z = np.eye(3)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def outline(g):
    assert not g.interiors and abs(g.area - g.convex_hull.area) < 1e-7, g
    return np.array(orient(g.convex_hull).exterior.coords[:-1])


class Mesh:
    """Сначала собираем все треугольники, затем считаем метрические UV в их плоскостях."""

    def __init__(self, lod, seed):
        self.lod, self.seed = lod, seed
        self.faces = []
        self.part = "Ground"
        self.omit_hidden = False
        self.angled = set()

    def face(self, name, mat, points, grain, edge=None, tone=None):
        p = np.array(points)
        if self.lod == 1 and mat == BOARD and self.seed == "Ochsengasse13":
            mat = OAK
            tone = 1.18
        rng = Random(f"{self.seed}/{self.part}/{name}")
        tint = tone if tone is not None else rng.uniform(0.73, 1.19)
        phase, angle, du, dv = rng.uniform(0.001, 0.999), rng.random() * tau, rng.random(), rng.random()
        if mat == LIME:
            # Длинное поле разворачиваем ближе к его короткой оси.
            # Сохраняем случайный знак и фазу, избегаем длинной диагонали карты.
            length = np.ptp(p @ grain)
            height = np.ptp(p[:, 2])
            if name.startswith("shop/masonry"):
                angle = 0.0
            elif name in self.angled or max(length, height) > 3.4:
                angle = 0.16 * sin(angle)
        if edge is None:
            edge = np.zeros(len(p))
        for j in range(1, len(p) - 1):
            ids = [0, j, j + 1]
            self.faces.append(
                (
                    self.part,
                    mat,
                    p[ids],
                    grain,
                    tint,
                    phase,
                    angle,
                    du,
                    dv,
                    np.array(edge)[ids],
                    p.mean(axis=0),
                )
            )

    def save(self, path, finish=None):
        part, mat, p, grain, tint, shift, angle, du, dv, edge, center = map(np.array, zip(*self.faces))
        n = unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
        wood = np.isin(mat, [OAK, BOARD, "Oak_Fresh"])
        cut = wood & (abs((n * unit(grain)).sum(1)) > 0.94)
        axis = grain.copy()
        bad = abs((n * unit(axis)).sum(1)) > 0.98
        axis[bad] = np.eye(3)[np.argmin(abs(n[bad]), axis=1)]
        v = unit(np.cross(n, axis))
        u = np.cross(v, n)
        lime = mat == LIME
        u[lime] = u[lime] * np.cos(angle[lime, None]) + v[lime] * np.sin(angle[lime, None])
        v[lime] = np.cross(n[lime], u[lime])
        local = p.copy()
        local[cut] -= center[cut, None]
        uv = local @ np.stack([u, v], axis=2)
        # Отогнуть кромку по общей линии с серединой поля. Нулевая точка
        # развёртки остаётся на шве, касательная не прыгает между гранями.
        rim = lime & (edge.max(1) > 0)
        if rim.any():
            normal = unit(np.cross(grain[rim], Z))
            base = p[rim, 0]
            axis = unit(np.cross(normal, n[rim]))
            along = np.cross(n[rim], axis)
            flat = np.cross(normal, axis)
            offset = p[rim] - base[:, None]
            q = base[:, None] + (offset * axis[:, None]).sum(2, keepdims=True) * axis[:, None]
            q += (offset * along[:, None]).sum(2, keepdims=True) * flat[:, None]
            right = grain[rim]
            up = np.cross(normal, right)
            theta = angle[rim, None]
            bu = right * np.cos(theta) + up * np.sin(theta)
            uv[rim] = q @ np.stack([bu, np.cross(normal, bu)], axis=2)
        # У профиля поля одна проекция. Грязную полосу через Wear не добавляем.
        panel = lime & (edge[:, 0] < 0)
        if panel.any():
            u, v = (p[panel] * grain[panel, None]).sum(2), p[panel, :, 2]
            c, s = np.cos(angle[panel, None]), np.sin(angle[panel, None])
            uv[panel] = np.stack((u * c + v * s, v * c - u * s), axis=2)
            edge[panel] = 0
        uv[lime] += 1.4 * np.stack([du, dv], axis=1)[lime, None]
        piece = np.zeros((len(p), 2))
        mark = wood | (mat == TILE)
        piece[mark, 0] = tint[mark]
        piece[mark, 1] = 2 + shift[mark] + 2 * cut[mark]
        x, y, z = p.transpose(2, 0, 1)
        splash = np.clip((0.94 - z) * 1.35, 0, 1)
        drip = 0.5 + 0.5 * np.sin(9 * x + 4 * y + shift[:, None] * 11)
        dirt = splash * (0.45 + 0.36 * drip)
        damp = splash * (0.18 + 0.45 * drip)
        dirt[lime] = np.maximum(dirt[lime], edge[lime] * (0.28 + 0.22 * drip[lime]))
        damp[lime] += edge[lime] * drip[lime] * 0.21
        age = 0.33 + shift[:, None] * 0.32 + splash * 0.16
        age[wood] += 0.15
        age[mat == IRON] = 0.86
        piece[mat == IRON] = [0.71, 2.4]
        age[mat == "Oak_Fresh"] = 0.085
        age[mat == TILE] *= 0.64
        wear = np.clip(np.stack([dirt, 0 * dirt, damp, age], axis=2), 0, 1)
        if finish:
            finish(mat, p, wear)
        assert np.isfinite(uv).all()
        print(path.stem, len(p), dict(zip(*np.unique(mat, return_counts=True))))
        np.savez(
            path,
            part=part,
            mat=mat,
            xyz=p.astype("f"),
            Metres=uv.astype("f"),
            Piece=np.repeat(piece[:, None], 3, axis=1).astype("f"),
            Wear=wear.astype("f"),
        )


class Plane:
    def __init__(self, mesh, name, origin=(0, 0, 0), right=X, up=Z):
        self.mesh, self.name = mesh, name
        self.o, self.u, self.v = np.array(origin), np.array(right), np.array(up)
        self.depth = np.cross(self.v, self.u)
        self.lod = mesh.lod

    def point(self, x, z, depth):
        return self.o + x * self.u + z * self.v + depth * self.depth

    def solid(self, name, mat, shape, d, back, grain=(1, 0), bevel=0, tone=None, end=False, inside=False):
        """Срез, тёсаная фаска и скрытый припуск обмазки. Габарит задаёт shape."""
        key = self.name + "/" + name
        g = self.depth if end else grain[0] * self.u + grain[1] * self.v

        def face(points, edge=None):
            self.mesh.face(key, mat, points, g, edge, tone)

        def ring(poly, depth):
            return np.array([self.point(x, z, depth) for x, z in poly])

        def connect(front, rear):
            for i in range(len(front)):
                j = (i + 1) % len(front)
                # Избегаем нулевой касательной у фаски 3 мм на длинной обвязке.
                n = (
                    max(1, int(np.ceil(np.linalg.norm(front[i] - front[j]) / 3.6)))
                    if self.mesh.seed.startswith("house_")
                    and not self.lod
                    and np.linalg.norm(front[i] - rear[i]) < 0.014
                    else 1
                )
                aa, bb = np.linspace(front[i], front[j], n + 1), np.linspace(rear[i], rear[j], n + 1)
                for k in range(n):
                    face([aa[k], bb[k], bb[k + 1], aa[k + 1]])

        if shape.geom_type == "MultiPolygon":
            for part in get_parts(shape):
                self.solid(name, mat, part, d, back, grain, bevel, tone, end, inside)
            return
        if getattr(self.mesh, "clean_cut", False):
            # На стыке полос при пересечении со скатами остаются коллинеарные
            # точки. Удаляем их до триангуляции в локальной плоскости щипца.
            shape = shape.simplify(0.000002)
            if mat == LIME and self.name.startswith("back") and bevel:
                bevel = 0.024
        if shape.interiors or shape.convex_hull.area - shape.area > 1e-7:
            # Ни одно внутреннее ребро триангуляции не порождает щёк или фасок.
            self.mesh.angled.add(key)
            shape = orient(shape)

            def cap(region, depth, reverse=False):
                for tri in get_parts(constrained_delaunay_triangles(region)):
                    if getattr(self.mesh, "clean_cut", False) and tri.area < 0.000001:
                        # Линия, округлённая при обрезке в 10 нм.
                        continue
                    points = ring(outline(tri), depth)
                    face(points[::-1] if reverse else points)

            inset = shape.buffer(-bevel, join_style=2) if bevel and not self.lod else shape
            loops = [shape.exterior, *shape.interiors]
            beveled = inset != shape and inset.geom_type == "Polygon" and not inset.is_empty
            if beveled:
                holes = list(orient(inset).interiors)
                rings = [orient(inset).exterior]
                for hole in shape.interiors:
                    if not holes:
                        break
                    other = min(holes, key=lambda h: h.distance(hole))
                    rings.append(other)
                    holes.remove(other)
                beveled = (
                    len(rings) == len(loops)
                    and not holes
                    and all(len(a.coords) == len(b.coords) for a, b in zip(loops, rings))
                )
            cap(inset if beveled else shape, d)
            if back is None:
                return
            cap(shape, back, True)
            if inside:
                return
            for i, border in enumerate(loops):
                points = np.asarray(border.coords[:-1])
                front = ring(points, d)
                if beveled:
                    small = np.asarray(rings[i].coords[:-1])
                    small = np.roll(small, -np.linalg.norm(small - points[0], axis=1).argmin(), axis=0)
                    front = ring(points, d + min(0.003, bevel))
                    inner = ring(small, d)
                    for j in range(len(front)):
                        end_id = (j + 1) % len(front)
                        face([inner[j], front[j], front[end_id], inner[end_id]], [0, 1, 1, 0])
                connect(front, ring(points, back))
            return
        if self.mesh.seed.startswith("house_"):
            shape = shape.simplify(1.0e-7)
        poly = outline(shape)
        front = ring(poly, d)
        if bevel and not self.lod:
            # Внутренний пояс идёт по тем же углам, включая косые запилы.
            inset = shape.buffer(-bevel, join_style=2)
            if not inset.is_empty and len(outline(inset)) == len(poly):
                small = outline(inset)
                small = np.roll(small, -np.linalg.norm(small - poly[0], axis=1).argmin(), axis=0)
                inner = ring(small, d)
                front = ring(poly, d + (0.003 if mat == LIME else bevel))
                if mat == LIME:
                    face(inner, np.zeros(len(inner)))
                    for i in range(len(poly)):
                        j = (i + 1) % len(poly)
                        face([inner[i], front[i], front[j], inner[j]], [0, 1, 1, 0])
                else:
                    face(inner)
                    connect(inner, front)
            else:
                face(front)
        else:
            face(front)
        if back is None:
            return
        if inside:
            face(ring(poly, back)[::-1])
            return
        if mat == LIME:
            # Заход в паз на глубине, наружный край точно совпадает с чертежом.
            lip = outline(shape.buffer(0.004, join_style=2, mitre_limit=10))
            if len(lip) == len(poly):
                lip = np.roll(lip, -np.linalg.norm(lip - poly[0], axis=1).argmin(), axis=0)
                middle = ring(lip, (d + back) / 2)
                connect(front, middle)
                front = middle
        rear = ring(poly, back)
        connect(front, rear)
        face(rear[::-1])


    def panel(self, name, shape, profile):
        """D37. Обмазка с переменной затиркой, включая отверстия и уступы."""
        import sys
        from pathlib import Path
        scripts = str(Path(__file__).resolve().parents[3] / ".agents/skills/fachwerk-construction/scripts")
        if scripts not in sys.path:
            sys.path.append(scripts)
        from wandprofil import level, table

        edge = -level("edge", profile)
        core = -level("core", profile)
        mean, spread, _ = table(profile)["stroke"]
        width = (mean + spread) / 1000
        key = self.name + "/" + name
        # На LOD1 строитель вправе убрать скрытые торцы поля. Тогда даже
        # затёртое место должно доставать до щеки заглублённого ригеля.
        contact = max(core, -level("rail", profile), -level("stud", profile)) if self.lod == 1 else core
        # Один проход тёрки между соседними углами. Вершина общая для обеих
        # сторон поля и торца. Не меняем ни линию контакта в плане, ни UV.
        # После разметки рамы снимаем сетку GEOS, чтобы difference не
        # округлил заново только одну сторону общей линии скоса.
        shape = set_precision(shape, 0)
        outer = get_coordinates(shape)
        depths, widths = {}, {}
        for x, y in outer:
            rng = Random(f"{self.mesh.seed}/{key}/{x:.5f}/{y:.5f}")
            t = max(0., (rng.random() - .42) / .58)
            depths[x, y] = contact if not t else max(contact, core + (edge - core) * (.17 + .83 * t))
            widths[x, y] = rng.uniform(mean - spread, mean + spread) / (mean + spread)
        # В узком поле оставляем сердцевину, не переворачиваем кольцо.
        for _ in range(10):
            inside = shape.buffer(-width, join_style=2, mitre_limit=12)
            if inside.area > 0.08 * shape.area:
                points = get_coordinates(inside)
                # У уступа или раскоса при отступе могут исчезнуть вершины.
                # Двигаем оставшиеся к ближайшему углу, проверяем и отверстия.
                corners = outer[np.linalg.norm(points[:, None] - outer, axis=2).argmin(axis=1)]
                scale = np.array([widths[tuple(p)] for p in corners])
                moved = set_coordinates(inside, corners + (points - corners) * scale[:, None])
                if moved.is_valid and shape.contains_properly(moved):
                    inside = moved
                    break
            width *= 0.5
        else:
            raise ValueError(f"{name}: нет места для профиля поля")

        self.mesh.angled.add(key)
        band = shape.difference(inside)
        inner = {tuple(p) for p in get_coordinates(inside)}

        def face(points):
            # Отрицательный маркер проекции снимается в Mesh.save до расчёта Wear.
            self.mesh.face(key, LIME, points, self.u, [-1] * len(points) if len(points) == 3 else None)

        def cap(region, depth, reverse=False):
            for tri in get_parts(constrained_delaunay_triangles(region)):
                pts = [self.point(x, y, depth(x, y)) for x, y in orient(tri).exterior.coords[:-1]]
                face(pts[::-1] if reverse else pts)

        cap(inside, lambda x, y: core)
        cap(band, lambda x, y: core if (x, y) in inner else depths[x, y])
        cap(shape, lambda x, y: 0.2, True)
        poly = orient(shape)
        for ring in [poly.exterior, *poly.interiors]:
            for a, b in zip(ring.coords, ring.coords[1:]):
                face([self.point(*a, depths[a]), self.point(*a, 0.2),
                      self.point(*b, 0.2), self.point(*b, depths[b])])

    def block(self, name, mat, a, b, lo, hi, d, back, **kw):
        assert a < b and lo < hi and (back is None or d < back), name
        self.solid(name, mat, box(a, lo, b, hi), d, back, **kw)


class Frame:
    def __init__(self, plane, shape):
        self.plane, self.shape = plane, set_precision(shape, 1e-8)
        self.pieces = {}
        self.corners = set()

    def reserve_corner(self, name, shape):
        self.corners.add(name)
        self.add(name, shape, mat=None)

    def add(self, name, g, grain=(1, 0), mat=OAK):
        assert name not in self.pieces
        g = set_precision(g, 1e-8).intersection(self.shape)
        assert g.area > 0.0001 and g.is_valid, (name, g)
        self.pieces[name] = (g, grain, mat)
        return g

    def beam(self, name, a, b, lo, hi, vertical=False, mat=OAK):
        assert a < b and lo < hi, (name, a, b, lo, hi)
        return self.add(name, box(a, lo, b, hi), (0, 1) if vertical else (1, 0), mat)

    def brace(self, name, cell, a, b, width=0.145):
        # Продлеваем обе кромки, границы пролёта задают каждый запил.
        direction = unit(np.subtract(b, a))
        perp = direction[::-1] * [1, -1] * width / 2
        strip = Polygon([a + direction * t + perp * s for t, s in [(-20, -1), (20, -1), (20, 1), (-20, 1)]])
        cut = self.add(name, cell.intersection(strip), direction)
        assert abs(np.ptp(get_coordinates(cut) @ unit(perp)) - width) < 1e-6
        return cut

    def cross(self, continuous, interrupted):
        """Первая заготовка сохраняет лицо, у второй выбираем место по фактическим граням."""
        keeper = self.pieces[continuous][0]
        other, grain, mat = self.pieces[interrupted]
        assert keeper.intersection(other).area > 1e-8 and continuous != interrupted
        clipped = other.difference(keeper)
        assert not clipped.is_empty and clipped.is_valid
        self.pieces[interrupted] = (clipped, grain, mat)

    def close(self, profile=None):
        # Подключается по паспорту пробы. Остальные сборки ждут решения по ряду.
        profile = profile or getattr(self.plane.mesh, "relief", None)
        stock = [p for p, _, _ in self.pieces.values()]
        for i, g in enumerate(stock):
            for other in stock[:i]:
                assert g.intersection(other).area < 1e-8, (g, other)
        free = self.shape.difference(union_all(stock))
        for i, g in enumerate(sorted(get_parts(free), key=lambda p: p.bounds)):
            if g.area > 1e-8:
                self.add(f"field{i}", g.simplify(1e-8), (1, 0), LIME)
        all_parts = [p for p, _, _ in self.pieces.values()]
        assert abs(sum(g.area for g in all_parts) - self.shape.area) < 1e-7
        assert union_all(all_parts).symmetric_difference(self.shape).area < 1e-7
        # На среднем плане целого дома убираем только скрытые грани контакта.
        # Изнанка остаётся мозаикой. У рамы общий замкнутый периметр.
        inside = self.plane.mesh.omit_hidden and self.plane.lod == 1 and not profile
        if inside:
            ring = outline(self.shape)
            for i, (x, z) in enumerate(ring):
                a, b = ring[(i + 1) % len(ring)]
                pt = self.plane.point
                if self.corners and abs(x - a) < 1.0e-7:
                    continue
                self.plane.mesh.face(
                    self.plane.name + f"edge{i}",
                    OAK,
                    [pt(x, z, 0), pt(x, z, 0.2), pt(a, b, 0.2), pt(a, b, 0)],
                    self.plane.u,
                )
        for name, (g, grain, mat) in self.pieces.items():
            if mat is None:
                # На LOD1 остаются откосы и дно ниши. Скрыты только контакты
                # двух глухих частей. База имеет свою замкнутую кладку.
                if inside and not name.startswith("base") and name not in self.corners:
                    boundary = outline(g)
                    for i, (x, z) in enumerate(boundary):
                        a, b = boundary[(i + 1) % len(boundary)]
                        self.plane.mesh.face(
                            self.plane.name + name + f"reveal{i}",
                            OAK,
                            [pt(x, z, 0), pt(a, b, 0), pt(a, b, 0.2), pt(x, z, 0.2)],
                            pt(a, b, 0) - pt(x, z, 0),
                        )
                continue
            lime = mat == LIME
            lod = self.plane.lod
            if lime and profile and lod < 2:
                for panel in get_parts(g):
                    self.plane.panel(name, panel, profile)
                continue
            # На дальней мозаике погрешность растеризации у Т-стыка даёт
            # белые пиксели. Удлинить только края полей за соседнюю древесину.
            d = 0.004 if lime and lod == 0 else 0
            if lod == 2 and mat == OAK and self.plane.mesh.seed.startswith("house_"):
                # Заход в Т-стык. Разнонаправленные кромки разведены по глубине.
                if not (grain[0] and grain[1]):
                    g = g.buffer(0.003, join_style=2, mitre_limit=12)
                d = 0.00008 if grain[0] == 0 else 0.00015 if grain[1] == 0 else 0.00023
                if name.startswith("low") and self.plane.name == "shop":
                    g = g.buffer(0.002, join_style=2, mitre_limit=12)
                    d = 0.00038
            elif lod == 2 and mat == OAK and name == "centre" and self.plane.mesh.omit_hidden:
                g = g.buffer(0.003, join_style=2)
                d = 0.00055
            if lime and lod == 2:
                g = g.buffer(0.005, join_style=2, mitre_limit=12)
                d = 0.00032 if self.plane.mesh.seed.startswith("house_") else 0.001
            self.plane.solid(
                name, mat, g, d, None if lod == 2 else 0.2, grain, 0.032 if lime else 0.0035, inside=inside
            )
