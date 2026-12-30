"""Макеты для сравнения пропорций. Запуск Blender -b -P study.py -- вне_проекта."""
import bpy,bmesh,sys
from math import sin,cos,pi,radians
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.cycles.max_bounces=2
sc.render.resolution_x=680
sc.render.resolution_y=920
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Sky')
sc.world.color=(.24,.28,.34)
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
def put(name,data):
 o=bpy.data.objects.new(name,data)
 sc.collection.objects.link(o)
 return o

def solid(pts,faces,label='Stone'):
 me=bpy.data.meshes.new(label)
 me.from_pydata(pts,[],faces)
 bm=bmesh.new()
 bm.from_mesh(me)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(me)
 bm.free()
 return put(label,me)

def slab(p,a,b,label='Stone'):
 n=len(p)
 return solid([(x,y,z) for y in [a,b] for x,z in p],[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],label)

def box(l,r,a,b,u,v,label='Stone'):
 return slab([(l,u),(r,u),(r,v),(l,v)],a,b,label)

def cut(o,c):
 bpy.context.view_layer.objects.active=o
 m=o.modifiers.new('Opening','BOOLEAN')
 m.object=c
 m.operation='DIFFERENCE'
 bpy.ops.object.modifier_apply(modifier=m.name)
 bpy.data.objects.remove(c,do_unlink=True)

def span(x,t):
 return (x-t/2,x+t/2)

