"""Один процесс Blender на шесть моделей. Общий экспортёр запускается в каждой игровой сцене."""
import sys
import json
import runpy
from pathlib import Path
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import ROOT,HERE
from delivery import rows,ASSETS
from build import build

work=Path(sys.argv[-1]).resolve()
if work.is_relative_to(ROOT) or not (work/'game' /'.bridge-test').is_file():
    raise ValueError('Сначала подготовьте временный проект через export.py --prepare')
blend=work/'Bruecken.blend'
if '--make' in sys.argv:
    build(blend)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
sys.argv=['blender','--',str(work/'geometry.json')]
runpy.run_path(str(HERE/'inspect_scene.py'),run_name='__main__')
source=bpy.data.filepath
for k,row in zip(ASSETS,rows()):
    bpy.ops.wm.open_mainfile(filepath=source,load_ui=False)
    spec=dict(asset=row['asset'],scene=row['scene'],kind=row['kind'],freeze=True,city=True,anchors=[])
    sys.argv=['blender','--',str(work/'game'/(k+'.glb')),json.dumps(spec)]
    runpy.run_path(str(ROOT/'tools/spielreife/asset.py'),run_name='__main__')
