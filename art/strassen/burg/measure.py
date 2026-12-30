"""Колёса и кузов идут по касательной к кривой задней оси. Ограничение поворота 20°."""

import json
import numpy as np
from road import (
    AXIS,
    AREA,
    BASE,
    CASTLE,
    DOORS,
    FILM,
    WORK,
    Model,
    along,
    geo,
    normal,
    sample,
    drift,
    gutter,
)
from clearance import pose, wagon, STEER

project = WORK / "proj"
folder = project / "assets/city"
road = Model(folder / "burgstrasse.glb").floor("COL_Burgstrasse")
castle = Model(folder / "burggraben.glb").floor("COL_SchlossCourt")
market = Model(folder / "marktplatz.glb").floor("COL_Marktplatz")


def height(q):
    p = geo.Point(q)
    if AREA.covers(p):
        return road.height(q)
    if CASTLE.covers(p):
        return castle.height(q)
    if q[0] < 20:
        return market.height(q)
    return BASE.height(q)


for (p, h, f), half in zip(DOORS, [0.47, 0.45, 0.42, 0.53] + [0.47] * (len(DOORS) - 4)):
    slopes = np.array(
        [[height(p + f @ [u, t]) for t in (0.0, 0.16, 0.41, 0.8)] for u in np.linspace(-half, half, 23)]
    )
    print(
        "door",
        np.round(p, 2),
        "centre mm",
        round((h - height(p)) * 1000, 3),
        "edge mm",
        np.round(1000 * (h - np.array([slopes[:, 0].max(), slopes[:, 0].min()])), 2),
    )
    assert abs(height(p) - h) < 0.01 and np.abs(np.diff(slopes, axis=1)).max() < 0.05
s = np.arange(15, 174, 0.1)
track = along(s)
n = normal(s)
for side in [-1, 1]:
    a, b, c = [sample(road, track + n * (drift(s) + side * 0.79 + t)[:, None]) for t in [-0.28, 0, 0.28]]
    print("rut mm", np.percentile(1000 * ((a + c) * 0.5 - b), [10, 50, 90]))
# Вершины оси лотка в сетке через 46,5 см, за вычетом сходов на соседние вырезы.
stations = np.arange(8.15 + 0.465 * 12, 175, 0.465)
axis = along(stations)
cross = normal(stations)
left, bottom, right = [
    sample(road, axis + cross * (gutter(stations) + t)[:, None]) for t in [-0.27, 0, 0.27]
]
peak = np.argmax(bottom)
assert np.all(np.diff(bottom[: peak + 1]) > 0) and np.all(np.diff(bottom[peak:]) < 0)
print(
    "gutter",
    len(bottom),
    "median depth mm",
    np.median((left + right - 2 * bottom) * 500),
    "peak",
    stations[peak],
)
s = np.arange(1.0, AXIS.length - 3.0, 0.05)
t = normal(s)
yaw = np.unwrap(np.arctan2(-t[:, 0], t[:, 1]))
turn = np.arctan(wagon.BASE * (np.interp(s + 0.5, s, yaw) - np.interp(s - 0.5, s, yaw)))
assert np.max(abs(turn)) < STEER
print("rear axle m", s[-1] - s[0], "max angle", np.rad2deg(max(abs(turn))))
poses = []
for p, angle, steer in zip(along(s), yaw, turn):
    boxes, wheels = pose(p, angle, steer)
    for box in boxes[:2]:
        d = (box[3] - box[0]) / 2
        e = d * (1.2 / np.linalg.norm(d) - 1)
        box[:] = np.array(box) + [-e, -e, e, e]
    poses.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
paths = [
    ["film", [10.0, -8.7], [22.0, -7.3], *FILM, [173.1, -82.11]],
    ["axle", *along(np.arange(1.0, 213.0, 1.0)).tolist()],
]
for j, (p, h, frame) in enumerate(DOORS):
    paths.append([str(j), *[list(p + frame @ [0, t]) for t in [3.4, 0.59]]])
(project / "travel.json").write_text(json.dumps(dict(paths=paths, wagon=[poses])))
shots = [
    ["page", [111.5, -14.9], [116.0, 1.31, -18.4], 55.0],
    ["markt", [19.2, -7.89], [84.0, 3.2, -7.6], 48.0],
    ["k4", [43.2, -5.7], [49.0, 1.5, -12.3], 58.0],
    ["bend", [127.0, -9.0], [134.0, 1.65, -18.0], 48.0],
    ["k6", [149.95, -56.48], [147.5, 1.81, -61.1], 57.0],
    ["shop", [149.9, -63.5], [147.3, 1.68, -60.65], 60.0],
    ["gate", [150.1, -63.1], [167.0, 4.0, -78.0], 54.0],
    ["well", [9.35, -8.7], [12.0, 0.08, -7.4], 53.0],
    ["middle", [90.0, -7.1], [99.0, 1.67, -8.4], 56.0],
]
for shot in shots:
    shot.append(height(shot[1]) + 1.65)
movie = [[float(x), height([x, z]) + 1.65, float(z)] for x, z in along(np.linspace(171.0, 193.0, 96))]
(project / "shots.json").write_text(json.dumps(dict(shots=shots, movie=movie)))
