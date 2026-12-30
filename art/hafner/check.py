"""Обмер цоколя, полок, опор и проезда по GLB гончара и по пробной сборке улицы."""

from pathlib import Path
import json
import sys
import numpy as np
from shapely import MultiPoint, LineString, box

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [
    str(ROOT / p)
    for p in (
        ".agents/skills/fachwerk-construction/scripts",
        "tools",
        "art/stadtmodell",
        "art/strassen/torweg",
    )
]
from accept import load
from pottery import U, V, O, ROW, R
import plan_roads as road
import wandprofil


def transform(row):
    x, z = row["front"]
    return np.array([[z, -x], [x, z]])


def project(points, axes, offset):
    return MultiPoint(np.unique(points[:, [0, 2]], axis=0) @ axes + offset).convex_hull


def workshop(mats):
    # Отдельный нижний ноль у стойки прилавка. Edge и core для фахверка есть только выше камня.
    a, b, c = np.concatenate(list(mats.values())).transpose(1, 0, 2)
    materials = np.concatenate([np.repeat(k, len(v)) for k, v in mats.items()])
    u, v = b - a, c - a
    cross = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    cross[abs(cross) < 1e-10] = np.nan

    def at(x, h, start=1.0):
        dx = x - a[:, 0]
        dy = h - a[:, 1]
        s = (dx * v[:, 1] - dy * v[:, 0]) / cross
        t = (dy * u[:, 0] - dx * u[:, 1]) / cross
        z = a[:, 2] + s * u[:, 2] + t * v[:, 2]
        valid = (z < start) & (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
        assert np.any(valid), (x, h)
        k = np.where(valid, z, -np.inf).argmax()
        return z[k], materials[k]

    zero, post = at(-0.69, 1.66, 0.08)
    upper, _ = at(-0.149, 4.078)
    assert "oak" in post and abs(upper - zero - 0.184) < 0.002
    print("Вынос над мастерской", round((upper - zero) * 1000, 1))
    checks = {
        "plate": (1.545, 2.788),
        "block": (-1.624, 2.997),
        "tip": (-2.051, 2.996),
        "jamb": (-0.54, 1.65),
        "doorstop": (-0.456, 1.286),
        "door": (-0.133, 1.435),
        "threshold": (0, 0.11),
        "plinth": (0.719, 0.269, 0.23),
        "foot": (0.719, 0.104, 0.23),
    }
    for role, coords in checks.items():
        z, mat = at(*coords)
        delta = (z - (upper if role == "tip" else zero)) * 1000
        target, tol, _ = wandprofil.table("B")[role]
        support = "mat_rubble" if role in ("foot", "plinth", "threshold") else "mat_oak_old"
        assert mat == support and abs(delta - target) <= tol, (role, mat, delta, target)
        print(role, round(delta, 1), mat, target, tol)
    for sign in (-1, 1):
        for h in (0.101, 0.243, 0.517, 0.792, 1.26, 1.516, 1.767, 2.051, 2.295, 2.444, 2.619):
            z, mat = at(sign * (R - 0.074), h, 0.126)
            assert mat == "mat_ashlar" and z > 0.019
    raw = mats["mat_clay"].reshape(-1, 3)
    x, h, z = raw.T
    for where, test, height in [
        ("выдача", (x < 0) & (z > -0.19), 1.0),
        ("запас", (x < 0) & (z < -0.19), 1.556),
        ("ком", (x < 1.6) & (x > 0.95) & (h < 0.9), 0.553),
    ]:
        print(where, h[test].min(), h[test].max())
        assert abs(h[test].min() - height) < 0.001

    x, h, z = mats["mat_lime"].reshape(-1, 3).T
    dry = h[(x > 0.72) & (h < 1.6) & (z > 0.062)]
    assert abs(dry.min() - 1.097) < 0.001 and dry.max() > 1.48
    print("сушка", dry.min(), dry.max())


def slab(a, base, lo, hi):
    x = a[:, :, [0, 2]]
    h = a[:, :, 1] + base
    selected = x[(h >= lo) & (h <= hi)]
    pts = [selected]
    for value in (lo, hi):
        h2 = np.roll(h, -1, 1)
        seek = (h - value) * (h2 - value) < 0
        idx = (value - h[seek]) / (h2[seek] - h[seek])
        pts.append(x[seek] + idx[:, None] * (np.roll(x, -1, 1)[seek] - x[seek]))
    return np.concatenate(pts)


def clearance(points, row, other):
    """Консервативный просвет между выпуклыми оболочками по слоям по 25 см.
    Крыша высокой мастерской нависает над свесом одноэтажной лавки.
    """
    ha, hb = ROW["origin"][2], row["origin"][2]
    base = max(points[:, 1].min() + ha, other[:, 1].min() + hb)
    top = min(points[:, 1].max() + ha, other[:, 1].max() + hb)
    gaps = []
    for lo in np.arange(base, top, 0.25):
        a = slab(points.reshape(-1, 3, 3), ha, lo, lo + 0.25)
        b = slab(other.reshape(-1, 3, 3), hb, lo, lo + 0.25)
        if not len(a) or not len(b):
            continue
        one = MultiPoint(a @ np.array([U, -V]) + O).convex_hull
        two = MultiPoint(b @ transform(row) + row["origin"][:2]).convex_hull
        gaps.append(one.distance(two))
    return min(gaps)


def site(path, points):
    outline = project(points, np.array([U, -V]), O)
    assert outline.distance(box(0, 168, 8, 176)) > 0.0
    axis = road.Exit()
    s = np.linspace(0.04, axis.length - 0.04, 7000)
    for offset in (-0.79, 0.79):
        pathline = LineString(axis.along(s) + axis.normal(s) * (road.sway(s) + offset)[:, None])
        gap = outline.distance(pathline)
        print(f"До колеи {offset:+.2f} {gap:.3f} м")
        assert gap > 0.90
    if not (path.parent / "hafner.glb").exists():
        print("Проверка оснований и соседей доступна в собранном квартале")
        return
    from stadtaufbau.geometry import Model

    ground = Model(path.parent / "hafner.glb").floor("COL_Hafner")
    assert abs(ground.height(O) - ROW["origin"][2]) < 0.001
    bases = [(x, 1.425, -0.119, 0.163) for x in [0.853, 2.741]]
    bases.extend((x, 0.555, -0.056, 0.91) for x in [0.853, 2.741])
    bases.extend((x, 0.973, -0.104, 0.503) for x in [1.01, 1.523])
    bases.extend((2.126 + s * 0.597 * 0.529, 1.013, -0.039, -0.039 + 0.12 * 0.791) for s in [-1, 1])
    bases.extend((x, 0.343 + s * 0.184 * 0.878, -0.051, 0.033) for x in [1.006, 2.577] for s in [-1, 1])
    for x, z, b, t in bases:
        level = ground.height(O + U * x - V * z) - ROW["origin"][2]
        assert b < level < t, (x, z, b, level, t)
        print(
            "Опора", round(x, 3), round(z, 3), round((level - b) * 1000, 1), round((t - level) * 1000, 1)
        )
    manifest = json.loads((path.parent / "manifest.json").read_text())
    for row in manifest["items"]:
        if row["id"] not in ["house_43_1425", "house_-341_1441", "house_-342_1359"]:
            continue
        other = np.concatenate(
            [t.reshape(-1, 3) for _, _, t, *_ in load(path.with_name(row["id"] + ".glb"), 0)]
        )
        dist = clearance(points, row, other)
        print(row["id"], f"просвет {dist:.4f} м")
        assert dist > 0.01


if __name__ == "__main__":
    path = Path(sys.argv[1])
    for lod, (nt, nm) in enumerate([(45000, 8), (3000, 5), (450, 3)]):
        batches = list(load(path, lod))
        count = sum(len(t) for _, _, t, *_ in batches)
        print(f"LOD{lod} {count}/{len(batches)}")
        assert 0 < count <= nt and len(batches) <= nm
        if not lod:
            mats = {mat: t for _, mat, t, *_ in batches}
            workshop(mats)
            site(path, np.concatenate(list(mats.values())).reshape(-1, 3))
