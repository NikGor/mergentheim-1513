"""Запустить на сохранённом .blend. Внутренние узлы измеряются после модификаторов."""
import sys
from pathlib import Path
from dataclasses import replace
from collections import defaultdict, Counter

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode = True
from frame import Part,frame,EAVE,FOOT,OUTER,PITCH,IRON
from exterior import game_parts,sign
from measure import survey
from movement import exercise


def main():
    scene = bpy.context.scene
    for collection in bpy.data.collections:
        collection.hide_viewport = False
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    assert scene.unit_settings.scale_length==1
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            assert im.filepath.startswith('//../materials/maps/') and Path(bpy.path.abspath(im.filepath)).is_file(),im.filepath

    # Перечитываем реальные координаты с размещением объекта, включая правки после сохранения.
    recovered = []
    for ob in scene.objects:
        if 'stock' in ob:
            m = ob.data
            recovered.append(Part(ob['layer'],ob['stock'],[tuple(ob.matrix_world @ v.co) for v in m.vertices],
                               [list(f.vertices) for f in m.polygons],m.materials[0].name[4:],tuple(ob['fibre'])))
    assert not survey(recovered,True)
    source = list(frame(True))
    assert set((p.group,p.name) for p in recovered)==set((p.group,p.name) for p in source)
    batches = defaultdict(list)
    for p in game_parts(source,0):
        batches[p.pivot].append(p)
    checked = []
    trees = []
    for k,batch in enumerate(batches.values()):
        tag = 'Shell' if not k else batch[0].group.capitalize()+str(k)
        ob = scene.objects[f'SM_Ochsenwirt_{tag}_LOD0']
        mesh = ob.data
        start = 0
        if k:
            assert (ob.location-Vector(batch[0].pivot)).length<.00001
            assert abs(ob['swing']-batch[0].swing)<.01
            assert abs(ob.rotation_euler.z-np.radians(ob['rest']))<.00001
        for p in batch:
            points = [tuple(mesh.vertices[start+j].co+ob.location) for j in range(len(p.points))]
            assert np.allclose(points,p.points,atol=.00001),p.name
            start += len(points)
            checked.append(replace(p,points=points))
        assert start==len(mesh.vertices)
        trees.append(BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],
                                          [tuple(f.vertices) for f in mesh.polygons]))
    assert not exercise(checked)
    assert [p.name for p in sign(0) if p.mat==IRON]==['Catch0','Catch1']

    # Лучи по шагу 7 см ловят исчезнувшие поля, неплотный косяк или щель в щипце.
    missed = []
    hits = 0
    for side in (-1,1):
        for i in range(-48,49):
            x = i*.071+.012
            top = max(5.77,FOOT+(OUTER-abs(x))*PITCH)
            for z in np.arange(.08,top-.02,.071):
                at = (x, -2 if side<0 else 13.86,z)
                if not any(t.ray_cast(at,(0,-side,0),2.40)[0] is not None for t in trees):
                    missed.append((side,x,z))
                hits += 1
        for i in range(165):
            y = .121+.0704*i
            for z in np.arange(.068,5.75,.071):
                if not any(t.ray_cast((side*4,y,z),(-side,0,0),.9)[0] is not None for t in trees):
                    missed.append((side,y,z))
                hits += 1
    print('Проверено лучами',hits,'пропусков',len(missed),missed[:8])
    assert not missed
    # Косой свет обнаружил четыре сантиметра не закрытого снизу неба
    # за зашивкой, куда горизонтальные лучи не попадали.
    for x in (-2.67,-1.28,-.58,.74,1.56,2.25,3.04):
        for y in (-.11,-.06,-.035,-.005):
            hit = trees[0].ray_cast((x,y,2.71),(0,0,1),.015)
            assert hit[0] is not None, ('Низ консоли',x,y)
    print('Проверено снизу под выносом 28 точек')
    for ob in (q for q in scene.objects if q.name.startswith('SM_') or q.name.startswith('COL_')):
        m = ob.data
        attr = m.color_attributes.active_color
        assert attr.name=='Wear' and attr.domain=='CORNER' and attr.data_type=='FLOAT_COLOR'
        assert m.uv_layers.active and min(f.area for f in m.polygons)>1.e-9,ob.name
    for key in ('COL_Ochsenwirt','PropsCollision'):
        col = scene.objects[key].data
        assert set(Counter(e for p in col.polygons for e in p.edge_keys).values())=={2}

    def volume(key):
        ob = scene.objects['Detail_'+key].evaluated_get(graph)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        assert all(e.is_manifold for e in bm.edges),key
        val = bm.calc_volume(signed=True)
        bm.free()
        return val
    # Сквозное сверление: сверло проходит через 2 щеки и через весь шип.
    drill = 8*np.sin(np.pi/8)*.01005**2
    for key,val in [('Joint_Beam',1.06*.2*.18-.1206*.0606*.11-drill*(.2-.0606)),
                    ('Joint_Tongue',.12*.06*.10-drill*.06),('Heel_Tie',.18*.24-.1206*.0606*.11)]:
        actual = volume(key)
        assert abs(actual-val)<1.e-6,(key,actual,val)
    assert 0<volume('Wattle_Rail')<1.16*.2*.14
    assert 0<volume('Wattle_Sill')<1.16*.2*.18
    # Сначала вынуть нагель к улице, затем поднять шип. Проверяем реальные грани
    # гнёзд после Boolean по всей длине, а не только в конечном положении.
    def tree(key,delta=(0,0,0)):
        obj = scene.objects['Detail_'+key].evaluated_get(graph)
        return BVHTree.FromPolygons([obj.matrix_world @ v.co+Vector(delta) for v in obj.data.vertices],
                                   [tuple(poly.vertices) for poly in obj.data.polygons])
    seat, tenon = tree('Joint_Beam'), tree('Joint_Tongue')
    for mm in range(0,231,2):
        peg = tree('Joint_Peg',(0,-mm/1000,0))
        assert not peg.overlap(seat) and not peg.overlap(tenon),mm
    for mm in range(0,121,2):
        lifted = tree('Joint_Tongue',(0,0,mm/1000))
        assert not lifted.overlap(seat) and not lifted.overlap(peg),mm
    print('Извлечение нагеля и шипа через 2 мм, положений 116 + 61')
    # Плотницкие углы, не только общий габарит. В четвертях угла каждый раз свой брус.
    for j in (0,1):
        half = scene.objects[f'02_Hall_FRail0_{j}_0']
        assert abs(min(v.co.x for v in half.data.vertices)-(-3.62+.2*j))<.00001
    gap_left = 4.325-.26-abs(EAVE[0])
    gap_right = 4.011-.15-EAVE[1]
    assert min(gap_left,gap_right)>.09
    print('До границы соседней кровли, м',round(gap_left,3),round(gap_right,3))
    # Две крайние и рядовая плитки. Проверка при обоих смещениях шва.
    def tile_extent(key):
        mesh = scene.objects['Detail_RoofTest_'+key].data
        along = Vector((-1,0,PITCH)).normalized()
        return [v.co.dot(along) for v in mesh.vertices[:11]]
    a,b = tile_extent('Tile0_2'),tile_extent('Tile2_2')
    lap = max(a)-min(b)
    edge_lap = max(a)-sorted(b)[-3]
    assert lap>.067 and edge_lap>.05
    print('Черепица: нахлёст через ряд по центру',round(lap,4),'по краю',round(edge_lap,4))
    print('PASS Blender')


main()