def build(i,w,d,h,r):
 for o in list(sc.objects):bpy.data.objects.remove(o,do_unlink=True)
 town=i==1
 a=w/2
 b=d/2
 west=i in [1,2]
 box(-200,200,-200,200,-1,0,'Ground')
 if i==3:
  body=slab([(-14,0),(14,0),(14,5.1),(a+2.25,5.1),(a,7.61),(a,h),(-a,h),(-a,8.17),(-a-1.6,6.12),(-14,6.12)],0,1.60)
  back=box(-a,a,1.6,d,0,h)
  cut(back,box(-1.6,-.62,d-1,d+1,4.72,6.72))
  cut(back,box(.66,1.15,d-1,d+1,8.11,8.79))
 else:
  body=box(-a,a,0,d,0,h)
  arch=2.85
  pts=[(-1.55,-.4),(1.55,-.4)]+[(1.55*cos(k*pi/36),arch+1.55*sin(k*pi/36)) for k in range(37)]
  cut(body,slab(pts,-1,d+1))
  # Уширение за наружной аркой, полотно открыто внутрь.
  cut(body,box(-2.16,2.16,.65,d-.65,-.1,3.8))
  for s in [-1,1]:
   box(*span(s*1.78,.13),.71,2.33,.12,3.16,'Leaf')
   for z in [.38,1.82,2.92]:box(*span(s*1.69,.06),.71,2.33,z,z+.105,'Band')
   box(*sorted([1.54*s,1.90*s]),-.081,0,2.73,2.85)
  for k in range(19):
   p=[(t*cos(u*pi/19),arch+t*sin(u*pi/19)) for t,u in [(1.55,k+.01),(1.55,k+.99),(1.795,k+.99),(1.795,k+.01)]]
   slab(p,-.016,0)
  x=3.78 if west else -3.78
  hut=box(*span(x,3.24),d,d+2.56,0,2.65)
  cut(hut,box(*span(x+(.83 if west else -.83),.9),d+2.16,d+3,-.05,2.14))
  box(*span(x,3.55),d-.04,d+2.83,2.65,2.84)
  seat=x+(-.46 if west else .46)
  box(*span(seat,1.5),d+2.65,d+3.1,.42,.49,'Bench')
  for t in [-.55,.55]:box(*span(seat+t,.12),d+2.68,d+3.08,0,.42)
  for s in [-1,1]:
   x=sorted((s*a,s*(a+13)))
   y=d*.46
   box(*x,y,y+1.6,0,5.41)
   if s>0:
    box(*x,y,y+.53,5.41,6.32)
   else:
    box(*x,y+.16,y+.58,5.4,7)
    for k in range(6):
     t=s*(a+.2+2*k)
     box(t-.09,t+.09,y+1.37,y+1.55,5.4,7.15)
    roof=slab([(-y+.17,6.85),(-y-.86,7.72),(-y-1.98,6.85),(-y-1.98,7.04),(-y-.86,7.91),(-y+.17,7.04)],*x)
    roof.rotation_euler.z=-pi/2
 if west:
  cut(body,box(-2.51,2.51,d-1.2,d+.1,5.2,h+1))
  for level in range(5):
   z=5.2+level*3
   box(-2.51,2.51,d-.33,d-.02,z,z+.22,'Tie')
   xs=[-2.41,-1.2,0,1.2,2.41]
   for j,x in enumerate(xs):
    box(x-.10,x+.10,d-.22,d-.02,z+.22,z+3,'Post')
    if not j:continue
    l=xs[j-1]+.10
    k=x-.10
    box(l,k,d-.2,d-.02,z+1.07,z+1.24,'Rail')
    box(l,k,d-.18,d-.024,z+.22,z+1.07,'Panel')
    if (level,j) not in [(0,4),(2,2),(4,1)]:
     box(l,k,d-.18,d-.024,z+1.24,z+3,'Panel')
    else:
     box(l,k,d-.20,d-.02,z+2.06,z+3,'Panel')
     for edge in [l,k-.2]:box(edge,edge+.2,d-.18,d-.024,z+1.24,z+2.06,'Panel')
 elif i==0:
  for x,z in [(-1.01,7.46),(.48,13.2)]:cut(body,box(*span(x,.56),d-1,d+1,z,z+.76))
 openings=[(.78,8.42,.18,.72),(-.55,14.27,.44,.47)] if not west else [(-1.42,7.78,.18,.67),(.86,7.96,.18,.67),(-.64,13.42,.42,.48)]
 if i==3:openings=[(-.64,6.03,.18,.66),(.28,9.04,.4,.46)]
 for x,z,u,v in openings:cut(body,box(*span(x,u),-1,.98,z,z+v))
 if i==2:
  for k in range(6):
   t=-4.5+k*1.8
   box(*span(t,.22),-1.28,0,16.45,16.7)
   brace=slab([(0,14.88),(1.16,16.45),(.9,16.45),(0,15.20)],*span(t,.19),'Brace')
   brace.rotation_euler.z=-pi/2
   box(*span(t,.2),-1.23,-1.,16.7,h)
   if k<5:
    panel=box(t+.1,t+1.7,-1.20,-.94,16.7,h)
    if k!=3:cut(panel,box(*span(t+.90,.34),-1.5,-.88,17.92,18.42))
  box(-4.6,4.6,-1.24,0,16.7,16.85)
  box(-4.6,4.6,-1.24,0,h-.23,h)
  for sign in (-1,1):box(*span(sign*4.5,.2),-1.13,0,16.84,h)
 e=1.38 if i==2 else .26
 box(-a-.14,a+.14,-e+.12,d+.14,h,h+.17,'Cornice')
 u=a+.26
 f=w*.21
 solid([(-u,-e,h+.17),(u,-e,h+.17),(u,d+.26,h+.17),(-u,d+.26,h+.17),(-f,b,h+r),(f,b,h+r)],[(0,1,2,3),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],'Hip')
 for o in sc.objects:
  m=o.modifiers.new('Edges','BEVEL')
  m.width=.018 if o.name.startswith('Stone') else .023
  m.segments=2
 sun=put('Sun',bpy.data.lights.new('Sun','SUN'))
 sun.data.energy=5
 sun.data.angle=.11
 sun.rotation_euler=Vector((1.,-.24 if town else .55,-.77)).to_track_quat('-Z','Y').to_euler()
 cam=put('Camera',bpy.data.cameras.new('Camera'))
 sc.camera=cam
 cam.data.lens=33
 cam.data.sensor_fit='VERTICAL'
 height=h+r
 cam.location=(height*.47,d+height*1.39 if town else -height*1.39,1.65)
 cam.rotation_euler=(Vector((0,b,height*.44))-cam.location).to_track_quat('-Z','Y').to_euler()
 sc.render.filepath=str(out/f'watch{i}.png')
 bpy.ops.render.render(write_still=True)

for i,v in enumerate([(6.4,7,17.4,4.2),(11,9,20.2,5.4),(11,9,20.2,5.4),(5,4,10.8,3.2)]):build(i,*v)
