"""Полупрозрачный фон без шейдеров. Ортографические проекции для assembly.py, осмотр в движении."""
import sys
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import L,D,deck

out=Path(sys.argv[-1])
out.mkdir(parents=True,exist_ok=True)
views={}


def active(n):
    sc=next(c for c in bpy.data.scenes if c.name.startswith(n))
    bpy.context.window.scene=sc
    bpy.context.view_layer.update()
    return sc


def render(sc,name,w,h,samples='8'):
    sc.display.render_aa=samples
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True,scene=sc.name)


def axon(n,direction,width):
    sc=active(n)
    cam=sc.camera
    forward=-Vector(direction).normalized()
    orientation=forward.to_track_quat('-Z','Y')
    cam.rotation_euler=orientation.to_euler()
    proj=orientation.inverted().to_matrix()
    pts=[proj @ (ob.matrix_world @ v.co) for ob in sc.objects if ob.type=='MESH' for v in ob.data.vertices]
    low,high=Vector(np.min(pts,axis=0)),Vector(np.max(pts,axis=0))
    midpoint=(high+low)*.5
    cam.location=orientation @ midpoint-forward*140
    size=high-low
    height=round(width*size.y/size.x)
    scale=max(size.x,size.y)*1.03
    cam.data.ortho_scale=scale
    views[n]=dict(width=width,height=height,scale=scale,center=list(midpoint),matrix=[list(row) for row in proj])
    render(sc,n,width,height)


def walk(n,stops):
    sc=active(n)
    cam=sc.camera
    cam.data.type='PERSP'
    cam.data.lens=25
    sc.render.film_transparent=False
    for j,(start,end) in enumerate(stops):
        cam.location=start
        cam.rotation_euler=(Vector(end)-cam.location).to_track_quat('-Z','Y').to_euler()
        render(sc,f'walk{n}_{j:02}',600,336,'FXAA')


if '--walk' in sys.argv:
    # Рабочие ракурсы на высоте глаз. Не входят в выдачу, видео не пишется.
    seq=[]
    for y in np.linspace(.3,L-1,12):
        h=deck(y)+1.65
        seq.append(((.0,y,h),(.05,y+9,h-.9)))
    for y in np.linspace(20,29,6):
        seq.append(((1.04,y,deck(y,1.04)+1.65),(3.3,24.5,-3.6)))
    walk('01',seq)
    walk('02',[((-.54,y,1.65),(.30,y+5,.75)) for y in np.linspace(-1,D-.7,8)])
else:
    for n,d,w in [('01',(1,-.28,.34),2300), ('02',(1,-.60,.53),840), ('03',(.83,-1.34,1.1),800),
                  ('04',(-1,.43,.33),925), ('05',(1,-.53,.41),1300),
                  ('06',(1,-.52,.60),1180), ('07',(.74,-1,.50),640)]:
        axon(n,d,w)
    (out/'views.json').write_text(json.dumps(views))
