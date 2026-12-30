"""Blender — запись сборки и проверка независимым повторным открытием, без игровых файлов."""
import sys
import json
from pathlib import Path
from math import atan2
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import siteplan
from timber import TINT,LAYERS,GUIDE
# Оба соседних ассета имеют build.py. Загружаем нужный файл по полному имени.
from importlib.util import spec_from_file_location,module_from_spec
api=spec_from_file_location("townhouse",HERE.parent/"rathaus/build.py")
townhouse=module_from_spec(api)
api.loader.exec_module(townhouse)

# Смещения заданы по высоте. У подмостей свой план сбоку, у пристройки — позади стены.
LIFT=[0.,3.55,7.2,10.,13.4,16.3,20.3,3.55,0.]
def shift(part):
    extra={8:(0.,12.),9:(0.,-9.)}.get(part.stage,(0.,0.))
    return Vector((*extra,LIFT[part.stage-1]))


def select(which):
    if which=="Krone":
        import court as specimen
    elif which=="Schoental":
        sys.path.insert(0,str(HERE.parent/"schoental"))
        import hof as specimen
    else:
        raise ValueError(which)
    return specimen


def eye(scene,points):
    lo,hi=[Vector([op(p[i] for p in points) for i in range(3)]) for op in (min,max)]
    center=(lo+hi)*.5
    cam=bpy.data.objects.new("CAM_"+scene.name,bpy.data.cameras.new("Axonometry"))
    scene.collection.objects.link(cam)
    cam.location=center+Vector((-51.,75.,40.))
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    trans=cam.rotation_euler.to_matrix().transposed()
    cam.data.ortho_scale=2.2*max(abs(v) for p in points for v in (trans@(p-center))[:2])
    cam.data.clip_end=500.
    scene.camera=cam
    scene.render.resolution_x=scene.render.resolution_y=1700
    scene.render.engine="BLENDER_WORKBENCH"
    townhouse.style(scene.display.shading)


def write(spec,src):
    if src.exists(): raise ValueError("Для новой сборки укажите свободное имя в рабочем каталоге")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit=spec.make()
    cache={}
    for explode in (False,True):
        scene=bpy.data.scenes.new("02_Assembly") if explode else bpy.context.scene
        if not explode: scene.name="01_Frame"
        groups={}
        points=[]
        for item in kit:
            if not explode and item.stage==9: continue
            solid=item.solid
            n=item.stage
            tag=f"{item.wing.code}_{n:02}_{LAYERS[n-1]}"
            if tag not in groups:
                group=bpy.data.collections.new(("EXP_" if explode else "")+tag)
                scene.collection.children.link(group)
                groups[tag]=group
            low,high=[Vector([op(q[d] for q in solid.vertices) for d in range(3)]) for op in (min,max)]
            pivot=tuple((low+high)*.5)
            data=townhouse.mesh(solid,pivot,cache)
            data.name="SM_"+solid.key
            ob=bpy.data.objects.new("SM_"+("EXP_" if explode else "")+solid.key,data)
            groups[tag].objects.link(ob)
            delta=shift(item) if explode else Vector((0.,0.,0.))
            ob.location=Vector(siteplan.pose(spec.MASTER,item.wing,pivot))+delta
            ob.rotation_euler.z=item.wing.yaw-spec.MASTER.yaw
            points.extend(Vector(siteplan.pose(spec.MASTER,item.wing,q))+delta for q in solid.vertices)
            ob.color=townhouse.color(TINT[solid.role])
            for k,v in dict(part=item.id,stage=n,role=solid.role,purpose=GUIDE[solid.role][0],seat=item.on,
                            operation=item.how,stock_m=[round(c,4) for c in high-low]).items():
                ob[k]=v
        eye(scene,points)
        if not explode:
            for tag,(w,x,y,z) in spec.ANCHORS.items():
                ob=bpy.data.objects.new("ANCHOR_"+tag,None)
                ob.location=siteplan.pose(spec.MASTER,w,(x,y,z))
                scene.collection.objects.link(ob)
        print("BUILD",scene.name,len([o for o in scene.objects if o.type=="MESH"]))
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            townhouse.style(area.spaces.active.shading)
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.region_3d.view_camera_zoom=8.
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True,check_existing=False)


def verify(spec,target):
    assembly=spec.make()
    frames={}
    for explode in (False,True):
        scene=bpy.data.scenes["02_Assembly" if explode else "01_Frame"]
        bpy.context.window.scene=scene
        bpy.context.view_layer.update()
        n=tris=0
        err=0.
        for item in assembly:
            if not explode and item.stage==9: continue
            ob=scene.objects["SM_"+("EXP_" if explode else "")+item.id]
            assert ob["seat"]==item.on and ob["stage"]==item.stage and ob["purpose"]
            assert list(map(tuple,item.solid.faces))==[tuple(q.vertices) for q in ob.data.polygons]
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            assert all(e.is_contiguous and e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>1.e-9,item.id
            bm.free()
            off=shift(item) if explode else Vector((0.,0.,0.))
            pts=[]
            for vert,q in zip(ob.data.vertices,item.solid.vertices,strict=True):
                x,y,z=ob.matrix_world@vert.co-off
                px,py=item.wing.local(*spec.MASTER.plan(x,y))
                actual=(px,py,z+spec.MASTER.h-item.wing.h)
                err=max(err,(Vector(actual)-Vector(q)).length)
                pts.append(actual)
            if item.id in frames:
                err=max(err,max((Vector(a)-Vector(b)).length for a,b in zip(pts,frames[item.id])))
            else:
                frames[item.id]=pts
            n+=1
            tris+=len(ob.data.loop_triangles)
        assert err<1.e-5 and n==sum(q.type=="MESH" for q in scene.objects)
        print(f"PASS {spec.NAME} {scene.name} parts {n} triangles {tris} delta {err*1000:.5f} mm")
    for tag,(w,x,y,z) in spec.ANCHORS.items():
        p=bpy.data.scenes["01_Frame"].objects["ANCHOR_"+tag]
        assert (p.location-Vector(siteplan.pose(spec.MASTER,w,(x,y,z)))).length<1.e-5
    target.write_text(json.dumps(frames))


if __name__=="__main__":
    mode,asset,out=sys.argv[sys.argv.index("--")+1:]
    (write if mode=="build" else verify)(select(asset),Path(out).resolve())
