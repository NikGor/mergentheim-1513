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
    openings,
    pockets,
    peak,
    eave,
    deck,
    profile,
)

sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load
from stone import level

root = Path(sys.argv[1])
parts = list(load(root / "game/Kemnate.glb", 0))
points = np.concatenate([p[:, :, [0, 2, 1]] * [1, -1, 1] for _, _, p, _, _ in parts])
names = np.concatenate([[name] * len(p) for _, name, p, _, _ in parts])
print("K5", len(points), len(set(names)), len(parts))
assert len(points) <= 11250 and np.isfinite(points).all() and len(set(names)) <= 8
assert np.allclose(xy @ base.axes.T + base.origin, outline) and np.min(xy[2:, 1]) > 13
assert np.allclose(camera @ base.axes.T + base.origin, [-27.5, -103.5])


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


probe(0, -1.38, 3.36, 0.042, "rubble")
probe(0, 0.15, 1.52, 0.112, "board")
for s in [-1, 1]:
    probe(0, s * 0.471, 1.5, 0.081, "oak_old")
    assert hit(0, s * 0.469, 1.5)[0] > 0.108
probe(1, -3.58, 1.82, 0.061, "rubble")
assert hit(1, -3.58, 2.25)[1] == "mat_rubble" and hit(1, -3.58, 2.25)[0] < -0.002
probe(1, -3.76, 1.04, 0.143, "iron")
probe(1, -3.71, 1.04, thick - 0.003, "board")
for i in [1, 3]:
    for k, kind, x, w, l, h, *_ in openings[i]:
        if kind == "shutter" and k != "E":
            probe(i, x - 0.019, (l + h) / 2, 0.092, "board")
for x in pockets:
    d, mat = hit(0, x, 2.595)
    print("socket", x, d, mat)
    assert 0.16 < d < 0.18 if x in (pockets[0], pockets[3]) else 0 < d < 0.09
for i in [0, 2]:
    for t, h in profile(i):
        x, y, _ = origin[i] + axes[i] * t
        assert np.isclose(level(base, eave, peak, y, min(base.z(x, y, s) for s in (-1, 1))), h)
for y in pairs:
    half = base.r + y * (base.k[1] - base.k[-1]) / 2
    seat = 0.23 * half / (peak - eave) - 0.08 * half / base.r
    assert seat > 0.079
    assert y + 0.095 < 1.55 or y - 0.095 > 2.18
with np.load(root / "K5.npz") as data:
    assert np.isclose(data["xyz"][data["part"] == "Truss", :, 2].max(), peak)
    assert np.any(np.isclose(data["xyz"][data["part"] == "Loft", :, 2], deck))
import json, struct

glb = Path(sys.argv[1]) / "game/Kemnate.glb"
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
    "COL_Kemnate",
    "ANCHOR_place__kemnate",
    "ANCHOR_smoke__hearth",
}
print("PASS distance")
