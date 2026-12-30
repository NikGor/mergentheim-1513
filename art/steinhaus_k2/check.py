"""Проверки пробного GLB после Blender, плана воза и двух разрезов исходника."""

import json, struct, sys
from pathlib import Path
import numpy as np
from shapely import polygons, union_all, distance, LineString
import route
from house import (
    west_axes,
    lights,
    west_run,
    HERE,
    base,
    xy,
    outline,
    threshold,
    local,
    axis,
    deck,
    eave,
    peak,
    cellar_x,
)

sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load

root = Path(sys.argv[1])
glb = root / "Johanniter.glb"
raw = glb.read_bytes()
doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
prims = [
    p
    for m in doc["meshes"]
    if "Courtyard" not in m["name"] and "COL_" not in m["name"]
    for p in m["primitives"]
]
attrs = {"TANGENT", "COLOR_0", "TEXCOORD_0", "TEXCOORD_1"}
assert all(attrs <= p["attributes"].keys() for p in prims)
parts = list(load(glb, 0))
points = np.concatenate([p[:, :, [0, 2, 1]] * [1, -1, 1] for _, _, p, _, _ in parts])
points[:, :, :2] = points[:, :, :2] @ np.load(root / "align.npy").T
points[:, :, :2] += local(threshold)
points[:, :, :2] -= points[:, :, 2:] * [0.004, 0.002]
names = np.concatenate([[name] * len(p) for _, name, p, _, _ in parts])
assert len(points) <= 45000 and 0 < len(parts) <= 12 and np.isfinite(points).all()
assert np.allclose(xy @ base.axes.T + base.origin, outline)
axes = np.c_[axis, np.zeros(4)]
origin = np.c_[xy, np.zeros(4)]
print("LOD0", len(points), len(parts), "reserve", round((60000 - len(points)) / 600, 2))


def hit(i, x, z):
    local = (points - origin[i]) @ np.stack([axes[i], [0, 0, 1], np.cross([0, 0, 1], axes[i])], axis=1)
    a, b, c = local.transpose(1, 0, 2)
    u, v = b - a, c - a
    delta = (x, z) - a[:, :2]

    def area(s, t):
        return s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]

    det = area(u, v)
    ids = np.abs(det) > 1e-10
    s = area(delta[ids], v[ids]) / det[ids]
    t = area(u[ids], delta[ids]) / det[ids]
    d = a[ids, 2] + u[ids, 2] * s + v[ids, 2] * t
    use = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1.0 + 1e-6) & (d >= -0.5)
    return sorted(zip(d[use].round(5), names[ids][use]))[0]


def probe(i, u, z, expected, name):
    d, m = hit(i, u, z)
    print(i, round(u, 4), round(z, 4), d, m)
    assert abs(d - expected) < 0.0002 and m == "mat_" + name


# Первое пересечение луча от улицы, включая железо и заглублённые заполнения.
probe(1, 2.62, 0.426, 0.069, "rubble")
probe(1, 12.87, 1.22, 0.171, "board")
probe(1, 6.39, 1.43, 0.102, "rubble")
probe(1, 4.31, 6.42, -0.064, "ashlar")
probe(1, 3.413, 6.63, 0.072, "rubble")
probe(1, 13.77, 5.72, 0, "lime_rubble")
probe(1, 11.06, 1.13, 0, "lime_rubble")
for x in [4.31, 15.05]:
    assert hit(1, x - 0.31, 6.33)[1] in ("mat_iron", "mat_glass")
    assert 0.178 <= hit(1, x + 0.31, 6.33)[0] < 0.20
probe(0, cellar_x + 0.04, -0.66, 0.171, "board")
for i, x, w, h in [(1, 12.89, 1.25, 0.72), (0, cellar_x, 1.39, -0.79)]:
    for dx in np.linspace(-w / 2 + 0.012, w / 2 - 0.012, 19):
        d, m = hit(i, x + dx, h)
        assert d < 0.25 and m == "mat_board", (i, x + dx, h, d, m)
print("Openings pass")
with np.load(root / "K2.npz") as data:
    part, xyz = data["part"], data["xyz"]
    assert np.isclose(xyz[part == "Truss", :, 2].max(), peak)
    assert np.isclose(xyz[part == "Floor", :, 2].max(), deck)
    assert np.isclose(xyz[part == "Loft", :, 2].max(), eave + 0.04)
    assert len(np.unique(np.round(xyz[part == "Cellar", :, 2], 4))) >= 18
    sweep = route.envelope(route.course())
    for name in ["Enclosure", "Firewood", "Privy", "Hatch", "Cellar", "Wing", "Porch", "Corners"]:
        poly = (xyz[part == name, :, :2] + local(threshold)) @ base.axes.T + base.origin
        g = union_all([p for p in polygons(poly) if p.is_valid and p.area > 1e-8])
        clearance = {key: round(float(distance(track, g).min()), 4) for key, track in sweep.items()}
        assert min(clearance.values()) >= 0.099
        if name not in ("Hatch", "Cellar"):
            assert LineString(route.unload).distance(g) > 0.60
        print(name, clearance)
for level, limit, slots in [(0, 45000, 12), (1, 9000, 8), (2, 900, 4)]:
    surfaces = list(load(glb, level))
    assert sum(m == "mat_lime_rubble" for _, m, *_ in surfaces) == 1
    with np.load(root / ("K2.npz" if level == 0 else f"K2_{level}.npz")) as parts_npz:
        for i in range(4):
            sel = parts_npz["part"] == f"Coat{i}"
            assert sel.any() and np.all(parts_npz["mat"][sel] == "Lime_Rubble")
            u, v = parts_npz["Piece"][sel].transpose(2, 0, 1)
            assert np.allclose(u, 1) and np.isclose(v.min(), 2) and np.isclose(v.max(), 2.98)
    n = sum(len(v) for _, _, v, _, _ in surfaces)
    print("LOD", level, n, len(surfaces))
    assert 0 < n <= limit and len(surfaces) <= slots
assert {row["name"] for row in doc["nodes"]} >= {"COL_Johanniter", "ANCHOR_place__commandery_john"}

# Оси с листа 27. Допуски проверяют саму раскладку, а не точность обмера по фото.
assert np.allclose([op[1] for op in lights[2][2:]], [3.35, 6.52, 3.71, 5.74, 4.64])
for j, u in enumerate(west_axes):
    first = hit(1, u, 6.62)[1]
    expected = "ashlar" if j in [1, 6] else "lime_rubble" if j in [2, 5, 8] else "iron"
    assert first == "mat_" + expected, (u, first)
for kind, u, _, lo, hi in lights[2][2:]:
    assert hit(2, u, (lo + hi) / 2)[1] == "mat_iron"
slope = np.degrees(np.arctan2(peak - eave, west_run / np.hypot(1, base.k[1])))
assert abs(slope - 51) < 1e-6 and np.isclose(eave, 8.0) and np.isclose(peak, 13.8)
print("PASS K2", slope)
