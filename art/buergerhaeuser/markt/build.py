"""Запад рынка. Три пробных участка, без изменений в сборках Ochsengasse."""

from pathlib import Path
import json
import sys
import numpy as np
from shapely import box, Polygon, Point, union_all

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reihe"))
from row import (
    House,
    Plot,
    StreetMesh,
    city,
    plans,
    Wall,
    Plane,
    unit,
    OAK,
    TILE,
    BOARD,
    STONE,
    X,
    Y,
    crop,
    outline,
)
from generations import generation, LapFrame
from frame import LIME
from joinery import door, stud, shutter

# План F. Сначала назначаем помещение и его место за фасадом.
# У верхних окон даны левый и правый косяк, число светов и высота.
# Наружные стойки у раскосов не двигаем. Ленты занимают внутренние пролёты.
PLOTS = {
    "house_-259_232": (
        "Vintner",
        -1.32,
        [1.73],
        [("stube", -2.97, -0.46, 5, 1.15), ("chamber", 2.64, 3.16, 1, 0.84)],
    ),
    "house_-240_430": (
        "Salt",
        1.06,
        [-0.88],
        [("stube", -1.41, -0.67, 2, 0.74), ("stair", 1.004, 1.405, 1, 0.59)],
    ),
    "house_-257_515": (
        "Spinner",
        -2.91,
        [0.06, 2.47],
        [("stair", -3.0, -2.49, 1, 0.81), ("stube", 1.37, 3.3, 4, 1.13)],
    ),
}

MULLION = 0.062


GATE_HALF = 1.42
GATE_FLOOR = 0.02
BED_DEPTH = 0.026


def fieldstone(p, name, cell, material, front, depth, rng):
    """Бут с обломанными углами. По краям раствор, в середине неровное лицо."""
    # Отколоть разную долю от двух сторон каждого угла.
    pts = np.array(cell.exterior.coords[:-1])
    rough = []
    for i, a in enumerate(pts):
        for other in (pts[i - 1], pts[(i + 1) % len(pts)]):
            rough.append(a + rng.uniform(0.07, 0.31) * (other - a))
    stone = Polygon(rough)
    if not stone.is_valid or stone.area < 0.003:
        return
    first = len(p.mesh.faces)
    # Лицевая грань мала. Скошенные рёбра уходят прямо в раствор.
    # Замыкает кладку сама постель, заднюю невидимую грань не дублируем.
    edge = np.array(stone.exterior.coords[:-1])
    if not stone.exterior.is_ccw:
        edge = edge[::-1]
    center = stone.representative_point().coords[0]
    face = edge + (center - edge) * rng.uniform(0.08, 0.2)
    cap = Polygon(face)
    if not stone.covers(cap):
        return
    p.solid(name, material, cap, front, None)
    a = [p.point(u, z, front) for u, z in face]
    b = [p.point(u, z, depth) for u, z in edge]
    for j in range(len(a)):
        p.mesh.face(name, material, [a[j - 1], b[j - 1], b[j], a[j]], p.u)
    p.mesh.block_age.append((slice(first, len(p.mesh.faces)), rng.uniform(0.35, 0.8)))


def blocking(p, fill, x):
    """Мелкий местный бут в постели раствора. Шнур перекидывают через несколько камней."""
    rng = np.random.default_rng(1493)
    first = len(p.mesh.faces)
    p.solid("mortar", STONE, fill, BED_DEPTH, 0.2)
    p.mesh.block_age.append((slice(first, len(p.mesh.faces)), 0.39 if p.lod else 0.16))
    if p.lod:
        return
    # Волнистые постели. У проёма два ряда подходят к подоконнику и перемычке.
    levels = [
        GATE_FLOOR,
        0.16,
        0.34,
        0.45,
        0.65,
        0.79,
        0.96,
        1.08,
        1.16,
        1.34,
        1.47,
        1.65,
        1.86,
        2.01,
        2.15,
        2.31,
        2.45,
    ]
    xs = np.linspace(x - 1.6, x + 1.6, 8)
    lines = []
    for z in levels:
        bends = np.zeros(len(xs)) if z in (GATE_FLOOR, 1.16, 2.01) else rng.uniform(-0.031, 0.031, len(xs))
        lines.append(list(zip(xs, z + bends)))
    for i, (lo, hi) in enumerate(zip(lines, lines[1:])):
        strip = Polygon(lo + hi[::-1]).intersection(fill)
        u = xs[0]
        while u < xs[-1]:
            v = u + rng.uniform(0.175, 0.49)
            joint = rng.uniform(0.004, 0.012)
            cell = strip.intersection(box(u, 0, v, 3)).buffer(-joint, join_style=2)
            u = v
            if cell.area < 0.006:
                continue
            # Мелкий скол вместо тонкого острия у дуги.
            cell = cell.simplify(0.013)
            if (
                cell.geom_type != "Polygon"
                or not cell.is_valid
                or cell.area < 0.006
                or not fill.covers(cell)
            ):
                continue
            fieldstone(p, f"rubble{i}_{u:.3f}", cell, STONE, rng.uniform(0.020, 0.024), BED_DEPTH, rng)


