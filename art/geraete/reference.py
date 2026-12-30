"""Срез настоящего фасада Ochsengasse 13 III для одной камеры пробы. Без записи в дом."""
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from game_mesh import Batch,OAK,NEW,IRON,BOARD

palette={'MAT_Hewn_oak':NEW,'MAT_Forged':IRON,'MAT_Rubble':'MAT_Rubble',
         'MAT_Lime_on_clay':'MAT_Lime','MAT_Fired_clay':'MAT_Clay','MAT_Herbs':'MAT_Grass',
         'MAT_Linen':'MAT_Sackcloth'}
scene=bpy.context.scene
sample=Batch(0)
for o in scene.objects:
    if o.type!='MESH' or o.hide_render:
        continue
    group=o.users_collection[0].name.split('_')[-1]
    if group not in ('Bearings','Bases','Frame','Ties','Shutters','Fittings','Openings','Infill','Cooper','Decks'):
        continue
    # В кадре только первый и второй этаж с улицы. Сохраняем геометрию модели, цвет даёт палитра игры.
    by_slot={}
    source=o.data
    world=o.matrix_world
    for f in source.polygons:
        x,y,z=world@f.center
        if abs(x)>4.12 or y>1.92 or y< -2.02 or z>6.36 or z<-.4:
            continue
        slot=source.materials[f.material_index].name
        vs,fs,indices=by_slot.setdefault(slot,([],[],{}))
        for j in f.vertices:
            if j not in indices:
                indices[j]=len(vs)
                vs.append(world@source.vertices[j].co)
        fs.append(tuple(indices[j] for j in f.vertices))
    for slot,(vs,fs,_) in by_slot.items():
        grain=max(range(3),key=lambda j:o.dimensions[j])
        sample.add((vs,fs),palette.get(slot,BOARD if group in ('Shutters','Cooper') else OAK),grain,age=.68)
bpy.ops.wm.read_factory_settings(use_empty=True)
m=sample.create('Facade',oriented=True)
ob=bpy.data.objects.new('SM_Facade_LOD0',m)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=sys.argv[-1],export_format='GLB',use_selection=True,
    export_materials='VIEWPORT',export_vertex_color='ACTIVE',export_tangents=True,
    export_animations=False,export_cameras=False,export_lights=False)
print('PASS facade',len(m.loop_triangles))
