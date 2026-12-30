from pathlib import Path
import bpy, sys, numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "konstruktor"))
import importlib.util

spec = importlib.util.spec_from_file_location("builder", Path(sys.path[0]) / "export.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
out = Path(sys.argv[-1])


def add(part, label):
    obj = bpy.data.objects.new(label, builder.mesh(part, label))
    bpy.context.scene.collection.objects.link(obj)
    obj["piece"] = True
    smooth = np.isin(part["part"], ["Jugs"])
    if np.any(smooth):
        obj.data.polygons.foreach_set("use_smooth", smooth)
    return obj


def write(label):
    import struct, json

    bpy.ops.export_scene.gltf(
        filepath=str(out / (label + ".glb")),
        export_format="GLB",
        export_materials="VIEWPORT",
        export_vertex_color="ACTIVE",
        export_tangents=True,
        export_extras=True,
        export_animations=False,
    )
    with (out / (label + ".glb")).open("rb") as f:
        f.seek(12)
        size = struct.unpack("<I", f.read(4))[0]
        f.read(4)
        doc = json.loads(f.read(size))
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                assert {"TANGENT", "COLOR_0", "TEXCOORD_0", "TEXCOORD_1"} <= set(prim["attributes"])


for label in ["Turn", "Rope"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in range(3):
        add(dict(np.load(out / f"{label}{i}.npz")), f"SM_{label}_LOD{i}")
    write(label)

import json

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
catalog = json.loads((out / "teile.json").read_text())
for i in range(3):
    kit = dict(np.load(out / f"kit{i}.npz"))
    for j, (name, row) in enumerate(catalog.items()):
        mask = kit["part"] == name
        if not mask.any():
            continue
        data = {k: v[mask] for k, v in kit.items()}
        data["xyz"][:, :, 0] -= row["centre"]
        data["xyz"][:, :, 2] -= row["base"]
        obj = add(data, f"SM_Teile_{name}_LOD{i}")
        obj.location = ((j % 6) * 3.54, (j // 6) * 3, 0)
        obj.hide_render = bool(i)
        obj.hide_viewport = bool(i)
        assert len(obj.data.polygons) == row["triangles"][i]
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Teile.blend"), compress=True)
for obj in list(scene.objects):
    if not obj.name.endswith("_LOD0"):
        bpy.data.objects.remove(obj, do_unlink=True)
write("Teile")
