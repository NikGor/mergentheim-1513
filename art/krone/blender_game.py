"""Сборка рыночного корпуса «Короны» из узлов конструктора."""

import json
from pathlib import Path
import sys
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "buergerhaeuser/konstruktor"))
from export import mesh, asset

folder = Path(sys.argv[-1])


def save(row):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    label = row["asset"]
    scene.name = label
    scene.unit_settings.system = "METRIC"
    with np.load(folder / (label + ".npz")) as parts:
        for part in np.unique(parts["part"]):
            name = f"SM_{label}_{part}_LOD0"
            bundle = {key: parts[key][parts["part"] == part] for key in parts.files}
            obj = bpy.data.objects.new(name, mesh(bundle, name))
            scene.collection.objects.link(obj)
    for lod in (1, 2):
        name = f"SM_{label}_Shell_LOD{lod}"
        with np.load(folder / f"{label}_{lod}.npz") as arrays:
            obj = bpy.data.objects.new(name, mesh(arrays, name))
        scene.collection.objects.link(obj)
        obj.hide_render = True
        obj.hide_set(True)
    data = bpy.data.meshes.new("Footprint")
    pts, idx = np.unique(np.load(folder / (label + "_col.npy")).reshape(-1, 3), axis=0, return_inverse=True)
    data.from_pydata(pts.tolist(), [], idx.reshape(-1, 3).tolist())
    assert not data.validate(verbose=True)
    ob = bpy.data.objects.new("COL_" + label, data)
    scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    ob.hide_set(True)
    item = row
    for key in item["anchors"]:
        anchor = bpy.data.objects.new(key, None)
        scene.collection.objects.link(anchor)
        anchor.empty_display_type = "ARROWS"
        anchor.empty_display_size = 0.34
        anchor.location = (0, 0, 0.059)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (label + ".blend")), compress=True)
    sys.argv[-2:] = [
        str(folder / (label + ".glb")),
        json.dumps(dict(asset=label, kind=item["kind"], anchors=item["anchors"], freeze=True, city=True)),
    ]
    asset.main()


rows = json.loads((HERE / "city.json").read_text())["items"]
save(rows[1] if (folder / "KroneHof.npz").is_file() else rows[0])
