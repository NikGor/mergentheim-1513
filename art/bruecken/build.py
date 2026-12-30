"""Blender 5.3.1, фоновая сборка только в новый файл. Команды см. README."""
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import SITES
from members import stone,wood,COLORS


def viewport(scene):
    shade=scene.display.shading
    shade.type='SOLID'
    shade.color_type='OBJECT'
    shade.light='STUDIO'
    shade.studio_light='paint.sl'
    shade.show_cavity=True
    shade.cavity_type='BOTH'
    shade.cavity_ridge_factor=.85
    shade.cavity_valley_factor=1.3
    shade.curvature_ridge_factor=1
    shade.curvature_valley_factor=1
    shade.show_object_outline=True
    shade.object_outline_color=(.055,.12,.135)
    shade.show_specular_highlight=False
    scene.view_settings.view_transform='Standard'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1800
    scene.render.resolution_y=900
    scene.unit_settings.system='METRIC'


def color(role):
    rgb=bytes.fromhex(COLORS[role])
    return (*[((v/255+.055)/1.055)**2.4 for v in rgb],1)


def make_object(coll,p,prefix):
    name=f'SM_{prefix}_{p.name}'
    me=bpy.data.meshes.new(name)
    center=Vector(p.verts.mean(axis=0))
    if p.name.startswith('Leaf'):
        center.y=p.verts[:,1].min()
        center.z=p.verts[:,2].min()
    me.from_pydata([Vector(v)-center for v in p.verts], [], p.faces)
    assert not me.validate(verbose=True), name
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if not all(e.is_manifold for e in bm.edges) or bm.calc_volume() < 1e-8:
        raise ValueError(f'Некорректный объём {name}')
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob=bpy.data.objects.new(name,me)
    coll.objects.link(ob)
    ob.location=center
    ob.color=color(p.role)
    ob['role']=p.role
    ob['part']=p.name
    ob['unit']=p.group
    return ob


def camera(scene,direction):
    cam=bpy.data.cameras.new('CAM_'+scene.name)
    cam.type='ORTHO'
    ob=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(ob)
    scene.camera=ob
    front=Vector(direction).normalized()
    orientation=(-front).to_track_quat('-Z','Y')
    local=orientation.inverted()
    vertices=[local @ (o.location + v.co) for o in scene.objects if o.type=='MESH' for v in o.data.vertices]
    low,high=[Vector([op(p[i] for p in vertices) for i in range(3)]) for op in (min,max)]
    width,height,_=high-low
    scene.render.resolution_y=round(1800*min(1.7,max(.44,height/width)))
    ratio=scene.render.resolution_y/scene.render.resolution_x
    cam.ortho_scale=1.09*max(1,ratio)*max(width,height/ratio)
    ob.location=orientation @ ((low+high)*.5)+front*110
    ob.rotation_euler=orientation.to_euler()
    ob.hide_set(True) if scene==bpy.context.scene else None
    ob.hide_select=True
    ob.hide_viewport=True
    ob.hide_render=True
    return ob


def setup(name,prefix,parts,first=False):
    sc=bpy.context.scene if first else bpy.data.scenes.new(name)
    sc.name=name
    viewport(sc)
    cols={}
    objects={}
    for p in parts:
        if p.group not in cols:
            c=bpy.data.collections.new(f'COL_{prefix}_{p.group}')
            sc.collection.children.link(c)
            cols[p.group]=c
        objects[p.name]=make_object(cols[p.group],p,prefix)
    print(sc.name,len(objects),'meshes',sum(len(o.data.loop_triangles) for o in objects.values()),'triangles')
    return sc,objects


def build(dest,frames_only=False,timber_only=False):
    if dest.exists():
        raise FileExistsError('Укажите свободный путь вне проекта для проверки сборки')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    src={}
    for key,name,parts,direction in (
            ('T','01_Tauber',stone(),(1,-.38,.42)),
            ('H','02_Graben',wood(),(1,-.62,.65)),
            ('M','08_Muehlwehr',wood('M'),(1,-.62,.65)),
            ('O','09_Oberes',wood('O'),(1,-.62,.65)),
            ('B','10_Burggasse',wood('B'),(1,-.62,.65))):
        sc,src[key]=setup(name,key,parts,key=='T')
        sc['origin']='Середина ближнего торца по верху. +Y от города, +X вправо, +Z вверх.'
        sc['site']=list(SITES[key])
        cam=camera(sc,direction)
        if key=='T':
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D':
                    view=area.spaces.active
                    view.overlay.show_overlays=False
                    view.shading.type='SOLID'
                    view.shading.color_type='OBJECT'
                    view.shading.show_cavity=True
                    view.shading.show_specular_highlight=False
                    view.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                    view.region_3d.view_location=(0,26,-2.3)
                    view.region_3d.view_distance=49
                    view.region_3d.view_perspective='ORTHO'
    if not frames_only:
        from temporary import study_scenes
        study_scenes(src,setup,viewport,camera)
        from game_mesh import game_scene
        from delivery import ASSETS
        for key in ASSETS:
            if not timber_only or key not in ('T','G'):
                game_scene(key)
        bpy.context.window.scene=bpy.data.scenes['01_Tauber']
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    build(Path(args[0]),'--frames' in args,'--timber' in args)
