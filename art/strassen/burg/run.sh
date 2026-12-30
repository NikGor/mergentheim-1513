#!/usr/bin/env bash
# Стенд общий с площадью. init требуется один раз на пустой папке.
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
cache="$HOME/.cache/hohenlohe1380"
work="$cache/work/strassen/markt"
project="$work/proj"
src=art/strassen/burg
py="${ROAD_PYTHON:-$cache/venv/bin/python}"
case "${1:-}" in
    init) art/strassen/markt/run.sh init ;;
    build)
        tools/heavy.sh "$py" "$src/surface_details.py"
        tools/heavy.sh blender --factory-startup -b -t 3 --python-exit-code 1 -P "$src/blender.py"
        ;;
    check)
        "$py" "$src/stage.py"
        tools/heavy.sh "$py" "$src/measure.py"
        cp art/strassen/{probe.gd,markt/finish.gd,markt/walk.gd,burg/proof.gd} "$project/"
        tools/heavy.sh timeout 150 "$(cat "$work/exe")" --headless --path "$project" --fixed-fps 60 --script res://proof.gd
        ;;
    views)
        tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
            python3 tools/spielreife/display.py "$(cat "$work/exe")" --path "$project" --disable-vsync \
            --script res://proof.gd -- views
        ;;
    *) echo "init | build | check | views"; exit 2 ;;
esac
