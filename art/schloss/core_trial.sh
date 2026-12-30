#!/usr/bin/env bash
# Лист 45. Запуск после установки замка в отдельный город, см. README.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/schloss
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
p="$cache/venv/bin/python"
w=$(realpath "${1:?Передай каталог рабочей копии}")
[[ "$w" == "$cache"/work/* && "$(realpath "$w/game")" == "$w/game" && -f "$w/game/assets/city/manifest.json" ]] || exit 2
mkdir -p "$w/core"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$d"/{route,detail,core_views}.gd "$w/game/"
g=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$g" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    [[ ${#candidates[@]} == 1 ]] || exit 2
    g=${candidates[0]}
fi
export OPENBLAS_NUM_THREADS=1
"$p" -B "$d/core_form.py" "$w"
tools/heavy.sh blender -t 3 -b --factory-startup --python-exit-code 1 -P "$d/core_form.py" -- "$w"
tools/heavy.sh "$g" --headless --path "$w/game" --import
tools/gpu.sh timeout 150 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    "$g" --path "$w/game" --display-driver x11 --disable-vsync --resolution 1536x864 \
    --script res://core_views.gd -- "$w/core"
"$p" -B "$d/core_sheet.py" "$w"
