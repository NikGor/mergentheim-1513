"""Доказательные кадры и проход на копии в памяти. Свет, ландшафт и настил рва не экспортируются."""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'materials')]
from build import site, CITY
from land import Land
from plan import read_plan
from mesh import Batch, put, OAK, BOARD
import random
from setting import gate_point, DEPTH, GRADE
from joinery import road_z

def context():
    west=os.environ.get('STONE_WEST')=='1'
    if west:
        from west import site as west_site
        layout=west_site()
    else:
        layout=site()
    land = Land(CITY / 'gelaende.npz', read_plan())
    def grid(low, high):
        return np.r_[np.linspace(-850, -75, 38), np.arange(-74,low,2.), np.arange(low,high,.5),
                     np.arange(high,75,2.), np.linspace(76,930,50)]
    xx, yy = np.meshgrid(grid(-43,21), grid(-16,33))
    x, y = xx.ravel(), yy.ravel()
    m = np.array(layout['base'])
    world = m @ np.vstack((x, y, x*0, x*0+1))
    xy = np.column_stack((world[0], -world[1]))
    z = land.hoehe(xy)-m[2,3]
    # Временный профиль подхода без отдельного второго слоя в городе.
    road=road_z(0,y)-.024*np.minimum(1,np.abs(x)/1.30)
    road+=np.clip((y-7.)/1.5,0,1)*.233
    ruts=np.exp(-((np.abs(x)-.85)**2)/.022)*.023
    apron=np.clip((3.2-np.abs(x))/.93,0,1)*np.clip((10.51-y)/1.0,0,1)*np.clip((y+13)/3,0,1)
    if west:
        road=np.clip(y/9.48,0,1)*.142-.016*np.minimum(1,np.abs(x)/1.30)
        apron=np.clip((3.4-np.abs(x))/.89,0,1)*np.clip((10.98-y)/.72,0,1)*np.clip((y+13)/3,0,1)
    z=z*(1-apron)+(road-ruts)*apron
    # Земля стенда за дальней рампой. Середина рва остаётся свободной.
    far=np.clip((y-25.3)/1.3,0,1)*np.clip((38-y)/6,0,1)*np.clip((6.-abs(x-3.))/2,0,1)
    if west:
        far=np.clip((y-24.50)/1.55,0,1)*np.clip((37-y)/6,0,1)*np.clip((5.-abs(x))/2,0,1)
    z=z*(1-far)+(.42 if west else .244)*far
    ids = np.arange(len(x)).reshape(xx.shape)[:-1,:-1].ravel()
    stride = xx.shape[1]
    faces = np.column_stack((ids,ids+1,ids+1+stride,ids+stride))
    me = bpy.data.meshes.new('Terrain')
    me.from_pydata(np.column_stack((x,y,z)).tolist(), [], faces.tolist())
    old = [bpy.data.materials.get('MAT_'+name) or bpy.data.materials.new('MAT_'+name) for name in ('Earth','Grass','Cobble')]
    for mat in old:
        me.materials.append(mat)
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.column_stack((x,y))[faces.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    me.polygons.foreach_set('material_index', ((y[ids]>10.5)|(abs(x[ids])>51)).astype(np.int32))
    me.polygons.foreach_set('material_index',np.where((abs(x[ids]+.25)<1.9)&(y[ids]>=-2.)&(y[ids]<8.5),
                   2, ((y[ids]>10.5)|(abs(x[ids])>51))).astype(np.int32))
    wear=me.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
    me.color_attributes.active_color_index=0
    me.color_attributes.render_color_index=0
    values=np.column_stack((.08+.24*apron,0*x,.08+.17*apron+ruts*24,x*0+.34))[faces.ravel()]
    wear.data.foreach_set('color',values.astype(np.float32).ravel())
    put(bpy.data.objects.new('Review_Ground',me),'Review')
    verge(layout)



def verge(layout):
    """Только кромки, защищённые от колёс. Трава — ячейка 11 общей карты, россыпь — цельный камень."""
    b=Batch('Review_Verge','Review')
    r=random.Random(423)
    def cluster(a,c):
        d=(c-a).normalized()
        n=V((d.y,-d.x))
        for _ in range(round((c-a).length*1.6)):
            p=a.lerp(c,r.uniform(0,1))+n*r.uniform(.09,.43)
            for _ in range(r.randint(1,4)):
                pt=p+n*r.uniform(.01,.13)+d*r.uniform(-.17,.17)
                h=layout['ground'](*pt)-.023
                u=V((*pt,h))
                axis=d.to_3d()
                off=n.to_3d()
                size=r.uniform(.12,.48)
                # Ячейка 11 заполнена у основания. Вывести непрозрачный низ в переход к земле.
                if r.random()>.46:
                    for side in (-1,1):
                        l=axis*size+side*off*size*.43
                        b.stain([u-l,u+l,u+l+V((0,0,size*1.76)),u-l+V((0,0,size*1.76))],11)
                for _ in range(r.randint(1,4)):
                    w=r.uniform(.035,.117)
                    v=u+axis*r.uniform(-.26,.26)
                    depth=w*r.uniform(.43,.88)
                    ring=[v+axis*x*w+off*y*depth for x,y in ((-.8,-.4),(-.65,.42),(.18,.71),(.8,.19),(.4,-.44))]
                    b.tone=r.uniform(.72,1.14)
                    b.solid(ring,[q.lerp(v,.25)+V((0,0,w*.71)) for q in ring],'Limestone')
                    b.tone=None
    for line,_,_ in layout['paths'][1 if 'other' in layout else 0:]:
        for a,c in zip(line,line[1:]):
            d=(c-a).normalized()
            n=V((d.y,-d.x))
            cluster(a+n*.8,c+n*.8)
    for a,c in [(V((-3.9,0)),V((-2.2,0))),(V((3.76,-2.56)),V((5.38,-2.56)))]:
        cluster(a,c)
    if 'other' in layout:
        tower=layout['other']
        cluster(*[(tower@V((x,-2,0))).xy for x in (-2.47,2.47)])
    b.finish()


def export(folder):
    """Копия LOD0 с анимацией и коллизиями плюс вспомогательный пейзаж."""
    import bmesh
    bpy.context.scene.frame_set(1)
    for col in bpy.data.collections:
        col.hide_viewport=False
    context()
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for key in ('LOD0','Anchors','Collision','Review','Origins'):
        for ob in bpy.data.collections[key].objects:
            ob.select_set(True)
            if ob.type=='MESH' and any(len(p.vertices)>4 for p in ob.data.polygons):
                bm=bmesh.new()
                bm.from_mesh(ob.data)
                bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
                bm.to_mesh(ob.data)
                bm.free()
                ob.data.update()
    bpy.ops.export_scene.gltf(filepath=str(folder/'trial.glb'),export_format='GLB',use_selection=True,
             export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_materials='VIEWPORT',
             export_tangents=True,export_yup=True,export_animation_mode='SCENE',export_extras=True)
    print('PASS preview')


if __name__=='__main__':
    export(Path(sys.argv[-1]).resolve())
