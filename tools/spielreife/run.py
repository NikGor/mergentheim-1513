"""Полная проба улицы в чистой копии. Запуск из корня проекта, см. docs/dev/spielreife.md."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from export_to_game import ROOT, WORK, check_glb, engine, export, run, install
from report import report

ORDERS = [
    "grey,manual,fixed,auto,multimesh,split,occlusion,hlod,unique",
    "unique,hlod,occlusion,split,multimesh,auto,fixed,manual,grey",
    "split,fixed,grey,hlod,auto,manual,unique,occlusion,multimesh",
]
EXTRA = ["blend,vertex,lightmap,sdfgi,stone,wall,library,city", "city,library,wall,stone,sdfgi,lightmap,vertex,blend",
         "lightmap,library,vertex,stone,blend,wall,city,sdfgi"]


def stage_materials(game):
    # Договор настроек импорта — у общей библиотеки. В игре остаётся только точка подключения.
    subprocess.run([ROOT/"art/materials/run.sh","install",game/"assets"],check=True)


def stone_sample(tmp,blender):
    """Северный участок разбит на три самостоятельных ассета. Повторяем самый длинный."""
    stone = tmp/"stone.blend"
    manifest = tmp/"stone.json"
    run(blender+["-P",ROOT/"art/stadtbefestigung/build.py","--",stone,"--manifest",manifest])
    walls = [row for row in json.loads(manifest.read_text()) if row["kind"]=="wall"]
    wall = max(walls,key=lambda row:row["length_m"])
    print("Секция для повторов",wall["asset"],wall["length_m"],"м")
    return stone,wall["asset"]


def prepare(tmp, extra=True):
    game = tmp/"game"
    shutil.copytree(ROOT/"game",game,ignore=shutil.ignore_patterns(".godot","build","buildings","materials","city"))
    for source in HERE.glob("*.gd"):
        shutil.copyfile(source,game/source.name)
    base = (game/"tests/measure.tscn").read_text()
    (game/"street.tscn").write_text(base.replace("res://tests/measure.gd","res://street.gd"))
    src = ROOT/"art/ochsengasse_13/Ochsengasse_13_v3.blend"
    blender = ["blender","-b","--factory-startup","--disable-autoexec","-t","3","--python-exit-code","1"]
    probe = tmp/"probe.blend"
    run(blender+[src,"-P",HERE/"probe.py","--",probe],"Проба SM_Probe_Main_LOD2")
    run(blender+[probe,"-P",HERE/"broken.py"],"Отклонены семь дефектов")
    glb = tmp/"site_-111500_66500.glb"
    spec = dict(asset="Probe", kind="house", x=-111.5,z=66.5,sx=-110,sz=53,
                anchors=["ANCHOR_place__cooper","ANCHOR_place__hero_home"])
    export(probe,glb,spec)
    broken = tmp/"missing_tangent.glb"
    broken.write_bytes(glb.read_bytes().replace(b'"TANGENT"',b'"missing"',1))
    try:
        check_glb(broken)
    except ValueError as exc:
        if "TANGENT" not in str(exc):
            raise
    else:
        raise ValueError("Не обнаружена потеря TANGENT")
    install(game,glb,spec["x"],spec["z"])
    walk(game)
    # Тестовая установка и серийная нагрузка идут раздельно.
    shutil.move(game/"assets/buildings",tmp/"verified")
    shutil.copyfile(glb,game/"probe.glb")
    if extra:
        stone,wall = stone_sample(tmp,blender)
        for key,asset,kind in [("Hadertor","Hadertor","special"),("Curtain",wall,"wall")]:
            export(stone,game/(key+".glb"),dict(asset=asset,kind=kind,freeze=True,anchors=[]))
            export(stone,game/(key+"Limit.glb"),dict(asset=asset,kind=kind,freeze=True,anchors=[],ceiling=True))
        stage_materials(game)
    run([engine(),"--headless","--path",game,"--import"])
    return game


def walk(game):
    run([engine(),"--headless","--path",game,"--fixed-fps","60","res://tests/walk.tscn"],"Конец. Ошибок 0")


def graphics(game, out, label, args, modes="", fullscreen=False, offscreen=False):
    cmd = [ROOT/"tools/gpu.sh",engine(),"--path",game,"--resolution","1920x1080","--disable-vsync",
           "--max-fps","0","--fixed-fps","10" if label in ("views","cityviews") else "30"]
    if offscreen:
        cmd[1:1] = [sys.executable,HERE/"display.py"]
    if fullscreen:
        cmd.append("--fullscreen")
    env = dict(os.environ,STREET_MODES=modes)
    env["STREET_SHOTS"] = "city" if label=="cityviews" else "manual"
    env["STREET_SHORT"] = "1" if label.startswith("extra") else "0"
    env.setdefault("__NV_PRIME_RENDER_OFFLOAD","1")
    env.setdefault("__GLX_VENDOR_LIBRARY_NAME","nvidia")
    env.setdefault("__VK_LAYER_NV_optimus","NVIDIA_only")
    # Тайм-аут касается только работы с картой, очередь может занимать дольше.
    print("Очередь на видеокарту",label,flush=True)
    with (out/(label+".log")).open("w") as stream:
        result = subprocess.run([cmd[0],"timeout","525",*cmd[1:],*args],env=env,stdout=stream,
                                stderr=subprocess.STDOUT)
    log = (out/(label+".log")).read_text()
    if result.returncode or "ERROR:" in log or "RTX 4050" not in log:
        raise RuntimeError(f"Проверь {label}.log, код {result.returncode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,nargs="?",help="свободное имя папки для отчёта вне проекта")
    parser.add_argument("--check",action="store_true",help="только экспорт, испорченные копии и физика")
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--fullscreen",action="store_true")
    window.add_argument("--offscreen",action="store_true",help="окно X11 за краем экрана")
    args = parser.parse_args()
    if not args.check:
        if not args.out:
            parser.error("Укажи папку для отчёта или --check")
        out = args.out.resolve()
        if ROOT==out or ROOT in out.parents or out.exists():
            parser.error("Нужно свободное имя папки за пределами проекта")
    WORK.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        game = prepare(Path(tmp),not args.check)
        walk(game)
        if args.check:
            print("Проверки пройдены")
            return
        out.mkdir(parents=True)
        for label in ("memory","ranges","views","cityviews"):
            cmd = ["--script",f"res://{label}.gd","--",out/label]
            if label in ("views","cityviews"):
                cmd = ["res://street.tscn","--","--shots",out/label]
            graphics(game,out,label,cmd,fullscreen=args.fullscreen,offscreen=args.offscreen)
        logs = []
        for group,orders in [("round",ORDERS),("extra",EXTRA),("extra_limit",["ceiling"]*3)]:
            for n,order in enumerate(orders,1):
                name = group+str(n)
                raw = out/(name+".csv")
                graphics(game,out,name,["res://street.tscn","--","--measure",raw],"manual,"+order,args.fullscreen,args.offscreen)
                logs.append(raw)
        report(logs,out/"measurements.csv")


if __name__ == "__main__":
    main()
