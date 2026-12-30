"""Проверка видимости боковых стен по плану с уровня первого этажа."""

import json, sys
from pathlib import Path
import numpy as np
import shapely as sh
from roof_clearance import ROOT, HERE, axes


# Точки с обеих сторон прохода. Шаг 4 м, лучи к девяти долям каждой стены.
def route(a, b):
    return np.linspace(a, b, 1 + round(np.linalg.norm(np.subtract(a, b)) / 4))


def observers():
    yield from [(-7, 179), (-3, 176), (-4, 171)]
    for a, b in [
        ((-8, -5), (-13, 70)),
        ((9, -3), (3, 72)),
        ((-20, 75), (-28, 171)),
        ((5, 76), (-5, 164)),
        ((-33, -27), (-33, -95)),
        ((-26, -28), (-30, -97)),
        ((21, -4), (135, -11)),
        ((24, -8), (128, -14)),
    ]:
        yield from route(a, b)


def visibility(city):
    items = json.loads((city / "manifest.json").read_text())["items"]
    plan = {s["id"]: s for s in json.loads((ROOT / "art/haeuser/stadt.json").read_text())["buildings"]}
    walls = {}
    local = {}
    for row in items:
        if not all(k in row for k in ("front", "origin", "width", "depth")) or row["kind"] not in (
            "house",
            "complex",
            "special",
        ):
            continue
        key = row["id"]
        spec = HERE / (row["asset"] + ".json")
        data = json.loads(spec.read_text()) if spec.exists() else {}
        if data.get("id") == key:
            local[key] = row["asset"]
        if key in local and "corners" in data:
            q = np.array(data["corners"])
        elif row["id"] in plan:
            walls[key] = np.asarray(plan[row["id"]]["outline"])
            continue
        else:
            r = row["width"] / 2
            d = row["depth"]
            q = np.array([[-r, 0], [r, 0], [r, d], [-r, d]])
        walls[key] = (q * [1, -1]) @ axes(row["front"]).T + row["origin"][:2]
    shapes = [sh.Polygon(v).buffer(0) for v in walls.values()]
    tree = sh.STRtree(shapes)
    eyes = np.array([o for o in observers() if not len(tree.query(sh.Point(o), predicate="intersects"))])
    for key in sorted(local):
        for sign, i in [(-1, 3), (1, 1)]:
            if len(walls[key]) != 4:
                continue
            a, b = walls[key][[i, (i + 1) % 4]]
            length = np.linalg.norm(b - a)
            norm = np.array([a[1] - b[1], b[0] - a[0]]) / length
            mid = (a + b) / 2
            vec = eyes - mid
            dist = np.linalg.norm(vec, axis=1)
            cosine = vec @ norm / dist
            ids = np.flatnonzero((cosine > 0.24) & (dist < 34))
            if not len(ids):
                continue
            samples = np.linspace(a, b, 11)[1:-1] + norm * 0.03
            rays = sh.linestrings(
                np.stack([np.repeat(eyes[ids], 9, axis=0), np.tile(samples, (len(ids), 1))], axis=1)
            )
            visible = np.ones(len(rays), bool)
            visible[tree.query(rays, predicate="intersects")[0]] = False
            n = visible.reshape(-1, 9).sum(1)
            score = n * length * cosine[ids] / dist[ids] / 9
            j = np.argmax(score)
            if n[j] >= 3:
                yield (
                    local[key],
                    sign,
                    round(score[j], 3),
                    int(n[j]),
                    eyes[ids[j]].round(2).tolist(),
                    mid.round(2).tolist(),
                )


# Оси из art/strassen/{rammel,funken}/route.py и hader/north.py.
LANES = {
    "west": [
        (-157, -37),
        (-171, -35.6),
        (-177, -32.2),
        (-192, -20),
        (-209, -10),
        (-222.067, -1.06),
        (-229, 2.818),
    ],
    "muehl": [(-17.5, -17), (-23, -24), (-28, -26.8), (-44, -29.4), (-75, -33.5), (-97, -36.6)],
    "oberes": [
        (0.38, 62),
        (0.35, 70),
        (-1.8, 87),
        (-4.6, 108),
        (-6.85, 129),
        (-9.16, 148),
        (-9.05, 166),
        (-8.88, 177.9),
    ],
    "weikersheim": [(134, -10.4), (157, -10.05), (169, -4.75), (179, 4.14), (194, 19.5), (210, 36.46)],
    "burg": [(21, -6), (135, -11)],
    "markt": [(-7, -8), (-9, 27), (-6, 59)],
    "ochsen": json.loads((ROOT / "art/stadtmodell/lanes.json").read_text())["streets"]["12"],
    "schoental": [(-95, -37), (-117, -37), (-138, -37), (-164, -38), (-176, -36)],
    "kirchhof": [(-32, -58), (-31, -83), (-32, -95), (-30, -109)],
    "johannes": [(11, -29), (14, -38), (20, -46), (21, -59), (21.5, -81), (22, -95)],
    "rammel": [
        (60.03, -7),
        (60.48, 1),
        (61.77, 9),
        (63.2, 14.4),
        (67.19, 19.58),
        (72.85, 23.45),
        (76.6, 30.7),
        (79.5, 37.65),
        (81.4, 44.6),
        (83.15, 52.7),
        (83.2, 57.4),
        (82.9, 59.86),
    ],
    "funken": [
        (5, 70.28),
        (10.6, 70.28),
        (18.2, 69.49),
        (26, 69.74),
        (33, 69.26),
        (40, 66.88),
        (50, 65.48),
        (63, 65.72),
        (71, 65.08),
        (78, 61.75),
        (82, 59.86),
        (90, 58.17),
        (99, 55.7),
        (107, 54.15),
        (116, 53.42),
    ],
    "hader": [
        [12, -24],
        [13, -32],
        [16, -38],
        [20.75, -46],
        [21.5, -54],
        [22.87, -62],
        [23.25, -67],
        [22.13, -76],
        [22.18, -85],
        [22.54, -97],
        [22.91, -104],
        [21.67, -112],
        [19.65, -119],
        [17.32, -123.2],
        [11.3, -127.6],
        [2, -132.3],
        [-7, -136.9],
        [-12.6, -140.7],
        [-15.17, -146.5],
        [-15.54, -154],
        [-15.61, -170],
        [-14, -176],
        [-10, -181],
        [-3, -185],
        [7, -189.2],
        [20, -197.3],
        [29, -204.94],
        [36.61, -213],
        [40.65, -219],
        [42.06, -221.85],
    ],
}


