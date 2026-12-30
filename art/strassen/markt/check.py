"""Замеры на выданном сборщиком GLB и маршруты для пробы Walker."""

import itertools
import json

import numpy as np
from platz import (
    ALL_BRIDGES as BRIDGES,
    CROSS,
    DOORS,
    ROOT,
    WORK,
    Model,
    gutter,
    river,
    sample,
    tracks,
    wheel,
)

project = WORK / "proj"
model = Model(project / "assets/city/marktplatz.glb")
floor = model.floor("COL_Marktplatz")
skin = model.floor("SM_Marktplatz_LOD0", True)
base = Model(ROOT / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
print("cross delta mm", 1000 * (floor.height(CROSS) - base.height(CROSS)))
assert abs(floor.height(CROSS) - base.height(CROSS)) < 1e-5
for (p, h, frame), half in zip(DOORS, [1.94, 1.012, 0.742]):
    line = p + np.outer(np.linspace(-half, half, 121), frame[:, 0])
    for layer in (floor, skin):
        gap = np.array([h - layer.height(q, 1e-6) for q in line])
        print("sill", np.round(p, 2), "mm", np.round([min(gap) * 1000, max(gap) * 1000], 1))
        assert gap.min() > 0 and gap.max() < 0.09
stations = np.r_[-29, np.arange(-28.9, 69, 0.62), 69]
channel = sample(floor, np.c_[gutter(stations), stations])
assert np.diff(channel).min() > 0
print("dirty gutter", len(stations), "drop", channel[-1] - channel[0])
z = np.arange(-27, 68, 0.10)
print("gutter to cross", np.min(np.hypot(gutter(z) + 4, z - 64)))
for x, fade in tracks(z)[:2]:
    low, mid, high = [sample(floor, np.c_[x + t, z]) for t in [-0.295, 0, 0.295]]
    assert 0.03 < np.median((low + high) * 0.5 - mid) < 0.06
    print("rut mm p10 p50 p90", np.round(np.percentile(1000 * ((low + high) * 0.5 - mid), [10, 50, 90]), 1))
for i in [0, 1]:
    batch = next(
        p
        for p in model.batches("SM_Marktplatz_LOD0")
        if model.data["materials"][p["material"]]["name"] == "MAT_Water"
    )
    xyz = model.array(batch["attributes"]["POSITION"])
    mask = xyz[:, 0] > 0 if i else xyz[:, 0] < 0
    stations = np.unique(xyz[mask, 2])
    heights = np.array(
        [xyz[xyz[:, 2] == t][(xyz[xyz[:, 2] == t, 0] > 0) == bool(i), 1].mean() for t in stations]
    )
    assert np.diff(heights).min() > 0
    wet = stations[(stations > -21) & (stations < 68)]
    wet = wet[np.min([np.abs(wet - b) - d * 0.5 for k, b, d in BRIDGES if i == k], axis=0) > 0.6]
    depths = np.interp(wet, stations, heights) - sample(floor, np.c_[river(i, wet), wet])
    assert depths.min() > 0 and depths.max() < 0.06
    print(
        "stream",
        i,
        len(stations),
        "drop",
        heights[-1] - heights[0],
        "depth mm",
        1000 * np.percentile(depths, [0, 50, 100]),
    )


def road(points):
    """По 5 см. Габарит с запасом до 2,40 м, оси и дышло по art/geraete."""
    from clearance import pose

    result = []
    for p, q in itertools.pairwise(points):
        yaw = np.arctan2(*(q - p)[::-1])
        for r in np.linspace(p, q, int(np.ceil(np.linalg.norm(q - p) * 20)), endpoint=False):
            boxes, wheels = pose(r, yaw, 0)
            for box in boxes[:2]:
                d = (box[3] - box[0]) / 2
                extra = d * (1.2 / np.linalg.norm(d) - 1)
                box[:] = np.array(box) + [-extra, -extra, extra, extra]
            for x, t in wheels:
                for i in [0, 1]:
                    if abs(x - river(i, t)) < 0.38:
                        assert any(i == k and abs(t - b) < w / 2 for k, b, w in BRIDGES)
            result.append([np.round(wheels, 5).tolist(), np.round(boxes, 5).tolist()])
    return result


zs = np.arange(-30, 71, 1.0)
routes = [
    np.c_[wheel(zs), zs],
    np.array([[22.0, -7.36], [8.0, -9.08]]),
    np.array([[-19.0, 66.4], [2.0, 66.4]]),
    np.array([[12.0, 52.0], [3.0, 52.0]]),
]
paths = [[str(i), *r.tolist()] for i, r in enumerate(routes)]
for i, (p, h, mat) in enumerate(DOORS):
    end = p + 0.42 * mat[:, 1]
    paths.append(["door" + str(i), [9.0 if i == 0 else -10.0, end[1]], end.tolist()])
paths.append(["west", [-15.3, 1.8], [-8.0, 1.8]])
paths.append(["cross", [-7.0, 64.0], [-5.65, 64.0], [-5.3, 65.35], [-2.8, 65.5], [-2.0, 63.0]])
(project / "travel.json").write_text(json.dumps({"paths": paths, "wagon": [road(r) for r in routes]}))

# Одна высота глаз для снимков и прохода после каждой перестройки покрытия.
cameras = [[-11.8, -17.35], [24, -7.52], [-12.2, -4.7], [-8.1, 67.5], [-13.1, -11.7], [-0.2, 1.1]]
eyes = [1.65 + (base if x > 23 else floor).height([x, z]) for x, z in cameras]
eyes.extend(1.65 + floor.height(p) for p in np.linspace(cameras[0], [-12.25, -4.7], 96))
(project / "eyes.json").write_text(json.dumps(eyes))
