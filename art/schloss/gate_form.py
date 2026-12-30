"""Макет Schloßthor для проверки формы. Работает в памяти, Castle.blend не сохраняет."""
from pathlib import Path
import math
import sys

# Координаты отсчитываются от плоскости городского порога по направлению во двор.
DEPTH = math.hypot(9.005, 5.125)
EAVES = 14.18
TOP = 20.69
WATCH = (-3.46, -1.32, 5.87, 8.29)
FRONT = [(-2.10, 6.83, .18, .71), (1.42, 10.91, .44, .48)]
BACK = [(-2.52, 6.91, .58, .81), (.95, 10.75, .53, .88)]
STAIRS = (-13.80, -8.16, 5.99, 6.98)
HUT = (-7.54, -4.35, 7.33, DEPTH)
WALK = 4.70


def render(folder):
    import bpy
    import bmesh
    from mathutils import Vector
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    world=bpy.data.objects["ROOT_Schlosstor"].matrix_world.copy()
    # Используем только геометрию подхода. Не правим и не сохраняем исходный файл.
    for obj in list(scene.objects):
        if obj.type!="MESH" or not obj.name.endswith("_LOD0") or not obj.name.startswith(
                ("SM_Burgbruecke","SM_SchlossWalk","SM_SchlossReturn","SM_SchlossCourt")):
            continue
        pose=world.inverted() @ obj.matrix_world
        obj.parent=None
        obj.matrix_world=pose
        # Убрать прозрачные карточки растительности.
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        idx=obj.data.materials.find("MAT_Sign")
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==idx],context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.materials.clear()
        obj["study"]=True
    for obj in list(scene.objects):
        if not obj.get("study"):
            bpy.data.objects.remove(obj,do_unlink=True)

    def put(data):
        obj=bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(obj)
        return obj

    def shape(v,f):
        mesh=bpy.data.meshes.new("Study")
        mesh.from_pydata(v,[],f)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        return put(mesh)

    def slab(points,start,end,across=False):
        n=len(points)
        v=[(t,x,z) if across else (x,t,z) for t in (start,end) for x,z in points]
        return shape(v,[list(range(n)),list(range(n,2*n))]+
                     [[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)])

    def box(a,b,c,d,z,h):
        return slab([(a,z),(b,z),(b,h),(a,h)],c,d)

    def cut(obj,tool):
        bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new("Opening","BOOLEAN")
        mod.operation="DIFFERENCE"
        mod.object=tool
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(tool,do_unlink=True)

    body=box(-4.35,4.35,0,DEPTH,-5.7,EAVES)
    def tunnel(r,h,a,b):
        arc=[(r*math.cos(j*math.pi/48),h+r*math.sin(j*math.pi/48)) for j in range(49)]
        cut(body,slab([(-r,-.15),(r,-.15),*arc],a,b))
    tunnel(1.80,2.86,-.1,DEPTH+.1)
    tunnel(2.12,3.37,.67,DEPTH-.67)
    for k in (-1,1):
        box(k*1.922-.067,k*1.922+.067,1.02,2.93,.035,3.14)
        box(k*1.96-.212,k*1.96+.212,-.045,.68,2.74,2.86)
    for j in range(28):
        slab([(r*math.cos(i*math.pi/28),2.86+r*math.sin(i*math.pi/28))
              for r,i in [(1.8,j+.012),(1.8,j+.988),(2.12,j+.988),(2.12,j+.012)]],-.009,0)
    # Отдельный малый вынос у северного края моста, доступ из нижнего поста.
    a,b,z,h=WATCH
    cut(body,box(a+.28,b-.28,-.1,1.48,z,h-.18))
    bay=box(a,b,-1.13,0,z,h)
    cut(bay,box(a+.22,b-.22,-.92,.1,z+.13,h-.16))
    for x in (a+.24,b-.24):
        slab([(0,4.71),(-1.09,5.67),(-1.09,z),(0,z)],x-.16,x+.16,True)
    slab([(-1.29,h-.02),(.02,h+.8),(.02,h+.96),(-1.29,h+.14)],a-.125,b+.125,True)
    for (x,z,w,h),obj,y in [(FRONT[0],bay,-1.13),(FRONT[1],body,0)]:
        cut(obj,box(x-w/2,x+w/2,y-.1,y+1,z,z+h))
    for x,z,w,h in BACK:
        cut(body,box(x-w/2,x+w/2,DEPTH-1,DEPTH+.1,z,z+h))
    cut(body,box(-4.55,-3.15,4.82,5.73,WALK,WALK+2.10))
    hut=box(*HUT,-.55,3.20)
    cut(hut,box(-5.81,-4.88,DEPTH-.64,DEPTH+.1,-.03,2.08))
    cut(hut,box(-7.65,-7.,7.86,8.46,1.17,1.94))
    slab([(7.2,3.13),(10.61,2.76),(10.61,2.92),(7.2,3.29)],-7.66,-4.33,True)
    x,X,y,Y=STAIRS
    for i in range(24):
        u=x+(X-x)*i/24
        v=x+(X-x)*(i+1)/24
        level=WALK*(i+1)/24
        box(u,v,y,Y,level-.20,level)
    box(X,X+1.04,5.66,Y,WALK-.21,WALK)
    for u in (X+.15,X+.92):
        box(u-.07,u+.07,Y-.18,Y,-.25,WALK)
    # Прежнее ограждение перекрывает высадку. Пока в листе оно показано без выреза.
    box(-4.46,4.46,-.11,DEPTH+.11,EAVES,EAVES+.20)
    e=EAVES+.24
    shape([(-4.58,-.23,e),(4.58,-.23,e),(4.58,DEPTH+.23,e),(-4.58,DEPTH+.23,e),
           (-1.12,DEPTH/2,TOP),(1.12,DEPTH/2,TOP)],
          [(0,1,2,3),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)])
    box(-56,56,DEPTH+.42,120,-1,0)
    scene.world=bpy.data.worlds.new("Sky")
    scene.world.color=(.37,.39,.42)
    scene.render.engine="CYCLES"
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=2
    scene.render.resolution_x=850
    scene.render.resolution_y=1180
    scene.render.resolution_percentage=100
    sun=put(bpy.data.lights.new("Sun","SUN"))
    sun.data.energy=3.0
    sun.data.angle=.10
    sun.rotation_euler=Vector((.85,.56,-.92)).to_track_quat("-Z","Y").to_euler()
    camera=put(bpy.data.cameras.new("Bridge"))
    camera.location=(.98,-10.96,1.665)
    camera.data.lens=18.0
    camera.rotation_euler=(Vector((0,0,7.23))-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(folder/"guard.png")
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    render(Path(sys.argv[-1]))
