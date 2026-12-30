"""Детали остова. Общие сети для одинаковых заготовок, цвет по функции без материалов."""
from math import cos, sin, tau
import bpy
import bmesh
from mathutils import Matrix, Vector

COLORS = {'support':'537983', 'pin':'C34D28', 'iron':'384953', 'hub':'B36637',
          'spoke':'DA9855', 'rim':'EAB778', 'board':'C79763', 'bow':'277C79',
          'cloth':'EBE2CB', 'stand':'988C79', 'rope':'7B5232', 'outline':'D2C9B6'}
MESHES = {}
COLS = {}


def circles(rows, n=48):
    """Ряды (z, радиус) вокруг местной Z. В том числе кольцевое сечение."""
    return [[(r*cos(tau*j/n), r*sin(tau*j/n), z) for j in range(n)] for z,r in rows]


def loft(rings, closed=False):
    """Замкнуть ряды по периметру и соединить их гранями."""
    n = len(rings[0])
    verts = [pt for row in rings for pt in row]
    faces = []
    for i in range(len(rings) if closed else len(rings)-1):
        a,b = n*i, n*((i+1)%len(rings))
        for j in range(n):
            k = (j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if not closed:
        faces.extend([tuple(range(n)), tuple(range(len(verts)-n,len(verts)))])
    return verts,faces


def square(z, a, b):
    return [(x*a/2,y*b/2,z) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]


def block(x,y,z):
    return loft([square(t*z/2,x,y) for t in (-1,1)])


def cylinder(r, h, n=32):
    return loft(circles([(-h/2,r),(h/2,r)],n))


def tube(inside, outside, h, n=48):
    return loft(circles([(-h/2,inside),(-h/2,outside),(h/2,outside),(h/2,inside)],n),True)


def sector(r1,r2,w,half_angle,steps=24):
    return loft([[(r*cos(a),r*sin(a),h*w/2) for r,h in ((r1,-1),(r2,-1),(r2,1),(r1,1))]
                 for a in ((2*i/steps-1)*half_angle for i in range(steps+1))])


def moved(geo, center, rot=None):
    c=Vector(center)
    m=rot if rot is not None else Matrix.Identity(3)
    return [c+m@Vector(p) for p in geo[0]],geo[1]


def compound(geos):
    verts,faces=[],[]
    for v,f in geos:
        off=len(verts)
        faces.extend(tuple(off+j for j in face) for face in f)
        verts.extend(v)
    return verts,faces


def mesh(name, geo, oriented=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(geo[0],[],geo[1])
    data.validate(verbose=False)
    if oriented:
        data.update()
        return data
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(data)
    bm.free()
    data.update()
    return data


def bore(data, cutters):
    """Вычислить профиль гнёзд на одной сменной заготовке в памяти."""
    src=bpy.data.objects.new('SM_Blank',data)
    cut=bpy.data.objects.new('SM_Mortises',mesh('Mortises',compound(cutters)))
    for ob in (src,cut):
        bpy.context.scene.collection.objects.link(ob)
    mod=src.modifiers.new('Sockets','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.solver='EXACT'
    mod.object=cut
    graph=bpy.context.evaluated_depsgraph_get()
    made=bpy.data.meshes.new_from_object(src.evaluated_get(graph))
    name=data.name
    tool=cut.data
    for ob in (src,cut):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in (tool,data):
        bpy.data.meshes.remove(m)
    made.name=name
    return made


def part(group, name, role, geo, pos=(0,0,0), rot=None, key=None, holes=()):
    """Коллекции сохраняют порядок сборки. role служит легендой сечений."""
    scene=bpy.context.scene
    cid=(scene.name,group)
    if cid not in COLS:
        col=bpy.data.collections.new(group)
        scene.collection.children.link(col)
        COLS[cid]=col
    mid=key or name
    if mid not in MESHES:
        base=mesh('G_'+name,geo)
        MESHES[mid]=bore(base,holes) if holes else base
    ob=bpy.data.objects.new('SM_'+name,MESHES[mid])
    COLS[cid].objects.link(ob)
    ob.location=pos
    if rot is not None:
        ob.rotation_euler=rot.to_euler()
    code=COLORS[role]
    ob.color=tuple(((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)
    ob['role']=role
    ob['step']=group
    return ob


def box(group,name,role,center,size,rot=None,holes=()):
    key=None if holes else ('box',*size)
    return part(group,name,role,block(*size),center,rot,key,holes)


def beam(group,name,role,p,q,w,d=None,n=16):
    p,q=Vector(p),Vector(q)
    v=q-p
    rot=v.to_track_quat('Z','Y').to_matrix()
    if d is None:
        return part(group,name,role,cylinder(w,v.length,n),(p+q)/2,rot,('round',w,round(v.length,6),n))
    return box(group,name,role,(p+q)/2,(w,d,v.length),rot)


def rx(a):
    return Matrix.Rotation(a,3,'X')


def ry(a):
    return Matrix.Rotation(a,3,'Y')


def rz(a):
    return Matrix.Rotation(a,3,'Z')
