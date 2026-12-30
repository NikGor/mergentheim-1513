"""Два слоя земли, пороги, глубина воды и габарит до восточного поворота."""

import json
import numpy as np
import shapely as geo
from route import ROAD, AREA, ADJOIN, WORK, DOORS, STEP, HEIGHTS, TOP, BASE, drive
from lane import POND, LEVEL, offset
from road import Model, sample

project = WORK / "proj"
folder = project / "assets/city"
model = Model(folder / "funkengasse.glb")
for a, b in [("SM_", "_LOD0"), ("COL_", "")]:
    layer = model.floor(a + "Funkengasse" + b, walkable_only=True)
    for row in ADJOIN:
        seam = AREA.boundary.intersection(geo.Polygon(row["cut"]).boundary)
        if seam.length < 0.05:
            # При дробном конце общей кромки GEOS иногда возвращает только точку.
            seam = AREA.boundary.intersection(geo.Polygon(row["cut"]).boundary.buffer(0.000001))
        assert seam.length > 6
        points = geo.get_coordinates(geo.segmentize(seam, 0.04))
        other = Model(folder / (row["id"] + ".glb")).floor(a + row["asset"] + b, walkable_only=True)
        delta = max(abs(layer.height(p) - other.height(p)) for p in points)
        print(a, row["id"], "seam m", seam.length, len(points), "mm", 1000 * delta)
        assert delta < 0.001
    rise = 1000 * (TOP - np.array([layer.height(q) for q in STEP]))
    print(
        a,
        "Herbs",
        min(rise),
        max(rise),
        "diff mm",
        1000 * max(abs(np.array([layer.height(q) for q in STEP]) - HEIGHTS)),
    )
    assert np.max(abs(rise - 1000 * (TOP - HEIGHTS))) < 0.5
    gap = max(abs(layer.height([x, z]) - y) for x, z, y in DOORS)
    print(a, len(DOORS), "doors mm", 1000 * gap)
    assert gap < 0.01
floor = layer
for batch, (v, _, f) in zip(model.batches("SM_Funkengasse_LOD0"), model.triangles("SM_Funkengasse_LOD0")):
    kind = model.data["materials"][batch["material"]]["name"]
    if kind == "MAT_Water":
        assert np.ptp(v[:, 1]) < 0.00001
        depth = LEVEL - sample(floor, v[:, [0, 2]])
        print("pool mm", depth.max() * 1000, "pond center", 1000 * (LEVEL - floor.height(POND)))
        assert 0.015 < max(depth) < 0.055
    if kind == "MAT_Foliage":
        uv = model.array(batch["attributes"]["TEXCOORD_0"])
        cells = np.floor(4 * uv).astype(int) @ [1, 4]
        assert np.all(np.ptp(cells[f], axis=1) == 0)
        assert set(cells) == {8, 14, 15}
        print("plants", np.unique(cells, return_counts=True))
s = np.arange(15, ROAD.length - 4, 0.1)
for sign in [-1, 1]:
    a, b, c = [
        sample(floor, ROAD.along(s) + ROAD.normal(s) * (offset(s) + sign * 0.785 + k)[:, None])
        for k in [-0.27, 0, 0.27]
    ]
    print("wheel mm", 1000 * np.percentile(0.5 * (a + c) - b, [10, 50, 90]))
    assert 0.018 < np.median(0.5 * (a + c) - b) < 0.057
path = ROAD.along(np.linspace(0, ROAD.length, 140))
paths = [
    ["Funkengasse", *path.tolist()],
    ["Herbs", [11.4, 70.28], [17.71, 69.65], [19.26, 68.54], [19.32, 66.68]],
    ["apron", [17.1, 66.87], [23.97, 67.17], [32.6, 67.4]],
]
(project / "travel.json").write_text(json.dumps(dict(district="funken", paths=paths, wagon=[drive()])))
views = []


def shot(key, x, z, u, v, dy=0.42, fov=55):
    def y(p):
        return (floor if AREA.covers(geo.Point(p)) else BASE).height(p)

    views.append(["funken-" + key, [x, z], [u, y([u, v]) + dy, v], fov, y([x, z]) + 1.65])


shot("store", 14.54, 72.01, 21.08, 66.64, 1.53, 61)
shot("shop", 16.97, 71.8, 21.82, 66.82, 1.12, 57)
shot("market", 12.15, 71.57, 22.64, 67.35, 1.96, 63)
shot("gate", 15.32, 70.43, 23.18, 68.21, 1.29, 62)
shot("entry", 16.26, 70.81, 23.25, 68.7, 1.44, 59)
shot("pond", 18.46, 69.43, 22.56, 68.61, 0.14)
shot("ditch", 18.85, 68.22, 22.11, 67.12, 0.39)
shot("turf", 25.06, 69.54, 33.85, 68.94, 0.37)
shot("wall", 22.13, 67.56, 24.53, 66.28, 0.21)
shot("east", 106.18, 54.28, 117, 53.42, 0.84)
shot("back", 118.48, 53.15, 108, 54.51, 0.64)
shot("bend", 74.42, 63.58, 83, 59.42, 1.04)
movie = [
    [x, (floor if x > 17 else BASE).height([x, z]) + 1.65, z]
    for x, z in ROAD.along(np.linspace(6, 27, 105))
]
(project / "shots.json").write_text(json.dumps(dict(shots=views, movie=movie)))
