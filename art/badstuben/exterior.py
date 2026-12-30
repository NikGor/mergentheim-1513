"""Добавить игровой экстерьер к двум сценам остова в рабочей копии Blender."""

from pathlib import Path
import json, sys, bpy, numpy as np
from mathutils import Matrix

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "buergerhaeuser/konstruktor"))
sys.path.insert(0, str(here))
from layout import UPPER as b, ROOT
from export import mesh, masonry, export_plot
import export

out = Path(sys.argv[-1])
if out.resolve().is_relative_to(ROOT):
    raise ValueError("Рабочая копия вне проекта")
spec = json.loads((out / "Oberbad.json").read_text())
scene = bpy.data.scenes.get("03_Game")
if scene:
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.scenes.remove(scene)
scene = bpy.data.scenes.new("03_Game")
bpy.context.window.scene = scene
for lod in range(3):
    with np.load(out / f"Oberbad{lod}.npz") as arrays:
        data = dict(arrays)
    for part in np.unique(data["part"]):
        label = f"SM_Oberbad_{part}_LOD{lod}"
        subset = {k: v[data["part"] == part] for k, v in data.items()}
        ob = bpy.data.objects.new(label, mesh(subset, label))
        scene.collection.objects.link(ob)
        ob.hide_viewport = ob.hide_render = bool(lod)
        masonry(ob.data)

# Встроенные предметы используются без собственных якорей и анимации.
things = [("Barrel", spec["barrel"]), ("Basin", [b.main[0], -0.737, 2.425])]
with bpy.data.libraries.load(str(ROOT / "art/geraete/Geraete.blend"), link=False) as (src, dst):
    dst.objects = [f"SM_{name}_LOD{lod}" for name, _ in things for lod in (0, 1)]
for obj in dst.objects:
    assert obj
    name, lod = obj.name.split("_")[1:]
    obj.parent = None
    obj.matrix_world = Matrix.Translation(dict(things)[name])
    obj.name = "SM_Oberbad_" + name + "_" + lod
    obj.data.uv_layers.active_index = 0
    obj.data.uv_layers[0].name = "Metres"
    for j, mat in enumerate(obj.data.materials):
        obj.data.materials[j] = bpy.data.materials[mat.name.split(".")[0]]
    if name == "Basin" and lod == "LOD0":
        # Вывеска F. Внутренность и плоский венчик покрыты золотистой краской
        # с непрозрачного участка росписи короны. Изнанка и крючок железные.
        data = obj.data
        paint = bpy.data.materials.get("MAT_Sign") or bpy.data.materials.new("MAT_Sign")
        data.materials.append(paint)
        uv = data.uv_layers[0].data
        for face in data.polygons:
            if face.normal.y > -0.11 or face.center.z > 0.51:
                continue
            if data.materials[face.material_index].name != "MAT_Iron":
                continue
            face.material_index = len(data.materials) - 1
            for i in face.loop_indices:
                x, y, z = data.vertices[data.loops[i].vertex_index].co
                uv[i].uv = ((1453 + 149 * x) / 2048, 1.0 - (667 - 86 * (z - 0.252)) / 2048)
                data.color_attributes["Wear"].data[i].color = (0.0, min(0.55, 0.21 + z * 0.44), 0.0, 0.78)
    scene.collection.objects.link(obj)
    obj.hide_viewport = obj.hide_render = lod == "LOD1"
    if lod == "LOD0":
        obj.hide_set(False)
anchor = bpy.data.objects.new("ANCHOR_place__barber_surgeon", None)
scene.collection.objects.link(anchor)
anchor.location = (b.main[0], -0.36, -0.066)


def save(folder, key):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (key + ".blend")), compress=True)


export.write_plot = save
r = b.width * 0.5
export_plot(out, b.key, np.array([[-r, 0], [r, 0], [r, b.depth], [-r, b.depth]]))
