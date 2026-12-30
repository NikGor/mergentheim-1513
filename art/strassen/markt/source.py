"""Исходник для штатного экспорта terrain, земля и ходовая оболочка."""

from pathlib import Path
import os

import bpy
import numpy as np

here = Path(__file__).resolve().parent
cache = Path.home() / ".cache/hohenlohe1380/work/strassen/markt"


def materialize(scene, asset, source):
    scene.name = asset
    scene.unit_settings.system = "METRIC"
    data = np.load(cache / (source + ".npz"))
    meshes = [("SM_" + asset + "_LOD0", [k for k in data.files if k != "COL"])]
    if "COL" in data:
        meshes.append(("COL_" + asset, ["COL"]))
    for name, keys in meshes:
        rows = np.concatenate([data[k] for k in keys])
        loop = rows.reshape(-1, 11)
        pts, idx = np.unique(loop[:, :3] * [1, -1, 1], axis=0, return_inverse=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(pts.tolist(), [], idx.reshape(-1, 3).tolist())
        assert not mesh.validate(), name
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        if name.startswith("COL_"):
            obj.display_type = "WIRE"
            obj.hide_render = True
            continue
        for k in keys:
            mesh.materials.append(bpy.data.materials.get("MAT_" + k) or bpy.data.materials.new("MAT_" + k))
        mesh.polygons.foreach_set(
            "material_index", np.repeat(np.arange(len(keys)), [len(data[k]) for k in keys]).astype(np.int32)
        )
        mesh.polygons.foreach_set(
            "use_smooth",
            np.repeat([k in ("Earth", "Limestone") for k in keys], [len(data[k]) for k in keys]),
        )
        for attr, i in [("UVMap", 3), ("Piece", 9)]:
            layer = mesh.uv_layers.new(name=attr)
            layer.data.foreach_set("uv", np.ascontiguousarray(loop[:, i : i + 2], np.float32).ravel())
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        wear = mesh.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
        wear.data.foreach_set("color", np.ascontiguousarray(loop[:, 5:9], np.float32).ravel())
        mesh.color_attributes.active_color = wear
        mesh.update()


if __name__ == "__main__":
    here = Path(os.getenv("MARKT_OUTPUT", here))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materialize(bpy.context.scene, "Marktplatz", "markt")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(here / "Marktplatz.blend"), compress=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    materialize(bpy.context.scene, "MarktOst", "ost")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(here / "MarktOst.blend"), compress=True)
