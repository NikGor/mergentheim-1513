"""Проверка пиков на предельном квартале и цены MultiMesh. Запуск из корня проекта."""
import argparse
import csv
import gzip
from collections import defaultdict
from math import dist
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(TOOLS/"spielreife"))
from export_to_game import engine
from rundgang_report import FIELDS,stats

STRESS = ["ceiling,pinned", "pinned,ceiling", "ceiling,pinned"]
DETAIL = ["empty,props,trees,both", "both,trees,props,empty", "trees,empty,both,props"]


def monitor(out, cmd):
    """Пишем занятость всей карты и процессора, без списка чужих процессов."""
    query = ["nvidia-smi","--query-gpu=memory.used,utilization.gpu,power.draw,temperature.gpu",
             "--format=csv,noheader,nounits"]
    if int(subprocess.check_output(query,text=True).split(",")[0]) > 300:
        return 75
    with open(out+".monitor","w") as log:
        proc = subprocess.Popen(cmd)
        while proc.poll() is None:
            load = subprocess.check_output(query,text=True).strip()
            with open("/proc/stat") as source:
                cpu = source.readline().strip()
            print(time.time_ns()//1000,load,cpu,sep=",",file=log,flush=True)
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                continue
        if not proc.returncode:
            memory = [int(s.split(",")[1]) for s in Path(out+".monitor").read_text().splitlines()]
            # На этом стенде предельная улица держит 1 429 МиБ, проба с деревьями около 660.
            if max(memory) > (1750 if Path(out).stem.startswith("peaks") else 980):
                print("Внешняя нагрузка на GPU, надо повторить серию")
                return 75
        return proc.returncode


def measure(game, out, peak):
    script = "peaks" if peak else "objects"
    for src in ("timing",script):
        path = game/(src+".gd")
        if not path.exists() or path.read_bytes()!=(HERE/path.name).read_bytes():
            shutil.copyfile(HERE/path.name,path)
    scene = (game/"tests/measure.tscn").read_text().replace("tests/measure.gd",script+".gd")
    if not (game/"bench.tscn").exists() or (game/"bench.tscn").read_text()!=scene:
        (game/"bench.tscn").write_text(scene)
    godot = engine()
    for i, order in enumerate(STRESS if peak else DETAIL,1):
        name = out/(script+str(i))
        args = [TOOLS/"gpu.sh","timeout","520",sys.executable,__file__,"--inside",name,
                sys.executable,TOOLS/"spielreife/display.py",godot,"--path",game,
                "--resolution","1920x1080","--disable-vsync","--max-fps","0","--fixed-fps","30",
                "res://bench.tscn","--","--measure",name.with_suffix(".csv")]
        env = dict(os.environ,STREET_MODES=",".join(["ceiling" if peak else "both",order]),STREET_SHORT="1",
                   __NV_PRIME_RENDER_OFFLOAD="1",__GLX_VENDOR_LIBRARY_NAME="nvidia",__VK_LAYER_NV_optimus="NVIDIA_only")
        log = name.with_suffix(".log")
        print("Очередь GPU",name.stem,flush=True)
        for _ in range(30):
            with log.open("w") as stream:
                code = subprocess.call(args,stdout=stream,stderr=subprocess.STDOUT,env=env)
            if code!=75:
                break
            time.sleep(20)
        text = log.read_text()
        if code or "ERROR:" in text or "RTX 4050" not in text or "Завершено проходов" not in text:
            raise RuntimeError(f"Ошибка измерения {log.name}. Код {code} — {text[-1200:]}")


if __name__=="__main__" and sys.argv[1:2]==["--inside"]:
    sys.exit(monitor(sys.argv[2],sys.argv[3:]))


def samples(path,compressed=False):
    def source(name):
        return gzip.open(str(name)+".gz","rt") if compressed else name.open()
    with source(path) as stream, source(Path(str(path)+".timing")) as counters:
        previous = None
        for line,log in zip(csv.DictReader(stream),csv.DictReader(counters),strict=True):
            r = {k:float(v) if k!="mode" else v for k,v in line.items()}
            t = {k:int(v) for k,v in log.items()}
            # При смене камеры и между проходами ещё 90 кадров прогрева, их нельзя отнести к первому кадру.
            known = previous is not None and abs((t["us"]-previous["us"])/1000-r["ms"])<.002
            for key in ["run_ns","wait_ns","read_bytes","major","compiles"]:
                r[key] = (t[key]-previous[key]) if known else 0
            r["known"] = known
            previous = t
            if r["pass"]:
                yield r


def table(folder):
    runs = defaultdict(list)
    sections = {"Путь":range(1,19),"Рынок":range(1,3),"У церкви и госпиталя":range(3,13),
                "Ворота и ров":range(13,19),"Башня":[0]}
    for prefix,modes in [("peaks",STRESS),("objects",DETAIL)]:
        reference = None
        difference = 0.0
        for lap,order in enumerate(modes,1):
            path = folder/f"{prefix}{lap}.csv"
            for row in samples(path):
                runs[row["mode"],lap].append(row)
            for mode in order.split(","):
                series = runs[mode,lap]
                poses = [(r["x"],r["y"],r["z"]) for r in series]
                if reference is None:
                    reference = poses
                if {r["point"] for r in series}!=set(range(19)) or sum(r["point"]==0 for r in series)!=450:
                    raise ValueError(f"{mode}: незаконченный путь")
                difference = max(difference,max(dist(a,b) for a,b in zip(reference,poses,strict=True)))
        if difference>.01:
            raise ValueError(f"Расходятся пути {prefix}, {difference} м")
        print(prefix,"наибольшее отклонение пути",round(difference,5),"м")
    with (folder/"stadtaufbau.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow([*FIELDS,"В пике на CPU мс","В пике ожидание CPU мс","В пике GPU мс",
                         "В пике чтение байт","В пике major","В пике компиляции","Сумма компиляций",
                         "Сумма чтения байт","Отсчёты без дельты"])
        for mode in ("ceiling","pinned","empty","props","trees","both"):
            for name,points in sections.items():
                total = []
                for lap in [1,2,3,"1–3"]:
                    series = total if lap=="1–3" else [s for s in runs[mode,lap] if s["point"] in points]
                    values = stats(mode,lap,name,series)
                    peak = max(series,key=lambda s:s["ms"])
                    cpu = [round(peak[k]/1e6,4) for k in ("run_ns","wait_ns")]
                    events = [peak[k] for k in ("read_bytes","major","compiles")]
                    writer.writerow([*values,*(cpu if peak["known"] else ["",""]),peak["gpu_ms"],
                                     *(events if peak["known"] else ["","",""]),
                                     sum(s["compiles"] for s in series),sum(s["read_bytes"] for s in series),
                                     sum(not s["known"] for s in series)])
                    if lap!="1–3":
                        total.extend(series)
                    elif name in {"Путь","Башня"}:
                        print(*values[:14])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--report",action="store_true",help="пересчитать таблицу по существующим CSV")
    args = parser.parse_args()
    folder = args.out.resolve()
    if args.report:
        table(folder)
        return
    if folder.is_relative_to(TOOLS.parent) or folder.exists():
        parser.error("Нужен новый каталог за пределами проекта")
    from build_city import geometry_python
    geometry_python()
    from stadtaufbau.assemble import WORK, build
    from stadtaufbau.check import make,walk
    from run import prepare
    WORK.mkdir(exist_ok=True,parents=True)
    folder.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        measure(prepare(Path(tmp)),folder,True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        game,rows,fixtures = make(Path(tmp))
        build(game,rows,fixtures)
        walk(game)
        measure(game,folder,False)
    table(folder)


if __name__=="__main__":
    main()
