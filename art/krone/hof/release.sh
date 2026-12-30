#!/usr/bin/env bash
# Из корня. Выход — новая рабочая папка, выпуск остаётся доступен только на чтение.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="$cache/venv/bin/python"
src=art/krone/hof
job=${1:?нужна новая папка вне репозитория}
city=${2:-"$cache/vorschau/current/game/assets/city"}
export GODOT=${GODOT:-"$HOME/.local/opt/serpukhov15/Godot_v4.8-stable_linux.x86_64"}
mkdir "$job"
job=$(realpath "$job")
heavy=(tools/heavy.sh nice -n18)
blender=(blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1)
bash art/krone/build_game.sh "$job/main"
"${heavy[@]}" "$python" "$src/form.py" "$job" "$city"
"${heavy[@]}" "${blender[@]}" -P "$src/assembly.py" -- "$job"
"${heavy[@]}" "$python" "$src/finish_yard.py" "$job" "$city"
"${heavy[@]}" "${blender[@]}" -P art/krone/blender_game.py -- "$job"
"${heavy[@]}" "$python" "$src/clearance.py" "$job" "$city"
"${heavy[@]}" "$python" "$src/install.py" "$job" "$city"
"${heavy[@]}" "$python" "$src/compare.py" "$job" "$city"
cp "$src/visit.gd" "$job/game/hof.gd"
"${heavy[@]}" "$GODOT" --headless --path "$job/game" --fixed-fps 60 --script res://hof.gd -- "$job" test
tools/gpu.sh nice -n18 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$GODOT" --path "$job/game" --disable-vsync --resolution 1920x1080 \
    --script res://hof.gd -- "$job" all bench motion
"${heavy[@]}" "$python" "$src/sheet.py" "$job" final
