#!/usr/bin/env bash
# Съёмка принятой прогулки в отдельном окне X11 без изменения настроек игрока.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/../.."
home="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/vorschau"
game="$(readlink -f "${1:-$home/current}/game")"
engine="$(python3 -B -c 'from sys import argv; import json; print(json.load(open(argv[1]))["engine"])' "$game/../build.json")"
export FILM_DIR="$home/film"
mkdir -p "$FILM_DIR"
name=tour.mp4
frames=3150
if [[ -f "$game/assets/city/yard_house_196_436_1.glb" ]]; then
    name=tour-2.mp4
    frames=4050
fi
tmp="$(mktemp -d "$FILM_DIR/.take.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
tools/gpu.sh timeout 900 env XDG_DATA_HOME="$tmp/user" FILM_DIR="$tmp" \
    __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "${GODOT_BIN:-$engine}" --path "$game" \
    --fixed-fps 30 --resolution 1920x1080 --script "$PWD/tools/vorschau/film.gd"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames \
    -of csv=p=0 "$tmp/tour.mp4")" = 1920,1080,"$frames"
test "$(stat -c %s "$tmp/tour.mp4")" -le 120000000
mv "$tmp/tour.mp4" "$FILM_DIR/$name"
echo "$FILM_DIR/$name"
