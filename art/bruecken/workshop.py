"""Парные виды для альбома. Одинаковые камеры для обеих сохранённых разборок."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

dest=Path(sys.argv[-2])
version=int(sys.argv[-1])
dest.mkdir(exist_ok=True,parents=True)
for i,(scene,location,target,lens,label) in enumerate((
        ('02_Graben',(4.92,1.15,1.56),(1.96,4.76,.06),54,'rail'),
        ('01_Tauber',(-.81,59.86,1.49),(.35,64.9,1.72),26,'portal'),
        ('04_Falsework',(-11.,26.,.3),(0,30.59,-3.15),32,'stage'))):
    sc=bpy.data.scenes[scene]
    bpy.context.window.scene=sc
    cam=sc.camera
    cam.data.type='PERSP'
    cam.data.lens=lens
    cam.location=location
    cam.rotation_euler=(Vector(target)-Vector(location)).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x,sc.render.resolution_y=1440,900
    sc.render.film_transparent=False
    sc.display.shading.background_type='VIEWPORT'
    sc.display.shading.background_color=(.65,.63,.57)
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.quality=91
    sc.render.filepath=str(dest/f'{2*i+version}-{label}.jpg')
    bpy.ops.render.render(write_still=True)
