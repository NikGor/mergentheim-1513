"""Шаги пробы в одном сеансе Blender. Между операциями заново читаем сохранённые файлы."""
from pathlib import Path
import runpy
import sys
import bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
folder,out=map(lambda a:Path(a).resolve(),sys.argv[-2:])
sys.path[:0]=[str(folder),str(HERE)]
import setting as c

if HERE.parents[1] in out.parents or HERE.parents[1]==out:raise ValueError('Вывод только вне проекта')
out.mkdir(exist_ok=True,parents=True)
start=out/'body.blend'
finished=out/(c.ID+'.blend')
if not start.exists():
    sys.argv=['blender','--',str(start)]
    runpy.run_path(str(folder/'build.py'),run_name='__main__')
for src,dest in [(start,finished),(finished,out/'geometry.json')]:
    bpy.ops.wm.open_mainfile(filepath=str(src))
    sys.argv=['blender','--',str(folder),str(dest)]
    runpy.run_path(str(HERE/'disassemble.py'),run_name='__main__')
