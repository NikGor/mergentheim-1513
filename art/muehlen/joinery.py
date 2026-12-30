"""Врезки по действительным смежным телам. Геометрия только в сборочной модели."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector

import layout as L


def tooth():
    # Левый и правый профили симметричны. Радиус включает 0,45 мм зазора.
    # Число сечений у головки повышено. Минимум берётся по обеим кромкам по Z.
    angle=np.linspace(-.32,.32,3841)[:,None]
    phase=(np.arange(8)+.5)*math.tau/8+9*angle
    x=L.PX+L.PINION*np.cos(phase)
    y=L.PINION*np.sin(phase)
    profile=[(1.615,.031),(1.725,.031),(1.75,.039)]
    for u in np.linspace(1.858,1.928,15):
        d=.02345**2-(u-x)**2
        c=(y+L.PITCH*np.sin(angle))/np.cos(angle)
        lower=c-np.sqrt(np.maximum(d,0))/np.cos(angle)-.024*np.abs(np.tan(angle))
        width=np.min(np.where((c>0)&(d>=0),lower,1.))
        profile.append((u,min(.039,float(width))))
    # Контур по хордам выпуклых участков проверяется затем по реальным граням.
    loop=profile+[(x,-y) for x,y in reversed(profile)]
    n=len(loop)
    verts=[(x-1.725,y,z) for z in (-.024,.024) for x,y in loop]
    faces=[tuple(range(n)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    return verts,faces


def slot(scene, body, tools):
    """Каждый рез выполняется один раз, с выборкой в хозяине гнезда."""
    if not tools:
        return
    inv=body.matrix_world.inverted()
    bm=bmesh.new()
    for tool in tools:
        tr=inv@tool.matrix_world
        verts=[bm.verts.new(tr@v.co) for v in tool.data.vertices]
        for f in tool.data.polygons:
            bm.faces.new([verts[j] for j in f.vertices])
    cut=bpy.data.meshes.new("mortise")
    bm.to_mesh(cut)
    bm.free()
    probe=bpy.data.objects.new("gauge",cut)
    scene.collection.objects.link(probe)
    probe.matrix_world=body.matrix_world
    mod=body.modifiers.new("Housing","BOOLEAN")
    mod.operation="DIFFERENCE"
    mod.solver="EXACT"
    mod.object=probe
    graph=bpy.context.evaluated_depsgraph_get()
    new=bpy.data.meshes.new_from_object(body.evaluated_get(graph))
    body.modifiers.remove(mod)
    bpy.data.objects.remove(probe,do_unlink=True)
    bpy.data.meshes.remove(cut)
    bm=bmesh.new()
    bm.from_mesh(new)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000003)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    assert len(bm.faces)>0 and all(e.is_manifold for e in bm.edges),body.name
    bm.to_mesh(new)
    bm.free()
    old=body.data
    body.data=new
    if not old.users:
        bpy.data.meshes.remove(old)
    new.materials.clear()
    new.name="Housing_"+body.name


def machine(scene,prefix):
    bpy.context.window.scene=scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    def ob(s):
        return scene.objects["SM_"+prefix+"_"+s]
    def cut(host,*tools):
        slot(scene,ob(host),list(map(ob,tools)))
    if prefix=="Engineer":
        for j in (-1,1):
            cut(f"Cheek_{j}","SheavePin")
        return
    cut("Shaft","Journal_0","Journal_1")
    for k in range(3):
        cut(f"Hub_{k}",*[f"Spoke_{k}_{i}" for i in range(8)])
        for j in range(8):
            # Обод начинается у +Y, спицы у +Z.
            group=[f"Spoke_{k}_{(j-2)%8}"]
            if k==2:
                group.extend(f"Cog_{(9*(j-2)+i)%72:02}" for i in range(-4,5))
            cut(f"Felloe_{k}_{j}",*group)
    for k in (-1,1):
        cut(f"Disc_{k}",*[f"Stave_{j}" for j in range(8)])
    cut("Runner","Rynd")
    cut("Rynd","Spindle")
