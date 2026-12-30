"""Исходник K6 с отдельным плотницким разрезом и три игровых уровня."""

import sys
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "buergerhaeuser/konstruktor"))
from export import mesh, asset
import json

folder = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = "Tenant"
scene.unit_settings.system = "METRIC"
with np.load(folder / "K6.npz") as parts:
    for key in np.unique(parts["part"]):
        name = f"Study_{key}" if key in ("Truss", "Loft", "Floor") else f"SM_Tenant_{key}_LOD0"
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
    with np.load(folder / f"K6_{lod}.npz") as parts:
        name = f"SM_Tenant_Shell_LOD{lod}"
        ob = bpy.data.objects.new(name, mesh(parts, name))
        scene.collection.objects.link(ob)
        ob.hide_set(True)
        ob.hide_render = True
xy = np.load(folder / "xy.npy")
col = bpy.data.meshes.new("Footprint")
vertices = []
faces = []
counter = [(-2.611, -0.55), (-0.918, -0.55), (-0.918, 0.0), (-2.611, 0.0)]
for loop, lo, hi in [(xy, -1.56, 6.50), (counter, -0.12, 1.005)]:
    first = len(vertices)
    vertices.extend([(x, y, z) for z in (lo, hi) for x, y in loop])
    faces.extend(
        [
            tuple(j + first for j in f)
            for f in [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        ]
    )
col.from_pydata(vertices, [], faces)
ob = bpy.data.objects.new("COL_Tenant", col)
ob.display_type = "WIRE"
ob.hide_render = True
scene.collection.objects.link(ob)
spec = json.loads(Path(__file__).with_name("city.json").read_text())
anchor = bpy.data.objects.new(spec["anchors"][0], None)
scene.collection.objects.link(anchor)
anchor.empty_display_type = "ARROWS"
anchor.empty_display_size = 0.34
vent = bpy.data.objects.new(spec["anchors"][1], None)
vent.location = (-0.104, -0.034, 7.99)
scene.collection.objects.link(vent)
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Tenant.blend"), compress=True)
sys.argv[-2:] = [
    str(folder / "game/Tenant.glb"),
    json.dumps(
        dict(asset=spec["asset"], kind=spec["kind"], anchors=spec["anchors"], freeze=True, city=True)
    ),
]
asset.main()
