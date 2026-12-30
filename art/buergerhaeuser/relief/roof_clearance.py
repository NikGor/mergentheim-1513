"""Пересечения кровли с соседним домом. Метры в координатах городского плана."""

from dataclasses import dataclass
from itertools import combinations, product
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from stadtaufbau.assemble import Model, facade
from stadtaufbau.geometry import axes

# Первые три пробы B выбраны сборщиком отдельно от последующих листов.
PILOTS = {"Cooper", "Broom", "Laundry"}
COVER = {"MAT_Tile", "MAT_Shingle", "MAT_Straw"}


@dataclass
class Skin:
    faces: np.ndarray
    low: np.ndarray
    high: np.ndarray

    @classmethod
    def from_faces(cls, faces):
        return cls(faces, faces.min(1), faces.max(1))


def load(row, path):
    key = row["asset"]
    obj = Model(path)
    street = np.array(row["street"])
    if "origin" in row:
        origin = np.array(row["origin"])
        front = street - origin[:2]
    else:
        city = Model(ROOT / "game/assets/stadt.glb")
        info = json.loads(obj.nodes["COL_" + key]["extras"]["plot"])
        origin, front = facade(city, city.lookup(np.array(row["plot"])), street, info)
    transform = axes(front)
    for lod in range(3):
        roof = []
        rest = []
        for part in obj.batches(f"SM_{key}_LOD{lod}"):
            material = obj.data["materials"][part["material"]]["name"]
            v = obj.array(part["attributes"]["POSITION"])
            xyz = np.column_stack((v[:, [0, 2]] @ transform.T, v[:, 1])) + origin
            tri = xyz[obj.array(part["indices"]).reshape(-1, 3)]
            (roof if material in COVER else rest).append(tri)
        if not roof:
            raise ValueError(f"{key} LOD{lod} без кровли")
        yield Skin.from_faces(np.concatenate(roof)), Skin.from_faces(np.concatenate(rest))


def pierce(edges, surfaces):
    """Точка прохода ребра сквозь грань. Одна лишь общая плоскость допустима."""
    a, b, c = surfaces.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    norm2 = (normal * normal).sum(1)
    for i in range(3):
        u = edges[:, i]
        direction = edges[:, (i + 1) % 3] - u
        dv = (direction * normal).sum(1)
        offset = ((a - u) * normal).sum(1)
        t = np.divide(offset, dv, out=np.full_like(dv, -1.0), where=np.abs(dv) > 1.0e-12)
        keep = (t > 1.0e-8) & (t < 1.0 - 1.0e-8)
        if not keep.any():
            continue
        point = u + direction * t[:, None]
        for x, y in ((a, b), (b, c), (c, a)):
            keep &= (np.cross(y - x, point - x) * normal).sum(1) >= -1.0e-9 * norm2
        if keep.any():
            return point[keep][0]
    return None


def crossing(left, right):
    # Сначала границы домов, затем треугольников. Ограничиваем временный массив
    # для больших скатов над косым рядом.
    lo = np.maximum(left.low.min(0), right.low.min(0))
    hi = np.minimum(left.high.max(0), right.high.max(0))
    if (lo > hi).any():
        return None

    def candidates(mesh):
        return np.flatnonzero(((mesh.low <= hi) & (mesh.high >= lo)).all(1))

    first, second = candidates(left), candidates(right)
    for idx in range(0, len(first), 64):
        group = first[idx : idx + 64]
        i, j = np.where(
            (
                (left.high[group, None] >= right.low[second])
                & (left.low[group, None] <= right.high[second])
            ).all(2)
        )
        if not len(i):
            continue
        a, b = left.faces[group[i]], right.faces[second[j]]
        for x, y in ((a, b), (b, a)):
            point = pierce(x, y)
            if point is not None:
                return point
    return None


def inspect(folder, names, *, all_pairs=False):
    rows = {
        r["asset"]: r
        for r in json.loads((HERE / "plots.json").read_text())
        if r["status"] == "accepted"
        or r["asset"] in PILOTS
        or (
            r["status"] == "trial"
            and (HERE / (r["asset"] + ".json")).is_file()
            and json.loads((HERE / (r["asset"] + ".json")).read_text()).get("lane")
        )
    }
    if folder:
        for name in names:
            rows[name] = json.loads((folder / (name + ".json")).read_text())
    homes = {}
    bounds = {}
    for name, row in rows.items():
        path = (folder / "game" if name in names else HERE) / (name + ".glb")
        levels = list(load(row, path))
        homes[name] = levels
        bounds[name] = (
            np.min([s.low.min(0) for pair in levels for s in pair], 0),
            np.max([s.high.max(0) for pair in levels for s in pair], 0),
        )
    tested = near = 0
    issues = []
    for a, b in combinations(sorted(homes), 2):
        if names and not all_pairs and not names.intersection((a, b)):
            continue
        tested += 1
        if (bounds[a][1] < bounds[b][0]).any() or (bounds[b][1] < bounds[a][0]).any():
            continue
        near += 1
        hits = []
        for i, j in product(range(3), repeat=2):
            roof_a, wall_a = homes[a][i]
            roof_b, wall_b = homes[b][j]
            for label, x, y in (
                ("скаты", roof_a, roof_b),
                ("скат первого", roof_a, wall_b),
                ("скат второго", roof_b, wall_a),
            ):
                pt = crossing(x, y)
                if pt is not None:
                    hits.append((i, j, label, pt))
                    break
        if hits:
            i, j, label, pt = hits[0]
            print(a, b, label, f"LOD{i}/{j}", " / ".join(f"{n:.3f}" for n in pt), f"({len(hits)}/9)")
            issues.append((a, b))
    print(f"Домов {len(homes)}, пар {tested}, смежных по габаритам {near}, с пересечением {len(issues)}")
    return issues


if __name__ == "__main__":
    if len(sys.argv) == 2:
        raise SystemExit("Проверка всех улиц без аргументов или ПАПКА ДОМ [ДОМ ...]")
    raise SystemExit(
        int(bool(inspect(Path(sys.argv[1]) if len(sys.argv) > 1 else None, set(sys.argv[2:]))))
    )
