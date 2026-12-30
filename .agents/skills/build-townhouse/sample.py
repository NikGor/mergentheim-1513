"""Собрать и проверить каменный и деревянный край одного пролёта. Blender -b -P ... -- output.blend"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"art/rathaus"))
import frame
import build

# Берём действительные размеры, вырезаем короткие участки прогонов по обе стороны оси.
def bay():
    source={p.key:p for p in frame.hall()}
    for j in (0,1):
        for stem in ("Pad","Plinth","Pier","Cap","Saddle"):
            name=f"{stem}_1_{j}"
            if name in source:
                yield source[name]
    x=frame.X[1]
    yield frame.box("Beam",3,"girder",x-.19,x+.19,0,frame.Y[1]+.86,3.20,3.62)
    for i,y in enumerate(frame.JOISTS[:11]):
        yield frame.box(f"Joist_{i}",4,"tie",x-.69,x+.69,y-.1,y+.1,3.62,3.95)


def check(scene):
    bpy.context.view_layer.update()
    def bounds(name):
        ob=scene.objects[name]
        pts=[ob.matrix_world@p.co for p in ob.data.vertices]
        return [tuple(op(p[i] for p in pts) for i in range(3)) for op in (min,max)]
    def seat(a,b):
        u,v=bounds(a),bounds(b)
        contact=[min(u[1][k],v[1][k])-max(u[0][k],v[0][k]) for k in (0,1)]
        assert abs(u[1][2]-v[0][2])<1e-5 and min(contact)>.14,(a,b,contact)
    for j in (0,1):
        names=[s+f"_1_{j}" for s in (["Pad","Plinth"] if j else ["Pad"])+["Pier","Cap","Saddle"]]+["Beam"]
        for a,b in zip(names,names[1:]):
            seat(a,b)
    for i in range(11):
        seat("Beam",f"Joist_{i}")


def main():
    out=Path(sys.argv[sys.argv.index("--")+1])
    if out.exists() or out.suffix!=".blend":
        raise ValueError("Укажи новый файл .blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    cache={}
    for p in bay():
        center=sum((Vector(x) for x in p.vertices),Vector())/len(p.vertices)
        ob=bpy.data.objects.new(p.key,build.mesh(p,center,cache))
        ob.location=center
        ob.color=build.color(frame.COLORS[p.role])
        scene.collection.objects.link(ob)
    check(scene)
    # Отрицательный контроль исключает проверку по одним лишь проектным отметкам.
    cap=scene.objects["Cap_1_1"]
    cap.location.z+=.014
    try:
        check(scene)
    except AssertionError:
        print("PASS 14 mm gap detected")
    else:
        raise RuntimeError("Проверка пропустила зазор")
    cap.location.z-=.014
    check(scene)
    build.camera(scene,False)
    bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()),compress=True)
    print("PASS bay",len(scene.objects)-1)


main()
