"""Проверка двух водоводов из городской поставки мельниц. Можно приложить их к временной пробе."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import ROOT,SITES,BRIDGES,map_to_site
sys.path.insert(0,str(ROOT/'tools/spielreife'))
from asset import collision_uv,triangulate,verify_surface


def tree(mesh,points):
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons(points,[t.vertices[:] for t in mesh.loop_triangles],all_triangles=True)


def preview(folder,k,parts):
    """Местные оси мостка, исходные UV. В город эти временные файлы не ставятся."""
    scene=bpy.data.scenes.new(k+'_Water')
    bpy.context.window.scene=scene
    for src,points in parts:
        me=src.data.copy()
        for vert,point in zip(me.vertices,points):
            vert.co=point
        me.update()
        for i,m in enumerate(me.materials):
            me.materials[i]=bpy.data.materials[m.name.split('.')[0]]
        triangulate(me)
        obj=bpy.data.objects.new(src.name,me)
        if src.name.startswith('COL_'):
            collision_uv(me)
        else:
            verify_surface(obj)
        scene.collection.objects.link(obj)
        obj.select_set(True)
    bpy.context.view_layer.update()
    result=bpy.ops.export_scene.gltf(
        filepath=str(folder/(k+'_water.glb')),export_format='GLB',use_active_scene=True,use_selection=True,
        export_materials='VIEWPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=False,
        export_tangents=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False)
    assert 'FINISHED' in result


def inspect(folder=None):
    # Только в памяти Blender. Загружаем сетки, не присоединяя сцены другой задачи.
    path=ROOT/'art/muehlen/city.json'
    rows={r['asset']:r for r in json.loads(path.read_text())['items']}
    reaches={'IntakeTrestles':'O','Outfall':'H','HadertorRun':'H','StadtFeed':'O'}
    source=ROOT/rows['IntakeTrestles']['source']
    with bpy.data.libraries.load(str(source),link=False) as (available,objects):
        objects.objects=[n for n in available.objects if any(
            n.startswith('SM_'+label+'_') and n.endswith('_LOD0') and '_Ditch_' not in n
            or n=='COL_'+label and label!='StadtFeed' for label in reaches)]
    found=set()
    parts={'H':[],'O':[]}
    for item in objects.objects:
        label=item.name.split('_')[1]
        k=reaches[label]
        spec=BRIDGES[k]
        row=rows[label]
        assert ROOT/row['source']==source
        x,z,h=row['points'][0] if row['kind']=='prop' else (0,0,0)
        points=[Vector((*map_to_site(k,(x+q.co.x,z-q.co.y)),h+q.co.z-SITES[k][3]))
                for q in item.data.vertices]
        parts[k].append((item,points))
        water=tree(item.data,points)
        scene=bpy.data.scenes['Game_'+spec.asset]
        key='COL_'+spec.asset if item.name.startswith('COL_') else 'SM_'+spec.asset+'_Body_LOD0'
        bridge=scene.objects[key]
        body=tree(bridge.data,[q.co for q in bridge.data.vertices])
        hits=body.overlap(water)
        # Ближайшая из вершин — контрольный размер, не нижняя оценка зазора между рёбрами.
        best=min(min(body.find_nearest(p)[3] for p in points),
                 min(water.find_nearest(q.co)[3] for q in bridge.data.vertices))
        print(key,item.name,len(hits),'пересечений, от вершины до поверхности, мм',round(1000*best,2),flush=True)
        assert not hits and 0<best<1.5,(item.name,hits[:5])
        found.add(label)
    assert found==set(reaches),found
    print('Проверены оба водовода',sorted(found))
    if folder is not None:
        if folder.is_relative_to(ROOT) or not (folder/'.bridge-test').is_file():
            raise ValueError('Нужен отдельный пробный проект export.py --prepare')
        for k,items in parts.items():
            preview(folder,k,items)


if __name__=='__main__':
    inspect(Path(sys.argv[-1]).resolve() if '--' in sys.argv else None)
