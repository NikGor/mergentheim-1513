"""Two consecutive passes at 24 fps. Geometry only. Unmodified source file."""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from shoot import isolate

s = bpy.context.scene
destination = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
for c in s.collection.children:
    if c.name.startswith(("COL_08", "COL_09")):
        c.hide_render = True
bpy.data.objects["SM_Shavings"].hide_render = True
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.color_type = "MATERIAL"
sh.light = "STUDIO"
sh.show_shadows = True
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.cavity_ridge_factor = 0.58
sh.cavity_valley_factor = 1.36
sh.curvature_ridge_factor = 0.45
sh.curvature_valley_factor = 1.18
sh.background_type = "WORLD"
sh.show_specular_highlight = False
s.world.color = (0.388, 0.381, 0.36)
s.display.render_aa = "5"
s.view_settings.exposure = 0.776
s.render.resolution_x, s.render.resolution_y = 1280, 1080
s.render.resolution_percentage = 100
s.render.fps = 24
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 22.56
s.camera.data.shift_y = 0
s.render.filepath = str(destination / "frame_")
center = Vector((0, 6.27, 5.96))
for pass_no in (0, 1):
    if pass_no:
        isolate("OpenHouse")
        sh.show_shadows = False
        s.view_settings.exposure = 1.03
    s.frame_start, s.frame_end = [(1, 144), (145, 240)][pass_no]
    for i in range(s.frame_start, s.frame_end + 1):
        a = (i - s.frame_start) / (s.frame_end - s.frame_start)
        ease = a * a * (3 - 2 * a)
        t = 0.514 + tau * a if pass_no == 0 else 0.514 + 1.926 * ease
        eye = center + Vector((26 * sin(t), -26 * cos(t), 6.59 + 6.6 * sin(t) ** 2))
        s.camera.location = eye
        s.camera.rotation_euler = (center - eye).to_track_quat("-Z", "Y").to_euler()
        s.camera.keyframe_insert(data_path="location", frame=i)
        s.camera.keyframe_insert(data_path="rotation_euler", frame=i)
    bpy.ops.render.render(animation=True)
