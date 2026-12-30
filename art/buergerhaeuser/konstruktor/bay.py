"""Практикум. Один левый пролёт с окном, торцами балок и краем ската."""

from pathlib import Path
import sys
import numpy as np
from frame import Frame, Mesh, Plane, OAK, STONE, TILE, BOARD, box
from joinery import window


def bay(mesh):
    wall = Plane(mesh, "bay")
    f = Frame(wall, box(-1.85, 0.32, 1.85, 2.77))
    wall.block("base", OAK if mesh.lod == 2 else STONE, -1.85, 1.85, -1.55, 0.32, -0.02, 0.23)
    f.beam("foot", -1.85, 1.85, 0.32, 0.5)
    f.beam("head", -1.85, 1.85, 2.57, 2.77)
    for i, x in enumerate([-1.85, -0.54, 1.65]):
        f.beam(f"post{i}", x, x + 0.2, 0.5, 2.57, True)
    f.brace("leg", box(-1.65, 0.5, -0.54, 2.57), (-0.78, 0.5), (-1.65, 2.20))
    f.beam("sill", -0.34, 1.65, 1, 1.15)
    f.beam("lintel", -0.34, 1.65, 2.33, 2.47)
    f.beam("hole", -0.34, 1.65, 1.15, 2.33, mat=None)
    f.close()
    window(wall, "loom", -0.34, 1.65, 1.15, 2.33, (158, 123))
    if mesh.lod < 2:
        x = -1.85
        for i, b in enumerate(np.linspace(-1.85, 1.65, 6)):
            if i:
                wall.block(f"seal{i}", BOARD, x, b, 2.77, 2.98, 0, 0.2)
            wall.block(f"end{i}", OAK, b, b + 0.2, 2.77, 2.98, -0.31, 1.8, end=True, bevel=0.005)
            x = b + 0.2
        wall.block("deck", BOARD, -1.85, 1.85, 2.98, 3.04, -0.26, 1.8)
    else:
        wall.block("frieze", OAK, -1.85, 1.85, 2.77, 3.04, 0, None)
    wall.block("crown", TILE, -1.91, 1.91, 3.04, 3.12, -0.36, 1.85)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    np.save(folder / "Bay.npy", [3.7, 1.8])
    for lod in range(3):
        mesh = Mesh(lod, "weber")
        bay(mesh)
        mesh.save(folder / f"Bay{lod}.npz")
