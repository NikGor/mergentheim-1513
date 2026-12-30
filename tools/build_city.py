"""Собрать принятые модели города и проверить в Godot. Без параметров используется tools/stadtaufbau/city.json."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from export_to_game import ROOT, WORK as OTHER, engine, run


def geometry_python():
    try:
        import shapely
        import numpy
        if hasattr(shapely,"constrained_delaunay_triangles"):
            return
    except ImportError:
        pass
    python = OTHER.parents[1]/"venv/bin/python"
    if python.is_file() and os.path.abspath(sys.executable)!=str(python):
        os.execv(python,[python,*sys.argv])
    raise SystemExit("Нужны NumPy и Shapely 2.1 с GEOS 3.10 или новее в окружении инструментов")


def package(game,folder,platform,release=False):
    if folder.resolve().is_relative_to(ROOT) or (folder.exists() and any(folder.iterdir())):
        raise ValueError("Для выпуска укажи свободный каталог за пределами проекта")
    preset = "Linux" if platform=="linux" else "Windows Desktop"
    folder.mkdir(exist_ok=True,parents=True)
    pack = folder/"Mergentheim.pck"
    output = pack
    if release:
        output = folder/("Mergentheim.x86_64" if platform=="linux" else "Mergentheim.exe")
    run([engine(),"--headless","--path",game,"--export-release" if release else "--export-pack",
         preset,output])
    if not output.is_file() or not pack.is_file():
        raise ValueError("Godot не создал файл выпуска")
    shutil.copyfile(game/"assets/NOTICE.txt",folder/"NOTICE.txt")
    if not release and platform=="linux":
        launcher = folder/"Mergentheim.sh"
        launcher.write_text("""#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    if [[ ${#candidates[@]} == 1 ]]; then engine=${candidates[0]}; fi
fi
if [[ -z "$engine" || $("$engine" --version) != 4.8.stable.* ]]; then
    echo 'Укажи Godot 4.8 stable в GODOT_BIN' >&2
    exit 2
fi
exec "$engine" --main-pack "$PWD/Mergentheim.pck" "$@"
""")
        launcher.chmod(0o755)
    print(f"Пакет {preset}, {pack.stat().st_size/2**20:.2f} МиБ")
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list",type=Path,default=ROOT/"tools/stadtaufbau/city.json",help="список города")
    parser.add_argument("--game",type=Path,default=ROOT/"game",help="для пробы в отдельной копии")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--play",action="store_true",help="после проверки открыть прогулку")
    actions.add_argument("--check",action="store_true",help="испытания только во временном проекте")
    parser.add_argument("--views",type=Path,help="вместе с --check снять пробу в X11, новый каталог за проектом")
    actions.add_argument("--inspect",nargs="+",type=Path,help="сверить пробные строки JSON или блоки json в Markdown без установки")
    actions.add_argument("--pack",type=Path,help="собрать PCK в указанной пустой папке")
    actions.add_argument("--release",type=Path,help="собрать программу с установленными шаблонами")
    parser.add_argument("--platform",choices=("linux","windows"),default="linux")
    args = parser.parse_args()
    if args.views and (not args.check or args.views.exists() or args.views.resolve().is_relative_to(ROOT)):
        parser.error("--views требует --check и нового каталога вне проекта")
    geometry_python()
    from stadtaufbau.assemble import WORK, build, read
    if args.check:
        from stadtaufbau.check import test
        WORK.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            test(Path(tmp),args.views.resolve() if args.views else None,args.game.resolve())
        return
    game = args.game.resolve()
    if args.inspect:
        from stadtaufbau.inspect_rows import inspect
        inspect(game,args.inspect)
        return
    data = read(args.list)
    build(game,data.get("items",[data]) if isinstance(data,dict) else data)
    if args.pack or args.release:
        package(game,(args.pack or args.release).resolve(),args.platform,bool(args.release))
    if args.play:
        subprocess.run([ROOT/"tools/gpu.sh",engine(),"--path",game],check=True)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        sys.exit(f"Проверка города не прошла. {exc}")
