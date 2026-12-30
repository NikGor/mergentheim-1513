"""Сохраняет только чистую форму дома. Улица и эскизы двора остаются в просмотровой сцене."""

from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

folder = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = "Berlichingen"
scene.unit_settings.system = "METRIC"


def add(name, tri):
    data = bpy.data.meshes.new(name)
    pts, idx = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    data.from_pydata(pts.tolist(), [], idx.reshape(-1, 3).tolist())
    assert not data.validate(verbose=True), name
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


data = np.load(folder / "forms.npz")
part, mat, xyz = [data[k] for k in ["part", "mat", "xyz"]]
for group in sorted(set(part) - {"Sight"}):
    for surface in np.unique(mat[part == group]):
        label = f"SM_Berlichingen_{group}{surface}_LOD0"
        add(label, xyz[(part == group) & (mat == surface)])
item = bpy.data.objects.new("ANCHOR_place__berlichingen_court", None)
item.empty_display_type = "ARROWS"
item.empty_display_size = 0.33
item.location = (0, 0, 0.247)
scene.collection.objects.link(item)
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Preview.blend"), compress=True)
for k in ["Axle", "Reiff", "Lane"]:
    add(k, np.load(folder / (k + ".npy")))
add("Sight", np.concatenate([xyz[part == "Sight"], np.load(folder / "Well.npy")]))
add(
    "Soil",
    np.array(
        [
            [[-32, -21, -0.105], [32, -21, -0.105], [32, 24, -0.105]],
            [[-32, -21, -0.105], [32, 24, -0.105], [-32, 24, -0.105]],
        ]
    ),
)
bpy.ops.export_scene.gltf(
    filepath=str(folder / "Preview.glb"),
    export_format="GLB",
    export_materials="NONE",
    export_normals=True,
    export_yup=True,
)
