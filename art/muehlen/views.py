"""Кадры для листа. Запускать через tools/gpu.sh. Исходная сцена на диске не меняется."""
import sys
from pathlib import Path

import bpy

dest=Path(sys.argv[sys.argv.index("--")+1])
dest.mkdir(exist_ok=True,parents=True)
for no,w in ((6,1480),(7,1640),(2,1320),(4,1100),(5,1100),(3,930),(1,1140)):
    current=next(s for s in bpy.data.scenes if s.name.startswith(f"{no:02}_"))
    bpy.context.window.scene=current
    current.frame_set(1)
    r=current.render
    r.resolution_y=round(w*r.resolution_y/r.resolution_x)
    r.resolution_x=w
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.filepath=str(dest/f"{no}.png")
    bpy.ops.render.render(write_still=True,scene=current.name)
