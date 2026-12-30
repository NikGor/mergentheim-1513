"""Обмер рабочего места по игровому GLB и колеи по оси Burgstraße."""

import json
from pathlib import Path
import sys
import numpy as np
from shapely import MultiPoint, LineString

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [
    str(ROOT / p)
    for p in (
        ".agents/skills/fachwerk-construction/scripts",
        "tools",
        "art/stadtmodell",
        "art/strassen/burg",
    )
]
from accept import load
from workshop import (
    ROW,
    O,
    U,
    V,
    PLAN,
    D,
    WX,
    WY,
    WZ,
    WATER,
    WR,
    CRANK,
    LONG_AXIS,
    LONG_BASE,
    STANDING,
    deform,
)
import road


def transform(row):
    x, z = row["front"]
    return np.array([[z, -x], [x, z]])


def project(points, axes, offset):
    return MultiPoint(np.unique(points[:, [0, 2]], axis=0) @ axes + offset).convex_hull


def tool(tris):
    stone = tris["mat_ashlar"].reshape(-1, 3)
    x, h, z = stone.T
    rim = stone[(abs(z + WY) < 0.112) & (abs(x - WX) < 0.53) & (abs(h - WZ) < 0.52)]
    r = np.linalg.norm(rim[:, [0, 1]] - [WX, WZ], axis=1)
    water = tris["mat_water"].reshape(-1, 3)
    assert len(rim) > 1500 and np.allclose(water[:, 1], WATER)
    assert WR < r.max() < WR + 0.004 and abs(r.min() - 0.042) < 0.001
    side = min(rim[:, 2].min() - water[:, 2].min(), water[:, 2].max() - rim[:, 2].max())
    bottom = WZ - r.max() - 0.331
    assert side > 0.095 and bottom > 0.129 and WATER > (WZ - r.max())
    print(
        f"Круг: радиус {r.max():.4f}, в воде {WATER - WZ + r.max():.4f}, зазор до дна {bottom:.4f}, сбоку {side:.4f} м"
    )
    # Полный оборот кривошипа до неподвижных деревянных опор с запасом на рукоять.
    radius = np.linalg.norm(CRANK) + 0.036
    wood = np.concatenate([tris[m] for m in ["mat_board", "mat_oak_old"]])
    lo = wood.min(1)
    hi = wood.max(1)
    near = np.all(
        (hi >= [WX - radius, WZ - radius, 1.30]) & (lo <= [WX + radius, WZ + radius, 1.62]), axis=1
    )
    handle = wood[near].reshape(-1, 3)
    assert len(handle) > 0 and handle[:, 2].min() > 1.39 and handle[:, 2].max() < 1.591
    print(f"Вылет кривошипа {radius:.4f} м, пересечений полного оборота с деревом нет")
    # Высота проёма здесь меньше длины меча с эфесом. Восстанавливаем
    # локальные оси до подгонки к косому контуру участка.
    steel = tris["mat_iron"].reshape(-1, 3)
    world = steel[:, [0, 2, 1]] * [1, -1, 1]
    pts = world.copy()
    for _ in range(6):
        cloud = pts.copy()[:, None, :]
        deform(cloud)
        pts += world - cloud[:, 0]
    x, y, z = pts.T
    upright = pts[(y > 0.348) & (y < 0.413) & (x < -1) & (x > -3.32) & (z > 1.3)]
    groups = np.split(
        upright[np.argsort(upright[:, 0])], np.flatnonzero(np.diff(np.sort(upright[:, 0])) > 0.15) + 1
    )
    assert len(groups) == 5
    for g, (tag, _, length, width, tilt) in zip(groups, sorted(STANDING, key=lambda t: t[1])):
        start = 1.169 if tag.startswith("Blank") else 1.212
        assert abs(g[:, 2].max() - start - length / np.hypot(1, tilt)) < 0.003
    q = pts - LONG_BASE
    along = q @ LONG_AXIS
    cross = q @ np.cross([0, 1, 0], LONG_AXIS)
    flat = (abs(q[:, 1]) < 0.009) & (abs(cross) < 0.027) & (along > -0.001)
    assert abs(along[flat].max() - 0.95) < 0.0002
    assert abs(np.ptp(cross[flat]) - 0.050) < 0.0002
    assert np.ptp(q[flat, 1]) > 0.008 and np.max(z[flat]) < 2.291
    print(
        "Клинок меча, мм",
        np.round(1000 * np.array([along[flat].max(), np.ptp(cross[flat]), np.ptp(q[flat, 1])]), 2),
        "стоя",
        len(groups),
    )


