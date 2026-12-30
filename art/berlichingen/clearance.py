"""Две пары девятью сочетаниями детализации по установленным сеткам."""

from pathlib import Path
import itertools
import json
import sys
import numpy as np
from dimensions import HERE, ROOT, neighbour, P, UV

sys.path.insert(0, str(ROOT / "art/buergerhaeuser/relief"))
from roof_clearance import load, crossing
from stadtaufbau.assemble import Model
from export_to_game import check_glb


def inspect(city, model):
    row = json.loads((HERE / "city.json").read_text())
    check_glb(model, row["anchors"])
    levels = list(load(row, model))
    for lod, (roof, rest) in enumerate(levels):
        tris = len(roof.faces) + len(rest.faces)
        assert tris <= (60000, 12000, 1200)[lod]
        print("LOD", lod, tris)
    for name in ("Axle", "Reiff"):
        other = neighbour(name)
        near = list(load(other, city / (other["id"] + ".glb")))
        separations = []
        sign = 1 if name == "Reiff" else -1
        for (i, (r1, h1)), (j, (r2, h2)) in itertools.product(enumerate(levels), enumerate(near)):
            for a, b in [(r1, h2), (r1, r2), (h1, r2)]:
                hit = crossing(a, b)
                assert hit is None, (name, i, j, hit)

            def extent(pair):
                return np.concatenate([skin.faces.reshape(-1, 3)[:, :2] @ (sign * UV[:, 0]) for skin in pair])

            separations.append(extent((r2, h2)).min() - extent((r1, h1)).max())
        print(name, "9 пар LOD, минимальный зазор, мм", round(min(separations) * 1000, 2))
    well = P[:2] + UV @ [4.785, 10.96526 + 3.46]
    layer = Model(city / "ochsengasse.glb").floor("COL_Ochsengasse")
    print("well_10", well, layer.height(well))
    assert abs(layer.height(well) - 0.343488) < 0.001


if __name__ == "__main__":
    city = Path(sys.argv[1]) / "assets/city"
    inspect(city, Path(sys.argv[2]) if len(sys.argv) > 2 else city / "berlichingen.glb")
