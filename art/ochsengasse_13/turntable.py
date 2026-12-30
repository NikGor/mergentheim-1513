"""Neutral studio rotation for checking the mesh independently of the street."""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1 :]
destination = Path(args[0]).resolve()
count = int(args[1]) if len(args) > 1 else 144
s = bpy.context.scene
for c in s.collection.children:
    if c.name.startswith(("COL_08", "COL_09")):
        c.hide_render = True
bpy.data.objects["SM_Shavings"].hide_render = True
for obj in bpy.data.collections["COL_05_Infill"].objects:
    axis = 0 if obj.name.startswith(("SM_West", "SM_East")) else 1
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal[axis]) > 0.94
s.render.engine = "BLENDER_WORKBENCH"
s.display.shading.color_type = "MATERIAL"
s.display.shading.light = "STUDIO"
s.display.shading.show_cavity = True
s.display.shading.cavity_type = "BOTH"
s.display.shading.cavity_ridge_factor = 0.77
s.display.shading.cavity_valley_factor = 1.4
s.display.shading.curvature_ridge_factor = 0.55
s.display.shading.curvature_valley_factor = 1.3
s.display.shading.show_shadows = True
s.display.shading.background_type = "WORLD"
s.display.shading.show_specular_highlight = False
s.world.color = (0.277, 0.305, 0.341)
s.display.render_aa = "8"
s.view_settings.exposure = 0.81
s.render.resolution_x, s.render.resolution_y = 1080, 960
s.render.resolution_percentage = 100
s.render.fps = 24
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 20.57
s.camera.data.shift_y = 0
s.frame_start, s.frame_end = 1, count
for i in range(count):
    t = tau * i / count
    center = Vector((0, 6.14, 5.46))
    eye = center + Vector((26 * sin(t), -26 * cos(t), 6.35 + 4.861 * sin(t) ** 2))
    s.camera.location = eye
    s.camera.rotation_euler = (center - eye).to_track_quat("-Z", "Y").to_euler()
    s.camera.keyframe_insert(data_path="location", frame=i + 1)
    s.camera.keyframe_insert(data_path="rotation_euler", frame=i + 1)
s.render.filepath = str(destination / "spin_")
bpy.ops.render.render(animation=True)
