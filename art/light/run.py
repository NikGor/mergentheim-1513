"""Чистая сборка пробы. Из корня проекта запусти python3 art/light/run.py --help."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from report import BANK, COST, ORDERS, summarize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT / "tools"
BASE = Path(os.environ.get("XDG_CACHE_HOME",Path.home()/".cache"))/"hohenlohe1380/work/licht"
MATERIALS = ROOT/"art/materials"


def run(*cmd, expect=None):
    child = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if child.returncode or "ERROR:" in child.stdout or (expect and expect not in child.stdout):
        raise SystemExit(child.stdout[-5000:] or f"Exit {child.returncode}: {cmd[0]}")
    if expect:
        print(expect,flush=True)
    return child.stdout


def engine():
    binary = os.environ.get("GODOT_BIN") or shutil.which("godot")
    if not binary:
        paths = list((Path.home()/".local/opt").glob("*/Godot_v4.8-stable_linux.x86_64"))
        if len(paths) != 1:
            raise SystemExit("Укажи Godot 4.8 stable в GODOT_BIN")
        binary = paths[0]
    run(TOOLS/"heavy.sh",binary,"--version",expect="4.8.stable.")
    return binary


def prepare(binary, project, reference=False, house=None):
    heavy = TOOLS/"heavy.sh"
    (project/".surface-preview").touch()
    run(sys.executable,MATERIALS/"stage.py",project)
    shutil.copyfile(HERE/"preview.cfg",project/"project.godot")
    if reference:
        cfg = project/"project.godot"
        cfg.write_text(cfg.read_text().replace('run/main_scene="res://probe.tscn"',''))
        shutil.copyfile(ROOT/"art/ochsenwirt/Ochsenwirt.glb",project/"ox.glb")
        if house:
            shutil.copyfile(house,project/"house.glb")
            context = house.with_name("Context.glb")
            if context.is_file():
                shutil.copyfile(context,project/context.name)
    else:
        (project/"assets").mkdir()
        for name in ("stadt.glb","forest.dat","NOTICE.txt"):
            shutil.copyfile(ROOT/"game/assets"/name,project/"assets"/name)
        shutil.copyfile(ROOT/"game/world/forest.gd",project/"forest.gd")
    patterns = ("reference.gd","late.gd","day.tscn","afternoon.tscn","*.tres","clouds.jpg") if reference else (
        "*.gd","*.tscn","*.tres","clouds.jpg")
    for pattern in patterns:
        for path in HERE.glob(pattern):
            shutil.copyfile(path,project/path.name)
    run(sys.executable,HERE/"sun.py",project/"sun.json")
    scope = ["--wall-only"] if reference else []
    run(heavy,"blender","-b","--factory-startup","--disable-autoexec","-t","4",
        "--python-exit-code","1","-P",HERE/"export.py","--",*scope,project,expect="PASS exports")
    cmd = (heavy,binary,"--headless","--path",project)
    run(*cmd,"--import",expect="Godot Engine")
    if not reference:
        run(*cmd,"--quit-after","20","--","check",expect="PASS light")


def graphics(binary, project, dest, mode, *options):
    dest.mkdir(exist_ok=True)
    print("Очередь GPU",dest,*options,flush=True)
    log = run(TOOLS/"gpu.sh","timeout","525",sys.executable,HERE/"window.py",
        binary,project,dest,mode,*options,expect="PASS light")
    if mode == "measure":
        for variant, line in zip(options, (s for s in log.splitlines() if s.startswith("First frame"))):
            print(variant, line, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","views","measure","outdoors","cost","reference"))
    parser.add_argument("--gpu-limit", type=int, help="повторить прогоны, где вся карта заняла больше указанного числа МиБ")
    parser.add_argument("--house",type=Path,help="Игровая модель дома 13 для Street, Step и Joint")
    args = parser.parse_args()
    if args.house and args.mode != "reference":
        parser.error("--house доступно для reference")
    bank = args.mode == "outdoors"
    cost = args.mode == "cost"
    orders = BANK if bank else (COST if cost else ORDERS)
    if args.gpu_limit and (args.mode not in ["measure","outdoors","cost"] or not shutil.which("nvidia-smi")):
        parser.error("--gpu-limit требует measure, cost или outdoors и nvidia-smi")
    os.environ.update(PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="2")
    BASE.mkdir(parents=True,exist_ok=True)
    dest = BASE/args.mode
    if args.mode != "check" and dest.exists():
        raise SystemExit(f"Сохрани прежние результаты и освободи имя {dest}")
    binary = engine()
    with tempfile.TemporaryDirectory(dir=BASE,prefix="preview.") as tmp:
        project = Path(tmp)
        prepare(binary,project,args.mode=="reference",args.house)
        if args.mode == "check":
            subprocess.run([sys.executable,HERE/"check.py"],check=True)
            return
        if args.mode == "reference":
            graphics(binary,project,dest,"reference")
            if args.house and not (dest/"house_afternoon_step.jpg").is_file():
                raise SystemExit("Нет кадра игровой модели")
            subprocess.run([sys.executable,HERE/"check.py","--reference",dest],check=True)
        elif args.mode == "views":
            graphics(binary,project,dest,"shots")
            subprocess.run([sys.executable,HERE/"check.py",dest],check=True)
        else:
            dest.mkdir()
            if bank:
                graphics(binary,project,dest,"outdoors")
                subprocess.run([sys.executable,HERE/"check.py","--water",dest],check=True)
            for i, order in enumerate(orders,1):
                for start in range(0,len(order),4):
                    graphics(binary,project,dest/f"m{i}","measure",*order[start:start+4])
            if args.gpu_limit:
                for i, order in enumerate(orders,1):
                    folder = dest/f"m{i}"
                    for mode in order:
                        trace = folder/("gpu_"+mode+".csv")
                        for attempt in range(3):
                            readings = [int(s.split(",")[0]) for s in trace.read_text().splitlines()]
                            if readings and max(readings) <= args.gpu_limit:
                                break
                            if attempt == 2 or mode == "cold":
                                raise SystemExit(f"Проверь нагрузку в {trace} и повтори серию")
                            print("Внешняя нагрузка, повтор",folder.name,mode,flush=True)
                            graphics(binary,project,folder,"measure",mode)
            summarize(dest,bank,cost)
        print("Результаты",dest)


if __name__ == "__main__":
    main()
