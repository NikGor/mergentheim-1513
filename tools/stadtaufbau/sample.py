"""Временные образцы для --check. Остальные модели собираются отдельно."""
import json
from math import cos,sin,tau
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
folder = Path(sys.argv[-1])
data = json.loads((folder/"layout.json").read_text())
rows = data["items"]


def add(kind,name,**opts):
    rows.append(dict(kind=kind,id=name.lower(),asset=name,source="trial.blend",status="accepted",**opts))


def mesh(name,parts):
    verts,faces,slots = [],[],[]
    for v,f,material in parts:
        head = len(verts)
        faces.extend(tuple(i+head for i in t) for t in f)
        verts.extend(v)
        slots.extend([material]*len(f))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    if name.startswith("SM_"):
        mats = sorted(set(slots))
        for key in mats:
            m.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
        uv = m.uv_layers.new()
        wear = m.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
        m.color_attributes.active_color = wear
        for face,material in zip(m.polygons,slots):
            face.material_index = mats.index(material)
            u = face.normal.orthogonal().normalized()
            v = face.normal.cross(u)
            for corner,i in enumerate(face.loop_indices):
                p = m.vertices[m.loops[i].vertex_index].co
                uv.data[i].uv = p.dot(u),p.dot(v)
                if material=="MAT_Foliage":
                    u0,v0 = (face.index%4)*.25, ((face.index//4)%4)*.25
                    uv.data[i].uv = (u0+.25*(corner in (1,2)),v0+.25*(corner in (2,3)))
                wear.data[i].color = (.17,.04,.05,.22)
    obj = bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def tube(a,b,mat):
    n = len(a)
    return a+b, [tuple(reversed(range(n))),tuple(range(n,2*n))]+[
        (i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat


def box(x,y,z,mat="MAT_Board"):
    def cap(h):
        return [(x[i],y[j],h) for i,j in [(0,0),(1,0),(1,1),(0,1)]]
    return tube(cap(z[0]),cap(z[1]),mat)


def asset(key,parts,collider=None):
    mesh("COL_"+key,collider or parts)
    for i in range(3):
        mesh("SM_"+key+"_LOD"+str(i),parts)


def sites():
    b = data["bridge"]
    half,span = b.pop("half"),b.pop("span")
    asset("TestBridge",[box((-half,half),(0,span),(-.6,0))]+[
        box((x-.08,x+.08),(0,span),(0,1.05),"MAT_Oak_Old") for x in (-half+.10,half-.10)])
    add("bridge","TestBridge",**b)
    blocks = []
    for outline in data["hospital"].pop("blocks"):
        def cap(z):
            return [(x,-y,z) for x,y in reversed(outline)]
        blocks.append(tube(cap(-1.6),cap(8),"MAT_Lime"))
    mesh("COL_Hospital",blocks)
    for level in range(3):
        mesh(f"SM_Hospital_Hall_LOD{level}",blocks[1:])
        # У второго крыла собственный тон. Проверяем объединение с первым без разметки.
        wing = mesh(f"SM_Hospital_Wing_LOD{level}",blocks[:1])
        piece = wing.data.uv_layers.new(name="Piece",do_init=False)
        for loop in piece.data:
            loop.uv = (1.0625,2.375)
        wing.data.uv_layers.active_index = 0
    marker = bpy.data.objects.new("ANCHOR_place__hospital",None)
    bpy.context.scene.collection.objects.link(marker)
    root = bpy.data.objects.new("HospitalRoot",None)
    bpy.context.scene.collection.objects.link(root)
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(("SM_Hospital_","COL_Hospital")) or obj==marker:
            obj.parent = root
    add("complex","Hospital",**data["hospital"])
    floor = data["floor"]
    def surface(part):
        points,faces,mat = part
        return [(x,-z,h) for x,z,h in points],faces,mat
    parts = [surface(p) for p in floor.pop("parts")]
    mesh("COL_Paving",parts[:-1])
    mesh("SM_Paving_LOD0",parts)
    add("terrain","Paving",**floor)


def props():
    for name in ("Barrel","Linden"):
        tree = name=="Linden"
        for level,n in enumerate([12,8,5]):
            def trunk(r,r2,h,h2,mat):
                def cap(x,y):
                    return [(x*cos(tau*i/n),x*sin(tau*i/n),y) for i in range(n)]
                return tube(cap(r,h),cap(r2,h2),mat)
            if tree:
                parts = [trunk(.15,.09,-.2,4,"MAT_Bark")]
                for i in range([18,9,4][level]):
                    angle = i*2.39
                    w = [.97,1.2,1.5][level]
                    r = [1,.75,.22][level]
                    h = 2+((i%5)/5)*1.8
                    card = [(r*cos(angle)-sin(angle)*x,r*sin(angle)+cos(angle)*x,h+y)
                            for x,y in [(-w,0),(w,0),(w,2*w),(-w,2*w)]]
                    parts.append((card,[(0,1,2,3)],"MAT_Foliage"))
            else:
                parts = [trunk(.23,.28,0,.4,"MAT_Oak_Old"),trunk(.28,.23,.4,.8,"MAT_Oak_Old")]
                if level==0:
                    parts += [trunk(.257,.257,y,y+.045,"MAT_Iron") for y in (.12,.63)]
            mesh(f"SM_{name}_LOD{level}",parts)
        mesh("COL_"+name,[trunk(.15,.15,0,3,"MAT_Bark") if tree else box((-.26,.26),(-.26,.26),(0,.8))])
        add("tree" if tree else "prop",name,distance=230 if tree else 95,points=data[name])


sites()
props()
(folder/"rows.json").write_text(json.dumps(rows))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"trial.blend"),compress=True)
print("Пробы готовы",len(rows))
