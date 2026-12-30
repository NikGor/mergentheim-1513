"""Проверка установленных треугольников, четвертей, проезда и разных решений."""

import sys
import json
from pathlib import Path
from collections import Counter
import numpy as np
from shapely import (
    Polygon,
    LineString,
    Point,
    area,
    distance,
    union_all,
    polygons,
    convex_hull,
    multipoints,
)
from row import ROOT, House, PLAN, Model, read, unit, plans
from regress import side_distances, load

sys.path[:0] = [str(ROOT), str(ROOT / "art/strassen")]
from clearance import pose, RADIUS, STEER, direction, normal, wagon

out = Path(sys.argv[1])
houses = [House(i) for i in range(len(PLAN))]
terrain = Model(out / "Ochsengasse.glb").floor("COL_Ochsengasse")
regions = []
screens = []


def arcade(h, points, level):
    # Замеры уже после Blender. Отступ по X отсчитывается от косого бока.
    x, y, z = points.T
    d = h.r + y * h.k[1] - x

    def vertex(depth, inset, height):
        return np.any((abs(y - depth) < 1e-5) & (abs(d - inset) < 1e-5) & (abs(z - height) < 1e-5))

    for inset in (0, 0.32):
        for height in (2.67, 2.96):
            assert vertex(-h.jet, inset, height), ("runner", inset, height)
    for center, _ in h.supports():
        for side in (-1, 1):
            edge = center + side * 0.13
            for height in (0.32, 2.67):
                for inset in (0.037 if level == 0 else 0.03, 0.29):
                    assert vertex(edge, inset, height), ("post", edge, inset, height)
            knees = (abs(d - 0.256) < 1e-5) & (abs(y - edge) < 1e-5) & (z > 1.4) & (z < 1.9)
            assert knees.any(), ("knee", edge)
    # Просвет даже у самого верха, между запилами подкосов.
    tips = y[(abs(d - 0.256) < 1e-5) & (abs(z - 2.67) < 1e-5)]
    free = tips[tips > 6.25].min() - tips[tips < 6.25].max()
    assert free >= 2.8
    print("ARCADE free", free)


def inspect(h):
    name = h.label
    path = out / (name + ".glb")
    model = Model(path)
    col = np.concatenate([v[f] for v, _, f in model.triangles("COL_" + name)])[:, :, [0, 2, 1]] * [1, -1, 1]
    edges = Counter(
        tuple(sorted((tuple(a), tuple(b)))) for t in col for a, b in zip(t, np.roll(t, 1, axis=0))
    )
    assert set(edges.values()) == {2}, (name, Counter(edges.values()))
    ground = col[(col[:, :, 2] < -1.5).all(1), :, :2]
    region = union_all(polygons(ground @ h.axes.T + h.origin))
    expected = Polygon(h.xy @ h.axes.T + h.origin)
    if h.drive:
        expected = expected.difference(Polygon(h.drive["cut"]))
        for _, foot in h.supports():
            expected = expected.union(Polygon(np.array(foot.exterior.coords) @ h.axes.T + h.origin))
    assert region.symmetric_difference(expected).area < 0.00005, name
    regions.append(region)
    sizes = []
    for level in range(3):
        data = list(load(path, level))
        size = sum(len(t) for _, _, t, _, _ in data)
        assert size <= (15000, 3000, 450)[level] and len(data) <= (8, 5, 3)[level]
        sizes.append([size, len(data)])
        # Пересечение проверяется по торцам самой поперечины в готовом GLB.
        # Нужны все четыре угла на каждом из двух концов.
        points = np.concatenate([t for _, mat, t, _, _ in data if mat == "mat_oak_old"]).reshape(-1, 3)[
            :, [0, 2, 1]
        ] * [1, -1, 1]
        x, y, z = points.T
        right, left, rear = side_distances(h.xy, points)
        if h.drive and level < 2:
            arcade(h, points, level)
        for dist in [left, right]:
            if not level == 2 and not h.single and not h.drive:
                center = h.xy[2, 1] / (5 if h.rope else 4)
                for pos in [center - 0.107, center + 0.107]:
                    for height in [2.56, 2.77]:
                        if h.early:
                            height += h.raise_by * (height - 0.49) / (h.topwall - 0.49)
                        cut = (abs(y - pos) < 1e-5) & (abs(z - height) < 1e-5)
                        assert np.any(abs(dist[cut] - 0.188) < 1e-5), (name, level, pos, height)
            band = (y > 0.22) & (rear > 0.24) & (z < h.world["eave"] - 0.44) & (z > 0.18)
            if level == 2:
                # Только дальние доски в раскрытии между двумя домами используют MAT_Oak_Old.
                for endpoints in read(out / (name + ".json"))["screens"]:
                    a, b = sorted(np.array(endpoints), key=lambda p: p[0])
                    u = unit(b - a)
                    for tip in (a - 0.018 * u, b + 0.018 * u):
                        at_tip = np.linalg.norm(points[:, :2] - tip, axis=1) < 0.00001
                        band &= ~(at_tip & (abs(z - (2.31 + 0.14 * (h.i % 3))) < 1e-5))
            if band.any():
                assert dist[band].min() >= -0.00001, (name, level, points[band][dist[band].argmin()])
    assert 3 <= len(set(h.items)) == len(h.items) <= 5
    for ends in read(out / (name + ".json"))["screens"]:
        screens.append(LineString(np.array(ends) @ h.axes.T + h.origin).buffer(0.065))
    print(name, "COL", len(col), "LOD", sizes)
    return sizes


