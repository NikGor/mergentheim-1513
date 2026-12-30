"""Обмер углов, опор и следов старого дома во временном экспорте."""

import sys
from pathlib import Path
import numpy as np
from house import (
    HERE,
    base,
    xy,
    outline,
    camera,
    axes,
    origin,
    thick,
    pairs,
    stair_start,
    stair_end,
    stair_cut,
    peak,
    eave,
    deck,
    profile,
)

sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load
from stone import level

root = Path(sys.argv[1])
parts = list(load(root / "game/Tenant.glb", 0))
points = np.concatenate([p[:, :, [0, 2, 1]] * [1, -1, 1] for _, _, p, _, _ in parts])
points[:, :, :2] -= points[:, :, 2:] * [0.004, 0.002]
names = np.concatenate([[name] * len(p) for _, name, p, _, _ in parts])
print("K6", len(points), len(set(names)), len(parts))
assert len(points) <= 15000 and np.isfinite(points).all() and len(set(names)) <= 8
assert np.allclose(xy @ base.axes.T + base.origin, outline) and np.min(xy[2:, 1]) > 9
assert np.allclose(camera @ base.axes.T + base.origin, [154.5, -41.5])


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


probe(0, 0.84, 4.3, 0.058, "rubble")
probe(0, 0.15, 1.52, 0.127, "board")
probe(3, 2.476, 5.02, 0.058, "rubble")
probe(3, 0.57, 4.77, -0.054, "ashlar")
probe(3, 0.189, 4.745, 0.087, "board")
assert hit(3, 0.243, 5.493)[1] in ("mat_glass", "mat_iron")
assert hit(3, -1.26, 4.92)[0] < -0.012
assert hit(0, -1.7, 1.56)[0] > 0.7
probe(0, -2.623, 2.7, 0.133, "rubble")
probe(0, -0.832, 2.674, 0.041, "rubble")
probe(3, -2.47, 2.9, 0, "rubble")
probe(3, 1.79, 2.9, 0, "rubble")
for i in [0, 2]:
    for t, h in profile(i):
        x, y, _ = origin[i] + axes[i] * t
        assert np.isclose(level(base, eave, peak, y, min(base.z(x, y, s) for s in (-1, 1))), h)
assert pairs[0] - 0.095 > thick and pairs[-1] + 0.095 < xy[2:, 1].min() - thick
steps = int(np.ceil((stair_cut - stair_start) / 0.21))
clear = deck - 0.044 - 0.172 - steps * deck / 16
print("Stair", clear, "m, landing", base.r + base.k[1] * pairs[5] - thick - stair_end)
assert clear > 2.1 and np.isclose(stair_start + 15 * 0.21, stair_end)
for y in pairs:
    half = base.r + y * (base.k[1] - base.k[-1]) / 2
    seat = 0.23 * half / (peak - eave) - 0.08 * half / base.r
    assert seat > 0.067
with np.load(root / "K6.npz") as data:
    assert np.isclose(data["xyz"][data["part"] == "Truss", :, 2].max(), peak)
    assert np.any(np.isclose(data["xyz"][data["part"] == "Floor", :, 2], deck))
    n = np.count_nonzero(~np.isin(data["part"], ["Floor", "Loft", "Truss"]))
    print("Exterior", n)
    assert n <= 11250
print("PASS form")
import json, struct

glb = Path(sys.argv[1]) / "game/Tenant.glb"
raw = glb.read_bytes()
doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
prims = [p for m in doc["meshes"] if not "Footprint" in m["name"] for p in m["primitives"]]
attrs = {"TANGENT", "COLOR_0", "TEXCOORD_0", "TEXCOORD_1"}
assert all(attrs <= p["attributes"].keys() for p in prims)
for lod, budget, slots in [(0, 15000, 8), (1, 3000, 5), (2, 450, 3)]:
    parts = list(load(glb, lod))
    n = sum(len(v) for _, _, v, _, _ in parts)
    print("LOD", lod, n, len(parts))
    assert 0 < n <= budget * 0.75 and len(parts) <= slots
    assert min(v[:, :, 1].min() for _, _, v, _, _ in parts) <= -1.5
assert {n["name"] for n in doc["nodes"]} >= {
    "COL_Tenant",
    "ANCHOR_place__tenant",
    "ANCHOR_smoke__hearth",
}
print("PASS distance")
# Визуальные признаки на стенде. Проверяем раздельные развёртки и
# направление влажности в данных до объединения поверхностей.
with np.load(root / "K6.npz") as data:
    parts = data["part"]
    assert np.all(data["mat"][np.isin(parts, ["Tower3", "Annex3"])] == "Rubble")
    assert set(data["mat"][parts == "Tiles"]) == {"Tile", "Oak_Old"}
    assert np.any(parts == "Verge")
    assert np.any(parts == "Crack")
    assert data["Piece"][parts == "Tower3", 0, 0].mean() < data["Piece"][parts == "Annex3", 0, 0].mean()
    assert data["Wear"][parts == "Tower0", :, 1].max() > 0.9
    assert data["Wear"][parts == "Tower3", :, 2].max() > 0.86
for filename in ["K6.npz", "K6_1.npz", "K6_2.npz"]:
    with np.load(root / filename) as data:
        tile = data["mat"] == "Tile"
        x, _, z = data["xyz"][tile].transpose(2, 0, 1)
        wet = data["Wear"][tile, :, 2]
        assert wet[z > 11.5].max() < 0.01
        south = wet[(z < 6.45) & (x < 0)].mean()
        north = wet[(z < 6.45) & (x > 0)].mean()
        print(filename, "Eaves", south, north)
        assert 0.5 < south < north
print("PASS traces")
