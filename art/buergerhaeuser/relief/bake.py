"""Общий экспорт с двумя прежними местами встречи на ступени бондаря."""

from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "konstruktor"))
import export

sys.path.insert(0, str(Path(__file__).resolve().parent))

standard = export.write_plot


def write(folder, label):
    if label in ("Bowl", "Brine"):
        import json
        from pottery import dress

        dress(bpy.context.scene, json.loads((folder / (label + ".json")).read_text()))
    if label in ("BurgAcht", "Posthof", "Butcher", "Reiff", "Quill", "Chisel", "Bore", "Collar", "Smithy", "Wright", "Vintner", "Brewer", "Tanner", "Weaver", "Carpenter", "Midwife", "Greta", "Kin", "Escort", "Steam", "Receiver", "Factor", "Suetzel", "Wagoner", "Bakehouse"):
        import json

        spec = json.loads((folder / (label + ".json")).read_text())
        obj = bpy.data.objects.new(spec["anchors"][0], None)
        obj.location = (spec["offset"], -0.37, spec["step"])
        bpy.context.scene.collection.objects.link(obj)
    if label in ("Smithy","Bakehouse","Brewer","Steam"):
        port = bpy.data.objects.new(spec["anchors"][1], None)
        port.location = spec["flue"]
        bpy.context.scene.collection.objects.link(port)
    if label == "BurgAcht":
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "materials"))
        from madder import shade_wool
        for obj in bpy.context.scene.objects:
            if obj.type != "MESH" or not obj.name.endswith("_LOD0"):
                continue
            shade_wool(obj.data)
            for face in obj.data.polygons:
                mat = obj.data.materials[face.material_index].name
                if mat == "MAT_Sackcloth" or (mat == "MAT_Sign" and abs(face.normal.x) < .7):
                    face.use_smooth = True
    if label in ("Weaver", "Midwife", "Kin"):
        for obj in bpy.context.scene.objects:
            if obj.type != "MESH" or not obj.name.startswith(f"SM_{label}_LOD"):
                continue
            for face in obj.data.polygons:
                if obj.data.materials[face.material_index].name in ("MAT_Sign", "MAT_Sackcloth"):
                    face.use_smooth = True
    if label == "Cooper":
        for name, x in [("cooper", 1.35), ("hero_home", 1.92)]:
            obj = bpy.data.objects.new("ANCHOR_place__" + name, None)
            obj.location = (x, -0.37, 0.076)
            bpy.context.scene.collection.objects.link(obj)
    standard(folder, label)


export.write_plot = write
out, *names = sys.argv[sys.argv.index("--") + 1 :]
out = Path(out)
for key in names:
    export.build(out, key, np.load(out / (key + ".npy")))
