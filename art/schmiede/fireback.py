"""Сплошность топки и степень закопчённости по лучам в игровой геометрии."""

import sys
import json
from pathlib import Path
import numpy as np
from workshops import mapped, FORGE_SHIFT

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "buergerhaeuser/ochsengasse_13"))
from landing import Model


def check(directory, key):
    model = Model(directory / (key + ".glb"))
    spec = json.loads((directory / (key + ".json")).read_text())
    smith = key == "Smithy"
    x = FORGE_SHIFT - 2.3355 if smith else 0.005
    # Шаг менее 2 мм, включая все междурядные зазоры, направление вглубь.
    u, v = np.meshgrid(np.linspace(x - 0.414, x + 0.414, 463), np.linspace(0.92, 1.445, 295))
    grid = np.stack((u, v), axis=-1).reshape(-1, 2)
    for i in [0, 1]:
        body = model.data["meshes"][model.nodes[f"SM_{key}_LOD{i}"]["mesh"]]
        depth = np.full(len(grid), np.inf)
        soot = np.zeros_like(depth)
        for part in body["primitives"]:
            attrs = part["attributes"]
            p = model.array(attrs["POSITION"]).copy()[:, [0, 2, 1]]
            p[:, 1] *= -1
            color = model.array(attrs["COLOR_0"])[:, 1]
            if color.dtype.kind == "u":
                color = color / np.iinfo(color.dtype).max
            idx = model.array(part["indices"]).reshape(-1, 3)
            tri = p[idx]
            mask = ((tri.max(1) > [x - 0.48, 0.95, 0.915]) & (tri.min(1) < [x + 0.48, 1.51, 1.45])).all(1)
            for face, vertices in zip(tri[mask], idx[mask]):
                face = face.astype(float)
                for _ in range(7):
                    face += p[vertices] - mapped(spec, face)
                t = face[:, [0, 2]]
                mat = t[1:] - t[0]
                if abs(np.linalg.det(mat)) < 1.0e-10:
                    continue
                indices = np.flatnonzero(
                    (grid[:, 0] >= min(t[:, 0]))
                    & (grid[:, 0] <= max(t[:, 0]))
                    & (grid[:, 1] >= min(t[:, 1]))
                    & (grid[:, 1] <= max(t[:, 1]))
                )
                b, c = ((grid[indices] - t[0]) @ np.linalg.inv(mat)).T
                weight = np.array([1 - b - c, b, c]).T
                d = weight @ face[:, 1]
                hit = (weight.min(1) > -1.0e-7) & (d < depth[indices]) & (d > 0.41)
                depth[indices[hit]] = d[hit]
                soot[indices[hit]] = weight[hit] @ color[vertices]
        print(
            key,
            i,
            len(grid),
            "miss",
            sum(depth > 1.5),
            "m",
            depth.min(),
            depth.max(),
            "wear",
            np.percentile(soot, [0, 10, 50, 100]),
        )
        assert (depth < 1.5).all()
        assert soot.min() >= (0.98 if smith else 0.93)


if __name__ == "__main__":
    for key in sys.argv[2:]:
        check(Path(sys.argv[1]), key)
