#!/usr/bin/env bash
# Пересборка в новом каталоге и проверка пробной установки. Исходники и прогулку не меняет.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/schloss
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
p="$cache/venv/bin/python"
w=${1:?Передай новый рабочий каталог вне проекта}
w=$(realpath -m "$w")
[[ "$w" == "$cache"/work/* && ! -e "$w" ]] || { echo "Укажи новый каталог в кеше work"; exit 2; }
mkdir "$w" "$w/game" "$w/shots"
export OPENBLAS_NUM_THREADS=1
tools/heavy.sh "$p" -B "$d/layout.py" "$w"
tools/heavy.sh blender -t 3 -b --factory-startup --python-exit-code 1 -P "$d/export_scene.py" -- "$w"
cmp "$d/city.json" "$w/city.json"
cmp "$d/budget.json" "$w/budget.json"
python3 -B tools/build_city.py --inspect "$w/city.json"
# Внешние исходники запрещены сборщиком. Испытание города читает именно сданный Castle.blend.
cp -r game/{assets,world,ui,tests,player,project.godot} "$w/game/"
if [[ -f "$cache/vorschau/current/game/assets/city/o13_detail.glb" ]]; then
    cp "$cache/vorschau/current/game/assets/city/o13_detail.glb" "$w/game/"
fi
python3 -B tools/build_city.py --list "$w/city.json" --game "$w/game"
tools/heavy.sh "$p" -B "$d/verify.py" "$w/game"
cp art/light/{day.tscn,summer.tres} "$d/route.gd" "$w/game/"
if [[ ${2:-} == --wing ]]; then
    "$p" -B "$d/wing_form.py" "$w"
    tools/heavy.sh blender -t 3 -b --factory-startup --python-exit-code 1 -P "$d/wing_form.py" -- "$w"
fi
if [[ ${2:-} == --yard ]]; then
    tools/heavy.sh "$p" -B "$d/yard_form.py" "$w"
    tools/heavy.sh blender -t 3 -b --factory-startup --python-exit-code 1 -P "$d/yard_form.py" -- "$w"
fi
if [[ ${2:-} == --granary ]]; then
    tools/heavy.sh "$p" -B "$d/granary_form.py" "$w"
    tools/heavy.sh blender -t 3 -b --factory-startup --python-exit-code 1 -P "$d/granary_form.py" -- "$w"
fi
g=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$g" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    [[ ${#candidates[@]} == 1 ]] || { echo "Укажи GODOT_BIN"; exit 2; }
    g=${candidates[0]}
fi
tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    "$g" --path "$w/game" --display-driver x11 --disable-vsync --resolution 1536x864 \
    --script res://route.gd -- "$w/shots"
if [[ ${2:-} == --wing ]]; then
    "$p" -B "$d/wing_sheet.py" "$w"
fi
if [[ ${2:-} == --yard ]]; then
    tools/heavy.sh "$p" -B "$d/yard_sheet.py" "$w"
fi
tools/heavy.sh "$p" -B "$d/west_survey.py" "$w"
if [[ ${2:-} == --granary ]]; then
    tools/heavy.sh "$p" -B "$d/granary_sheet.py" "$w"
fi
