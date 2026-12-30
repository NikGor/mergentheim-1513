"""Сборка только в новый файл. Координаты порога и цепочки вычисляет scheme.py."""
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scheme as s
import frame as f
import assembly as a


def inside(p,ring):
    x,y=p
    return sum((a[1]>y)!=(b[1]>y) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
               for a,b in zip(ring,np.roll(ring,-1,axis=0))) % 2


def water():
    q=np.array([*s.bank(11.8),*s.ISLAND])
    n=len(s.MOAT)
    edges=[(i,k+(i-k+1)%count) for k,count in ((0,n),(n,len(s.ISLAND))) for i in range(k,k+count)]
    v,_,tri,*_=delaunay_2d_cdt([Vector(p) for p in q],edges,[],0,.0001)
    v=np.asarray(v)
    faces=[list(t) for t in tri if inside(v[t].mean(0),q[:n]) and not inside(v[t].mean(0),s.ISLAND)]
    k=len(v)
    faces+=[[i+k for i in reversed(t)] for t in faces]
    faces+=[[i,i+k,j+k,j] for i,j in edges]
    f.mesh("34_Land","moat","water",[[*p,h] for h in (s.BED,s.WATER) for p in v],faces)


def ground():
    """Подоснова ВНЕ берега из сетки Land с сохранением переломов внешнего рва."""
    from land import versatz, verdichten
    outer=s.local(s.rect(123,-250,380,86))
    inner=s.land_ring()
    ditch=s.path("graben-schloss")
    pts=[]
    edges=[]
    for q,closed in [(outer,True),(inner,True),(s.GATE,True),(s.strip(s.EAST_AT-3*s.EAST_OUT,s.EAST_AT+3*s.EAST_OUT,6.8),True)]+[(versatz(ditch,k),False) for k in (-6,-3.5,3.5,6)]:
        path=verdichten(q,5,closed)
        i=len(pts)
        pts.extend(path)
        edges.extend([(i+j,i+(j+1)%len(path)) for j in range(len(path)-int(not closed))])
    pts.extend(s.local([(x,z) for x in range(129,380,8) for z in range(-246,86,8)]))
    verts,_,faces,*_=delaunay_2d_cdt([Vector(v) for v in pts],edges,[],0,.001)
    verts=np.array(verts)
    abc=verts[np.asarray(faces)]
    u,t=abc[:,1]-abc[:,0],abc[:,2]-abc[:,0]
    area=abs(u[:,0]*t[:,1]-u[:,1]*t[:,0])/2
    keep=[face for face,a in zip(faces,area) if a>.003 and not inside(verts[face].mean(0),inner)]
    used=sorted({i for face in keep for i in face})
    remap={v:i for i,v in enumerate(used)}
    v=verts[used]
    z=s.SITE.hoehe(s.city(v))-s.LEVEL
    # В проездах пороги в уровне камня, на плечах возвращаемся к высоте двора.
    for ref,normal,long,wide,level in ((s.CITY_AT,s.CITY_IN,4.54,3.99,s.GATE_FLOOR),
                                       (s.EAST_AT,s.EAST_OUT,3,3.4,s.EAST_Z)):
        d=v-ref
        w=np.maximum(np.abs(d@normal)-long,np.abs(d@(normal[::-1]*[1,-1]))-wide)
        z+=(level-z)*np.clip(1-w/3,0,1)
    f.mesh("35_Surface","terrain","shore",np.column_stack([v,z]),[[remap[i] for i in face] for face in keep])


def linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


def make(piece,collection):
    name="SM_Schloss_"+piece.name
    data=bpy.data.meshes.new(name)
    data.from_pydata((piece.vertices-piece.pivot).tolist(),[],piece.faces)
    assert not data.validate(verbose=True),name
    m=bmesh.new()
    m.from_mesh(data)
    bmesh.ops.recalc_face_normals(m,faces=list(m.faces))
    if piece.group!="35_Surface" and m.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(m,faces=list(m.faces))
    if piece.group=="35_Surface" and sum(face.normal.z for face in m.faces)<0:
        bmesh.ops.reverse_faces(m,faces=list(m.faces))
    m.to_mesh(data)
    m.free()
    data.update()
    o=bpy.data.objects.new(name,data)
    collection.objects.link(o)
    o.location=piece.pivot
    rgb=f.COLORS[piece.color]
    o.color=tuple(linear(int(rgb[i:i+2],16)/255) for i in (0,2,4))+(1,)
    o["role"]=piece.color
    o["group"]=piece.group
    return o


