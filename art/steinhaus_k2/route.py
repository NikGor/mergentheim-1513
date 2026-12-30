"""Проверка ворот K2 в плане. X к востоку, Z к югу. Длины в метрах."""

from pathlib import Path
import math, sys, json
import numpy as np
from shapely import LineString, Polygon, Point, polygons, distance

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stadtmodell"))
from plan import read_plan
from routes import WIDTH, LENGTH

data = json.loads((HERE.parent / "haeuser/stadt.json").read_text())
court = next(y for y in data["yards"] if y["id"] == "yard_johanniter_1")
rim = Polygon(court["polygon"][0])
foot = np.array(next(p for p in read_plan()["L70"] if p.get("id") == "johanniter")["subs"][0][0])
site = Polygon(foot)


def unit(a):
    return a / np.linalg.norm(a)


def side(a):
    return np.array([-a[1], a[0]])


street = unit(np.array([5.534, 0.692]))
angle = math.radians(25)
u = street * math.cos(angle) + side(street) * math.sin(angle)
v = side(u)
gate = np.array([33.535, -106.646]) + 3.95 * street + 0.92 * side(street)
width = 2.6
stop = gate + 1.75 * v
radius = 5.5
piers = [gate + (width / 2 + 0.18) * sign * u for sign in (-1, 1)]
leaves = [
    (
        gate + sign * (width / 2 + 0.08) * u + 0.182 * v,
        gate
        + sign * (width / 2 + 0.08) * u
        + 0.182 * v
        + ((width - 0.02) / 2) * unit(sign * 0.27 * u + v),
    )
    for sign in (-1, 1)
]
walls = [
    [piers[0], [33.40, -106.45], [32.58, -101.482]],
    [[32.50, -100.849], [32.25, -97.33]],
    [piers[1], [38.94, -102.09], [42.36, -101.24], [44.94, -95.70]],
]
unload = [[37.85, -102.3], [37.40, -101.08], [35.45, -99.65], [35.05, -99.0]]
front = unit(foot[9] - foot[0])
cellar = foot[0] + front * np.dot([35.05, -97] - foot[0], front)
hatch = Polygon(
    [cellar + x * front + y * side(front) for x, y in [(-0.9, -2.02), (0.9, -2.02), (0.9, 0), (-0.9, 0)]]
)
flags = np.array([[47.8335, -114.5], [44.673, -113.1455]])


def fixed():
    # Только участки подхода к воротам. У улицы поперёк пути две чужие ограды.
    block = {"L70": site}
    for y in data["yards"]:
        if y["id"] not in ["yard_house_495_-1296_1", "yard_house_585_-987_1", court["id"]]:
            continue
        if y is court:
            for n, p in enumerate(piers):
                block[f"post{n}"] = Polygon(
                    [p + 0.18 * (i * u + j * v) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
                )
                block[f"leaf{n}"] = LineString(leaves[n]).buffer(0.065, cap_style="flat")
            for n, wall in enumerate(walls):
                block[f"wall{n}"] = LineString(wall).buffer(0.132, cap_style="flat")
            block["hatch"] = hatch
        else:
            fence = LineString(y["polygon"][0])
            for gap in y["openings"]:
                fence = fence.difference(LineString(gap).buffer(0.001))
            block[y["id"]] = fence
        for f in y["fixtures"]:
            block[str(f["at"])] = Point(f["at"]).buffer(f["radius"])
    for b in data["buildings"]:
        if "outline" not in b:
            continue
        p = Polygon(b["outline"])
        if p.distance(Point(gate)) < 14:
            block[b["id"]] = p
    return block


def course(radius=radius, arr=flags):
    # Две касательные с круговым сопряжением по следу задней оси.
    a = unit(arr[1] - arr[0])
    joint = np.linalg.solve(np.stack([a, -v], axis=1), gate - arr[0])
    turn = math.acos(a @ v)
    cross = gate + v * joint[1]
    d = radius * math.tan(turn / 2)
    lo, hi = cross - a * d, cross + v * d
    centre = hi + side(v) * (-radius)
    # От центра к задней оси в конце поворота идёт +side(v).
    steps = math.ceil(radius * turn / 0.035)
    angles = np.linspace(math.atan2(a[1], a[0]), math.atan2(v[1], v[0]), steps + 1)

    def line(p, q, vec):
        for pt in np.linspace(p, q, math.ceil(np.linalg.norm(p - q) / 0.035) + 1):
            yield pt, vec, vec

    yield from line(arr[0] - a * 3, lo, a)

    def steering(p, h, start, end):
        for t in np.linspace(start, end, 32):
            yield p, h, unit(h - t * side(h))

    yield from steering(lo, a, 0, 2.08 / radius)
    for t in angles:
        h = np.array([math.cos(t), math.sin(t)])
        yield centre + side(h) * radius, h, unit(h - 2.08 / radius * side(h))
    yield from steering(hi, v, 2.08 / radius, 0)
    yield from line(hi, stop - 1.04 * v, v)


def envelope(path):
    rear, axis, draw = [np.array(i) for i in zip(*path)]

    def bodies(pt, fwd, start, end, width):
        normal = fwd[:, ::-1] * [-1, 1]
        return polygons(
            np.stack(
                [
                    pt + x * fwd + sign * width / 2 * normal
                    for x, sign in [(start, 1), (end, 1), (end, -1), (start, -1)]
                ],
                axis=1,
            )
        )

    pivot = rear + 2.08 * axis
    return {
        "cart": bodies(rear, axis, 1.04 - LENGTH / 2, 1.04 + LENGTH / 2, WIDTH),
        "shafts": bodies(pivot, draw, 0, 3.10, 1.16),
        "horse": bodies(pivot, draw, 0.91, 3.65, 1.04),
    }


def check():
    obs = fixed()
    # На всём пути учитываются и развороты передней оси на границах дуги.
    parts = envelope(course())
    for name, p in parts.items():
        d, what = min((float(distance(p, g).min()), k) for k, g in obs.items())
        print(name, what, round(d, 3))
        assert d >= 0.099
        obs_at_stop = p[-1]
        assert LineString(unload).distance(obs_at_stop) > 0.6
    assert min(LineString(unload).distance(g) for k, g in obs.items() if k != "hatch") > 0.6
    for k in ("post0", "post1", "leaf0", "leaf1"):
        assert rim.covers(obs[k])
    assert obs["wall0"].distance(obs["wall1"]) >= 0.62
    print("gate", gate, "stop", stop)


if __name__ == "__main__":
    check()
