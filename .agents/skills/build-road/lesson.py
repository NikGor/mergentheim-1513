"""Собирает западный переезд из тех же ячеек, что и уличный остов."""
import sys
from pathlib import Path
from math import isclose

import numpy as np

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'art/strassen'))
from layout import PATCH, ZW, BANK, channel, layers, market
from parts import DETAIL, LIFTS, VIEW, street


def section(z):
    """Проверить назначение уступа под доской и порядок слоёв на месте."""
    pieces=channel(z,ZW)
    bed=next(p for p in pieces if p[0]=='Bed')
    left,right=[p for p in pieces if p[0]=='Cheek']
    cover=[p for p in pieces if p[0]=='Board']
    assert np.allclose([left[3],right[3]],bed[4])
    clear=right[1]-left[2]
    assert isclose(clear,.60)
    if cover:
        _,a,b,bottom,top=cover[0]
        assert np.allclose([bottom,bottom],[left[4],right[4]])
        assert np.allclose([top-bottom,bottom-bed[4],left[2]-a,b-right[1]],[.10,.26,.18,.18])
    return bed[4],left[4],bool(cover)


def exercise():
    layers_mm=[round((base-top)*1000) for name,base,top in layers('Paving') if name!='Soil']
    assert layers_mm==[160,60,140]
    low,high=PATCH[2:]
    h0,h1=section(low),section(high)
    assert h1[0]>h0[0] and h1[2] and not h0[2]
    assert np.allclose([h0[1]-h0[0],h1[1]-h1[0]],[.36,.26])
    assert market(69.)[3][1]<min(market(69.)[i][1] for i in [2,4,5])
    parts={k:v for k,v in street().items.items() if k[0]==DETAIL}
    assert {k[2] for k in parts}==set(LIFTS)
    boards=[np.array(cell) for (_,role,_,_),cells in parts.items() if role=='Board' for cell in cells]
    assert len(boards)==7
    for plank in boards:
        assert np.allclose(np.ptp(plank,axis=0)[:2],[2*BANK,.20])
    # Отрицательный опыт. Лишний лежень поднимает верх и образует порог.
    _,_,_,seat,rim=channel(69.,ZW)[-1]
    assert isclose(seat+.10,rim) and not isclose(seat+.20,rim)
    print('Проверено сеток',len(parts),'плах',len(boards),'падение дна, мм',round(1000*(h1[0]-h0[0]),2))
    return parts


def workshop(parts):
    import bpy
    from mathutils import Vector
    from build import init,collections,camera,shading
    from check_blend import top_mesh,support
    dest=Path.home()/'.cache/hohenlohe1380/work/strassen/lesson.blend'
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        raise FileExistsError('Учебный файл уже есть, сохрани свою версию под другим именем')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='01_Crossing'
    init(scene)
    linked=collections(scene,parts)[DETAIL].objects
    bpy.context.view_layer.update()
    top,roles=top_mesh(linked)
    support(linked,top,roles)
    ref=Vector(((PATCH[0]+PATCH[1])*.5,-(PATCH[2]+PATCH[3])*.5,.18))
    cam=camera(scene,'Crossing',ref+8*Vector(VIEW),ref,5.75)
    diagram=bpy.data.scenes.new('02_Layers')
    init(diagram)
    for i,(name,rise) in enumerate(LIFTS.items(),1):
        layer=bpy.data.collections.new(f'{i:02}_{name}')
        diagram.collection.children.link(layer)
        for obj in linked:
            if obj['stage']!=name:
                continue
            copy=obj.copy()
            copy.location.z+=rise
            layer.objects.link(copy)
    target=ref+Vector((0,0,2.60))
    camera(diagram,'Layers',target+9*Vector(VIEW),target,10.8)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                shading(space.shading)
                space.overlay.show_overlays=False
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_perspective='ORTHO'
                space.region_3d.view_location=ref
                space.region_3d.view_distance=4.2
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    group=exercise()
    if 'bpy' in sys.modules:
        workshop(group)
