"""Проверки игрового GLB. Все лучи идут с улицы вглубь."""

from pathlib import Path
import struct
import sys, json
import numpy as np
from plan import (
    HERE,
    camera,
    site,
    xy,
    outline,
    profile,
    openings,
    thick,
    origins,
    axes,
    top,
    eaves,
    supports,
)

sys.path.insert(0, str(HERE.parents[1] / ".agents/skills/fachwerk-construction/scripts"))
from accept import load

glb = Path(sys.argv[1]) / "game/Tuchlager.glb"
raw = glb.read_bytes()
doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
prims = [p for m in doc["meshes"] if not "Footprint" in m["name"] for p in m["primitives"]]
attrs = {"TANGENT", "COLOR_0", "TEXCOORD_0", "TEXCOORD_1"}
assert all(attrs <= p["attributes"].keys() for p in prims)
tris = list(load(glb, 0))
points = np.concatenate([p for _, _, p, _, _ in tris])
names = np.concatenate([[name] * len(p) for _, name, p, _, _ in tris])
print(
    "LOD0",
    len(points),
    "reserve %.2f%%" % (100 - len(points) / 200),
    "slots",
    len(set(names)),
    "all primitives",
    len(prims),
)
assert len(points) <= 20000 and len(set(names)) <= 8
assert np.isfinite(points).all() and points[:, :, 1].min() <= -1.5
assert np.allclose((camera @ site.axes.T) + site.origin, [52, -6])
assert np.allclose(xy @ site.axes.T + site.origin, outline)
assert np.allclose((profile(1)[1][1], profile(3)[1][1]), [16.0, 16.0], atol=0.00001)
assert sum(map(len, openings)) == 21
for ops in openings:
    reflected = [
        k
        for k, _, u, w, l, h, *_ in ops
        if any(
            abs(u + t) < 0.03 and abs(w - v) < 0.03 and abs(z - l) < 0.03 and abs(h - e) < 0.03
            for _, _, t, v, z, e, *_ in ops
        )
    ]
    print("mirrored", reflected)
    assert len(reflected) < 2


def ray(x, z):
    a, b, c = points.transpose(1, 0, 2)
    u, v = b - a, c - a
    delta = (x, z) - a[:, :2]

    def area(s, t):
        return s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]

    det = area(u, v)
    ids = np.abs(det) > 1e-10
    s = area(delta[ids], v[ids]) / det[ids]
    t = area(u[ids], delta[ids]) / det[ids]
    use = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6)
    d = -(a[ids, 2] + u[ids, 2] * s + v[ids, 2] * t)
    return sorted(zip(d[use].round(5).tolist(), names[ids][use].tolist()))


for x, z, name, depth in [
    (-5.4, 1.3, "rubble", 0.047),
    (-2.06, 1.04, "rubble", 0.039),
    (5.18, 4.71, "rubble", 0.029),
    (0.12, 1.4, "board", 0.112),
    (0.87, 4.85, "board", 0.112),
    (-4.55, 1.48, "iron", 0.087),
    (-4.49, 1.48, "dark", 0.909),
    (-5.86, 5.16, "oak_old", 0.051),
    (1.72, 1.6, "rubble", 0),
    (0.46, 1.22, "oak_old", 0.08),
]:
    hit = ray(x, z)[0]
    print(x, z, hit)
    assert abs(hit[0] - depth) < 0.0001 and hit[1] == "mat_" + name
assert abs(max(d for d, m in ray(1.72, 1.6) if m == "mat_rubble" and d < 1.2) - thick) < 0.0001
for z in (1.66, 2.06):
    x = -2.06 if z == 1.66 else 0
    assert ray(x, z + 0.075)[0][1] == "mat_limestone"
    assert ray(x, z - 0.060)[0][1] != "mat_limestone"
# Верхняя опора и обе торцевые стены позади отверстий.
for i, ops in enumerate(openings):
    for k, kind, x, w, l, h, *_ in ops:
        if i % 2 and l > 7:
            assert min(top(origins[i] + axes[i] * (x + s * (w / 2 + 0.081))) for s in (-1, 1)) > h + 0.081
for x in np.linspace(-5.18, 6.45, 17):
    rear = site.rear(0, x)[1]
    left = (10.66 - eaves + 0.24) / (top((x, 1, 0)) - eaves)
    right = rear - (10.66 - eaves + 0.24) / (top((x, rear - 1, 0)) - eaves)
    assert left < supports[0] - 0.107 and right > supports[1] + 0.107
print("PASS form")

for lod, budget, slots in [(0, 15000, 8), (1, 3000, 5), (2, 450, 3)]:
    parts = list(load(glb, lod))
    n = sum(len(v) for _, _, v, _, _ in parts)
    print("LOD", lod, n, len(parts))
    assert 0 < n <= budget and len(parts) <= slots
    assert min(v[:, :, 1].min() for _, _, v, _, _ in parts) <= -1.5
assert {n["name"] for n in doc["nodes"]} >= {"COL_Tuchlager", "ANCHOR_place__tuchlager"}
print("PASS distance")
