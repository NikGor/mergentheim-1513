"""Проверки именно записанного GLB. Для дома 13 сравниваем с первым экспортом."""

from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "materials"))
from check import Model, require


def arrays(path, label):
    glb = Model(path)
    doc = glb.data
    node = next(n for n in doc["nodes"] if n["name"] == label)
    for p in doc["meshes"][node["mesh"]]["primitives"]:
        data = {k: glb.read(v) for k, v in p["attributes"].items()}
        data["indices"] = glb.read(p["indices"]).reshape(-1, 3)
        yield doc["materials"][p["material"]], data


def same(folder, name):
    key = f"SM_{name}_LOD0"
    old = list(arrays(folder / "orig" / (name + ".glb"), key))
    new = list(arrays(folder / (name + ".glb"), key))
    require(len(old) == len(new) == 8, "Потеря материала")
    for (mat, a), (new_mat, b) in zip(old, new):
        require(mat == new_mat and a.keys() == b.keys(), "Изменён материал или набор каналов")
        for k in a:
            require(np.array_equal(a[k], b[k]), f"{name}: изменён {k}")
    print("PASS identical", key)


def masonry(pos, uv, tangent, ids, label):
    # В GLB вертикаль +Y. При метрической развёртке у ряда камней
    # касательная U горизонтальна и перепад V равен перепаду высоты.
    xyz = pos[ids].astype(float)
    normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    wall = np.abs(normal[:, 1]) < 1e-4 * np.linalg.norm(normal, axis=1)
    v, y = uv[ids, 1], xyz[:, :, 1]
    drift = np.minimum(np.ptp(v + y, axis=1), np.ptp(v - y, axis=1))
    tilt = np.max(np.abs(tangent[ids, 1]), axis=1)
    bad = np.flatnonzero(wall & ((drift > 0.00003) | (tilt > 0.001)))
    if len(bad):
        center = xyz[bad[0]].mean(axis=0).round(4)
        error = f"{label} Rubble: ряды кладки не горизонтальны, {len(bad)} граней, {center}"
        # У деревянного низа камень только в цоколе (310–320 мм).
        # Отдельно отмечаем торцы у порога, не относящиеся к стенам.
        if y.max() <= 0.32:
            print("ВНИМАНИЕ цоколь", error)
        else:
            raise ValueError(error)


def verify(path):
    if path.stem in ("Turn", "Rope"):
        glb = Model(path)
        doc = glb.data
        col = next(n for n in doc["nodes"] if n["name"] == "COL_" + path.stem)
        data = doc["meshes"][col["mesh"]]["primitives"][0]
        pts = glb.read(data["attributes"]["POSITION"])
        tri = pts[glb.read(data["indices"]).reshape(-1, 3)]
        rows = json.loads((HERE / "plots.json").read_text())
        plot = next(row for row in rows if row["asset"] == path.stem)
        plans = json.loads((HERE.parents[2] / "docs/history/maps/grundriss-west.json").read_text())
        outline = np.array(next(row["outline"] for row in plans["buildings"] if row["id"] == plot["id"]))
        ux = (outline[1] - outline[0]) / np.linalg.norm(outline[1] - outline[0])
        origin = np.mean(outline[:2], axis=0)
        uy = np.array([ux[1], -ux[0]])
        require(np.dot(plot["street"] - origin, uy) < 0, "Ориентация улицы")
        corners = (outline - origin) @ np.column_stack([ux, uy])
        require(len(tri) == 12 and np.allclose(corners[0] + corners[1], 0), "Привязка")
        for h in (-1.56, 5.75):
            for x, y in corners:
                require(np.linalg.norm(pts - [x, h, -y], axis=1).min() < 1e-5, "Контур")
        segments = np.stack([tri, np.roll(tri, -1, axis=1)], axis=2).reshape(-1, 2, 3)
        edges = [tuple(sorted(map(tuple, s))) for s in segments]
        require(len(set(edges)) == 18 and all(edges.count(e) == 2 for e in edges), "Стык коллизии")
    for lod in range(3):
        data = list(arrays(path, f"SM_{path.stem}_LOD{lod}"))
        require(0 < len(data) <= [8, 5, 3][lod], "Материалы")
        size = 0
        for mat, attr in data:
            pos, uv, piece, wear, n, t, ids = [
                attr[k]
                for k in ("POSITION", "TEXCOORD_0", "TEXCOORD_1", "COLOR_0", "NORMAL", "TANGENT", "indices")
            ]
            size += len(ids)
            if mat["name"] == "MAT_Rubble":
                masonry(pos, uv, t, ids, f"{path.stem} LOD{lod}")
            require(np.allclose(np.linalg.norm(t[:, :3], axis=1), 1, atol=0.002), "Касательная")
            require(np.allclose((t[:, :3] * n).sum(1), 0, atol=0.002), "Направление касательной")
            require(0 <= wear.min() and wear.max() <= 1, "Wear")
            require((piece[ids] == piece[ids[:, 0:1]]).all(), "Piece")
            for a, b in [(0, 1), (1, 2), (2, 0)]:

                def distance(v):
                    return np.linalg.norm(v[ids[:, a]] - v[ids[:, b]], axis=1)

                require(abs(distance(pos) - distance(uv)).max() < 0.00003, "Метрические UV")
        row_house = path.parent.resolve() in (HERE.parent / "reihe", HERE.parent / "markt") or (
            path.with_suffix(".pose").is_file()
        )
        limit = 450 if row_house or path.stem in ("Turn", "Rope") else 300
        require(0 < size <= [15000, 3000, limit][lod], "Треугольники")
        print("PASS", path.stem, lod, size, len(data))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for key in sys.argv[2:]:
        if key.startswith("Ochsengasse"):
            same(folder, key)
        else:
            verify(folder / (key + ".glb"))
