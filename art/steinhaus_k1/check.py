"""Размеры со стороны двора на треугольниках временного GLB."""

from barn import HERE, xy, base, outline, axes_ties, pair, top, peak, support, arc, axes, origin, openings
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load

root = Path(sys.argv[1])
parts = list(load(root / "game/Spitalscheune.glb", 0))
points = np.concatenate([p[:, :, [0, 2, 1]] * [1, -1, 1] for _, _, p, _, _ in parts])
names = np.concatenate([[name] * len(p) for _, name, p, _, _ in parts])
assert np.isfinite(points).all() and len(points) <= 11250 and len(set(names)) <= 8
assert np.allclose(xy @ base.axes.T + base.origin, outline)
assert np.allclose(xy[0] + xy[1], 0) and xy[3, 1] > 0
print("LOD0", len(points), "materials", len(set(names)), "primitives", len(parts))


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


for x, name in [(-0.55, "board"), (0.55, "board")]:
    probe(0, x, 1.42, 0.112, name)
for side in [-1, 1]:
    probe(0, side * 1.202, 1.4, 0.081, "oak_old")
    assert hit(0, side * 1.198, 1.4)[0] > 0.108
probe(0, 0.39, 2.351, 0.081, "oak_old")
assert hit(0, 0.39, 2.349)[0] > 0.108
for i, ops in enumerate(openings):
    for key, kind, x, w, l, h, *_ in ops:
        if kind in ("arch", "slit"):
            probe(i, x, (l + h) / 2, 0.035, "rubble")
            if kind == "arch":
                z = arc(x, w, l, h, 0)[9][1]
                probe(i, x + 0.01, z - 0.09, 0.035, "rubble")
                assert hit(i, x + 0.01, z + 0.05)[1] == "mat_limestone"
        if kind == "air":
            probe(i, x, (l + h) / 2, 0.876 if i == 1 else 0.956, "dark")
    probe(i, 1.27, 3.52, 0, "rubble")
    probe(i, 1.27, 3.86, 0.04, "rubble")
probe(0, -3.26, 0.59, 0.0, "limestone")
probe(3, 0.97, 6.18, 0.152, "board")
assert hit(0, -3.26, 0.651)[0] > 0.03
with np.load(root / "barn.npz") as data:
    part, xyz = data["part"], data["xyz"]

    def zband(key):
        a = xyz[part == key, :, 2]
        return a.min(), a.max()

    print("truss", zband("Couples"), "loft", zband("Loft"), "tiles", zband("Tiles"))
    assert abs(zband("Couples")[1] - peak) < 1e-5 and abs(zband("Loft")[1] - 5.70) < 1e-5
    assert np.min(np.abs(xyz[(part == "Posts") & (xyz[:, :, 2].min(axis=1) < 2.35), :, 0])) > 1.55
    # Все 13 пар садятся на карниз и опираются ригелем на оба прогона.
    for x in axes_ties:
        a, b, v, mid, width = pair(x)
        assert np.isclose(top(a + v * mid), peak)
        assert np.isclose(top(a), 5.40) and np.isclose(top(b), 5.40)
        t = (9.03 + 0.22 - 5.4) / (peak - 5.4)
        assert (a + mid * t * v)[1] < support[0] - 0.107 and (b - (width - mid) * t * v)[1] > support[
            1
        ] + 0.107
        for y in (0.38, b[1] - 0.34):
            for dx in (-0.10, 0.10):
                assert top([x + y * v[0] / v[1] + dx, y, 0]) > 5.648
import json, struct

glb = Path(sys.argv[1]) / "game/Spitalscheune.glb"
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
assert {n["name"] for n in doc["nodes"]} >= {"COL_Spitalscheune", "ANCHOR_place__spitalscheune"}
print("PASS distance")
