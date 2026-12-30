"""Однотонный осмотр в Workbench. Путь вывода после --. Запуск через tools/gpu.sh."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
out=Path(args[0])
out.mkdir(parents=True,exist_ok=True)
sc=bpy.data.scenes["01_Castle"]
cam=sc.camera
base=cam.matrix_world.copy()


def shoot(scene,camera,name,w,h,aa="8"):
    scene.camera=camera
    scene.display.render_aa=aa
    scene.render.film_transparent=True
    v=scene.display.shading
    v.light="STUDIO"
    v.studio_light="paint.sl"
    v.color_type="OBJECT"
    v.show_shadows=True
    v.show_cavity=True
    v.cavity_type="BOTH"
    v.curvature_ridge_factor=1.05
    v.curvature_valley_factor=1.15
    v.cavity_valley_factor=1.5
    v.shadow_intensity=.38
    v.show_specular_highlight=False
    scene.display.light_direction=(-.42,-.33,.84)
    scene.display.matcap_ssao_distance=1.1
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True,scene=scene.name)


if "walk" in args:
    # Серия с высоты глаза, только для осмотра. Видео не выпускается.
    cam.data.type="PERSP"
    cam.data.lens=23
    for i,y in enumerate((-28,-22,-17,-12,-7,-4,-1,1.8,5.8,9.3)):
        cam.location=(.05,y,1.65+min(0,y+17.6)*1.193/13.4)
        cam.rotation_euler=(Vector((max(0,-y/6),y+17,1.9+max(0,-y/5)))-cam.location).to_track_quat("-Z","Y").to_euler()
        shoot(sc,cam,f"walk{i:02}",640,384,"5")
if "proof" in args:
    for name in ("Entrance","Ensemble","Bank","Throat","Watch","Hall"):
        if name=="Entrance":
            cam.matrix_world=base
            cam.data.type="ORTHO"
            cam.location.z+=2
            cam.data.ortho_scale=68
        shoot(sc,sc.objects["CAM_"+name],name,1440,940)
if "explode" in args:
    view=bpy.data.scenes["02_Assembly"]
    shoot(view,view.camera,"parts",2184,2184,"16")
