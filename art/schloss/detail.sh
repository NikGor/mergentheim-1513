#!/usr/bin/env bash
# Съёмка в готовой внешней копии города из trial.sh, без правок игры.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/schloss
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
p="$cache/venv/bin/python"
w=$(realpath "${1:?Передай каталог после сборки trial.sh}")
[[ "$w" == "$cache"/work/* && "$(realpath "$w/game")" == "$w/game" && -f "$w/game/assets/city/manifest.json" ]] || exit 2
mode=${2:-barn}
case "$mode" in
    barn|before|after) ;;
    *) exit 2 ;;
esac
mkdir -p "$w/$mode"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$d"/{route,detail}.gd "$w/game/"
g=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$g" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    [[ ${#candidates[@]} == 1 ]] || { echo "Укажи GODOT_BIN"; exit 2; }
    g=${candidates[0]}
fi
tools/heavy.sh "$g" --headless --path "$w/game" --import
tools/gpu.sh timeout 120 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    "$g" --path "$w/game" --display-driver x11 --disable-vsync --resolution 1536x864 \
    --script res://detail.gd -- "$w/$mode"
if [[ "$mode" == barn ]]; then
    tools/heavy.sh "$p" -B "$d/schaf_sheet.py" "$w"
elif [[ -f "$w/before/shore.jpg" && -f "$w/after/shore.jpg" ]]; then
    tools/heavy.sh "$p" -B "$d/detail_sheet.py" "$w"
fi
