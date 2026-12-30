"""Экспорт типов, импорт в отдельный проект, контрольный проход и сохранение кадров."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import argparse

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_to_game import engine,run


def trial(blend,folder,headless):
    project=folder/'preview'
    shots=folder/'captures'
    folder.mkdir(exist_ok=False,parents=True)
    project.mkdir()
    shots.mkdir()
    run(['blender','-b','--factory-startup','--disable-autoexec','-t','4',blend,'--python-exit-code','1',
         '-P',HERE/'inspect_game.py','--',project],'PASS props')
    print('Проверено предметов',len(list(project.glob('*.glb')))-1,flush=True)
    if headless:
        return
    run(['blender','-b','--factory-startup','--disable-autoexec','-t','4',
         ROOT/'art/ochsengasse_13/Ochsengasse_13_v3.blend','--python-exit-code','1',
         '-P',HERE/'reference.py','--',project/'reference.glb'],'PASS facade')
    godot=engine()
    subprocess.run([ROOT/'art/materials/run.sh','install',project],check=True)
    light=ROOT/'art/light'
    for source in (ROOT/'game/assets/stadt.glb',light/'day.tscn',light/'summer.tres',
                   HERE/'probe.gd',HERE/'probe.tscn'):
        shutil.copyfile(source,project/source.name)
    shutil.copyfile(light/'preview.cfg',project/'project.godot')
    run([godot,'--headless','--path',project,'--import'])
    run([godot,'--headless','--path',project,'--check-only','--script','res://probe.gd'])
    subprocess.run([ROOT/'tools/gpu.sh','timeout','510',sys.executable,light/'window.py',
                    godot,project,shots,'gear'],check=True)
    print('Кадры прохода',shots)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,help='Новая пустая папка вне проекта')
    parser.add_argument('--blend',type=Path,default=HERE/'Geraete.blend')
    parser.add_argument('--export-only',action='store_true',help='Остановиться после проверки GLB')
    args=parser.parse_args()
    if args.folder.resolve().is_relative_to(ROOT):
        parser.error('Рабочая папка должна быть за пределами проекта')
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='4',MKL_NUM_THREADS='1')
    trial(args.blend.resolve(),args.folder.resolve(),args.export_only)
