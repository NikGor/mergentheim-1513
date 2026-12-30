"""Снять реальные треугольники из сохранённой сцены и проверить разнесение."""
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import ENTRY, HALF
from parts import PREFIX

bpy.context.window.scene=bpy.data.scenes['St. Johannes | 1513']
s=bpy.context.scene
s.frame_set(1)
for col in bpy.data.collections:
    col.hide_viewport=False
bpy.context.view_layer.update()
def world(ob):
    # Blender не пересчитывает matrix_world скрытых лесов при прокрутке.
    # Читаем локальную матрицу и матрицу родителя, проверяем видимые экземпляры.
    m=ob.parent.matrix_world@ob.matrix_parent_inverse@ob.matrix_basis if ob.parent else ob.matrix_world
    if not ob.hide_viewport:
        assert (m.translation-ob.matrix_world.translation).length<1e-5,ob.name
    return m

objects=[ob for ob in s.objects if ob.type=='MESH']
data={}
before={}
for ob in objects:
    tmp=ob['part'][:2] in ('18','19')
    assert ob.name.startswith(PREFIX)
    if 'pair' in ob:
        assert ob.name==PREFIX+f"T{ob['pair']:02}_Tie"
        assert ob['reference_face']==('E' if ob['pair']<=10 else 'W')
    assert ob.hide_viewport==tmp and ob.hide_render==tmp
    assert not ob.modifiers and not ob.data.materials
    mesh=ob.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert bm.calc_volume(signed=True)>0 and all(e.is_manifold for e in bm.edges),ob.name
    bm.free()
    mesh.calc_loop_triangles()
    faces=[list(f.vertices) for f in mesh.loop_triangles]
    before[ob.name]=world(ob).copy()
    pts=[list(before[ob.name]@v.co+Vector((ENTRY,-HALF,0))) for v in mesh.vertices]
    data[ob.name.removeprefix(PREFIX)]=dict(role=ob['role'],group=ob['part'],pts=pts,tri=faces)
for frame in (1,16,31,37,46,61,1):
    s.frame_set(frame)
    for o in objects:
        mat=before[o.name]
        assert world(o).to_3x3()==mat.to_3x3()
        if frame==1:
            assert (world(o).translation-mat.translation).length<1e-5
        if frame==61 and o['part'][:2]!='17':
            assert not o.hide_render and not o.hide_viewport
            assert (world(o).translation-mat.translation).length>.1,o.name
    print(f'Frame {frame}, visible {sum(not o.hide_render and not o.users_collection[0].hide_render for o in objects)}')
for a,b in [(1,16),(17,17),(18,19)]:
    sel=[v for v in data.values() if a<=int(v['group'][:2])<=b]
    print(a,b,'bodies',len(sel),'verts',sum(len(o['pts']) for o in sel),'tris',sum(len(o['tri']) for o in sel))
print('Watch anchor',tuple(bpy.data.objects['ANCHOR_place__tower_watch'].location))
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(data,separators=(',',':')))
