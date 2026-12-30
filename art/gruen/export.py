"""Экспорт открытого Gruen.blend во временный проект. Исходная сцена не записывается."""
import json
from pathlib import Path
import struct
import sys

import bmesh
import bpy
import numpy as np


def check_game(scene):
    counts = {}
    for ob in scene.objects:
        mesh = ob.data
        assert ob.location.length<1e-6 and np.allclose(ob.scale,(1,1,1))
        assert mesh.color_attributes.active_color.name=="Wear"
        assert mesh.color_attributes["Wear"].domain=="CORNER"
        assert mesh.color_attributes["Wear"].data_type=="FLOAT_COLOR"
        assert mesh.uv_layers.active.name=="UVMap"
        assert min(t.area for t in mesh.loop_triangles)>1e-10,ob.name
        counts[ob.name] = len(mesh.loop_triangles)
        for layer in mesh.uv_layers:
            assert np.isfinite(np.array([v.uv[:] for v in layer.data])).all()
        tag = ob["prototype"]
        if ob.name.startswith("COL_"):
            assert tag not in ("DitchWater","StreamWater","RunoffWater")
            continue
        if tag in ["AppleA","AppleB","AppleC","WillowA","WillowB","Vine"]:
            n = int(ob.name[-1])
            limits = (800,150,20) if tag=="Vine" else (8000,1500,150)
            assert counts[ob.name]<=limits[n] and (tag=="Vine" or len(mesh.materials)<=2)
        if any(m.name in ("MAT_Bark","MAT_Oak_Old") for m in mesh.materials):
            layer = mesh.uv_layers["Piece"]
            assert mesh.uv_layers[1].name=="Piece"
            for face in mesh.polygons:
                if mesh.materials[face.material_index].name not in ("MAT_Bark","MAT_Oak_Old"):
                    continue
                pairs = {tuple(layer.data[i].uv) for i in face.loop_indices}
                assert len(pairs)==1,ob.name
                ((u,v),) = pairs
                assert .69<=u<=1.23 and (2<=v<3 or 4<=v<5),(ob.name,u,v)
        if "_Water_" in ob.name:
            assert [m.name for m in mesh.materials]==["MAT_Water"]
            uv = mesh.uv_layers.active.data
            for face in mesh.polygons:
                a,b,c,d = [uv[i].uv for i in face.loop_indices]
                assert abs(a.x-b.x)<1e-5 and c.x>b.x
                assert mesh.vertices[face.vertices[2]].co.z<mesh.vertices[face.vertices[1]].co.z
    for tag in ("Stream","Ditch"):
        tri = sum(n for k,n in counts.items() if k.startswith("SM_"+tag+"_"))
        print(tag,tri/20,"triangles/m")
        assert tri<=5000
    return counts


def export(path):
    if path.exists():
        raise FileExistsError(path)
    scene = bpy.data.scenes["03_Game"]
    bpy.context.window.scene = scene
    expected = check_game(scene)
    for ob in scene.objects:
        ob.hide_set(False)
        ob.hide_render = False
        m = ob.data
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
        bm.to_mesh(m)
        bm.free()
        m.update()
    bpy.ops.export_scene.gltf(
        filepath=str(path),use_active_scene=True,export_animations=False,
        export_materials="VIEWPORT",export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,export_tangents=True,export_yup=True)
    raw = path.read_bytes()
    size = struct.unpack_from("<I",raw,12)[0]
    doc = json.loads(raw[20:20+size])
    counts = {}
    batches = 0
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        n = node["name"]
        assert n in expected,n
        counts[n] = 0
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            attrs = primitive["attributes"]
            assert {"TANGENT","COLOR_0","POSITION","TEXCOORD_0","NORMAL"}<=attrs.keys(),n
            if "Piece" in scene.objects[n].data.uv_layers:
                assert "TEXCOORD_1" in attrs,n
            counts[n] += doc["accessors"][primitive["indices"]]["count"]//3
            batches += 1
    assert counts==expected
    print("PASS green GLB",len(counts),"meshes",batches,"primitives",len(raw),"bytes")


if __name__=="__main__":
    export(Path(sys.argv[-1]).resolve())
