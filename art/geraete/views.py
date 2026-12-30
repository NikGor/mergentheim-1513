"""Плоские цвета Workbench. Пишет только временные слои для иллюстраций."""
from pathlib import Path
import sys
import bpy
import json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
out.mkdir(exist_ok=True,parents=True)
for scene in sorted(bpy.data.scenes,key=lambda x:x.name):
    if scene.name.startswith('00_'):
        continue
    stem=scene.name.split('_')[1]
    if len(args)>1 and stem not in args[1:]:
        continue
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    w,h=scene.render.resolution_x,scene.render.resolution_y
    centers={}
    for o in scene.objects:
        if o.type=='MESH':
            point=o.matrix_world@(sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices))
            p=world_to_camera_view(scene,scene.camera,point)
            centers[o.name]=[round(w*p.x,1),round(h*(1-p.y),1)]
    (out/(stem+'.json')).write_text(json.dumps(centers))
    scene.render.filepath=str((out/(stem+'.png')).resolve())
    bpy.ops.render.render(scene=scene.name,write_still=True)

if len(args)==1 or 'Patch' in args[1:]:
    from math import radians,cos,sin
    from mathutils import Matrix
    sc=bpy.data.scenes['01_Wagon']
    bpy.context.window.scene=sc
    part=sc.objects['SM_Wagon_NearRear_Shoe_01']
    for o in sc.objects:
        o.hide_render=o.type=='MESH' and o!=part
    a=radians(105)
    normal=Vector((cos(a),-.69,sin(a))).normalized()
    right=Vector((sin(a),0,-cos(a)))
    up=normal.cross(right)
    cam=sc.camera
    cam.rotation_euler=Matrix((right,up,normal)).transposed().to_euler()
    cam.location=part.location+Vector((cos(a),0,sin(a)))*.57+normal*5
    cam.data.ortho_scale=.71
    sc.render.resolution_x,sc.render.resolution_y=1180,380
    sc.render.filepath=str((out/'Patch.png').resolve())
    bpy.ops.render.render(scene=sc.name,write_still=True)