def grey(city):
    """Девять лучей на каждое ребро серого дома, с шагом в два метра по пути."""
    built = {s["id"] for s in json.loads((city / "manifest.json").read_text())["items"]}
    from common_arch import routes

    town = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    houses = town["buildings"]
    if "--yards" in sys.argv:
        LANES["nordbogen"] = LANES["hader"][9:14]
        LANES["osthof"] = [(24, -52), (33, -49), (41, -47), (47, -44)]
    crossings = routes(town)
    tree = sh.STRtree([sh.Polygon(b["outline"]).buffer(0) for b in houses])
    if "--remaining" in sys.argv:
        built.update(
            s["id"] for s in json.loads((HERE / "plots.json").read_text()) if s["status"] == "accepted"
        )
    # При разборе конкретного кадра учитываем также ключевые места.
    # Они могут перекрывать рядовые участки, но строятся отдельно.
    point = "--point" in sys.argv
    paths = LANES
    if point:
        pos = sys.argv.index("--point")
        x, y = map(float, sys.argv[pos + 1 : pos + 3])
        paths = {f"{x:g},{y:g}": [(x, y)]}
    for name, path in paths.items():
        if point:
            eyes = np.asarray(path)
        else:
            road = sh.LineString(path)
            eyes = sh.get_coordinates(sh.line_interpolate_point(road, np.arange(0, road.length, 2)))

        def scores(b):
            q = np.roll(b["outline"], -b["door"]["edge"], axis=0)
            if sh.Polygon(q).exterior.is_ccw:
                q = q[[1, 0, 3, 2]]
            for i, a in enumerate(q):
                c = q[(i + 1) % 4]
                dist = np.linalg.norm(eyes - (a + c) * 0.5, axis=1)
                width = np.linalg.norm(c - a)
                outer = np.array([a[1] - c[1], c[0] - a[0]]) / width
                facing = (eyes - (a + c) * 0.5) @ outer / dist
                ids = np.flatnonzero((dist < (60 if "--deep" in sys.argv else 46 if "--yards" in sys.argv else 30)) & (facing > 0.15))
                if not len(ids):
                    yield 0
                    continue
                samples = np.linspace(a, c, 11)[1:-1] + outer * 0.035
                lines = sh.linestrings(
                    np.stack([np.repeat(eyes[ids], 9, axis=0), np.tile(samples, (len(ids), 1))], axis=1)
                )
                visible = np.ones(len(lines), bool)
                visible[tree.query(lines, predicate="intersects")[0]] = False
                portion = visible.reshape(-1, 9).mean(1)
                # Угловой размер видимой части с самой открытой точки.
                yield round(
                    float(np.max(2 * np.arctan(width * facing[ids] * portion / (2 * dist[ids])))), 3
                )

        rows = []
        for b in houses:
            if b["id"] in built:
                continue
            if not point and (
                b["model"] not in (("kit", "barn") if "--yards" in sys.argv else ("kit",))
                or b["places"]
                or b["kind"] not in ("house", "barn")
            ):
                continue
            view = list(scores(b))
            if max(view) >= (0.05 if "--deep" in sys.argv else 0.101):
                rows.append(
                    (
                        max(view),
                        b["label"],
                        b["id"],
                        view,
                        b["trade"],
                        b["roof"],
                        b["floors"],
                        b["street_card"],
                        [(p.get("id", p.get("type")), p["width"]) for p in crossings.get(b["id"], [])],
                    )
                )
        for row in sorted(rows, reverse=True):
            print(name, *row)


if __name__ == "__main__":
    if "--grey" in sys.argv:
        grey(Path(sys.argv[1]))
    else:
        for row in sorted(visibility(Path(sys.argv[1])), key=lambda r: -r[2]):
            print(*row)