def cart():
    h = houses[-1]
    lane = np.array(read(ROOT / "art/stadtmodell/lanes.json")["streets"]["12"])[::-1]
    xy = np.linspace(-145, -72, 1461)
    road = np.c_[xy, np.interp(xy, *lane.T)]
    a, b = np.array(h.drive["path"])
    forward = unit(b - a)
    end = a + h.drive["approach"] * forward
    center = end + RADIUS * normal(forward)
    yaw = np.arctan2(*forward[::-1])
    start = yaw - np.pi / 2
    p = center - RADIUS * normal(direction(start))
    path = [pose(q, start, 0) for q in np.linspace(p - 4 * direction(start), p, 81)]
    path.extend(pose(p, start, t) for t in np.linspace(0, STEER, 21))
    path.extend(
        pose(center - RADIUS * normal(direction(t)), t, STEER) for t in np.linspace(start, yaw, 181)
    )
    path.extend(pose(end, yaw, t) for t in np.linspace(STEER, 0, 21))
    drive = [pose(q, yaw, 0) for q in np.linspace(end, b, 430)]
    all_walls = union_all(regions + screens)
    # На повороте нужны также створки, цоколи, детали и ступени.
    # Плановая проекция до 2,35 м, в том числе нижние узлы ворот бондаря.
    around = []
    for model in [*houses, o13]:
        if isinstance(model, House):
            model_path = out / (model.label + ".glb")
            origin = model.origin
            axes = model.axes
        else:
            model_path = out / (model["asset"] + ".glb")
            origin = np.array(model["origin"][:2])
            f = np.array(model["front"])
            axes = np.column_stack([f[::-1] * [1, -1], -f])
        if np.linalg.norm(origin - a) > 18:
            continue
        xyz = np.concatenate([q for _, _, q, _, _ in load(model_path, 0)])
        q = xyz[xyz[:, :, 1].min(1) < 2.35][:, :, [0, 2]] * [1, -1]
        q = q @ axes.T + origin
        candidates = polygons(q)
        valid = area(candidates) > 1e-8
        around.append(union_all(candidates[valid], grid_size=0.00001))
    surface = union_all([all_walls, *around], grid_size=0.00001)

    def test(seq, wall=all_walls, swept=False):
        shapes = []
        for boxes, wheels in seq:
            for i, corners in enumerate(boxes):
                q = np.array(corners)
                if i < 2:
                    extra = unit(q[3] - q[0]) * (2.4 - wagon.WIDTH) * 0.5
                    q += [-extra, -extra, extra, extra]
                shapes.append(q)
        if swept:
            # Выпуклая оболочка двух положений с запасом на стрелу дуги
            # 0,5° (при вывороте на месте до 1° на радиусе 3,35 м).
            q = np.array(shapes)
            swept_boxes = convex_hull(multipoints(np.concatenate([q[:-3], q[3:]], axis=1)))
            gaps = distance(swept_boxes, wall) - 0.00015
        else:
            gaps = distance(polygons(shapes), wall)
        assert gaps.min() > 0, (gaps.argmin(), gaps.min(), shapes[gaps.argmin()])
        return float(gaps.min())

    track = [pose(q, np.arctan2(*(r - q)[::-1]), 0) for q, r in zip(road, road[1:])]
    print("CART 2.4 m, street/turn/129", test(track), test(path), test(drive))
    print("CART incl. protrusions, turn/129", test(path, surface), test(drive, surface))
    for key, poses in (("turn", path), ("through", drive)):
        gap = test(poses, surface, True)
        print("CART swept incl. protrusions", key, round(gap, 6))
        assert gap >= 0.15, (key, gap)
    side = LineString(h.drive["side"])
    print("SIDE", side.distance(drive_region))
    assert side.distance(drive_region) > 0.35
    top = terrain.height(h.origin) + 0.004 + 2.67
    heights = [
        terrain.height(q)
        for _, wheels in drive
        for q in wheels
        if Polygon(h.xy @ h.axes.T + h.origin).covers(Point(q))
    ]
    print("HEADROOM", top - max(heights), "WAGON", wagon.RIDGE)
    assert top - max(heights) >= max(2.646, wagon.RIDGE + 0.2)


