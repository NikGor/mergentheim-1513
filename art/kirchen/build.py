"""Blender 5.3.1, исследовательская сцена. Не перезаписывает существующий файл."""
from math import hypot, pi, sin, cos, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import east
import nave
from parts import GROUPS, Wall, box, local, strut
from layout import ENTRY, HALF, FENCE, PLOTS


def context():
    from random import Random
    from survey import CITY, Land, read_plan, town, local as uv
    from parts import solid
    g='17_Churchyard'
    land=Land(CITY/'gelaende.npz',read_plan())
    level=land.boden([(-25.39271,-58.72042)])[0]+.15
    for i,coords in enumerate(FENCE):
        for j,(a,b) in enumerate(zip(coords,coords[1:])):
            w=Wall(uv(*a),uv(*b),.44)
            # Уровень низа ниже понижений грунта у калиток.
            w.rect(f'Boundary{i}_{j}',g,'masonry',0,-1.50,w.n,1.42)
    rand=Random(15130719)
    for i,((x,z),floor) in enumerate(zip(PLOTS,land.boden(PLOTS)-level)):
        r=rand.uniform
        a,b=r(.77,1.05),r(.33,.51)
        tilt=r(-.29,.29)
        w=Wall(uv(x,z),uv(x+cos(tilt),z+sin(tilt)),.08)
        # Даты захоронений неизвестны. Пять степеней осадки F, от почти
        # сровнявшихся со склоном до нескольких ещё заметных насыпей.
        height=(.026,.038,.061,.095,.138)[(7*i+i//4)%5]*r(.85,1.08)
        pts=[]
        n=12
        offsets=[(cos(2*pi*j/n)*a*r(.92,1.08),sin(2*pi*j/n)*b*r(.9,1.1)) for j in range(n)]
        for scale,h in ((1,-.12),(.85,.17*height),(.53,.8*height)):
            pts.extend(w.p(e*scale,h+(r(-.09,.09)*height if h>0 else 0),v*scale) for e,v in offsets)
        pts.append(w.p(.05,height,0))
        grades=land.boden([town(u,v) for u,v,h in pts])-level
        pts=[(u,v,h+float(ground)) for (u,v,h),ground in zip(pts,grades)]
        faces=[tuple(range(n))]
        for j in range(n):
            k=(j+1)%n
            for t in (0,n):
                faces.extend([(j+t,k+t,j+t+n),(k+t,k+t+n,j+t+n)])
            faces.append((2*n+j,2*n+k,n*3))
        solid(f'Plot{i:02}',g,'garden',pts,faces)
        if i in (0,1,7,9,16,25):
            # Низкий тёсаный камень без вымышленного имени или герба.
            h=r(.46,.79)+floor
            from parts import prism
            def slab(d):
                return [w.p(-a*.87+d,k,v) for v,k in [(-.22,floor-.12),(.22,floor-.12),
                        (.22,h-.14),(.11,h-.04),(-.12,h),(-.22,h-.10)]]
            prism(f'Marker{i}',g,'cut',slab(0),slab(.14))
        elif i%3!=0 and i not in (4,13,28,34):
            h=r(.69,1.28)
            lean=r(-.18,.18)
            k=-.81*a
            strut(f'Cross{i}_Post',g,'oak',w.p(k,floor-.16,0),w.p(k,floor+h,lean),.082,.078)
            side=r(.17,.33)
            q=r(.60,.79)
            strut(f'Cross{i}_Arm',g,'oak',w.p(k+.061,floor+h*q+side*lean,lean*q-side),
                  w.p(k+.061,floor+h*q-side*lean,lean*q+side*r(.56,1.2)),.045,.074)


def scaffold():
    # Съёмные кружала южной аркады III и помост плотников. Не часть храма.
    name='18_Centering'
    wall=Wall((0,-4.65),(31.8,-4.65),1.)
    from parts import arc
    for i,x in enumerate((13.89,15.93,17.97)):
        wall.rect(f'Shore{i}',name,'temporary',x-.09,-.15,x+.09,4.52,0,.19)
    wall.rect('ShoreBeam',name,'temporary',13.49,4.52,18.36,4.76,0,.91)
    for s in (-1,1):
        for k in (-1,1):
            wall.form(f'Center{s}_{k}',name,'temporary',
                      arc(15.925,2.515,3.54,5.,s,0)+arc(15.925,2.515,3.54,5.,s,-.165)[::-1],
                      k*.36,.11)
            strut(f'CenterBrace{s}_{k}',name,'temporary',(15.925+s*.145,-4.65+k*.4625,4.81),
                  (15.925+s*1.72,-4.65+k*.4625,7.11),.095,.13)
        x=15.925+s*2.34
        wall.rect(f'CenterWedge{s}',name,'temporary',x-.09,4.76,x+.09,5.,0,.91)
    a,b=arc(15.925,2.515,3.54,5.,1,-.165)[-2:]
    h=b[1]-.085*(b[1]-a[1])/(a[0]-b[0])
    wall.form('CenterMast',name,'temporary',[(15.84,4.76),(15.84,h),b,(16.01,h),(16.01,4.76)],0,.83)
    g='19_Scaffold'
    for i,u in enumerate((13,16,19)):
        for j,v in enumerate((-11.0,-12.1)):
            box(f'Post{i}_{j}',g,'temporary',u-.065,v-.065,-.25,u+.065,v+.065,9.12)
        for k in range(4):
            h=k*2.06+1.75
            box(f'Ledger{i}_{k}',g,'temporary',u+.065,-12.30,h,u+.18,-10.48,h+.14)
    for k in range(4):
        h=k*2.06+1.89
        for j in range(6):
            v=-12.02+j*.242 if j<4 else -10.915+(j-4)*.19
            box(f'Plank{k}_{j}',g,'temporary',12.76,v,h,19.36,v+(.223 if j<4 else .18),h+.065)
        strut(f'Brace{k}',g,'temporary',(13+3*(k%2),-12.216,h-1.82),
              (16+3*(k%2),-12.216,h+.05),.10,.115)


def camera(scene):
    data=bpy.data.cameras.new('Ortho')
    data.type='ORTHO'
    data.ortho_scale=77.
    ob=bpy.data.objects.new('CAM_Assembly',data)
    scene.collection.objects.link(ob)
    scene.camera=ob
    center=local((23,0,15.5))
    ob.location=center+Vector((62,-115,43))
    ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    data.clip_end=500
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.color_type='OBJECT'
            space.shading.show_cavity=True
            space.shading.cavity_type='BOTH'
            space.region_3d.view_distance=50
            space.region_3d.view_location=center
            space.region_3d.view_rotation=ob.rotation_euler.to_quaternion()
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=7
    scene.display.shading.color_type='OBJECT'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=1700
    scene.render.resolution_y=1320
    scene.render.resolution_percentage=100
    scene.render.threads_mode='FIXED'
    scene.render.threads=4


def build(dest):
    if dest.exists():raise FileExistsError(dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='St. Johannes | 1513'
    s.unit_settings.system='METRIC'
    s['phase']='II / construction. H50. 28 pairs. No 1584 nave vault, no 1593 crown.'
    s['origin']='South portal. U 6.50 / V -10.30. See README.'
    nave.build()
    east.build()
    context()
    scaffold()
    for group in ('17_Churchyard','18_Centering','19_Scaffold'):
        GROUPS[group].hide_viewport=True
        GROUPS[group].hide_render=True
    for name,p in [('ANCHOR_place__tower_watch',(38,-8.25,0)),('REF_SouthPortal',(ENTRY,-HALF,0))]:
        a=bpy.data.objects.new(name,None)
        a.location=local(p)
        a.empty_display_type='ARROWS'
        a.empty_display_size=.6
        s.collection.objects.link(a)
    camera(s)
    bpy.context.view_layer.update()
    print('Parts',[(k,len(col.objects)) for k,col in GROUPS.items()])
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
