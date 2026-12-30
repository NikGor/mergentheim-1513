"""Одна команда для установки .blend на участок. См. docs/dev/spielreife.md."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools/spielreife"
HEAVY = ROOT / "tools/heavy.sh"
WORK = Path(os.environ.get("XDG_CACHE_HOME", Path.home()/".cache")) / "hohenlohe1380/work/spielreife"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "art/stadtmodell"))
from plan import read_plan


def engine():
    godot = os.getenv("GODOT_BIN") or shutil.which("godot")
    if not godot:
        local = list((Path.home()/".local/opt").glob("*/Godot_v4.8-stable_linux.x86_64"))
        if len(local) == 1:
            godot = str(local[0])
    if not godot or not subprocess.check_output([HEAVY, godot, "--version"], text=True).startswith("4.8.stable."):
        raise ValueError("Укажи Godot 4.8 stable в GODOT_BIN")
    return godot


def run(cmd, token=None):
    process = subprocess.run([HEAVY, *cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output = process.stdout
    if process.returncode or "ERROR:" in output or "Could not calculate tangents" in output or (token and token not in output):
        errors = [line for line in output[:-2400].splitlines()
                  if "ERROR:" in line or "Could not calculate tangents" in line]
        raise ValueError("\n".join(errors[:6]+[output[-2400:]]))
    for line in output.splitlines():
        if line.startswith(("Треугольники", "Участок", "Проверено домов", "Проба ", "Сборка проверена", "Конец. Ошибок")):
            print(line)


def inside(x, z, polygon):
    hit = False
    for (a,b), (c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        if (b>z) != (d>z) and x < a+(z-b)*(c-a)/(d-b):
            hit = not hit
    return hit


def anchors(x, z):
    plan = read_plan()
    plots = [p for k in ("L50","L70") for p in plan[k]
             if len(p["subs"][0][0]) >= 3 and inside(x,z,p["subs"][0][0])]
    if len(plots) != 1:
        raise ValueError(f"В плане нужно одно здание при X={x}, Z={z}. Найдено {len(plots)}")
    plot = plots[0]
    places = json.loads((ROOT/"docs/design/places.json").read_text())["places"]
    return ["ANCHOR_"+p["id"].replace(".", "__") for p in places
            if (p.get("plan") and p["plan"] == plot["id"]) or
            ("x" in p and inside(p["x"],p["z"],plot["subs"][0][0]))]


def check_glb(path, expected=(), terrain=False, visual_only=False):
    with open(path,"rb") as f:
        f.seek(12)
        length,tag = struct.unpack("<I4s",f.read(8))
        data = json.loads(f.read(length))
    if tag != b"JSON" or data.get("images") or data.get("textures"):
        raise ValueError("Ожидается GLB без индивидуальных текстур")
    lost = set(expected) - {node["name"] for node in data["nodes"]}
    if lost:
        raise ValueError("В GLB пропущены якоря " + ", ".join(sorted(lost)))
    levels = [0,0,0]
    for node in data["nodes"]:
        if "mesh" in node and any("TANGENT" not in p["attributes"] for p in data["meshes"][node["mesh"]]["primitives"]):
            raise ValueError(f"{node['name']}: в GLB отсутствует TANGENT")
        if not node["name"].startswith("SM_"):
            continue
        level = int(node["name"][-1])
        for batch in data["meshes"][node["mesh"]]["primitives"]:
            attributes = batch["attributes"]
            if node.get("extras",{}).get("piece"):
                if "TEXCOORD_1" not in attributes:
                    raise ValueError(f"{node['name']}: потерян Piece (TEXCOORD_1)")
                attr = data["accessors"][attributes["TEXCOORD_1"]]
                if attr["type"]!="VEC2" or attr["count"]!=data["accessors"][attributes["POSITION"]]["count"]:
                    raise ValueError(f"{node['name']}: повреждён TEXCOORD_1")
            missing = {"TANGENT","COLOR_0","POSITION","TEXCOORD_0","NORMAL"} - attributes.keys()
            if missing or data["accessors"][attributes["COLOR_0"]]["type"] != "VEC4":
                raise ValueError(f"{node['name']}: недостающие каналы {missing} или потеря альфы")
            levels[level] += 1
    if (max(levels) if visual_only else min(levels[:1] if terrain else levels)) == 0:
        raise ValueError("В GLB пропущен уровень")
    print("Поверхностей GLB по уровням", levels)


def export(blend, path, spec):
    run(["blender","-b","--factory-startup","--disable-autoexec",blend,"-t","3","--python-exit-code","1",
         "-P",TOOLS/"asset.py","--",path,json.dumps(spec)], "Треугольники и материалы")
    check_glb(path, spec["anchors"], spec["kind"] == "terrain", spec.get("collision") is False)


def passport_year(x, z):
    """Год сруба дома под точкой по паспорту города; None, если дом не один."""
    town = json.loads((ROOT/"art/haeuser/stadt.json").read_text())
    found = [b for b in town["buildings"] if inside(x, z, b["outline"])]
    return found[0]["years"]["frame"] if len(found) == 1 else None


def soften(source, target, year, edges="full"):
    """Шаг «Мягкие кромки»: копия GLB с кромками, источник не меняется; выход проверяется заново.

    edges: full — кайма, волна бруса, фаски и камни угла; band — только кайма.
    """
    cmd = ["blender","-b","--factory-startup","--disable-autoexec","-t","4","--python-exit-code","1",
           "-P",ROOT/"tools/kanten.py","--",source,target]
    if year:
        cmd += ["--year",str(year)]
    if edges == "band":
        cmd.append("--band-only")
    run(cmd, "kanten:")
    with open(source,"rb") as f:
        f.seek(12)
        length = struct.unpack("<I4s",f.read(8))[0]
        names = [node["name"] for node in json.loads(f.read(length))["nodes"]]
    check_glb(target, names)


def verify(project, x, z):
    cmd = [engine(),"--headless","--path",project]
    run(cmd+["--import"])
    run(cmd+["--script","res://tests/building.gd","--",str(x),str(z)],", ошибок 0")


def install(project, source, x, z):
    """Проверка настоящего импорта. При отказе возвращаем предыдущий GLB и переимпортируем."""
    dest = project / "assets/buildings" / source.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    backup = dest.read_bytes() if dest.exists() else None
    if backup is not None and b'"plot":' not in backup:
        raise ValueError("По этому имени уже есть посторонний GLB")
    try:
        # Публикуем готовые байты за одну операцию внутри файловой системы проекта.
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, suffix=".tmp") as tmp:
            tmp.write(source.read_bytes())
        os.replace(tmp.name, dest)
        verify(project, x, z)
    except BaseException:
        if backup is None:
            dest.unlink(missing_ok=True)
        else:
            dest.write_bytes(backup)
        run([engine(),"--headless","--path",project,"--import"])
        raise
    print("Готово",dest.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend",type=Path)
    parser.add_argument("--asset",required=True, help="имя после COL_")
    parser.add_argument("--scene",help="точное имя экспортируемой сцены Blender")
    parser.add_argument("--kind",choices=["house","special","wall"],default="house")
    parser.add_argument("--plot",nargs=2,type=float,metavar=("X","Z"),help="точка внутри здания на плане")
    parser.add_argument("--street",nargs=2,type=float,metavar=("X","Z"),help="точка перед фасадом")
    parser.add_argument("--check-only",action="store_true",help="только Blender и проверка GLB, без установки")
    parser.add_argument("--freeze",action="store_true",help="запечь позу створок в статику для сравнения")
    parser.add_argument("--edges",choices=["full","band","none"],
                        help="мягкие кромки: всё, только кайма, без шага; по умолчанию full у дома, none у прочих")
    parser.add_argument("--year",type=int,help="год сруба для кромок вместо паспорта")
    parser.add_argument("--game",type=Path, default=ROOT/"game",help="для испытаний в копии проекта")
    args = parser.parse_args()
    if not args.blend.is_file() or args.blend.suffix != ".blend" or not re.fullmatch(r"[a-zA-Z0-9_-]+",args.asset):
        parser.error("Нужны .blend и имя ассета без префикса COL_")
    if not args.check_only and (not args.plot or not args.street or args.kind=="wall"):
        parser.error("Для замены дома укажи --plot X Z --street X Z. У стены нет единой коробки, используй --check-only")
    x,z = args.plot or (0,0)
    sx,sz = args.street or (0,0)
    if not all(map(math.isfinite,(x,z,sx,sz))):
        parser.error("Неверные координаты")
    spec = dict(x=x,z=z,sx=sx,sz=sz,asset=args.asset,kind=args.kind,freeze=args.freeze,
                anchors=anchors(x,z) if args.plot else [])
    if args.scene:
        spec["scene"] = args.scene
    name = f"site_{round(x*1000)}_{round(z*1000)}.glb"
    project = args.game.resolve()
    WORK.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        path = Path(tmp)/name
        export(args.blend.resolve(),path,spec)
        edges = args.edges or ("full" if args.kind == "house" else "none")
        if edges != "none":
            year = args.year or (passport_year(x,z) if args.plot else None)
            print(f"Мягкие кромки: {edges}, год сруба {year or 'не найден, заход кромки наибольший'}")
            soft = Path(tmp)/"soft"/name
            soft.parent.mkdir()
            soften(path, soft, year, edges)
            path = soft
        if args.check_only:
            return
        if not (project/"tests/building.gd").is_file():
            raise ValueError("Не найден проект прогулки")
        install(project,path,x,z)


if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        sys.exit(f"Проверка не прошла. {exc}")
