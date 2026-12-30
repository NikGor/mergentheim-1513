#!/usr/bin/env bash
# Из корня проекта. Параметры — пустой каталог вне репозитория и assets/city выпуска.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="$cache/venv/bin/python"
src=art/krone/hof
out=${1:?нужна рабочая папка}
city=${2:-"$cache/vorschau/current/game/assets/city"}
engine=${GODOT:-"$HOME/.local/opt/serpukhov15/Godot_v4.8-stable_linux.x86_64"}
mkdir -p "$out/game/ui/map"
cp -r game/player "$out/game/"
cp game/ui/map/map_data.gd "$city/../../ui/map/map.json" "$out/game/ui/map/"
cp "$src/study.gd" "$out/game/"
echo 'config_version=5' >"$out/game/project.godot"
tools/heavy.sh nice -n19 "$python" "$src/form.py" "$out" "$city"
tools/heavy.sh nice -n19 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$src/assembly.py" -- "$out"
tools/heavy.sh nice -n19 "$engine" --headless --path "$out/game" --fixed-fps 60 --script res://study.gd -- "$out" test
tools/gpu.sh nice -n19 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only python3 tools/spielreife/display.py "$engine" --path "$out/game" --disable-vsync --resolution 1536x960 --script res://study.gd -- "$out" all
tools/heavy.sh nice -n19 "$python" "$src/sheet.py" "$out"