targets = set(sys.argv[2:])
sizes = {}
for h in houses:
    if not targets or h.label in targets:
        sizes[h.label] = inspect(h)
    else:
        # Неизменившиеся соседи нужны только как препятствия для воза.
        assert not h.drive, "Include Pass in the test"
        regions.append(Polygon(h.xy @ h.axes.T + h.origin))
        for ends in read(out / (h.label + ".json"))["screens"]:
            screens.append(LineString(np.array(ends) @ h.axes.T + h.origin).buffer(0.065))
assert targets.issubset(sizes)
drive_region = regions[-1]
for key in ["1414_614", "1264_634", "1270_410"]:
    regions.append(Polygon(plans["house_-" + key]["outline"]))
o13 = next(r for r in read(out / "stage.json") if r["asset"] == "Ochsengasse45")
a = np.array(o13["origin"][:2])
f = np.array(o13["front"])
u = f[::-1] * [1, -1] * o13["width"] / 2
regions.append(Polygon([a - u, a + u, a + u - f * o13["depth"], a - u - f * o13["depth"]]))
cart()


def diversity():
    # См. Plot.rooms и shop в ../konstruktor/houses.py. Два уже принятых соседа.
    # Положение двери и центров окон обоих этажей в долях полуширины.
    from types import SimpleNamespace

    group = list(houses)
    for row in read(Path(__file__).resolve().parent.parent / "konstruktor/plots.json"):
        label = row["asset"]
        q = np.array(plans[row["id"]]["outline"])
        top = [-1.1665, 1.215] if label == "Rope" else [-1.355, 1.098]
        group.append(
            SimpleNamespace(
                origin=q[:2].mean(0),
                upper=top,
                label=label,
                r=row["width"] / 2,
                entry_x=0,
                lower=[-1.4105 if label == "Rope" else 1.703],
                eaves=False,
                hip=False,
                single=False,
                items=[label],
            )
        )

    def signature(q):
        return (
            q.eaves,
            q.hip,
            q.single,
            round(q.entry_x / q.r, 1),
            tuple(round(x / q.r, 1) for x in q.lower),
            tuple(round(x / q.r, 1) for x in q.upper),
        )

    pairs = 0
    for i, h in enumerate(group):
        for g in group[:i]:
            if np.linalg.norm(g.origin - h.origin) > 40:
                continue
            pairs += 1
            assert signature(h) != signature(g) and set(h.items) != set(g.items), (h.label, g.label)
    print("DIVERSITY", pairs)
    paint = Counter(
        h.row["oak_finish"] for h in houses if h.row["oak_finish"] not in ("natural", "silver_grey")
    )
    assert paint == {"black": 1, "red_brown": 1, "ochre": 2} and sum(h.stack for h in houses) == 3


if not targets:
    diversity()
(out / "sizes.json").write_text(json.dumps(sizes))
