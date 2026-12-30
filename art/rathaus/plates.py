"""Два ортогональных вида для листа. Не меняет сохранённый .blend."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index("--")+1:]
out = Path(args[0]).resolve()
out.mkdir(parents=True,exist_ok=True)


def view(scene,name):
    scene.render.filepath = str(out/(name+".png"))
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True,scene=scene.name)


exploded = bpy.data.scenes["02_Assembly"]
building = bpy.data.scenes["01_Frame"]
view(exploded,"layers")
view(building,"whole")
# Координаты выносок берём с той же камеры.
anchors = {}
for obj in exploded.objects:
    if obj.type=='MESH':
        p = world_to_camera_view(exploded,exploded.camera,obj.matrix_world.translation)
        anchors[obj["part"]] = [round(p.x*exploded.render.resolution_x,3),
                                round((1-p.y)*exploded.render.resolution_y,3)]
(out/"anchors.json").write_text(json.dumps(anchors))
if "--orbit" in args:
    # Малые рабочие пробы для осмотра, в поставку не входят.
    sc = building
    cam = sc.camera
    sc.render.resolution_x,sc.render.resolution_y = 600,560
    sc.display.render_aa = "FXAA"
    cam.data.ortho_scale = 32
    target = Vector((0,10,7.7))
    for i in range(8):
        angle = math.radians(7+45*i)
        cam.location = target+Vector((35*math.sin(angle),-35*math.cos(angle),9))
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        view(sc,f"orbit{i}")
    cam.data.type = 'PERSP'
    cam.data.lens = 24
    for i,(x,y) in enumerate([(6,-12),(0,-6),(-4.78,-2),(-4.78,.5)]):
        cam.location = Vector((x,y,1.65))
        aim = Vector((x*.65,7,3.8))
        cam.rotation_euler = (aim-cam.location).to_track_quat('-Z','Y').to_euler()
        view(sc,f"eye{i}")
