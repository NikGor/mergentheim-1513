"""Контрольный метр. Запуск через run.sh cube."""
import sys
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=1, calc_uvs=False)
obj = bpy.context.object
obj.name = "SM_Probe_Cube"
mesh = obj.data
mesh.materials.append(bpy.data.materials.new("MAT_Oak_Old"))
uv = mesh.uv_layers.new(name="UVMap")
wear = mesh.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
for face in mesh.polygons:
    for i in face.loop_indices:
        x, y, z = (a + .5 for a in mesh.vertices[mesh.loops[i].vertex_index].co)
        uv.data[i].uv = (y if abs(face.normal.x) > .5 else x,
                         y if abs(face.normal.z) > .5 else z)
        wear.data[i].color = (x*.75, y*.5, z*.25, (x + 2*y + 4*z)/7)

piece = mesh.uv_layers.new(name="Piece")
for face in mesh.polygons:
    for i in face.loop_indices:
        piece.data[i].uv = (.83, 4.25 if abs(face.normal.x) > .5 else 2.25)
mesh.uv_layers.active_index = 0

bpy.ops.export_scene.gltf(
    filepath=sys.argv[-1], export_materials="VIEWPORT", export_vertex_color="ACTIVE",
    export_all_vertex_colors=False, export_tangents=True, export_yup=True)
