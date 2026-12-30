"""Одна стена с прорезанным окном и крышей. Запускать через tools/heavy.sh blender."""
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'art/kirchen'))
from parts import Wall, section, box, PREFIX, local
from layout import ENTRY, HALF
from audit import edge_gap
from cuts import cut

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if out.exists() or ROOT in out.parents or out.suffix!='.blend':raise ValueError(out)
bpy.ops.wm.read_factory_settings(use_empty=True)
wall=Wall((0,-4),(5,-4),.84)
g='01_Bay'
l,r=wall.opening('Window',g,2.50,2.04,1.8,5.1,1.92,8.0,.22,True)
wall.rect('West',g,'masonry',0,0,l,8.)
wall.rect('East',g,'masonry',r,0,5.,8.)
wall.tracery('Window',g,2.5,2.04,5.1,1.92,1.8)
wall.rect('Sole',g,'foot',0,-1.50,5.,0,0,1.14)
wall.rect('Plate',g,'oak',0,8.,5.,8.20,0,.32)
for i,x in enumerate((.5,1.5,2.5,3.5,4.5)):
    box(f'Tie{i}',g,'fir',x-.10,-4.32,8.2,x+.10,4.32,8.5)
    for s in (-1,1):
        section(f'Rafter{i}_{s}',g,'fir',x,.15,
                [(s*3.86,8.5),(s*4.12,8.5),(0,14.68),(0,14.29)])
for s in (-1,1):
    if s==1:
        wall=Wall((0,4),(5,4),.84)
        wall.rect('Opposite',g,'masonry',0,0,5.,8.)
        wall.rect('BackSole',g,'foot',0,-1.50,5.,0,0,1.14)
        wall.rect('BackPlate',g,'oak',0,8.,5.,8.20,0,.32)
    section(f'Cover{s}',g,'cover',2.5,5.3,[(s*y,z-1.5*y) for y,z in
            [(0,15.02),(4.65,15.02),(4.65,15.13),(0,15.13)]])
# Контур и опирание кольца проверяем на треугольниках в средней плоскости.
def profile(key):
    ob=bpy.data.objects[PREFIX+key]
    m=ob.data
    item=dict(pts=[ob.location+v.co+Vector((ENTRY,-HALF,0)) for v in m.vertices],
              tri=[t.vertices[:] for t in m.loop_triangles])
    return cut(item,-4.,1)[0]

for i in range(2):
    k=profile('Window_EyeSeat'+str(i))
    assert edge_gap(k,profile(f'Window_Light{i}_{1-2*i}'))<.001
    assert min(edge_gap(k,profile('Window_Eye_'+str(j))) for j in range(4))<.001
for ob in bpy.context.scene.objects:
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    assert bm.calc_volume(signed=True)>0 and all(e.is_manifold for e in bm.edges)
    bm.free()
data=bpy.data.cameras.new('View')
data.type='ORTHO'
data.ortho_scale=18
cam=bpy.data.objects.new('View',data)
scene=bpy.context.scene
scene.collection.objects.link(cam)
scene.camera=cam
cam.location=local((16,-28,13))
cam.rotation_euler=(local((2.5,0,6.6))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=scene.render.resolution_y=1000
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='OBJECT'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('PASS bay',len(scene.objects)-1,'closed solids, 4 contacts')
