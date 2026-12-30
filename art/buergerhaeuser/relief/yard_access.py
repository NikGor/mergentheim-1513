"""Подход к воротам. Проверяем всю ломаную door.path и пятно заборок в саду."""

import json
import sys

import numpy as np
from shapely import LineString, Polygon, union_all

from roof_clearance import Model, axes, load, HERE, ROOT
from seam_sight import blocked

sys.path.insert(0, str(ROOT / "art/gruen"))
from west import validate

# Радиус капсулы из game/player/walker.tscn, в проекции на план.
RADIUS = .31


def footprint(row, headroom=None):
    """Проекция COL. Заборка и корпус не занимают клин сада между ними."""
    key = row["asset"]
    obj = Model(HERE / (key + ".glb"))
    origin = np.array(row["origin"][:2])
    matrix = axes(row["street"] - origin)
    faces = []
    for part in obj.batches("COL_" + key):
        vertices = obj.array(part["attributes"]["POSITION"])
        points = vertices[:, [0, 2]] @ matrix.T + origin
        indices = obj.array(part["indices"]).reshape(-1, 3)
        if headroom is not None:
            # Не считать сплошной стеной перекрытие арки над проезжей частью.
            heights = vertices[indices, 1]
            indices = indices[(heights.min(axis=1) < headroom) & (heights.max(axis=1) > .05)]
        for triangle in points[indices]:
            face = Polygon(triangle)
            if face.area > 1e-8:
                faces.append(face)
            elif headroom is not None:
                faces.append(LineString(triangle))
    assert faces, key
    return union_all(faces)


def check_wicket(spec):
    """По обе стороны заборки, от земли до поперечной доски, без дальних стен."""
    site = spec["wicket"]
    origin = np.array(spec["origin"])
    axis = -axes(spec["street"] - origin[:2])[:, 1]
    start = origin[:2] + axis * site["depth"]
    a, b = site["left"], site["right"]
    xs = np.linspace(a+.01, b-.01, int((b-a)*100)+1)
    heights = np.arange(.01, site["height"]-.01, .015) + origin[2]
    samples = np.stack(np.meshgrid(xs, heights), -1).reshape(-1, 2)
    count = 0
    for lod, level in enumerate(load(spec, HERE / (spec["asset"] + ".glb"))):
        for part in level:
            depth = (part.faces[:, :, :2] - start) @ axis
            part.faces = part.faces[(abs(depth) < .156).all(1)]
        hits = blocked(level, start, axis, samples)
        assert hits.all(), (spec["asset"], lod, samples[(~hits).any(0)][0])
        count += hits.size
    return count


def inspect(names, cart=False):
    plan = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    sites = {b["id"]: Polygon(b["outline"]) for b in plan["buildings"]}
    rows = json.loads((HERE / "plots.json").read_text())
    known = {row["id"]: row for row in rows if "origin" in row}
    if cart:
        from cart_paths import SPITALSCHEUNE

        hospital = json.loads((ROOT / "art/steinhaus_k1/city.json").read_text())
        extra = next(b for b in plan["buildings"] if b["id"] == hospital["id"])
        extra["sill"] = extra["door"]["path"][0]
        extra["door"]["path"][1:] = SPITALSCHEUNE
        names = [row["asset"] for row in rows if row["id"].startswith("barn_")] + [hospital["asset"]]
        assert len(names) == sum(b["kind"] == "barn" for b in plan["buildings"])
    radius = .60 if cart else RADIUS
    keep, paths = [], []
    rays = 0
    for key in names:
        spec = extra if cart and key == hospital["asset"] else json.loads((HERE / (key + ".json")).read_text())
        if not cart:
            keep.append(footprint(spec))
        if not cart and isinstance(spec.get("wicket"), dict):
            rays += check_wicket(spec)
        if spec["trade"] != "barn":
            continue
        path = LineString(spec["door"]["path"])
        assert path.coords[0] == tuple(spec["sill"]), key
        paths.append(path.buffer(radius))
        others = {}
        for label, outline in sites.items():
            if label == spec["id"]:
                continue
            if label in known and outline.distance(path) < 6:
                # Проверяем арку, если сквозь неё проходит ломаная.
                arch = plan["drives"].get(label, {}).get("type") == "arch"
                outline = footprint(known[label], 2.08 if arch else None)
            others[label] = outline.distance(path)
        nearest = min(others, key=others.get)
        gap = others[nearest]
        print(key, nearest, round(gap, 3))
        assert gap > radius, (key, nearest, gap)
    if cart:
        print("Подъезды к сараям", len(names), "ширина", 2*radius)
    else:
        print("Wicket rays", rays)
    plants = json.loads((ROOT / "art/gruen/west.json").read_text())["items"]
    if keep:
        validate(plants, union_all(keep))
    if paths:
        # Рассыпанное сено и низкая трава остаются под колёсами. Под домом
        # не допускаем даже их. Грядки, деревья, кусты и ограды проверяем везде.
        herbs = {"Hay", "Plantain", "Burdock", "Dandelion", "Nettle"}
        validate([p for p in plants if p["collision"] or p["asset"] not in herbs], union_all(paths))


if __name__ == "__main__":
    if not sys.argv[1:]:
        raise SystemExit("Передайте имена моделей из plots.json")
    inspect(sys.argv[1:], cart=sys.argv[1:] == ["--cart"])
