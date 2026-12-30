"""Настил в локальных координатах и западная земля в координатах города."""

import sys
from pathlib import Path
import bpy
import bmesh

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "markt"))
from source import materialize

bpy.ops.wm.read_factory_settings(use_empty=True)
materialize(bpy.context.scene, "OchsenWest", "OchsenWest")
materialize(bpy.data.scenes.new("JohanniterUfer"), "JohanniterUfer", "JohanniterUfer")
materialize(bpy.data.scenes.new("OchsenKies"), "OchsenKies", "OchsenKies")
scene = bpy.data.scenes.new("JohanniterSteg")
materialize(scene, "JohanniterSteg", "JohanniterSteg")
for level in (1, 2):
    key = "Steg" + str(level)
    materialize(scene, key, key)
    scene.objects["SM_" + key + "_LOD0"].name = "SM_JohanniterSteg_LOD" + str(level)
scene.name = "JohanniterSteg"
for obj in scene.objects:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(here / "Anschluss.blend"), compress=True)
