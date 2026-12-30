"""Восемь отдельных сцен и разнесённый остов возчика со связанными мешами."""
import sys
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import read
from timber import assemble, staging, STONE, BOARD, LIFT
from survey import audit, describe, known, label
from dataclasses import replace


def grey(key):
    # Только назначение заготовки в рабочем чертеже. Шейдеры не создаются.
    value = {'Stone':.42,'Frame':.64,'Link':.51,'Access':.74,'Stage':.32}[key]
    mat = bpy.data.materials.get('Study_'+key)
    if not mat:
        mat = bpy.data.materials.new('Study_'+key)
        mat.diffuse_color = (value,value,value,1)
    return mat


def assign(p):
    if p.group=='Stage':
        return 'Stage'
    if p.mat==STONE:
        return 'Stone'
    if p.mat==BOARD:
        return 'Access'
    return 'Link' if p.group in ('Ties','Floor','Hips') or 'Brace' in p.name else 'Frame'


def build(path):
    if path.exists():
        raise FileExistsError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    source = {}
    for i,plan in enumerate(read()):
        scene = bpy.context.scene if not i else bpy.data.scenes.new(plan.name)
        scene.name = plan.name
        scene.unit_settings.system = 'METRIC'
        scene['passport'] = plan.id
        scene['seed'] = plan.row['seed']
        scene['datum'] = 'Z = 0, centre of street wall, looking towards +Y'
        scene['phase'] = 1513-plan.row['age']
        scene['openings'] = json.dumps({str(a)+b:[o.__dict__ for o in group.values()]
                                       for (a,b),group in plan.openings.items()},sort_keys=True)
        scene['plot'],scene['street'] = plan.row['plot'],plan.row['street']
        groups = {}
        for p in assemble(plan):
            if p.group not in groups:
                group = bpy.data.collections.new(plan.name+'_'+p.group)
                scene.collection.children.link(group)
                groups[p.group] = group
            name = plan.name+'_'+p.group+'_'+p.name
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(p.points,[],p.faces)
            mesh.update()
            assert not mesh.validate(), name
            mesh.materials.append(grey(assign(p)))
            item = bpy.data.objects.new(name,mesh)
            item['stock'] = label(p)
            item['grain'] = list(map(float,p.grain))
            groups[p.group].objects.link(item)
            if plan.name=='Store':
                source[name] = item
                store = plan
    scene = bpy.data.scenes.new('Assembly_Store')
    scene.unit_settings.system = 'METRIC'
    for name,obj in source.items():
        clone = obj.copy()
        clone.name = 'Lift_'+name
        clone.location.z = LIFT[obj['stock'].split('/')[0]]
        scene.collection.objects.link(clone)
    for p in staging(store):
        mesh = bpy.data.meshes.new('Stage_'+p.name)
        mesh.from_pydata(p.points,[],p.faces)
        mesh.update()
        mesh.materials.append(grey('Stage'))
        scene.collection.objects.link(bpy.data.objects.new(mesh.name,mesh))
    bpy.context.window.scene = bpy.data.scenes['Store']
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v = area.spaces.active
            v.overlay.show_overlays = False
            v.shading.color_type = 'MATERIAL'
            v.shading.show_cavity = True
            v.shading.cavity_type = 'BOTH'
            v.region_3d.view_distance = 23.6
            v.region_3d.view_location = (0,5.7,5.94)
            v.region_3d.view_rotation = Vector((-6,15,-6)).to_track_quat('-Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def inspect(path):
    if Path(bpy.data.filepath).resolve()!=path.resolve():
        raise ValueError('Ожидался файл рабочей пробы')
    plans = read()
    assert set(bpy.data.scenes.keys())=={p.name for p in plans}|{'Assembly_Store'}
    reports = []
    for plan in plans:
        scene = bpy.data.scenes[plan.name]
        assert scene['passport']==plan.id and scene['seed']==plan.row['seed']
        assert scene.unit_settings.scale_length==1
        found = {ob['stock']:ob for ob in scene.objects}
        actual = []
        for p in assemble(plan):
            ob = found.pop(label(p))
            vertices = [tuple(ob.matrix_world @ v.co) for v in ob.data.vertices]
            faces = [list(f.vertices) for f in ob.data.polygons]
            assert faces==p.faces and np.allclose(p.points,vertices,atol=.000004,rtol=0),ob.name
            assert np.allclose(ob['grain'],p.grain) and not ob.modifiers
            assert not ob.data.uv_layers and ob.data.materials[0].name=='Study_'+assign(p)
            actual.append(replace(p,points=vertices,faces=faces))
        assert not found
        reports.append(audit(plan,actual))
    scene = bpy.data.scenes['Assembly_Store']
    for ob in bpy.data.scenes['Store'].objects:
        clone = scene.objects['Lift_'+ob.name]
        assert clone.data==ob.data
        assert abs(clone.location.z-LIFT[ob['stock'].split('/')[0]])<1.e-5
    assert len([ob for ob in scene.objects if ob.name.startswith('Stage_')])==15
    describe(reports)
    known(reports)
    print('ПЕРВАЯ ПРИЁМКА. Замечания воспроизведены после открытия Blender. Строительство серии закрыто.')


if __name__=='__main__':
    mode,path = sys.argv[sys.argv.index('--')+1:]
    {'build':build,'inspect':inspect}[mode](Path(path))
