"""Сборка в чистом Blender без запуска рендера. Путь вывода задаётся после --."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import wagon


def scene(name):
    sc=bpy.data.scenes.new(name)
    bpy.context.window.scene=sc
    return sc


def frame(sc,eye,size):
    """Камера ортографическая, поля считаются по вершинам, aspect сохраняется."""
    bpy.context.window.scene=sc
    bpy.context.view_layer.update()
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard'
    sc.display.render_aa='8'
    sc.render.resolution_x,sc.render.resolution_y=size
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=4
    light=sc.display.shading
    light.light='STUDIO'
    light.color_type='OBJECT'
    light.show_cavity=True
    light.cavity_type='BOTH'
    light.cavity_ridge_factor=.75
    light.cavity_valley_factor=1.36
    light.show_shadows=True
    light.show_specular_highlight=False
    light.show_object_outline=True
    light.object_outline_color=(.105,.125,.129)
    cam=bpy.data.cameras.new(sc.name)
    cam.type='ORTHO'
    ob=bpy.data.objects.new('CAM_'+sc.name,cam)
    sc.collection.objects.link(ob)
    sc.camera=ob
    q=(-Vector(eye)).to_track_quat('-Z','Y')
    ob.rotation_euler=q.to_euler()
    px=[q.inverted()@(o.matrix_world@v.co) for o in sc.objects if o.type=='MESH' and not o.hide_render for v in o.data.vertices]
    lo=Vector(map(min,zip(*px)))
    hi=Vector(map(max,zip(*px)))
    cam.ortho_scale=max(hi.x-lo.x,(hi.y-lo.y)*size[0]/size[1])*1.065
    ob.location=q@((lo+hi)/2+Vector((0,0,20)))
    sc.world=bpy.data.worlds.new('Paper_'+sc.name)
    bpy.context.view_layer.update()
    print('SCENE',sc.name,len(sc.objects),[round(val,3) for val in hi-lo],flush=True)


def main():
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    if out.exists():
        raise FileExistsError('Выберите свободный путь для сборки')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    master=bpy.context.scene
    master.name='01_Wagon'
    wagon.build()
    frame(master,(.65,-1,.44),(1880,1070))
    if '--wagon' not in sys.argv:
        import street
        small=scene('04_Street')
        street.build()
        frame(small,(.54,-1,.68),(2200,1380))
    if '--sheets' in sys.argv:
        import explode
        explode.make(master,scene,frame)
    if '--sheets' in sys.argv:
        from game_props import generate
        master=generate(scene)
        frame(master,(.48,-1,.6),(1920,1280))
    bpy.context.window.scene=master
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sv=area.spaces.active
            sv.region_3d.view_perspective='CAMERA'
            sv.region_3d.view_camera_zoom=8
            sv.shading.color_type='MATERIAL' if master.name.startswith('00') else 'OBJECT'
            sv.shading.show_cavity=True
            sv.shading.show_shadows=True
            sv.shading.show_specular_highlight=False
            sv.overlay.show_overlays=False
            sv.region_3d.view_location=(.8,0,1.3)
            sv.region_3d.view_distance=8
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)


if __name__=='__main__':
    main()
