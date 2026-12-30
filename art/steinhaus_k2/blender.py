"""Исходник K2 с отдельным плотницким разрезом и три уровня для Godot."""

import sys, json
from mathutils import Matrix
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "buergerhaeuser/konstruktor"))
from export import mesh, asset

folder = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = "Johanniter"
scene.unit_settings.system = "METRIC"
with np.load(folder / "K2.npz") as parts:
    for key in np.unique(parts["part"]):
        name = f"Study_{key}" if key in ("Truss", "Loft", "Floor") else f"SM_Johanniter_{key}_LOD0"
        subset = {k: parts[k][parts["part"] == key] for k in parts.files}
        # Две одинаковые постели с противоположной ориентацией внутри массива.
        points, indices = np.unique(subset["xyz"].reshape(-1, 3), axis=0, return_inverse=True)
        triangles = indices.reshape(-1, 3)
        _, ids, count = np.unique(
            np.sort(triangles, axis=1), axis=0, return_inverse=True, return_counts=True
        )
        keep = count[ids.ravel()] == 1
        assert count.max() <= 2
        if not keep.all():
            internal = triangles[~keep][np.argsort(ids.ravel()[~keep])]
            wind = np.sign(np.prod(internal - np.roll(internal, 1, axis=1), axis=1))
            assert np.all(wind[::2] * wind[1::2] < 0)
            print("Internal", key, len(internal))
            subset = {k: v[keep] for k, v in subset.items()}
        ob = bpy.data.objects.new(name, mesh(subset, name))
        scene.collection.objects.link(ob)
for lod in (1, 2):
    name = f"SM_Johanniter_Shell_LOD{lod}"
    with np.load(folder / f"K2_{lod}.npz") as parts:
        obj = bpy.data.objects.new(name, mesh(parts, name))
    scene.collection.objects.link(obj)
    obj.hide_set(True)
    obj.hide_render = True
data = bpy.data.meshes.new("Courtyard")
# Совпадающие координаты замкнутых тел используют общие вершины.
pts, ids = np.unique(np.load(folder / "collision.npy").reshape(-1, 3), axis=0, return_inverse=True)
data.from_pydata(pts.tolist(), [], ids.reshape(-1, 3).tolist())
assert not data.validate(verbose=True)
col = bpy.data.objects.new("COL_Johanniter", data)
scene.collection.objects.link(col)
col.display_type = "WIRE"
col.hide_render = True
col.hide_set(True)
# Продольная ось из чертежа становится X, в игре наружу по +Z.
rot = Matrix(np.load(folder / "align.npy").T.tolist()).to_4x4()
for ob in scene.objects:
    ob.data.transform(rot)
    ob.data.update()
spec = json.loads(Path(__file__).with_name("city.json").read_text())
anchor = bpy.data.objects.new(spec["anchors"][0], None)
scene.collection.objects.link(anchor)
anchor.empty_display_type = "ARROWS"
anchor.empty_display_size = 0.34
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Johanniter.blend"), compress=True)
sys.argv[-2:] = [
    str(folder / "Johanniter.glb"),
    json.dumps(
        dict(asset=spec["asset"], kind=spec["kind"], anchors=spec["anchors"], freeze=True, city=True)
    ),
]
asset.main()
