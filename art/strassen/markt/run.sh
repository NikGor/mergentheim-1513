#!/usr/bin/env bash
# Изолированная сборка. Список рынка принят.
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
cache="$HOME/.cache/hohenlohe1380"
work="$cache/work/strassen/markt"
project="$work/proj"
src=art/strassen/markt
py="${ROAD_PYTHON:-$cache/venv/bin/python}"
mkdir -p "$work"
case "${1:-}" in
    init)
        test ! -e "$project/assets/stadt.glb"
        mkdir -p "$project"/{assets/city,world,ui/map,player}
        cp game/world/{buildings,city,smoke}.gd "$project/world/"
        cp game/ui/map/{map_data.gd,map.json} "$project/ui/map/"
        cp game/player/{walker.gd,walker.tscn,landing.gd} "$project/player/"
        cp art/light/{afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$project/"
        sed '/run\/main_scene/d;s/1920/1440/;s/1080/810/' art/light/preview.cfg >"$project/project.godot"
        printf '\n[physics]\n3d/physics_engine="GodotPhysics3D"\n' >>"$project/project.godot"
        art/materials/run.sh install "$project/assets/city"
        for f in "$project"/assets/city/materials/maps/*.png; do
            ln -sf "$PWD/art/materials/maps/${f##*/}" "$f"
        done
        PYTHONPATH=tools "$py" -c 'from export_to_game import engine;print(engine())' >"$work/exe"
        tools/heavy.sh "$(cat "$work/exe")" --headless --path "$project" --import
        ;;
    build)
        tools/heavy.sh "$py" "$src/paving.py"
        tools/heavy.sh blender --factory-startup -b -t 3 --python-exit-code 1 -P "$src/source.py"
        ;;
    east)
        "$py" "$src/ost_stage.py"
        tools/heavy.sh "$py" "$src/check.py"
        tools/heavy.sh "$py" "$src/ost_check.py"
        cp art/strassen/{probe.gd,burg/proof.gd} "$src/"{finish,walk}.gd "$project/"
        tools/heavy.sh timeout 120 "$(cat "$work/exe")" --headless --path "$project" --fixed-fps 60 --script res://proof.gd
        ;;
    east-views)
        tools/gpu.sh timeout 150 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
            python3 tools/spielreife/display.py "$(cat "$work/exe")" --path "$project" --disable-vsync \
            --script res://proof.gd -- views
        ;;
    check)
        # Экспорт в prepare уже использует tools/heavy.sh.
        "$py" "$src/assemble_market.py"
        tools/heavy.sh "$py" "$src/check.py"
        cp art/strassen/probe.gd "$src/walk.gd" "$project/"
        tools/heavy.sh timeout 120 "$(cat "$work/exe")" --headless --path "$project" --fixed-fps 60 --script res://walk.gd
        ;;
    views)
        cp "$src/finish.gd" "$src/views.gd" "$project/"
        tools/gpu.sh timeout 150 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
            python3 tools/spielreife/display.py "$(cat "$work/exe")" --path "$project" --disable-vsync \
            --script res://views.gd -- "$PWD" "$work" final
        ;;
    *) echo "init | build | check | views | east | east-views"; exit 2 ;;
esac
