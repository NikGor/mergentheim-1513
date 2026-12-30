"""Сечения по треугольникам после повторного открытия Blender. Все координаты в метрах."""
from collections import defaultdict
from pathlib import Path
import json
import sys
import bpy
import bmesh

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from spec import FRONT, BACK, HUB


def edges(ob,axis,value):
    mesh=ob.data
    coords=[ob.matrix_world@v.co for v in mesh.vertices]
    if min(p[axis] for p in coords)>value or max(p[axis] for p in coords)<value:
        return
    for tri in mesh.loop_triangles:
        points=[coords[k] for k in tri.vertices]
        cut=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if (a[axis]<value)!=(b[axis]<value):
                f=(value-a[axis])/(b[axis]-a[axis])
                q=tuple(round(a[k]+(b[k]-a[k])*f,6) for k in (1-axis,2))
                cut.append(q)
        if len(cut)==2 and cut[0]!=cut[1]:
            yield cut


def loops(segments):
    """Соединить отрезки с привязкой концов до 1 мкм."""
    links=defaultdict(list)
    for i,(a,b) in enumerate(segments):
        links[a].append((i,b))
        links[b].append((i,a))
    used=set()
    out=[]
    for i,(a,b) in enumerate(segments):
        if i in used:
            continue
        path=[a,b]
        used.add(i)
        while path[-1]!=a:
            choices=[(j,k) for j,k in links[path[-1]] if j not in used]
            if not choices:
                raise ValueError(f'Контур разорван около {path[-1]}')
            j,k=choices[0]
            used.add(j)
            path.append(k)
        out.append(path)
    return out


def inspect(scene):
    meshes=[o for o in scene.objects if o.type=='MESH']
    unique={o.data for o in meshes}
    errors=[]
    for data in unique:
        data.calc_loop_triangles()
        bm=bmesh.new()
        bm.from_mesh(data)
        nonmanifold=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
        if nonmanifold or bm.calc_volume(signed=True)<=0:
            errors.append((data.name,nonmanifold,bm.calc_volume(signed=True)))
        bm.free()
    allpts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    print(scene.name,'meshes, unique, tris',len(meshes),len(unique),
          sum(len(o.data.loop_triangles) for o in meshes))
    print('min max', [tuple(round(fn(q),6) for q in zip(*allpts)) for fn in (min,max)])
    print('nonmanifold or signed volume <=0',errors)
    return meshes,errors


def main():
    out=Path(sys.argv[sys.argv.index('--')+1])
    master=bpy.data.scenes['01_Wagon']
    bpy.context.window.scene=master
    bpy.context.view_layer.update()
    body,errors=inspect(master)
    bpy.context.window.scene=bpy.data.scenes['04_Street']
    bpy.context.view_layer.update()
    small,other=inspect(bpy.context.scene)
    sections={}
    for name,obs,axis,value in [
            ('A',body,1,.00031),('B',body,0,FRONT+.00031),('wheel',body,0,BACK+.00031),
            ('C',body,1,-HUB+.00031)]:
        row=[]
        for o in obs:
            seg=list(edges(o,axis,value))
            if seg:
                row.append(dict(id=o.name,role=o['role'],paths=loops(seg)))
        sections[name]=row
        print(name,len(row),'деталей')
    (out/'cuts.json').write_text(json.dumps(sections,separators=(',',':')))
    if errors+other:
        raise ValueError('Проверить топологию, см. список сетей выше')


if __name__=='__main__':
    main()
