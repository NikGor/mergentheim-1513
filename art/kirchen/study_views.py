"""Технические проекции из разборочной сцены. Только через tools/gpu.sh."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
folder,dest=map(lambda a:Path(a).resolve(),sys.argv[-2:])
sys.path[:0]=[str(folder),str(HERE)]
import setting as c
from campus import TEMP,look

dest.mkdir(exist_ok=True,parents=True)
s=bpy.data.scenes[c.ID+' | 1513']
bpy.context.window.scene=s
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.max_bounces=1
s.cycles.diffuse_bounces=1
s.cycles.use_denoising=False
s.cycles.samples=7
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=91
s.render.resolution_percentage=100
s.render.film_transparent=False
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Paper')
s.world.color=(.944,.943,.915)
s.render.threads_mode='FIXED'
s.render.threads=4
mat=bpy.data.materials.new('Temporary body tint')
mat.use_nodes=True
t=mat.node_tree
info=t.nodes.new('ShaderNodeObjectInfo')
shade=t.nodes.new('ShaderNodeBsdfDiffuse')
t.links.new(info.outputs['Color'],shade.inputs['Color'])
t.links.new(shade.outputs[0],t.nodes.get('Material Output').inputs[0])
base=[o for o in s.objects if o.type=='MESH']
for o in base:o.data.materials.append(mat)
for name,energy,d in [('Day',2.52,(.46,-.8,-1.)),('Sky',.82,(-.84,.21,-.57))]:
    sun=bpy.data.lights.new(name,'SUN')
    sun.energy=energy
    sun.angle=.15
    ob=bpy.data.objects.new(name,sun)
    s.collection.objects.link(ob)
    ob.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler()


def shot(name,frame,display=None):
    s.frame_set(frame)
    if display:
        for o in base:o.hide_render=not display(o)
    s.render.filepath=str(dest/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)


shot('exploded',61)
shot('whole',1)
s.camera.data.animation_data_clear()
if c.ID=='Dominikaner':
    look(c,(26,-8,6),(-58,-62,45),88)
    shot('inside',1,lambda o:o['part'][:2] in ('01','02','03','04','05','07','08','09'))
    look(c,(39,0,9),(20,-62,39),39)
    shot('ribs',1,lambda o:o['part'][:2]=='04')
else:
    look(c,(20,-14,3.8),(63,-20,38),56)
    shot('inside',1,lambda o:o['part'][:2] not in ('09','10','11','12'))
    look(c,(18,-12,3),(41,50,24),17)
    shot('ribs',1,lambda o:o['part'][:2] in ('06','07','08'))
