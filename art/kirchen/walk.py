"""Изолированная проба Godot. Старт из корня проекта, путь к пустой рабочей папке снаружи."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import os

sys.dont_write_bytecode=True
from survey import Land, CITY, read_plan, town

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TOOLS=ROOT/'tools'
LIGHT=HERE.parent/'light'
sys.path.insert(0,str(TOOLS))
from export_to_game import export, engine


def terrain(project):
    land=Land(CITY/'gelaende.npz',read_plan())
    level=land.boden([town(6.5,-10.3)])[0]+.15
    grid=[town(x,y) for y in range(-48,43) for x in range(-26,77)]
    heights=(land.boden(grid)-level).round(4).reshape(91,103)
    (project/'height.json').write_text(json.dumps(heights.tolist()))


def probe(dest,source,graphics=True):
    if dest==ROOT or ROOT in dest.parents:raise ValueError('Нужна папка за пределами проекта')
    project=dest/'project'
    project.mkdir(parents=True,exist_ok=True)
    env=engine()
    if not (project/'materials').exists():
        subprocess.run([ROOT/'art/materials/run.sh','install',project],check=True)
    for row in json.loads((HERE/'city.json').read_text())['items']:
        asset=row['asset']
        yard=row['kind']=='prop'
        export(source,project/(asset+'.glb'),dict(asset=asset,kind='prop' if yard else 'complex',
               scene=row['scene'],collision=row.get('collision',True),anchors=[] if yard else ['ANCHOR_place__tower_watch'],freeze=True,city=True))
    for f in ('day.tscn','summer.tres','cloudy.tres','clouds.jpg'):shutil.copyfile(LIGHT/f,project/f)
    shutil.copyfile(LIGHT/'preview.cfg',project/'project.godot')
    (project/'probe.tscn').write_text((LIGHT/'probe.tscn').read_text().replace('probe.gd','walk.gd'))
    shutil.copyfile(HERE/'walk.gd',project/'walk.gd')
    terrain(project)
    for args,ok in [(['--import'],'Godot Engine'),(['--quit-after','60','--','check'],'PASS walk')]:
        proc=subprocess.run([TOOLS/'heavy.sh',env,'--headless','--path',project,*args],text=True,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if proc.returncode or 'ERROR:' in proc.stdout or ok not in proc.stdout:
            raise RuntimeError(proc.stdout[-2600:])
        if 'check' in args:print(proc.stdout.strip())
    if graphics:
        dest=dest/'shots'
        dest.mkdir(exist_ok=True)
        subprocess.run([TOOLS/'gpu.sh','timeout','240',sys.executable,LIGHT/'window.py',
                        env,project,dest,'walk'],check=True)


if __name__=='__main__':
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
    probe(Path(sys.argv[1]).resolve(),HERE/'StJohannes.blend','--headless' not in sys.argv)
