"""Проверка комплекта, пересборка и отдельная проба Godot. Ручные файлы не перезаписываются."""
import sys
import os
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from argparse import ArgumentParser

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from export_to_game import engine,anchors,export
from form import Survey as House
from frame import SITES

NAMES={"Rathaus":"altes-rathaus","Tuchhaus":"markt-4","Gewuerz":"markt-8"}
HOME=Path.home()/".cache/hohenlohe1380"
PYTHON=HOME/"venv/bin/python"
CACHE=HOME/"work/rathaus"


def run(*opts):
    subprocess.run(list(map(str,opts)),cwd=ROOT,check=True)


def blender(script,*args,src=None,gpu=False):
    cmd=["tools/gpu.sh","timeout","450s"] if gpu else ["tools/heavy.sh"]
    cmd+=["blender","-b","--factory-startup","--disable-autoexec","-t","3"]
    if src:
        cmd.append(src)
    run(*cmd,"--python-exit-code",1,"-P",HERE/(script+".py"),"--",*args)


def inspect(w,src,create=False):
    for name,key in NAMES.items():
        blend=src/(name+".blend")
        if create:
            blender("build",blend,name)
            spec=dict(asset=name,kind="complex",
                      anchors=anchors(*SITES[key][:2]),freeze=True)
            export(blend,src/(name+".glb"),spec)
        blender("verify",w/(name+".json"),src=blend)
    run("python3","-B",HERE/"measure.py",w/"Rathaus.json")
    run("tools/heavy.sh",PYTHON,"-B",HERE/"audit.py",w,src)
    for level in range(3):
        run("tools/heavy.sh",PYTHON,ROOT/".agents/skills/fachwerk-construction/scripts/accept.py",
            "--lod",level,"--openings",HERE/"openings.csv",*(src/(name+".glb") for name in NAMES))
    if create:
        run("python3","-B",HERE/"sheets.py",w)
        run("python3","-B",HERE/"details.py",w/"Rathaus.json",w)
        blender("plates",w,src=src/"Rathaus.blend",gpu=True)
        run("python3","-B",HERE/"assembly.py",w,w/"exploded.png")


def masks(w,src):
    shutil.copyfile(HERE/"masks.gd",w/"masks.gd")
    config=(ROOT/"art/light/preview.cfg").read_text().replace("1920","1024").replace("1080","640")
    (w/"project.godot").write_text(config.replace('run/main_scene="res://probe.tscn"', ""))
    for name in NAMES:
        shutil.copyfile(src/(name+".glb"),w/(name+".glb"))
    run("tools/heavy.sh","timeout","120s",engine(),"--headless","--path",w,"--import")
    run("tools/gpu.sh","timeout","100s","env","__NV_PRIME_RENDER_OFFLOAD=1",
        "__VK_LAYER_NV_optimus=NVIDIA_only","python3","tools/spielreife/display.py",
        engine(),"--disable-vsync","--path",w,"--script","res://masks.gd","--",src,w)


def launch(w,src,views):
    godot=engine()
    cpu=",".join(map(str,sorted(os.sched_getaffinity(0))[:4]))
    p=w/"probe"
    (p/"player").mkdir(parents=True)
    for name in NAMES:
        shutil.copyfile(src/(name+".glb"),p/(name+".glb"))
    for name in ("walker.gd","walker.tscn","landing.gd"):
        shutil.copyfile(ROOT/"game/player"/name,p/"player"/name)
    (p/"ui/map").mkdir(parents=True)
    for name in ("map_data.gd","map.json"):
        shutil.copyfile(ROOT/"game/ui/map"/name,p/"ui/map"/name)
    rows=[House(n).pose() for n in NAMES if n!="Rathaus"]
    (p/"haeuser.json").write_text(json.dumps(rows))
    lines=(ROOT/"docs/handoffs/tasks/rathaus.md").read_text().splitlines()
    ages={row["asset"]:dict(row["house_age"],tone=row["house_tone"]) for row in
          (json.loads(line) for line in lines if line.startswith('{"id":'))}
    assert ages.keys()==NAMES.keys()
    (p/"age.json").write_text(json.dumps(ages))
    light=ROOT/"art/light"
    for name in ("day.tscn","summer.tres","cloudy.tres","clouds.jpg"):
        shutil.copyfile(light/name,p/name)
    shutil.copyfile(HERE/"visit.gd",p/"visit.gd")
    config=(light/"preview.cfg").read_text()
    config="\n".join(line for line in config.splitlines() if not line.startswith("run/main_scene"))
    config=config.replace("1920","1360").replace("1080","840")
    if "[physics]" not in config:
        config+='\n[physics]\n3d/physics_engine="GodotPhysics3D"\n'
    (p/"project.godot").write_text(config)
    run("art/materials/run.sh","install",p)
    for name in ("bread.png","notice.gd","paving.gd"):
        shutil.copyfile(HERE/name,p/name)
    run("tools/heavy.sh","timeout","200s","taskset","-c",cpu,godot,"--headless","--path",p,"--import")
    common=["--path",p,"--fixed-fps","60","--script","res://visit.gd","--",ROOT/"game/assets/stadt.glb"]
    if views:
        shots=w/"shots"
        shots.mkdir()
        run("tools/gpu.sh","timeout","225s","env","__NV_PRIME_RENDER_OFFLOAD=1",
            "__VK_LAYER_NV_optimus=NVIDIA_only","taskset","-c",cpu,"python3",
            "tools/spielreife/display.py",godot,"--disable-vsync",*common,shots)
    else:
        run("tools/heavy.sh","timeout","120s","taskset","-c",cpu,godot,"--headless",*common)


if __name__=="__main__":
    ap=ArgumentParser()
    ap.add_argument("mode",choices=("check","build","views","walk","masks"))
    args=ap.parse_args()
    os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="2",PYTHONDONTWRITEBYTECODE="1")
    CACHE.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix=args.mode+"-",dir=CACHE))
    try:
        if args.mode=="masks":
            masks(out,HERE)
        elif args.mode in ("check","build"):
            inspect(out,HERE if args.mode=="check" else out,args.mode=="build")
        else:
            launch(out,HERE,args.mode=="views")
        print("PASS",args.mode,out)
    finally:
        if (out/"probe").exists():
            shutil.rmtree(out/"probe")
        if args.mode in ("check","walk"):
            shutil.rmtree(out)
