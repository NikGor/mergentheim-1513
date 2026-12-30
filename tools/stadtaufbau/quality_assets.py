"""Временные варианты предельного стенда. Рабочие лимиты экспорта не меняются."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"spielreife"))
import asset


def tiles(columns):
    """Дополнительная геометрия без дублирования фасада. Два ската по 25 рядов."""
    vertices, faces, coords = [],[],[]
    for sign in (-1,1):
        across = Vector((0,1,0))
        up = Vector((-sign*4.15,0,7.11))
        normal = sign*across.cross(up).normalized()
        for row in range(25):
            for col in range(columns):
                first = len(vertices)
                for top in (0,1):
                    for left,high in ((0,0),(1,0),(1,1),(0,1)):
                        t = (row+high*.992)/25
                        y = (col+left*.992)/columns * (13.86-1.87*max(0,(t-.60)/.4))
                        depth = .001+top*(.014 if high else .026)
                        vertices.append(Vector((sign*4.15,-.49,5.31))+up*t+across*y+normal*depth)
                        coords.append((y,t*up.length))
                for face in [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
                    faces.append(tuple(first+i for i in face[::sign]))
    mesh = bpy.data.meshes.new("Roof")
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(bpy.data.materials["MAT_Tile"])
    uv = mesh.uv_layers.new()
    wear = mesh.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
    for p in mesh.polygons:
        side = p.index%5!=0
        for i in p.loop_indices:
            j = mesh.loops[i].vertex_index
            t = coords[j]
            if side:
                t = (t[0] if p.index%5 in [1,3] else t[1], .02 if j%8>=4 else 0)
            uv.data[i].uv = t
            wear.data[i].color = (.04,.02,.15,.58)
    mesh.color_attributes.active_color = wear
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("SM_Probe_Roof_LOD0",mesh))


def make():
    path,target = sys.argv[-2:]
    target = int(target)
    if target in (30000,45000):
        tiles(30 if target==30000 else 60)
        kind,key = "house","Probe"
    elif target==120000:
        kind,key = "special","Hadertor"
    else:
        raise ValueError(target)
    # Отдельный процесс Blender и отдельный набор для замера, без флага обхода у сборки города.
    levels,slots = asset.LIMITS[kind]
    asset.LIMITS[kind] = ((target,*levels[1:]),slots)
    spec = dict(asset=key,kind=kind,freeze=True,anchors=[],ceiling=kind=="special")
    sys.argv[-1] = json.dumps(spec)
    counts = asset.main()
    assert counts[0][0] in (target,target-1) and counts[0][1]==slots[0]


if __name__=="__main__":
    make()
