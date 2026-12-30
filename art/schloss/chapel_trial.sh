#!/usr/bin/env bash
# Лист 57. В отдельном пробном городе после trial.sh. Сохраняет только копию.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/schloss
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
p="$cache/venv/bin/python"
w=$(realpath "${1:?Передай каталог рабочей копии}")
[[ "$w" == "$cache"/work/* && "$(realpath "$w/game")" == "$w/game" && -f "$w/game/assets/city/manifest.json" ]] || exit 2
study="$w/art/schloss"
[[ "$(realpath -m "$study")" == "$study" && ! -e "$study" ]] || {
    echo "Нужен новый каталог для копии замка"; exit 2
}
mkdir -p "$study" "$w/views"
cp "$d"/{Castle.blend,city.json} "$study/"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$d"/{route,detail,chapel_views}.gd "$w/game/"
g=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$g" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    [[ ${#candidates[@]} == 1 ]] || exit 2
    g=${candidates[0]}
fi
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
tools/heavy.sh "$p" -B "$d/chapel_form.py" "$w"
tools/heavy.sh blender --factory-startup --disable-autoexec -b "$study/Castle.blend" -t 3 --python-exit-code 1 -P "$d/chapel_form.py" -- "$w"
tools/heavy.sh "$g" --headless --path "$w/game" --import
tools/gpu.sh timeout 150 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    "$g" --path "$w/game" --display-driver x11 --disable-vsync --resolution 1536x864 \
    --script res://chapel_views.gd -- "$w/views"
"$p" -B "$d/chapel_sheet.py" "$w"
