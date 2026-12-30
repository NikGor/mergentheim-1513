"""Читает только ближний уровень соседей. Сохраняет геометрию в местных осях для серой пробы."""

from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dimensions as dim


def source(path):
    with bpy.data.libraries.load(str(path), link=False) as (available, load):
        load.objects = [
            name for name in available.objects if name.startswith("SM_") and name.endswith("_LOD0")
        ]
    for obj in load.objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        xyz = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", xyz)
        indices = np.empty(len(mesh.loop_triangles) * 3, dtype="i")
        mesh.loop_triangles.foreach_get("vertices", indices)
        yield (
            obj,
            xyz.reshape(-1, 3) @ np.asarray(obj.matrix_world)[:3, :3].T + np.asarray(obj.matrix_world)[:3, 3],
            indices.reshape(-1, 3),
        )


folder = Path(sys.argv[-1])
for key in ["Axle", "Reiff"]:
    row = dim.neighbour(key)
    bank = []
    for obj, xyz, faces in source(dim.ROOT / row["source"]):
        pts = dim.local(xyz, row)
        bank.append(pts[faces])
    geom = np.concatenate(bank)
    print(key, len(geom), geom.min((0, 1)), geom.max((0, 1)))
    np.save(folder / (key + ".npy"), geom.astype("f"))
for obj, xyz, faces in source(dim.ROOT / "art/strassen/Ochsengasse.blend"):
    if obj.name != "SM_Ochsengasse_ground_LOD0":
        continue
    xyz[:, 1] *= -1
    pts = np.column_stack(((xyz[:, :2] - dim.P[:2]) @ dim.UV, xyz[:, 2] - dim.P[2]))
    xyz = pts[faces]
    strip = xyz[
        (xyz[:, :, 0].min(1) < 27)
        & (xyz[:, :, 0].max(1) > -27)
        & (xyz[:, :, 1].min(1) < 18)
        & (xyz[:, :, 1].max(1) > -20)
    ]
    print(obj.name, len(strip))
    np.save(folder / "Lane.npy", strip.astype("f"))