def mortar_run(p, edge, side):
    """Раствор заполняет перепад между старым косяком и закладкой.
    Уровень в середине чуть выше старой стены, по краям уходит в основание.
    """
    rng = np.random.default_rng(42 + side)
    start = len(p.mesh.faces)
    rows = []
    for u, z in edge:
        # Затирка сохранилась на разной высоте у двух косяков.
        peak = 0.84 if side < 0 else 1.16
        weight = np.clip(1 - ((z - peak) / 0.57) ** 2, 0, 1)
        if z in (edge[0][1], edge[-1][1]):
            weight = 0
        extent = rng.uniform(0.15, 0.31) * (0.4 + 0.6 * weight)
        profile = [
            (-extent, 0.032),
            (-0.42 * extent, 0.012),
            (0, -0.004),
            (0.31 * extent, -0.001),
            (0.73 * extent, 0.007),
        ]
        row = [p.point(u + side * dx, z, 0.033 * (1 - weight) + d * weight) for dx, d in profile]
        rows.append(row if side > 0 else row[::-1])
    for low, high in zip(rows, rows[1:]):
        for a, b, c, d in zip(low, low[1:], high[1:], high):
            p.mesh.face("joint", STONE, [a, b, c, d], p.u)
    p.mesh.block_age.append((slice(start, len(p.mesh.faces)), 0.36))


def old_gate(p, wall, x):
    """F. Проём от уровня пола 1432 года. Общие границы кольца и закладки."""
    half, rise, spring = GATE_HALF, 0.77, 1.64
    radius = (half**2 + rise**2) / (2 * rise)
    angle = np.arcsin(half / radius)
    rng = np.random.default_rng(1432)
    widths = rng.uniform(0.56, 1.52, 10 if p.lod else 21)
    theta = -angle + 2 * angle * np.r_[0, np.cumsum(widths)] / widths.sum()
    rays = np.column_stack((np.sin(theta), np.cos(theta)))
    inner = (x, spring + rise - radius) + radius * rays
    outer = inner + rays * rng.uniform(0.225, 0.335, (len(rays), 1))
    ring = Polygon([*inner, *outer[::-1]])

    # Уровень сохранившихся тычков разный с каждой стороны. Точки общие
    # со старой кладкой: никакой прямой вертикальной борозды под заплатой.
    def jamb(sign):
        heights = np.linspace(GATE_FLOOR, spring - 0.104, 6 if p.lod else 19)
        return [(x + sign * (half + rng.uniform(-0.104, 0.094)), z) for z in heights]

    left, right = jamb(-1), jamb(1)
    gate = Polygon([*left, *inner, *right[::-1]])
    if not p.lod:
        mortar_run(p, left, -1)
        mortar_run(p, right, 1)
    window = box(x - 0.39, 1.16, x + 0.39, 2.01)
    assert gate.contains(window) and wall.contains(ring) and wall.contains(gate)
    fill = gate.difference(window)
    old = wall.difference(gate.union(ring))
    assert abs(old.area + fill.area + ring.area + window.area - wall.area) < 1e-7
    blocking(p, fill, x)
    p.solid("bed", STONE if p.lod else "Limestone", ring, 0.008, 0.2)
    for i, (a, b, c, d) in enumerate(zip(inner, inner[1:], outer[1:], outer)):
        wedge = Polygon([a, b, c, d]).buffer(-rng.uniform(0.008, 0.017), join_style=2)
        if p.lod:
            p.solid(f"arch{i}", STONE, wedge, 0, 0.008)
        else:
            fieldstone(p, f"arch{i}", wedge, STONE, 0, 0.008, rng)
    return old


def old_joint(f, l, r, h, x):
    """После переноса правого косяка остались гнездо и два отверстия в ригеле."""
    socket = box(x - 0.047, h, x + 0.047, h + 0.06)
    holes = [Point(x + dx, h + 0.088).buffer(0.015, quad_segs=2) for dx in (-0.028, 0.028)]
    cuts = union_all([socket, *holes])
    f.add("formerHead", box(l, h, r, h + 0.13).difference(cuts))
    f.add("formerJoint", cuts, mat=None)
    f.plane.solid("socket", OAK, cuts, 0.052, 0.2, tone=0.69)