def collection(scene,group):
    c=bpy.data.collections.new("COL_"+group)
    scene.collection.children.link(c)
    return c


def camera(scene,name,eye,target,size=None):
    data=bpy.data.cameras.new(name)
    o=bpy.data.objects.new("CAM_"+name,data)
    scene.collection.objects.link(o)
    o.location=eye
    o.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    data.clip_end=1600
    data.display_size=.35
    if size:
        data.type="ORTHO"
        data.ortho_scale=size
    else:
        data.lens=25
    o.hide_viewport=False
    return o


def setup(scene):
    scene.unit_settings.system="METRIC"
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=1800
    scene.render.resolution_y=1400
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.view_settings.view_transform="Standard"
    shade(scene.display.shading)


def shade(sh):
    sh.type="SOLID"
    sh.light="STUDIO"
    sh.color_type="OBJECT"
    sh.show_cavity=True
    sh.cavity_type="BOTH"
    sh.show_object_outline=False
    sh.show_specular_highlight=False


def split_scene(objects,parts):
    scene=bpy.data.scenes.new("02_Assembly")
    setup(scene)
    scene.use_fake_user=True
    scene.render.resolution_y=scene.render.resolution_x
    scene.world=bpy.data.scenes["01_Castle"].world
    start=len(parts)
    a.temporary(f)
    groups={}
    for i,part in enumerate(parts):
        index=int(part.group[:2])
        if index not in a.MOVE:
            continue
        if index not in groups:
            groups[index]=collection(scene,"Split_"+part.group)
        if i<start:
            obj=objects[part.name]
            replica=bpy.data.objects.new("SM_Split_"+part.name,obj.data)
            groups[index].objects.link(replica)
            replica.color=obj.color
            replica["group"]=part.group
            replica["role"]=part.color
        else:
            replica=make(part,groups[index])
        replica["original"]=part.name
        replica["offset"]=list(a.MOVE[index])
        replica.location=part.pivot+np.asarray(a.MOVE[index])
    scene.camera=camera(scene,"Assembly",a.CENTRE+a.LOOK,a.CENTRE,a.SIZE)
    print("Сборочных групп",len(groups),"временных деталей",len(parts)-start)


def assemble(out):
    if out.exists():
        raise FileExistsError("Сборка в существующий файл запрещена. Задайте свободное имя.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name="01_Castle"
    setup(sc)
    parts=f.design()
    water()
    ground()
    groups={g:collection(sc,g) for g in sorted({p.group for p in parts})}
    objects={p.name:make(p,groups[p.group]) for p in parts}
    hinge=bpy.data.objects.new("AXIS_Drawbridge",None)
    groups["08_Leaf"].objects.link(hinge)
    hinge.location=s.AXIS
    hinge.empty_display_type="ARROWS"
    hinge.empty_display_size=.6
    for p in parts:
        if p.group=="08_Leaf":
            ob=objects[p.name]
            ob.parent=hinge
            ob.location-=hinge.location
    sc.camera=camera(sc,"Entrance",(42,-76,39),(7,0,6),59)
    camera(sc,"Ensemble",(185,-240,269),(-20,75,0),405)
    camera(sc,"Bank",(-2,-24,1.48),(4,1,6.6))
    camera(sc,"Throat",(0,-5,1.65),(0,14,2.4))
    camera(sc,"Watch",(0,12.1,17),(-2,33,5))
    camera(sc,"Hall",(19,-14,2.1),(16,2,5.6))
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            shade(space.shading)
            space.clip_end=1800
            space.overlay.show_overlays=False
            space.region_3d.view_distance=46
            space.region_3d.view_location=(7,0,6)
            space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective="ORTHO"
    bpy.context.view_layer.update()
    print("Собрано",len(parts),"деталей",len(groups),"групп")
    split_scene(objects,parts)
    if "--game" in sys.argv:
        raise ValueError("Учебный остов 27.12. Действующая сборка — layout.py и export_scene.py, см. README.md.")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)


if __name__=="__main__":
    assemble(Path(sys.argv[sys.argv.index("--")+1]).resolve())
