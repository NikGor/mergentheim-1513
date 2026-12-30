"""Сборка каркаса и разборки в один новый файл, отдельно от рабочей сцены игры."""
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'geraete')]
from frame import House,SHIFTS,SIGNS,LABELS
from parts import mesh
from wells import Curb,GROUPS,LIFTS
TYPES={**dict.fromkeys(SIGNS,House),**dict.fromkeys(('Windlass','LogCurb'),Curb)}


def stage(name):
    scene=bpy.data.scenes.new(name)
    bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC'
    return scene


def show(scene,center,extent):
    camera=bpy.data.cameras.new('View_'+scene.name)
    cam=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(cam)
    cam.location=Vector(center)+Vector((-11,-22,11))
    cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler()
    camera.type='ORTHO'
    camera.ortho_scale=extent
    scene.camera=cam
    scene.render.resolution_x=1500
    scene.render.resolution_y=1700


def workshop(house):
    f=stage(house.key+'_Frame')
    e=stage(house.key+'_Assembly')
    e.frame_start,e.frame_end=1,100
    e.timeline_markers.new('Ready',frame=1)
    e.timeline_markers.new('Separated',frame=100)
    shifts,labels=(LIFTS,GROUPS) if isinstance(house,Curb) else (SHIFTS,LABELS)
    for i,delta in enumerate(shifts):
        col=bpy.data.collections.new(house.key+f'_{i:02}_'+labels[i])
        f.collection.children.link(col)
        group=bpy.data.objects.new(house.key+f'_Lift{i:02}',None)
        e.collection.objects.link(group)
        group.empty_display_size=.15
        group.location=(0,0,0)
        group.keyframe_insert(data_path='location',frame=1)
        group.location=delta
        group.keyframe_insert(data_path='location',frame=100)
        for key,p in house.members.items():
            if p.step!=i:continue
            name=house.key+'_'+key
            obj=bpy.data.objects.new(name,mesh('G_'+name,p.mesh))
            col.objects.link(obj)
            obj['stage']=i
            obj['part']=p.role
            obj.color=((.48,.5,.5,1) if p.role in ('stone','cut','shaft') else
                       (.22,.1,.036,1) if p.role=='iron' else
                       (.09,.28,.31,1) if p.role in ('beam','brace','rafter') else (.58,.32,.14,1))
            copy=obj.copy()
            copy.name='Lift_'+name
            e.collection.objects.link(copy)
            copy.parent=group
    e.frame_set(100)
    if isinstance(house,Curb):
        show(f,(0,0,.86),3.7)
        show(e,(0,0,1.55),5.4)
    else:
        show(f,(0,house.d*.45,4.0),18)
        show(e,(0,house.d*.43,9.3),27)
    return f


def measure(h):
    stage=bpy.data.scenes[h.key+'_Frame']
    exp=bpy.data.scenes[h.key+'_Assembly']
    for k,p in h.members.items():
        name=h.key+'_'+k
        o=stage.objects[name]
        assert o.data==exp.objects['Lift_'+name].data
        bm=bmesh.new()
        bm.from_mesh(o.data)
        assert all(ed.is_manifold for ed in bm.edges) and bm.calc_volume(signed=True)>1e-8,name
        bm.free()
        assert len(o.data.vertices)==len(p.mesh[0])
        assert all((o.matrix_world@v.co-Vector(q)).length<.00001
                   for v,q in zip(o.data.vertices,p.mesh[0])),name
    bpy.context.window.scene=exp
    # В первой разборке оголовки поднимаются на том же стенде, что и рамы.
    # На собственном стенде оголовков всего семь групп и меньше ход.
    compact=isinstance(h,Curb) and h.key+'_Lift08' not in exp.objects
    shifts=LIFTS if compact else SHIFTS
    for i in (100,70,30,1):
        exp.frame_set(i)
        if i not in (100,1):continue
        for k,p in h.members.items():
            name=h.key+'_'+k
            mv=Vector(shifts[p.step]) if i==100 else Vector((0,0,0))
            assert (exp.objects['Lift_'+name].matrix_world.translation-mv).length<1.e-5,name
    exp.frame_set(100)
    print('FRAME',h.key,len(h.members),'solid, linked and aligned',flush=True)


def main(args):
    verify='--check' in args
    keys=[key for key in TYPES if key in args] or list(TYPES)
    if verify:
        for key in keys:measure(TYPES[key](key))
        return
    path=Path(args[0]).resolve()
    if path.exists():raise FileExistsError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty=bpy.context.scene
    houses=[TYPES[k](k) for k in keys]
    start=[workshop(h) for h in houses][0]
    bpy.data.scenes.remove(empty)
    bpy.context.window.scene=start
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sv=a.spaces.active
            sv.region_3d.view_perspective='CAMERA'
            sv.shading.color_type='OBJECT'
            sv.shading.show_cavity=True
            sv.shading.show_shadows=True
            sv.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
