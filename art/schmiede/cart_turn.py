"""Шаблон проезда Haus_141. Положение кузова задаёт середина задней оси.

Колонка 1 shunt.csv — поворот передка в градусах, колонка 2 — пробег
задней оси в метрах со знаком. Угол меняется только на остановке.
Между отсчётами точка корпуса или дышла проходит меньше 3 см.
"""

from pathlib import Path
import sys
import json
import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "art/geraete")]
from stadtaufbau.assemble import Model
from spec import BASE, WIDTH, FRONT_R, POLE, EYE, FRONT, TURN


def direction(a):
    t = np.radians(a)
    return np.stack((np.cos(t), np.sin(t)), axis=-1)


def box(p, a, lo, hi, r):
    v = np.array([[lo, r], [hi, r], [hi, -r], [lo, -r]])
    return sh.polygons(p[:, None, :] + v @ np.stack([direction(a), direction(a + 90)], axis=-2))


def swept(sequence):
    p = sequence[:, :2]
    h = sequence[:, 2]
    front = p + BASE * direction(h)
    steer = h + sequence[:, 3]
    yield "body", box(p, h, -0.671, 2.911, WIDTH / 2)
    yield "axle", box(front, steer, -FRONT_R - 0.006, FRONT_R + 0.006, WIDTH / 2)
    yield "pole", box(front, steer, 0, POLE + EYE - FRONT + 0.001, 0.48)


def play(start, angle, commands):
    p = start.copy()
    steer = 0
    for target, length in commands:
        assert abs(target) <= TURN
        for heading in np.linspace(steer, target, int(np.ceil(abs(steer - target) * 4)) + 1):
            yield *p, angle, heading
        steer = target
        n = int(np.ceil(abs(length) / 0.015))
        delta = np.degrees(length * np.tan(np.radians(steer)) / BASE / n)
        for i in range(n):
            p = p + direction(angle + delta / 2) * (length / n) * np.sinc(delta / 360)
            angle += delta
            yield *p, angle, steer


def neighbours(city, yard):
    manifest = json.loads((city / "manifest.json").read_text())
    for item in manifest["items"]:
        if item["id"] not in ("gear_barrelcart", "west_bed", "west_herbs", "west_hurdle"):
            continue
        model = Model(city / (item["id"] + ".glb"))
        col = next(k for k in model.nodes if k.startswith("COL_"))
        v = np.concatenate([model.array(p["attributes"]["POSITION"]) for p in model.batches(col)])
        for x, z, _, angle, scale in item["points"]:
            if sh.Point(x, z).distance(yard) > 3.5:
                continue
            axes = np.array([direction(-angle), direction(90 - angle)])
            yield sh.MultiPoint(v[:, [0, 2]] @ axes * scale + [x, z]).convex_hull


def parked():
    for item in json.loads((ROOT / "art/geraete/placement.json").read_text())["items"]:
        if item["asset"] not in ("Wagon", "Leiter"):
            continue
        q = next(x for x in item["points"] if x["place"] == "place.carter_yard")
        p = np.array([q["at"][:2]])
        a = np.array([-q["angle"]])
        assert q["scale"] == 1
        yield box(p, a, -1.80, 1.79, 1.04)[0].union(box(p, a, 1.68, 4.50, 0.48)[0])


def verify(city, output=None):
    data = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    lot = next(y for y in data["yards"] if y["id"] == "yard_house_173_-2128_1")
    house = next(b for b in data["buildings"] if b["label"] == "Haus_141")
    plan, *holes = lot["polygon"]
    yard = sh.Polygon(plan, holes)
    path = sh.LineString(house["drive"]["path"])
    start, end = map(np.array, path.coords)
    mouth = sh.LineString(max(lot["openings"], key=lambda p: sh.LineString(p).length))
    fence = yard.boundary - mouth.buffer(0.002)
    width = house["drive"]["width"]
    assert width == 2.8 and fence.distance(path) > width / 2
    obstacles = list(neighbours(city, yard))
    assert len(obstacles) >= 7
    walls = sh.union_all([sh.Polygon(b["outline"]) for b in data["buildings"]] + obstacles)
    assert walls.distance(path) > width / 2
    actual = yard.difference(walls)
    a, b = parked()
    assert actual.contains(a) and actual.contains(b) and a.distance(b) > 0.08
    aisle = sh.LineString([start, path.interpolate(9.0)]).buffer(width / 2, cap_style=2)
    assert not aisle.intersects(a.union(b))
    print(
        "Bays: boundary/fixtures %.3f m, between %.3f m, first 9 m free %.3f m"
        % (a.union(b).distance(actual.boundary), a.distance(b), aisle.distance(a.union(b)))
    )
    axis = (end - start) / path.length
    heading = np.degrees(np.arctan2(axis[1], axis[0]))
    rear = start + 0.40 * (end - start)
    # Две стоянки свободны. По прямой задом, дышлом к улице. Выезд
    # точно по той же колее. Нос в начале выходит на свободную улицу.
    reverse = np.array(list(play(rear, heading + 180, [(0, -path.length * 0.60), (0, path.length * 0.60)])))
    for name, p in swept(reverse):
        assert not sh.intersects(walls.union(fence), p).any(), name
    print("Straight reverse in / forward out", len(reverse))
    # Разворот допускает только двор и реальную горловину въезда.
    free = yard.union(path.buffer(width / 2, cap_style=2)).difference(walls)
    commands = np.loadtxt(HERE / "shunt.csv", delimiter=",")
    route = np.array(list(play(rear, heading, commands)))
    assert np.isclose(route[-1, 2] - heading, 180, atol=0.0001) and route[-1, 3] == 0
    changes = np.sum(np.diff(np.sign(commands[:, 1])) != 0)
    print(
        "Turn 180, reversals", changes, "travel", round(abs(commands[:, 1]).sum(), 3), "poses", len(route)
    )
    sh.prepare(free)
    for name, p in swept(route):
        assert sh.contains(free, p).all(), name
        margin = sh.distance(free.boundary, p).min()
        assert margin > 0.03, (name, margin)
        print(name, "min clearance mm", round(margin * 1000, 1))
    if output is not None:
        assert not output.resolve().is_relative_to(ROOT)
        np.savetxt(output, route, fmt="%.6f", delimiter=",")
    return route


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
