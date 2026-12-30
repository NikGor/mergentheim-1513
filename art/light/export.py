"""Read-only .blend inputs. Export one visible LOD to a private Godot project."""
from pathlib import Path
import json
import struct
import sys
import bmesh
import bpy

ART = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[-1]).resolve()
if not (OUT / ".surface-preview").is_file():
    raise ValueError("use run.py")


def export(source, target, groups):
    bpy.ops.wm.open_mainfile(filepath=str(ART / source), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    for group in groups:
        col = bpy.data.collections[group]
        col.hide_viewport = False
        bpy.context.view_layer.update()
        for obj in col.objects:
            if obj.type == "MESH":
                if target == "gate" and not obj.name.startswith("SM_Hadertor_"):
                    continue
                mesh = obj.data
                if any(len(p.vertices) > 4 for p in mesh.polygons):
                    bm = bmesh.new()
                    bm.from_mesh(mesh)
                    bmesh.ops.triangulate(bm, faces=[p for p in bm.faces if len(p.verts) > 4])
                    bm.to_mesh(mesh)
                    bm.free()
                if "Wear" not in mesh.color_attributes:
                    raise ValueError(obj.name)
                mesh.color_attributes.active_color = mesh.color_attributes["Wear"]
            obj.hide_set(False)
            obj.select_set(True)
    out = OUT / (target + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=str(out), export_animations=False, use_selection=True,
        export_materials="VIEWPORT", export_vertex_color="ACTIVE",
        export_all_vertex_colors=False, export_tangents=True, export_yup=True)
    with out.open("rb") as stream:
        n = struct.unpack_from("<I", stream.read(20), 12)[0]
        data = json.loads(stream.read(n))
    count = 0
    for mesh in data["meshes"]:
        for p in mesh["primitives"]:
            for key in ("TEXCOORD_0", "TANGENT", "COLOR_0"):
                if key not in p["attributes"]:
                    raise ValueError((mesh["name"], key))
            count += 1
    print(target, count, "primitives", [ob["name"] for ob in data["nodes"]][:12])


if "--wall-only" not in sys.argv:
    export("haeuser/Ochsengasse.blend", "street", ["Street", "LOD0"])
    houses = {ob.name: [ob["replace"], (ob["seed"] % 17 - 8) / 8]
              for ob in bpy.data.collections["Street"].objects if "replace" in ob}
    (OUT / "houses.json").write_text(json.dumps(houses))
    export("stadtbefestigung/Hadertor.blend", "gate", ["LOD0"])
export("materials/Wall.blend", "wall", ["Wall_Used"])
print("PASS exports")
