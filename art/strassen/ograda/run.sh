#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
export OCHSEN=1 COOPER=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="$HOME/.cache/hohenlohe1380"
project="$cache/work/strassen/ochsen/proj"
src=art/strassen/ograda
case "$1" in
    model) tools/heavy.sh blender -b --factory-startup -t 4 --python-exit-code 1 -P "$src/model.py" ;;
    street) "${ROAD_PYTHON:-$cache/venv/bin/python}" art/strassen/fahrt.py ;;
    place|check) "${ROAD_PYTHON:-$cache/venv/bin/python}" "$src/$1.py" ;;
    photos)
        cp art/strassen/probe.gd art/strassen/lehm.gd "$src/photos.gd" "$project/"
        exe=$(PYTHONPATH=tools python3 -B -c 'from export_to_game import engine;print(engine())')
        tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
            "$exe" --display-driver x11 --rendering-method forward_plus --position 8000,8000 \
            --disable-vsync --audio-driver Dummy --path "$project" --max-fps 0 \
            --script res://photos.gd --fixed-fps 60 -- view photos ;;
    *) art/strassen/run.sh "$1" ;;
esac
