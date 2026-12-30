"""Временный проект, свет и очередь общие с пробой улиц. Игра остаётся закрытой."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIGHT = HERE.parent/"light"
sys.path.insert(0,str(LIGHT))
from run import engine

BASE = Path(os.environ.get("XDG_CACHE_HOME",Path.home()/".cache"))/"hohenlohe1380"
WORK = BASE/"work/gruen"
STAGE = WORK/"stage"
os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="2",PYTHONDONTWRITEBYTECODE="1")


def launch(*cmd,success=""):
    r = subprocess.run(cmd,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if r.returncode or "ERROR:" in r.stdout or success not in r.stdout:
        raise SystemExit(r.stdout[-3500:] or f"Exit {r.returncode}")
    return r.stdout


def prepare(model,gd):
    STAGE.mkdir(parents=True,exist_ok=False)
    print("Стадия импорта",flush=True)
    launch(ROOT/"art/materials/run.sh","install",STAGE,success="PASS install")
    for p in ("day.tscn","summer.tres"):
        shutil.copyfile(LIGHT/p,STAGE/p)
    (STAGE/"assets").mkdir()
    shutil.copyfile(ROOT/"game/world/forest.gd",STAGE/"forest.gd")
    shutil.copyfile(ROOT/"game/assets/forest.dat",STAGE/"assets/forest.dat")
    shutil.copyfile(ROOT/"game/assets/NOTICE.txt",STAGE/"assets/NOTICE.txt")
    cfg = (LIGHT/"preview.cfg").read_text().replace('run/main_scene="res://probe.tscn"','')
    (STAGE/"project.godot").write_text(cfg.replace("Summer daylight probe","Green grove probe"))
    shutil.copyfile(HERE/"probe.gd",STAGE/"probe.gd")
    print(launch(BASE/"venv/bin/python","-B",HERE/"plant.py",STAGE/"planting.json"))
    heavy = ROOT/"tools/heavy.sh"
    stats = launch(heavy,"blender","-t","4","-b","--factory-startup","--disable-autoexec",model,
                   "--python-exit-code","1","-P",HERE/"export.py","--",STAGE/"green.glb",
                   success="PASS green GLB")
    print(next(line for line in stats.splitlines() if line.startswith("PASS")))
    launch(heavy,gd,"--headless","--path",STAGE,"--import",success="Godot Engine")
    print(launch(heavy,gd,"--headless","--path",STAGE,"--quit-after","90",
                 "--script","res://probe.gd","--","check",WORK,success="PASS green"))


def graphics(gd,mode):
    # Дочерний процесс под tools/gpu.sh. Настройки видео совпадают с art/light/window.py.
    import tkinter
    host = tkinter.Tk()
    host.overrideredirect(True)
    host.geometry("1920x1080+-4000+0")
    host.update()
    os.environ.update(__NV_PRIME_RENDER_OFFLOAD="1",__VK_LAYER_NV_optimus="NVIDIA_only")
    try:
        log = launch(gd,"--path",STAGE,"--wid",str(host.winfo_id()),"--display-driver","x11",
                     "--resolution","1920x1080","--disable-vsync","--max-fps","0","--fixed-fps","30",
                     "--quit-after","12000" if mode=="measure" else "1200",
                     "--script","res://probe.gd","--",mode,WORK,ROOT/"game/assets/stadt.glb",success="PASS green")
        if "1920, 1080" not in log:
            raise SystemExit(log)
        print(log)
    finally:
        host.destroy()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=["check","views","measure","pond","outlook"])
    parser.add_argument("--model",type=Path,default=HERE/"Gruen.blend")
    parser.add_argument("--child",help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        graphics(args.child,args.step)
    elif args.step=="check":
        prepare(args.model.resolve(),engine())
    else:
        binary = engine()
        if args.step=="pond":
            print(launch(BASE/"venv/bin/python","-B",HERE/"shore.py",STAGE))
            launch(ROOT/"tools/heavy.sh",binary,"--headless","--path",STAGE,"--import",success="Godot Engine")
        if args.step=="outlook":
            shutil.copyfile(HERE/"city.json",STAGE/"city.json")
            shutil.copyfile(HERE.parent/"bruecken/city.json",STAGE/"bridges.json")
        shutil.copyfile(HERE/"probe.gd",STAGE/"probe.gd")
        limit = {"measure":"525","views":"160","pond":"90","outlook":"90"}[args.step]
        subprocess.run([ROOT/"tools/gpu.sh","timeout","--kill-after=5",limit,sys.executable,"-B",__file__,
                        args.step,"--child",binary],check=True)