def wall(t):
    # Переводим наклонный задник в его собственную плоскость. Два угла
    # запила укоса и обвязка должны сходиться по высоте и ширине без щели.
    x, h, z = t.transpose(2, 0, 1)
    end = (PLAN[2] + PLAN[3]) / 2
    delta = (PLAN[2] - PLAN[3]) / (2 * PLAN[1, 0])
    local = (x - end[0]) / delta[0]
    back = (abs(z + D + local * delta[1]) < 0.021).all(1)
    top = abs(h - 5.361) < 0.00015
    brace = back & (h.min(1) < 3.05) & (h.min(1) > 2.98) & (top.sum(1) == 2) & (local.mean(1) > 0)
    assert brace.sum() == 1
    ends = local[top & brace[:, None]]
    plate = back & (top.sum(1) == 2) & (h.max(1) > 5.54)
    support = local[plate[:, None] & top]
    assert support.min() < ends.min() < ends.max() < support.max()
    print("Задний укос на обвязке", np.round(ends, 4), "z=5.361")


def site(path, points):
    outline = project(points, np.array([U, -V]), O)
    s = np.linspace(0.04, road.AXIS.length - 0.04, 7000)
    track = road.along(s)
    normal = road.normal(s)
    for offset in (-0.79, 0.79):
        rut = LineString(track + normal * (road.drift(s) + offset)[:, None])
        gap = outline.distance(rut)
        assert gap > 0.90
        print(f"Запас до оси колеи {offset:+.2f}: {gap:.3f} м")
    if not (path.parent / "burgstrasse.glb").exists():
        print("Проверка оснований и соседей доступна в собранном квартале")
        return
    from stadtaufbau.geometry import Model

    ground = Model(path.parent / "burgstrasse.glb").floor("COL_Burgstrasse")
    delta = ground.height(O) - ROW["origin"][2]
    assert abs(delta) < 0.001
    print(f"Порог над улицей {0.063 - delta:.4f} м")
    bases = [(0.922, 1.725, -0.082, 0.164), (3.469, 1.725, -0.082, 0.164)]
    bases.extend((WX, y, -0.082, 0.139) for y in [1.116, 0.418])
    bases.extend((x, 0.755, -0.108, 0.253) for x in [WX - 0.52, WX + 0.527])
    bases.extend((2.959, y, -0.061, 0.439) for y in [0.542, 1.432])
    margins = []
    for x, z, b, t in bases:
        level = ground.height(O + U * x - V * z) - ROW["origin"][2]
        assert b < level < t
        margins.append(level - b)
    print("Вход в грунт, мм", np.rint(np.array(margins) * 1000))
    manifest = json.loads((path.parent / "manifest.json").read_text())
    for row in manifest["items"]:
        if row["id"] not in ["house_1130_-246", "house_1232_24", "house_1328_16"]:
            continue
        lot = path.with_name(row["id"] + ".glb")
        other = np.concatenate([t.reshape(-1, 3) for _, _, t, *_ in load(lot, 0)])
        dist = outline.distance(project(other, transform(row), row["origin"][:2]))
        print(row["id"], f"просвет {dist:.4f} м")
        assert dist > 0.01


if __name__ == "__main__":
    path = Path(sys.argv[1])
    for lod, (nt, nm) in enumerate([(45000, 8), (3000, 5), (450, 3)]):
        batches = list(load(path, lod))
        count = sum(len(t) for _, _, t, *_ in batches)
        print(f"LOD{lod}: {count}/{len(batches)}")
        assert 0 < count <= nt and len(batches) <= nm
        if lod == 0:
            mats = {mat: t for _, mat, t, *_ in batches}
            tool(mats)
            wall(mats["mat_oak_old"])
            site(path, np.concatenate(list(mats.values())).reshape(-1, 3))
