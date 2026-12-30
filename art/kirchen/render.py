"""Иллюстрации для обсуждения. Только CPU. Запускать на копии Blender в фоне."""
from math import sin, cos, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from parts import local

bpy.context.window.scene=bpy.data.scenes['St. Johannes | 1513']
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.mkdir(parents=True,exist_ok=True)
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.use_denoising=False
s.cycles.max_bounces=1
s.cycles.diffuse_bounces=1
s.cycles.samples=10
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Paper')
s.world.color=(.68,.74,.83)
s.render.threads_mode='FIXED'
s.render.threads=4
sun=bpy.data.lights.new('Wash','SUN')
sun.energy=2.2
sun.angle=.16
lamp=bpy.data.objects.new('Wash',sun)
s.collection.objects.link(lamp)
lamp.rotation_euler=Vector((.35,.67,-1)).to_track_quat('-Z','Y').to_euler()
# Временный шейдер выводит цвета частей, сцена с ним не сохраняется.
bounce=bpy.data.lights.new('Bounce','SUN')
bounce.energy=1.05
bounce.angle=.35
fill=bpy.data.objects.new('Bounce',bounce)
s.collection.objects.link(fill)
fill.rotation_euler=Vector((-.9,-.08,-1)).to_track_quat('-Z','Y').to_euler()
mat=bpy.data.materials.new('Viewport')
mat.use_nodes=True
tree=mat.node_tree
info=tree.nodes.new('ShaderNodeObjectInfo')
shade=tree.nodes.new('ShaderNodeBsdfDiffuse')
tree.links.new(info.outputs['Color'],shade.inputs['Color'])
tree.links.new(shade.outputs[0],tree.nodes.get('Material Output').inputs[0])
for ob in s.objects:
    if ob.type=='MESH':ob.data.materials.append(mat)
cam=s.camera
cam.animation_data_clear()
cam.data.animation_data_clear()
base=[o for o in s.objects if o.type=='MESH']


def show(name,target,eye,width,w,h,include=None,frame=1,persp=False,aux=False):
    s.frame_set(frame)
    for o in base:
        o.hide_render=not include(o) if include else False
    for col in bpy.data.collections:
        if col.name.startswith(('COL_18','COL_19')):
            col.hide_render=not aux
            col.hide_viewport=not aux
    cam.data.type='PERSP' if persp else 'ORTHO'
    cam.location=local(eye) if persp else local(target)+Vector(eye).normalized()*180
    cam.rotation_euler=(local(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if persp:cam.data.lens=width
    else:cam.data.ortho_scale=width
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


for view in args[1:]:
    if view=='whole':
        show('whole',(23,0,19),(49,-103,42),72,1640,1300)
    elif view=='south':
        show('south',(18.3,-9.6,4.52),(14,-25,2.1),34,1340,940,persp=True)
    elif view=='roof':
        show('roof',(24.1,0,19.7),(-64,-59,28),20,1450,980,
             lambda o:o['part'].startswith(('09','10')) and o.location.x>11)
    elif view=='bell':
        show('bell',(34.55,-7.5,33.6),(55,-90,26),14.45,1190,1000,
             lambda o:o['part'].startswith('14'))
    elif view=='explode':
        show('explode',(23,0,17),(49,-103,42),143,2000,2060,frame=61,aux=True)
    elif view=='move':
        s.cycles.samples=2
        for i in range(12):
            a=radians(i*30)
            show(f'orbit{i:02}',(23,0,15),(sin(a),-cos(a),.30),78,420,336)
    else:
        raise ValueError(view)
