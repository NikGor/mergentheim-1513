"""Повторно открыть blend в Blender. Снять мировые координаты и проверить разборку."""
import json
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
destination=Path(sys.argv[sys.argv.index("--")+1])
assembly=bpy.data.scenes["01_Castle"]
parts={}
tris=0
surface=0
bpy.context.view_layer.update()
for ob in assembly.objects:
    if ob.type!="MESH":
        continue
    mesh=ob.data
    key=ob.name.removeprefix("SM_Schloss_")
    assert key not in parts, key
    bm=bmesh.new()
    bm.from_mesh(mesh)
    if key!="terrain":
        assert all(e.is_manifold for e in bm.edges),key
        assert bm.calc_volume(signed=True)>0,key
    assert min(face.calc_area() for face in bm.faces)>1e-8,key
    bm.free()
    mesh.calc_loop_triangles()
    tris+=len(mesh.loop_triangles)
    if int(ob["group"][:2])>=30:
        surface+=len(mesh.loop_triangles)
    parts[key]=dict(group=ob["group"],role=ob["role"],
                    v=[list(ob.matrix_world @ v.co) for v in mesh.vertices],
                    e=[list(e.vertices) for e in mesh.edges],
                    t=[list(t.vertices) for t in mesh.loop_triangles])
print("Сборка",len(parts),"тел. Треугольников",tris,"в т.ч. контекст",surface)
print("Меш-пласты без замыкания: terrain. Замкнутых мешей",len(parts)-1)
if "02_Assembly" in bpy.data.scenes:
    exploded=bpy.data.scenes["02_Assembly"]
    exploded.view_layers[0].update()
    maximum=0
    count=0
    for ob in exploded.objects:
        if ob.type!="MESH":
            continue
        key=ob["original"]
        if key not in parts:
            assert ob["group"].startswith("2") and int(ob["group"][:2])>20
            parts[key]=dict(group=ob["group"],role=ob["role"],v=[],e=[],t=[])
        else:
            assert ob.data==assembly.objects["SM_Schloss_"+key].data
            count+=1
        pts=[ob.matrix_world @ v.co for v in ob.data.vertices]
        delta=Vector(ob["offset"])
        actual=parts[key]
        actual["exploded"]=[list(v) for v in pts]
        if actual["v"]:
            maximum=max(maximum,max((p-delta-Vector(q)).length for p,q in zip(pts,actual["v"],strict=True)))
    assert count==sum(int(p["group"][:2])<=20 for p in parts.values())
    print("Общих сеток",count,"макс. ошибка сборки, м",maximum)
    assert maximum<.00002
else:
    print("Только собранная сцена")
destination.write_text(json.dumps(parts,separators=(",",":")))
