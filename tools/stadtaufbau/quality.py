"""Варианты качества на предельной улице. Отдельная временная игра и процесс на каждый вариант."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
from math import dist
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
ROOT = TOOLS.parent
sys.path[:0] = [str(TOOLS),str(TOOLS/"spielreife")]
from export_to_game import check_glb, engine, export, run
from rundgang_report import FIELDS,stats
from bench import samples

MODES = {
    "morning":"", "base":"", "near":"", "medium":"Probe30","high":"Probe45","fifteen":"Probe45",
    "special":"", "sign":"", "stone":"", "tile":"", "cobble":"", "pom":"",
    "no_ao":"", "ssil":"", "sdfgi":"", "bake":"", "soft":"",
    "max":"Probe45","combined":"Probe45","balanced":"Probe30",
    "one15":"House15","one45":"House45",
    **{f"{route}{size}{suffix}":f"House{size}" for route in ["house","lane"]
        for size in (15,45) for suffix in ("","_all")},
}
SECTIONS = {"Путь":range(1,19),"Рынок":range(1,3),"У церкви и госпиталя":range(3,13),
            "Ворота и ров":range(13,19),"Башня":[0]}
LANE = {"Улица":range(1,19),"С рынка":range(1,6),"Подход к дому":range(6,11),
        "Перед домом 13":range(11,17),"К западному краю":range(17,19),"Башня":[0]}


def depth_maps(game):
    """Периодически интегрируем производные общих карт нормалей, сохраняем R8 только на стенде."""
    import numpy as np
    from PIL import Image
    for name in ("Rubble","Ashlar","Tile","Cobble"):
        normal = game/"assets/materials/maps"/(name.lower()+"_normal.png")
        n = np.asarray(Image.open(normal).convert("RGB"),np.float32)/127.5-1
        h,w = n.shape[:2]
        x = (2j*np.pi*np.fft.rfftfreq(w)).astype(np.complex64)
        y = (2j*np.pi*np.fft.fftfreq(h)[:,None]).astype(np.complex64)
        slope = n[:,:,:2]/np.maximum(.3,n[:,:,2:])
        # Понижаем вклад медленных изменений освещения и накопленной ошибки наклона.
        spectrum = (x*np.fft.rfft2(slope[:,:,0])-y*np.fft.rfft2(slope[:,:,1]))/(.0009-x*x-y*y)
        field = np.fft.irfft2(spectrum)
        lo,hi = np.quantile(field,[.01,.99])
        if not hi>lo:
            raise ValueError(f"{name}: пустой рельеф")
        data = np.clip((field-lo)*255/(hi-lo),0,255).astype("u1")
        (game/("MAT_"+name+".bin")).write_bytes(struct.pack("<II",w,h)+data.tobytes())


def configure(game):
    for name in ["peaks.gd","timing.gd","quality.gd"]:
        shutil.copyfile(HERE/name,game/name)
    shutil.copyfile(HERE/"depth.gdshaderinc",game/"depth.txt")
    for name in ["street.gd","geometry.gd","light.gd"]:
        shutil.copyfile(TOOLS/"spielreife"/name,game/name)
    scene = (game/"tests/measure.tscn").read_text().replace("tests/measure.gd","quality.gd")
    (game/"quality.tscn").write_text(scene)


def facades(game):
    """По паспорту определяем сторону улицы. Номера коробок известны только временной копии."""
    from stadtaufbau.assemble import Model, read, facade, vector, dump
    base = Model(game/"assets/stadt.glb")
    poses = {}
    for row in read(ROOT/"art/haeuser/stadt.json")["buildings"]:
        name = base.lookup(row["plot"])
        if not name.startswith("SM_Haus_"):
            continue
        at,front = facade(base,name,vector(row["street"]),row)
        if name in poses:
            raise ValueError(f"{name}: повтор участка")
        poses[name] = [*at,*front,row["width"],row["depth"]]
    (game/"facades.json").write_text(dump(poses))


def houses(game):
    """Два взаимоисключающих образца. В рабочий список города не добавляются."""
    catalog = ROOT/"art/buergerhaeuser/ochsengasse_13/variants.json"
    records = json.loads(catalog.read_text())
    if len(records)!=2:
        raise ValueError("Нужны два образца дома 13")
    for row in records:
        size = {"house":15,"special":45}[row["kind"]]
        spec = {k:row[k] for k in ("asset","kind","scene","anchors","freeze")}
        spec.update(x=row["plot"][0],z=row["plot"][1],sx=row["street"][0],sz=row["street"][1])
        export(ROOT/row["source"],game/f"House{size}.glb",spec)
    run([engine(),"--headless","--path",game,"--import"])


def fingerprint(game):
    paths = [game/k for k in ["day.tscn","summer.tres","afternoon.tscn","cloudy.tres","clouds.jpg",
                              "world/route.gd","assets/stadt.glb","facades.json","quality.gd","depth.txt","street.gd",
                              "light.gd","geometry.gd","tests/measure.gd","peaks.gd","timing.gd","project.godot"]]
    paths.extend(sorted(game.glob("*.glb")))
    paths.extend(sorted(p for p in (game/"assets/materials").rglob("*")
                        if p.is_file() and p.suffix not in {".import",".uid"}))
    return sha256(b"".join(sha256(p.read_bytes()).digest() for p in paths)).hexdigest()


def prepare(folder):
    from run import stage_materials,stone_sample
    game = folder/"game"
    shutil.copytree(ROOT/"game",game,ignore=shutil.ignore_patterns(
        ".godot","build","buildings","materials","city","stadt.glb"))
    # Только чтение большого неизменного GLB. Импорт и его настройки в отдельной копии.
    (game/"assets/stadt.glb").symlink_to(ROOT/"game/assets/stadt.glb")
    blender = ["blender","-b","--factory-startup","--disable-autoexec","-t","3","--python-exit-code","1"]
    probe = folder/"probe.blend"
    run(blender+[ROOT/"art/ochsengasse_13/Ochsengasse_13_v3.blend","-P",
                 TOOLS/"spielreife/probe.py","--",probe],"Проба SM_Probe_Main_LOD2")
    export(probe,game/"probe.glb",dict(kind="house",asset="Probe",anchors=[]))
    stone,wall = stone_sample(folder,blender)
    for key,asset,kind in [("Hadertor","Hadertor","special"),("Curtain",wall,"wall")]:
        export(stone,game/(key+"Limit.glb"),dict(asset=asset,kind=kind,freeze=True,anchors=[],ceiling=True))
    for name,target,src in (("Probe30",30000,"probe"),("Probe45",45000,"probe"),("Hadertor120",120000,"stone")):
        dest = game/(name+".glb")
        run(["blender","-b","--factory-startup","--disable-autoexec","-t","3",folder/(src+".blend"),
             "--python-exit-code","1","-P",HERE/"quality_assets.py","--",dest,str(target)],"Треугольники и материалы")
        check_glb(dest)
    probe.unlink()
    stone.unlink()
    stage_materials(game)
    for name in ["day.tscn","summer.tres","afternoon.tscn","cloudy.tres","clouds.jpg"]:
        shutil.copyfile(ROOT/"art/light"/name,game/name)
    (game/"project.godot").write_text((game/"project.godot").read_text().replace("[rendering]",
        "[threading]\nworker_pool/max_threads=3\n\n[rendering]\n"
        "lights_and_shadows/directional_shadow/soft_shadow_filter_quality=3\n"
        "textures/default_filters/anisotropic_filtering_level=3"))
    configure(game)
    facades(game)
    depth_maps(game)
    run([engine(),"--headless","--path",game,"--import"])
    print("Стенд готов",fingerprint(game),flush=True)


def watch(cmd):
    # pmon видит также графические процессы. PID окна Godot берём только у своего дочернего процесса.
    def used():
        lines = subprocess.check_output(["nvidia-smi","pmon","-s","m","-c","1"],text=True)
        return {int(t[1]):int(t[3]) for t in (l.split() for l in lines.splitlines())
                if len(t)>3 and t[1].isdigit() and t[3].isdigit()}
    if sum(used().values())>250:
        return 75
    proc = subprocess.Popen(cmd)
    peak = other = 0
    while proc.poll() is None:
        try:
            path = Path(f"/proc/{proc.pid}/task/{proc.pid}/children")
            own = [int(p) for p in path.read_text().split()]
        except FileNotFoundError:
            break
        if own:
            amounts = used()
            peak = max(peak,sum(amounts.get(pid,0) for pid in own))
            other = max(other,sum(m for pid,m in amounts.items() if pid not in own))
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
    print("Память процесса МиБ",peak,"сторонняя",other)
    return proc.wait() or (75 if other>250 else 0)


def execute(folder,mode,godot,shots=False):
    game = folder/"game"
    name = folder/mode
    dest = name if shots else name.with_suffix(".csv")
    cmd = [sys.executable,__file__,"--inside",sys.executable,
           TOOLS/"spielreife/display.py",godot,"--path",game,"--resolution","1920x1080",
           "--disable-vsync","--max-fps","0","--fixed-fps","10" if shots else "30",
           "res://quality.tscn","--","--shots" if shots else "--measure",dest]
    env = dict(os.environ,QUALITY_MODE=mode,QUALITY_HOUSE=MODES[mode],__NV_PRIME_RENDER_OFFLOAD="1",
               __GLX_VENDOR_LIBRARY_NAME="nvidia",__VK_LAYER_NV_optimus="NVIDIA_only")
    log = name.with_suffix(".shots" if shots else ".log")
    if MODES[mode] and not (game/(MODES[mode]+".glb")).is_file():
        raise ValueError(mode+": нет GLB образца")
    print("Снимаю" if shots else "Измеряю",mode,flush=True)
    with log.open("w") as stream:
        print("Стенд",fingerprint(game),file=stream,flush=True)
        code = subprocess.call(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT)
    if code==75:
        sys.exit(75)
    result = log.read_text()
    if (code or "ERROR:" in result or "RTX 4050" not in result or "Завершено проходов" not in result
            or f"Стенд {mode} домов " not in result
            or (MODES[mode].startswith("House") and "Дом 13 установлен на своём участке" not in result)):
        raise ValueError(f"{mode}, код {code}, {result[:1000]} … {result[-650:]}")
    if not shots:
        rows = list(samples(dest))
        print("Путь",stats(mode,0,"Путь",[q for q in rows if q["point"]])[:14],flush=True)
        print("Башня",stats(mode,0,"Башня",[q for q in rows if not q["point"]])[:14],flush=True)
        for path in [dest,Path(str(dest)+".timing")]:
            with gzip.open(str(path)+".gz","wb") as keep:
                keep.write(path.read_bytes())
            path.unlink()


def schedule(folder,modes,godot,shots=False):
    """Маленькие серии под общей блокировкой. Каждый вариант получает свой процесс Godot."""
    remaining = list(modes or [])
    failures = 0
    while remaining:
        group = remaining[:1 if failures else 3]
        after = len(remaining)-len(group)
        print("Очередь на видеокарту",*group,flush=True)
        cmd = [TOOLS/"gpu.sh","timeout","550",sys.executable,"-u",__file__,"--group",
               folder,godot,"shots" if shots else "measure",*group]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as batch:
            for line in batch.stdout:
                print(line,end="",flush=True)
                if remaining and line.strip()=="Завершён "+remaining[0]:
                    remaining.pop(0)
                    failures=0
            code = batch.wait()
        if code==0 and len(remaining)==after:
            continue
        if code not in (75,124) or failures>=24:
            raise RuntimeError(f"Ошибка серии {group}: код {code}")
        failures+=1
        print("Посторонняя нагрузка или задержка. Повтор отдельно",remaining[:1],flush=True)
        time.sleep(15)


def table(folder):
    import re
    references = {}
    versions = set()
    diff = 0
    with (folder/"quality.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow([*FIELDS,"Весь процесс по pmon МиБ","Сторонние МиБ","Компиляции","Пик ожидания CPU мс"])
        for mode in MODES:
            path=folder/(mode+".csv")
            if not Path(str(path)+".gz").exists():
                continue
            log = path.with_suffix(".log").read_text()
            memory = re.search(r"Память процесса МиБ (\d+) сторонняя (\d+)",log)
            if not memory or int(memory[1])<150 or int(memory[2])>250 or "Завершено проходов 4" not in log:
                raise ValueError(mode+": проверь фоновую нагрузку и статус")
            versions.add(log.splitlines()[0])
            if len(versions)>1:
                raise ValueError("Входные данные стенда различаются")
            lane = mode.startswith(("lane","one"))
            rows = list(samples(path,compressed=True))
            for lap in [1,2,3,"1–3"]:
                run_rows = rows if lap=="1–3" else [s for s in rows if s["pass"]==lap]
                if lap!="1–3":
                    points = [(q["x"],q["y"],q["z"]) for q in run_rows]
                    reference = references.setdefault(lane,points)
                    diff = max(diff,max(dist(a,b) for a,b in zip(points,reference,strict=True)))
                    order = [q["point"] or 19 for q in run_rows]
                    if (diff>.01 or set(order)!=set(range(1,20)) or order!=sorted(order)
                            or order.count(19)!=450 or any(q["mode"]!=mode for q in run_rows)):
                        raise ValueError(f"{mode}: отклонение пути {diff}")
                for section,indices in (LANE if lane else SECTIONS).items():
                    values = [q for q in run_rows if q["point"] in indices]
                    writer.writerow([*stats(mode,lap,section,values),*memory.groups(),sum(q["compiles"] for q in values),
                                     round(max(q["wait_ns"] for q in values)/1e6,4)])
    print("Максимальное отклонение",diff,"м")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--prepare",action="store_true")
    parser.add_argument("--houses",action="store_true",help="экспортировать оба учебных варианта дома 13")
    parser.add_argument("--modes",nargs="+",choices=MODES)
    parser.add_argument("--shots",nargs="+",choices=MODES)
    parser.add_argument("--table",action="store_true")
    args = parser.parse_args()
    folder = args.out.resolve()
    if folder.is_relative_to(ROOT):
        parser.error("Нужен каталог вне проекта")
    if args.prepare:
        from build_city import geometry_python
        geometry_python()
        folder.mkdir(parents=True)
        prepare(folder)
    if args.houses:
        houses(folder/"game")
    if args.modes or args.shots:
        godot = engine()
        schedule(folder,args.modes,godot)
        schedule(folder,args.shots,godot,True)
    if args.table:
        table(folder)


if __name__=="__main__":
    if sys.argv[1:2]==["--inside"]:
        sys.exit(watch(sys.argv[2:]))
    if sys.argv[1:2]==["--group"]:
        for selected in sys.argv[5:]:
            execute(Path(sys.argv[2]),selected,sys.argv[3],sys.argv[4]=="shots")
            print("Завершён",selected,flush=True)
        sys.exit(0)
    main()
