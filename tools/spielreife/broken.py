"""По одному дефекту на копию пробы. Проверка должна отказаться по ожидаемой причине."""
import json
from pathlib import Path
import runpy
import sys
import bpy

src = bpy.data.filepath
dest = Path(src).with_name("rejected.glb")
spec = dict(asset="Probe", kind="house", anchors=["ANCHOR_place__cooper"])
for case,message in [
    ("budget","превышен бюджет треугольников"), ("material","неизвестный материал"),
    ("wear","нужен активный Wear"), ("offset","Привязка COL"), ("collision","Нет коллизии"),
    ("open","замкнутой"), ("anchor","Нет якорей")
]:
    bpy.ops.wm.open_mainfile(filepath=src)
    objects = bpy.data.objects
    hull = objects["COL_Probe"]
    obj = objects["SM_Probe_Main_LOD0"]
    if case == "budget":
        extra = obj.copy()
        extra.name = "SM_Probe_Extra_LOD0"
        bpy.context.scene.collection.objects.link(extra)
    elif case == "material":
        obj.data.materials[0].name = "MAT_Unknown"
    elif case == "wear":
        obj.data.color_attributes.remove(obj.data.color_attributes["Wear"])
    elif case == "offset":
        hull.location.x += 1
    elif case == "collision":
        hull.name = "wrong_name"
    elif case == "open":
        import bmesh
        mesh = bmesh.new()
        mesh.from_mesh(hull.data)
        mesh.faces.ensure_lookup_table()
        mesh.faces.remove(mesh.faces[0])
        mesh.to_mesh(hull.data)
        mesh.free()
    elif case == "anchor":
        objects["ANCHOR_place__cooper"].name = "wrong_name"
    sys.argv = ["asset.py", "--", str(dest), json.dumps(spec)]
    try:
        runpy.run_path(str(Path(__file__).with_name("asset.py")),run_name="__main__")
    except ValueError as exc:
        if message not in str(exc):
            raise
        print("Отказ", case, str(exc))
    else:
        raise AssertionError(f"Дефект {case} не распознан")
print("Отклонены семь дефектов")