class Market(House):
    def __init__(self, key):
        data = city[key]
        assert data["outline"] == plans[key]["outline"] and data["years"] == plans[key]["years"]
        assert data["floors"] == 2 and data["form"] == "gable" and not data["places"]
        self.label, self.entry_x, self.lower, self.rooms = PLOTS[key]
        self.upper = [(l + r) * 0.5 for _, l, r, _, _ in self.rooms]
        self.i = list(PLOTS).index(key)
        self.items, self.drive = [], None
        self.single = False
        row = {
            k: data[k]
            for k in (
                "id",
                "plot",
                "street",
                "years",
                "seed",
                "means",
                "trade",
                "base",
                "front",
                "width",
                "depth",
                "roof",
                "floors",
                "form",
                "repair",
                "door",
            )
        }
        # На западной стороне рынка обход кадастрового контура обратный.
        q = np.array(data["outline"])[[1, 0, 3, 2]]
        row["depth"] = float(np.linalg.norm(q[2] - q[1]))
        Plot.__init__(self, row, q)
        assert np.all(self.xy[2:, 1] > 0) and self.axes[:, 1] @ (row["street"] - self.origin) < 0
        self.years = row["years"]
        self.gen = gen = generation(self.years["frame"])
        self.foot = generation(self.years["base"])
        self.roof = generation(self.years["roof"])
        self.early = gen.frame == "continuous"
        self.dense = gen.frame == "close_stud"
        self.stone = row["base"] == "stone"
        self.jet, self.pitch, self.topwall = gen.jet, self.roof.slope, gen.floor + gen.upper
        # Wear.A на старой побелке продолжает накапливаться после смены тона B.
        self.age = np.clip((1513 - self.years["alteration"] - 16) / 22, 0, 1)
        self.eaves = data["front"] == "eaves"
        self.stack = self.stone and not self.early
        self.raise_by, self.roofmat = 0, TILE
        self.corners2 = self.xy.copy()
        for j, s in enumerate((-1, 1)):
            self.corners2[j] = [s * self.r - self.k[s] * self.jet, -self.jet]
        self.equations = []
        for j in [0, 2] if self.eaves else [1, 3]:
            e = self.corners2[(j + 1) % 4] - self.corners2[j]
            n = unit(np.array([-e[1], e[0]])) * self.pitch
            self.equations.append(np.r_[n, self.topwall - n @ self.corners2[j]])
        threshold = self.origin + self.axes[:, 0] * self.entry_x
        row.update(
            asset=self.label,
            kind="house",
            source=f"art/buergerhaeuser/markt/{self.label}.blend",
            status="trial",
            freeze=True,
            anchors=[],
            frame_type=gen.frame,
            jetty=self.jet,
            pitch=self.pitch,
            eave=self.topwall,
            height=round(self.height(), 4),
            threshold=self.foot.sill,
            offset=self.entry_x,
            upper=self.upper,
            upper_rooms=[
                dict(
                    room=room,
                    left=l,
                    right=r,
                    lights=n,
                    height=h,
                    sill=self.window_sill(room),
                    clear_width=round((r - l - (n + 1) * MULLION) / n, 4),
                )
                for room, l, r, n, h in self.rooms
            ],
            lower=self.lower,
            door=dict(row["door"], path=[threshold.tolist(), (threshold - self.axes[:, 1] * 1.6).tolist()]),
        )
        row["house_age"] = dict(
            years=self.years, means=row["means"], trade=row["trade"], seed=row["seed"], mixed_joinery=False
        )
        row["traces"] = []
        if self.early:
            row["traces"].append(
                dict(
                    year=self.years["alteration"],
                    evidence="F",
                    reason="widen upper window for daylight",
                    part="old mortise over left window",
                )
            )
        if self.stack:
            row["traces"].append(
                dict(
                    year=self.years["alteration"],
                    evidence="F",
                    reason="convert cart entrance into workroom with barred window",
                    part="blocked gate",
                    former_floor=GATE_FLOOR,
                    clear_width=2 * GATE_HALF,
                )
            )
        self.world = dict(row, origin=[*self.origin, 0], front=(-self.axes[:, 1]).tolist())

    def window_sill(self, room):
        return self.gen.floor + 0.81 + {"stair": 0.37, "stube": 0, "chamber": 0.15}[room]

    def wall(self, mesh, j, upper):
        corners = self.corners2 if upper else self.xy
        a, b = corners[[j, (j + 1) % 4]]
        prev, nxt = corners[(j - 1) % 4], corners[(j + 2) % 4]
        w = np.linalg.norm(b - a)
        mid = (a + b) / 2
        p = Wall(mesh, f"wall{j}_{int(upper)}", np.r_[mid, 0], np.r_[unit(b - a), 0])
        p.bind(
            -w / 2,
            w / 2,
            [np.r_[unit((a - prev)[::-1]) * [-1, 1], 0], np.r_[unit((nxt - b)[::-1]) * [-1, 1], 0]],
        )
        return p, -w / 2, w / 2

    def timber(self, p, a, b, j, low, high, upper):
        far = p.lod == 2
        front = j == 0
        f = LapFrame(p, box(a, low, b, high))
        bottom, top = low + 0.17, high - 0.19
        entry = self.entry_x if front else -0.74
        ground_door = not upper and j in (0, 2)
        door_half = self.row["door"]["width"] / 2
        if ground_door:
            f.beam("leftSill", a, entry - door_half, low, bottom)
            f.beam("rightSill", entry + door_half, b, low, bottom)
        else:
            f.beam("sill", a, b, low, bottom)
        f.beam("plate", a, b, top, high)
        posts = [(a, a + 0.2), (b - 0.2, b)]
        windows = []
        openings = []
        if ground_door:
            posts.extend(
                [
                    (entry - door_half - 0.18, entry - door_half),
                    (entry + door_half, entry + door_half + 0.18),
                ]
            )
            openings.append(
                (entry - door_half, entry + door_half, low, 2.12 if self.early else 2.31, "door")
            )
        if front:
            for tier in [False, True] if self.early else [upper]:
                for i, x in enumerate(self.upper if tier else self.lower):
                    if tier:
                        room, l, r, count, height = self.rooms[i]
                        if self.early and room == "stube":
                            # Свободное место на старом ригеле после расширения 1419 года.
                            r = l + generation(self.years["alteration"]).window
                            assert abs(r - self.rooms[i][2]) < 1e-6
                        z = self.window_sill(room)
                        t = z + height
                    else:
                        width = self.gen.window
                        l, r = x - width / 2, x + width / 2
                        z = 1.39 if self.early else 1.03
                        t = z + (0.74 if self.early else 1.07)
                    windows.append((l, r, z, t, f"win{int(tier)}_{i}"))
                    if not self.early:
                        posts.extend([(l - 0.15, l), (r, r + 0.15)])
        elif j == 2 and (upper or self.early):
            z = self.gen.floor + 0.86
            windows.append((0.6, 1.43, z, z + 0.79, "yard"))
            posts.extend([(0.44, 0.6), (1.43, 1.59)])
        if self.early and front:
            posts.append((-1.94, -1.75))
        posts.sort()
        extra = []
        for (_, l), (r, _) in zip(posts, posts[1:]):
            if any(l <= x + 0.001 and y <= r + 0.001 for x, y, *_ in openings + windows):
                continue
            spacing = self.gen.spacing if front else (3.4 if far else 2.68)
            count = max(1, round((r - l) / spacing), int(np.ceil((r - l) / 3.7)))
            if far and not front and j != 2:
                count = max(2, count) if r - l > 5 else 1
            for x in np.linspace(l, r, count + 1)[1:-1]:
                extra.append((x - 0.08, x + 0.08))
        posts = sorted(posts + extra)
        for i, (l, r) in enumerate(posts):
            f.beam(f"post{i}", l, r, bottom, top, True)
        for i, ((_, l), (r, _)) in enumerate(zip(posts, posts[1:])):
            assert r > l + 0.09, (j, l, r)
            bay = box(l, bottom, r, top)
            rails = []
            if self.early:
                name = f"girt{i}"
                f.beam(name, l, r, self.gen.floor - 0.10, self.gen.floor + 0.10)
                rails.append(name)
            gaps = [v for v in openings + windows if l - 0.001 < v[0] and v[1] < r + 0.001]
            for x, y, z, t, key in gaps:
                f.beam(key, x, y, z, t, mat=None)
                if key != "door":
                    f.beam(key + "seat", l, r, z - 0.13, z)
                    for n, (u, v) in enumerate(((x - 0.115, x), (y, y + 0.115))):
                        if l - 0.001 <= u and v <= r + 0.001:
                            f.beam(key + f"jamb{n}", u, v, z, t, True)
                if key == "win1_0" and self.early and not p.lod:
                    old_joint(f, l, r, t, x + self.gen.window + 0.055)
                else:
                    f.beam(key + "head", l, r, t, t + 0.13)
            if gaps:
                continue
            edge = i in (0, len(posts) - 2)
            if not far or (self.early and front):
                for k, h in enumerate(([1.7, self.gen.floor + 0.91] if self.early else [bottom + 0.71])):
                    name = f"rail{i}_{k}"
                    f.beam(name, l, r, h, h + 0.128)
                    rails.append(name)
            if edge and (front or not far):
                name = f"brace{i}"
                x, y = (l, r) if i == 0 else (r, l)
                f.brace(name, bay, (x, bottom + 0.17), (y, top - 0.18), 0.165 if self.early else 0.14)
                for rail in rails:
                    if self.early:
                        f.lap(name, rail)
                    else:
                        f.cross(name, rail)
                if front and not p.lod and not self.early:
                    # Нагель у запила стойки, на высоте пересечения её грани с осью.
                    side = np.sign(y - x)
                    for n, (xx, z) in enumerate(
                        [(x - side * 0.054, bottom + 0.17), (y + side * 0.054, top - 0.18)]
                    ):
                        stud(p, name + str(n), xx, z)
        f.close()
        if not p.lod and front:
            for i, seat in enumerate(f.seats):
                stud(p, f"peg{i}", *seat.centroid.coords[0], r=0.022)
        for i, (l, r, z, t, key) in enumerate(windows):
            lights = self.rooms[int(key.split("_")[1])][3] if key.startswith("win1_") else None
            self.casement(p, l, r, z, t, i, front, lights)
        if ground_door:
            self.entrance(p, entry - door_half, entry + door_half, openings[0][3], front)

    def casement(self, p, l, r, z, t, j, front, lights=None):
        shutters = front and z < 3
        count = lights or (3 if r - l > 1.3 else 2 if r - l > 0.8 else 1)
        bars = np.linspace(l + MULLION / 2, r - MULLION / 2, count + 1)
        # Решётка в кладовой. В жилой комнате с достатком — свинцовая сетка.
        # Индекс торгового ряда не определяет, есть ли стекло.
        if p.lod == 2:
            start = len(p.mesh.faces)
            p.block(
                f"leaf{j}",
                OAK,
                l - 0.005,
                r + 0.005,
                z - 0.005,
                t + 0.005,
                0.00056,
                None,
                grain=(0, 1),
                tone=0.69,
            )
            if lights:
                self.shadows.append(slice(start, len(p.mesh.faces)))
                for n, x in enumerate(bars[1:-1]):
                    p.block(f"light{j}_{n}", OAK, x - 0.036, x + 0.036, z, t, -0.006, None, grain=(0, 1))
            return
        key = f"window{j}"
        self.recess(p, key, l, r, z, t)
        if lights:
            # Светлые боковины глубокой ниши и переменная тень на её дне.
            self.upper_shadows.append(self.shadows[-1])
        glazed = self.row["means"] == 2 and bool(lights)
        # Доска опирается на раствор даже у окна внутри закладки.
        seat = BED_DEPTH if self.stack and z < 3 and j == 1 else 0
        p.block(key + "sill", BOARD, l - 0.062, r + 0.062, z - 0.067, z, -0.128, seat, bevel=0.006)
        for n, x in enumerate(bars):
            p.block(
                key + str(n), BOARD, x - 0.031, x + 0.031, z, t, 0.034, 0.191, grain=(0, 1), bevel=0.004
            )
        if not lights:
            p.block(key + "rail", BOARD, l, r, t - 0.29, t - 0.24, 0.029, 0.167, bevel=0.004)
        if not p.lod:
            if glazed:
                for n, x in enumerate(np.linspace(l, r, 4)[:-1]):
                    p.block(key + f"glass{n}", "Glass", x, x + (r - l) / 3, z, t, 0.148 + 0.009 * n, None)
                for n, x in enumerate(np.linspace(l, r, 7)[1:-1]):
                    p.block(
                        key + f"lead{n}", "Iron", x - 0.009, x + 0.009, z, t, 0.124, 0.165, grain=(0, 1)
                    )
            elif z < 3:
                for n, x in enumerate(np.linspace(l, r, 8)[1:-1]):
                    p.block(key + f"rod{n}", OAK, x - 0.017, x + 0.017, z, t, 0.094, 0.129, grain=(0, 1))
                for n, y in enumerate(np.linspace(z + 0.2, t - 0.42, 2)):
                    p.block(key + f"band{n}", OAK, l, r, y, y + 0.024, 0.07, 0.094)
        if shutters:
            angles = [(132, 54), (109, 157), (28, 116), (157, 97)]
            for n, (x, side) in enumerate([(l, 1), (r, -1)]):
                angle = angles[(self.row["seed"] + j) % 4][n]
                shutter(p, key + str(n), x, z + 0.016, t - 0.012, (r - l) * 0.5 - 0.007, side, angle)

    def entrance(self, p, l, r, h, front):
        sill = self.foot.sill
        if not front or p.lod == 2:
            door(p, "door", l, r, sill, h, not front)
        elif self.stack:
            # Верхнюю створку открывают отдельно, оставляя нижнюю на крюке.
            split = 1.28
            door(p, "lower", l, r, sill, split)
            door(p, "upper", l, r, split, h, True)
            p.block("rebate", OAK, l, r, split - 0.048, split + 0.037, -0.035, 0.048, bevel=0.006)
            if not p.lod:
                p.block("latch", "Iron", l - 0.054, l + 0.19, 1.58, 1.621, 0.017, 0.048, bevel=0.003)
        elif self.early:
            # Старая створка уже проёма. Под неё выбраны четверти в новой коробке.
            first = len(p.mesh.faces)
            for i, (u, v) in enumerate([(l, l + 0.08), (r - 0.08, r)]):
                p.block(
                    f"liner{i}",
                    OAK,
                    u,
                    v,
                    sill,
                    h - 0.103,
                    -0.026,
                    0.146,
                    grain=(0, 1),
                    bevel=0.006,
                    tone=1.23,
                )
            p.block("linerHead", OAK, l, r, h - 0.103, h, -0.026, 0.146, bevel=0.006, tone=1.23)
            self.new_frame = slice(first, len(p.mesh.faces))
            door(p, "old", l + 0.08, r - 0.08, sill, h - 0.103)
        else:
            door(p, "door", l, r, sill, h)
            for i, z in enumerate([sill + 0.45, h - 0.45]):
                key = Polygon(
                    [
                        (l + 0.016, z - 0.068),
                        (r - 0.016, z - 0.042),
                        (r - 0.016, z + 0.042),
                        (l + 0.016, z + 0.068),
                    ]
                )
                p.solid(f"key{i}", OAK, key, -0.019, 0.063, bevel=0.005)
                if not p.lod:
                    for n, x in enumerate(np.linspace(l + 0.096, r - 0.096, 5)):
                        stud(p, f"pin{i}{n}", x, z, r=0.013, d=-0.026)
        if front and p.lod == 0:
            # Бут до самого откоса. Деревянная коробка посажена в проём.
            if self.stack:
                for n, x in enumerate([l - 0.048, r + 0.048]):
                    p.block(
                        f"doorJamb{n}",
                        OAK,
                        x - 0.048,
                        x + 0.048,
                        sill,
                        2.21,
                        -0.04,
                        0.008,
                        grain=(0, 1),
                        bevel=0.004,
                    )
            if self.early:
                # У подведённого порога верхняя грань ниже площади.
                for side, x in [(-1, l), (1, r)]:
                    y = x + side * 0.17
                    p.block(f"shoe{side}", STONE, min(x, y), max(x, y), -0.12, 0.27, -0.064, 0, bevel=0.008)
        if p.lod == 2:
            p.block("threshold", OAK, l, r, -1.56, sill, 0.002, None)
        else:
            p.block("threshold", STONE, l, r, -1.56, sill, -0.14, 0.2, bevel=0.009)
            if front and not self.early:
                p.block("step", STONE, l - 0.1, r + 0.1, -0.18, sill * 0.5, -0.43, -0.14, bevel=0.011)

    def masonry(self, p, a, b, j, h):
        front = j == 0
        entries = j in (0, 2)
        center = self.entry_x if front else -0.74
        l, r = center - 0.47, center + 0.47
        bottom, end = -1.56, None if p.lod == 2 else 0.2
        wall = box(a, bottom, b, h)
        if entries:
            wall = wall.difference(box(l, bottom, r, 2.21))
        if self.stone and not self.early:
            if entries:
                self.entrance(p, l, r, 2.21, front)
            if front:
                for i, x in enumerate(self.lower):
                    u, v = x - 0.39, x + 0.39
                    if i == 1 and p.lod < 2:
                        wall = old_gate(p, wall, x)
                    else:
                        wall = wall.difference(box(u, 1.16, v, 2.01))
                    self.casement(p, u, v, 1.16, 2.01, i, False)
            if not p.lod and front:
                for i, x in enumerate([center, *self.lower]):
                    y = 2.21 if not i else 2.01
                    seat = BED_DEPTH if i == 2 else 0
                    p.block(f"lintel{i}", OAK, x - 0.63, x + 0.63, y, y + 0.16, -0.045, seat, bevel=0.009)
        if self.stack and p.lod == 2:
            # Три поверхности на дом. На 60 м усредняем камень светлым полем.
            cuts = np.linspace(a, b, int(np.ceil((b - a) / 2.8)) + 1)
            for i, (u, v) in enumerate(zip(cuts, cuts[1:])):
                for k, (lo, hi) in enumerate([(bottom, 0.71), (0.71, h)]):
                    p.solid(f"base{i}_{k}", LIME, wall.intersection(box(u, lo, v, hi)), 0, None)
        else:
            p.solid("foot", STONE if p.lod < 2 else OAK, wall, 0, end)

    def deck(self, mesh):
        # Продольные выпуски опираются на пояс. Забирка заполняет только промежутки.
        low, high = self.gen.floor - 0.11, self.gen.floor + 0.11
        top = Plane(mesh, "deck", right=X, up=Y)
        p, a, b = self.wall(mesh, 0, True)
        footprint = Polygon(self.corners2)
        if mesh.lod == 2:
            top.solid("belt", OAK, footprint, -high - 0.002, -low + 0.002)
            return
        top.solid("floor", OAK, footprint, -high, -high + 0.04)
        # Два крайних выпуска лежат внутри угловых стоек, не пересекая боковые обвязки.
        start = a
        ends = np.linspace(a + 0.39, b - 0.39, round((b - a) / 0.76))
        for i, x in enumerate(ends):
            p.block(f"plug{i}", OAK, start, x - 0.089, low, high - 0.04, 0, 0.2)
            p.block(
                f"end{i}",
                OAK,
                x - 0.089,
                x + 0.089,
                low,
                high - 0.04,
                -0.073,
                0.2 + self.jet,
                end=True,
                bevel=0.006,
            )
            start = x + 0.089
        p.block("plug", OAK, start, b, low, high - 0.04, 0, 0.2)
        if mesh.lod == 0 and self.jet > 0.2:
            # Подкосы входят под выпуски, пята касается каменной стены.
            for i, x in enumerate(ends[1:-1:3]):
                brace = Plane(mesh, f"knee{i}", (x, 0, 0), Y)
                brace.solid(
                    "oak",
                    OAK,
                    Polygon([(-0.31, low), (-0.17, low), (0, low - 0.24), (0, low - 0.48)]),
                    -0.071,
                    0.071,
                    grain=(0.31, -0.42),
                    bevel=0.006,
                )
        for j in [1, 2, 3]:
            q, l, r = self.wall(mesh, j, True)
            q.block("rim", OAK, l, r, low, high - 0.04, 0, 0.2)

    def close_gable(self, mesh):
        # У поздней рамы частые стойки доходят до стропил. Средняя пара
        # оставляет место двустворчатому люку, дым выходит над ним.
        p, a, b = self.wall(mesh, 0, True)
        p.slopes = p.ends
        z = self.topwall
        roof = [np.array(t) for t in ((a, z), (b, z), (b, z + 17), (a, z + 17))]
        lines = [np.r_[eq[:2] @ p.u[:2], -1, eq[:2] @ p.o[:2] + eq[2]] for eq in self.equations]
        for line in lines:
            roof = crop(roof, line)
        shape = Polygon(roof)
        f = LapFrame(p, shape)
        inner = shape
        for i, line in enumerate(lines):
            line[2] -= 0.16 * np.linalg.norm(line[:2])
            inset = Polygon(crop(list(outline(inner)), line))
            f.add(f"rafter{i}", inner.difference(inset).buffer(0), (1, line[0]))
            # После округления у вершины может остаться отрезок длиной 10 нм.
            name = f"rafter{i}"
            face, grain, mat = f.pieces[name]
            f.pieces[name] = (face.buffer(0), grain, mat)
            inner = inset
        top = inner.bounds[3]
        center = max(outline(inner), key=lambda q: q[1])[0]
        spans = [(-0.82, -0.66), (0.66, 0.82)]
        if mesh.lod < 2:
            spans.extend([(-3.17, -3.02), (-2.01, -1.86), (1.86, 2.01), (3.02, 3.17)])
        spans.sort()
        for i, (u, v) in enumerate(spans):
            f.add(f"stud{i}", inner.intersection(box(u, z, v, top)), (0, 1))
        cap = z + 1.93
        f.beam("toe", -0.66, 0.66, z, z + 0.16)
        f.beam("head", -0.66, 0.66, cap - 0.32, cap - 0.19)
        f.beam("opening", -0.66, 0.66, z + 0.16, cap - 0.32, mat=None)
        f.beam("vent", -0.66, 0.66, cap - 0.19, cap, mat=None)
        f.beam("collar", -0.66, 0.66, cap, cap + 0.14)
        f.add("stem", inner.intersection(box(center - 0.08, cap + 0.14, center + 0.08, top)), (0, 1))
        self.vent = (p.point(0, cap, 0), p.u, p.depth)
        start = len(mesh.faces)
        p.block(
            "vent",
            OAK,
            -0.667,
            0.667,
            cap - 0.20,
            cap + 0.005,
            0.00055 if mesh.lod == 2 else 0.16,
            None,
            tone=0.7,
        )
        self.shadows.append(slice(start, len(mesh.faces)))
        for s in [-1, 1]:
            l, r = sorted([0, s * 0.66])
            door(p, f"hatch{s}", l, r, z + 0.16, cap - 0.32, True)
            for i in range(1 if mesh.lod == 2 else 3):
                x = [0.82, 2.01, 3.17][i]
                y = [1.86, 3.02, 6.0][i] if mesh.lod < 2 else 6.0
                region = inner.intersection(box(*[min(x * s, y * s), z, max(x * s, y * s), top]))
                if i == 0:
                    f.brace(f"leg{s}", region, (x * s, z + 0.07), ((x + 1.22) * s, cap), 0.15)
                if i < 2:
                    rail = region.intersection(box(a, cap, b, cap + 0.14))
                    if rail.area > 0.001:
                        f.add(f"tie{s}_{i}", rail)
                        if i == 0 and rail.intersection(f.pieces[f"leg{s}"][0]).area > 1e-6:
                            f.cross(f"leg{s}", f"tie{s}_{i}")
        f.close()

    def build(self, out, level):
        mesh = StreetMesh(level, self.row["id"])
        mesh.omit_hidden = True
        self.block_age = mesh.block_age = []
        self.shadows = []
        self.upper_shadows = []
        self.new_frame = slice(0, 0)
        mesh.part = "Street"
        for j, name in enumerate(("Street", "Right", "Court", "Left")):
            mesh.part = name
            p, a, b = self.wall(mesh, j, False)
            h = self.foot.plinth if self.early or not self.stone else self.gen.floor - 0.11
            self.masonry(p, a, b, j, h)
            if self.early or not self.stone:
                self.timber(p, a, b, j, h, self.topwall if self.early else self.gen.floor - 0.11, False)
            if not self.early:
                p, a, b = self.wall(mesh, j, True)
                self.timber(p, a, b, j, self.gen.floor + 0.11, self.topwall, True)
        if not self.early:
            mesh.part = "Deck"
            self.deck(mesh)
        mesh.part = "Gable"
        for j in [1, 3] if self.eaves else [0, 2]:
            if self.dense and j == 0:
                self.close_gable(mesh)
            else:
                self.endwall(mesh, j)
        mesh.part = "Roof"
        self.cover(mesh)
        self.settle(mesh)
        mesh.save(out / f"{self.label}{level}.npz", self.colour)

    def colour(self, mat, points, wear):
        super().colour(mat, points, wear)
        for recess in self.upper_shadows:
            wear[recess, :, 1] = 0.54 + 0.23 * np.sin(
                2.4 * points[recess, :, 2] + 0.7 * points[recess, :, 0]
            )
        oak = mat == OAK
        wear[oak, :, 3] = 0.28 * wear[oak, :, 3] + 0.72 * min(1, (1513 - self.years["frame"]) / 130)
        wear[self.new_frame, :, 3] = 0.18
        if self.stack:
            foot = (mat == LIME) & (points[:, :, 2].max(1) < self.gen.floor)
            wear[foot, :, 3] = 0.805
            for slab, age in self.block_age:
                wear[slab, :, 3] = age
            # Затирка заполняет шов без среза на периметре. Вес известкового
            # налёта интерполируется по камням и раствору до нуля за краем шва.
            selected = np.isin(mat, [STONE, "Limestone"]) & (points[:, :, 1].max(1) < 0.21)
            u, _, z = points[selected].transpose(2, 0, 1)
            u -= self.lower[1]
            wash = np.exp(-(((u + 1.36) / 0.39) ** 2) - ((z - 0.95) / 0.53) ** 2)
            wash += np.exp(-(((u - 1.4) / 0.53) ** 2) - ((z - 1.62) / 0.51) ** 2)
            wash *= 0.77 + 0.12 * np.sin(29 * z + 7 * u) + 0.09 * np.sin(11 * z - 13 * u)
            wear[selected, :, 3] *= 1 - wash
        if self.roof.sag > 0.1:
            wear[mat == TILE, :, 2] = 0.11

    def settle(self, mesh):
        # Рёбра скатов и конька режем по одним поперечным плоскостям.
        # Нулевая осадка у обоих щипцов. По скату от конька до карниза
        # смещение затухает, полоса опирания остаётся на месте.
        if not self.roof.sag or mesh.lod == 2:
            return
        assert not self.eaves
        length = self.xy[2:, 1].min()
        lines = [(0.0, 0), (length * 0.25, 0.71), (length * 0.5, 1), (length * 0.75, 0.71), (length, 0)]
        result = []
        for face in mesh.faces:
            part, mat, pts, grain, tone, phase, angle, du, dv, edge, center = face
            if part != "Roof" or pts[:, 2].max() < self.topwall + 0.25:
                result.append(face)
                continue
            pieces = [pts]
            for y, _ in lines:
                split = []
                for poly in pieces:
                    if poly[:, 1].min() < y - 1e-7 and poly[:, 1].max() > y + 1e-7:
                        left, right = [], []
                        for a, b in zip(poly, np.roll(poly, -1, 0)):
                            if a[1] <= y:
                                left.append(a)
                            if a[1] >= y:
                                right.append(a)
                            if (a[1] - y) * (b[1] - y) < 0:
                                cut = a + (b - a) * ((y - a[1]) / (b[1] - a[1]))
                                left.append(cut)
                                right.append(cut)
                        split.extend([np.array(left), np.array(right)])
                    else:
                        split.append(poly)
                pieces = split
            for poly in pieces:
                poly = poly.copy()
                weight = np.clip((poly[:, 2] - self.topwall - 0.25) / 4.3, 0, 1)
                poly[:, 2] -= weight * self.roof.sag * np.interp(poly[:, 1], *zip(*lines))
                for i in range(1, len(poly) - 1):
                    result.append(
                        (part, mat, poly[[0, i, i + 1]], grain, tone, phase, angle, du, dv, edge, center)
                    )
        mesh.faces = result


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for key in PLOTS:
        house = Market(key)
        for level in range(3):
            house.build(out, level)
        np.save(out / (house.label + ".npy"), house.xy)
        for ext, data in [(".json", house.row), (".pose", house.world)]:
            (out / (house.label + ext)).write_text(json.dumps(data, indent=2))
