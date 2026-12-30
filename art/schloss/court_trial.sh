#!/usr/bin/env bash
# Лист 56. На входе отдельная копия движка с установленным замком и Burgstraße.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/schloss
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
p="$cache/venv/bin/python"
w=$(realpath "${1:?Передай каталог рабочей копии}")
[[ "$w" == "$cache"/work/* && "$(realpath "$w/game")" == "$w/game" && -f "$w/game/assets/city/manifest.json" ]] || exit 2
export OPENBLAS_NUM_THREADS=1
g=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$g" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    [[ ${#candidates[@]} == 1 ]] || exit 2
    g=${candidates[0]}
fi
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} art/strassen/markt/finish.gd \
    "$d"/{route,detail,court_walk,court_step}.gd "$w/game/"
out=shots
if [[ ${2:-} == --before ]]; then
    out=before
else
    tools/heavy.sh "$p" -B "$d/court_check.py" "$w/game"
    tools/heavy.sh timeout 180 "$g" --headless --path "$w/game" --fixed-fps 60 --script res://court_step.gd
fi
mkdir -p "$w/$out"
tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    "$g" --path "$w/game" --display-driver x11 --disable-vsync --resolution 1536x864 \
    --script res://court_walk.gd -- "$w/$out"
if [[ $out == shots && -f "$w/before/arch.jpg" && -f "$w/before/stable.jpg" ]]; then
    "$p" -B "$d/court_sheet.py" "$w"
fi
