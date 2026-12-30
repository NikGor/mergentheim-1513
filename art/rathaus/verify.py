"""Сверка записанных объектов с проектными контурами. Для обмеров — фактические вершины."""
import json
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame


def read_scene(scene, exploded):
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    actual = {o["part"]: o for o in scene.objects if o.type=='MESH'}
    expected = list(frame.parts(exploded))
    assert len(actual)==len(expected)==sum(o.type=='MESH' for o in scene.objects)
    points,triangles,err = {},0,0.
    for p in expected:
        obj = actual[p.key]
        assert obj["group"]==p.group and obj["role"]==p.role and not obj.material_slots, p.key
        assert list(map(tuple,p.faces))==[tuple(f.vertices) for f in obj.data.polygons], p.key
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        assert all(e.is_contiguous and e.is_manifold for e in bm.edges), p.key
        assert bm.calc_volume(signed=True)>0
        bm.free()
        off = Vector(frame.OFFSETS[p.group-1] if exploded else (0,0,0))
        v = [obj.matrix_world @ q.co for q in obj.data.vertices]
        assert len(v)==len(p.vertices)
        deviation = max((a-off-Vector(b)).length for a,b in zip(v,p.vertices))
        assert deviation<1.e-5, f"{scene.name}/{p.key}: {deviation*1000:.5f} mm"
        err = max(err,deviation)
        points[p.key] = [tuple(q) for q in v]
        triangles += sum(len(f.vertices)-2 for f in obj.data.polygons)
    print(f"RATHAUS {scene.name} objects={len(points)}, tri={triangles}, max_error={err*1000:.5f} mm")
    return points


def main():
    src = bpy.data.scenes["01_Frame"]
    game=bpy.data.scenes["00_Game"]
    for obj in game.objects:
        if obj.name.startswith("SM_"):
            assert obj.data.uv_layers.active_index==0
            assert list(obj.data.uv_layers.keys())==["UVMap","Piece"]
            assert obj.data.color_attributes.active_color.name=="Wear"
    if "02_Assembly" not in bpy.data.scenes:
        from form import Survey as House
        house=House("Tuchhaus" if "COL_Tuchhaus" in game.objects else "Gewuerz")
        assert (game.objects["ANCHOR_"+house.anchor].location-Vector((house.door,0,0))).length<1.e-5
        bpy.context.window.scene=src
        bpy.context.view_layer.update()
        parts=house.structure().pieces
        data={}
        for i,piece in enumerate(parts):
            p=piece.solid
            key=f"{p.key}_{i:04}"
            ob=src.objects["Frame_"+key]
            pts=[ob.matrix_world@v.co for v in ob.data.vertices]
            assert list(map(tuple,p.faces))==[tuple(f.vertices) for f in ob.data.polygons]
            assert len(pts)==len(p.vertices)
            assert max((Vector(a)-b).length for a,b in zip(p.vertices,pts))<1.e-5,key
            data[key]=list(map(tuple,pts))
        assert len(data)==sum(ob.type=='MESH' for ob in src.objects)
        Path(sys.argv[sys.argv.index("--")+1]).write_text(json.dumps(data))
        print("PASS",house.name,len(data))
        return
    assert (game.objects["ANCHOR_place__town_hall"].location-Vector((frame.MARCH,0,0))).length<1.e-5
    data = {"frame":read_scene(src,False)}
    if "--frame-only" not in sys.argv:
        other = bpy.data.scenes["02_Assembly"]
        data["assembly"] = read_scene(other,True)
        for obj in src.objects:
            if obj.type=='MESH':
                assert other.objects["SM_Rathaus_EXP_"+obj["part"]].data == obj.data
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args and args[0]!="--frame-only":
        Path(args[0]).write_text(json.dumps(data))
    print("RATHAUS geometry verified")


if __name__=="__main__":
    main()
