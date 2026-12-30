#!/usr/bin/env bash
# Только копия. Тяжёлые команды берут общие места проекта.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
cache="$HOME/.cache/hohenlohe1380"
work="$cache/work/strassen${OCHSEN:+/ochsen}"
project="$work/proj"
src=art/strassen
py="${ROAD_PYTHON:-$cache/venv/bin/python}"
mkdir -p "$work"
case "${1:-}" in
    init)
        mkdir -p "$project/player" "$project/world" "$project/assets/city"
        cp game/world/{buildings,city}.gd "$project/world/"
        cp game/assets/stadt.glb "$project/assets/"
        mkdir -p "$project/ui/map"
        cp game/ui/map/{map_data.gd,map.json} "$project/ui/map/"
        cp game/player/{walker.gd,walker.tscn,landing.gd} "$project/player/"
        cp art/light/{day.tscn,summer.tres} "$project/"
        sed '/run\/main_scene=/d;s/1920/1280/;s/1080/720/' art/light/preview.cfg > "$project/project.godot"
        printf '\n[physics]\n3d/physics_engine="GodotPhysics3D"\n' >> "$project/project.godot"
        art/materials/run.sh install "$project/assets/city"
        ;;
    city)
        # Только для новой редакции плана, которой ещё нет в игровом GLB.
        test -f "$project/project.godot"
        tools/heavy.sh blender -b --factory-startup art/stadtmodell/Stadtmodell.blend -t 4 --python-exit-code 1             -P tools/export_rundgang.py -- "$project/assets"
        ;;
    rain) tools/heavy.sh "$py" -B "$src/regen.py" ;;
    ochsen)
        "$py" -B "$src/ochsen.py"
        tools/heavy.sh blender -b --factory-startup -t 4 --python-exit-code 1 -P "$src/ochsen_blend.py"
        "$py" -B "$src/fahrt.py"
        ;;
    build)
        "$py" -B "$src/surface.py"
        tools/heavy.sh blender -b --factory-startup -t 4 --python-exit-code 1 -P "$src/build.py"
        ;;
    inspect)
        tools/heavy.sh blender -b --factory-startup "$src/strassen.blend" -t 4 --python-exit-code 1 -P "$src/check_blend.py"
        "$py" -B "$src/check.py"
        "$py" -B "$src/classes.py"
        "$py" -B "$src/runoff.py"
        for sheet in draw assembly diagnostic district; do
            "$py" -B "$src/$sheet.py"
        done
        ;;
    export) "$py" -B "$src/stage.py" ;;
    import|walk|view|sky|measure|measure_sky)
        exe=$(PYTHONPATH=tools python3 -B -c 'from export_to_game import engine;print(engine())')
        args=(--path "$project" --max-fps 60 --log-file "$work/$1.log")
        if [[ $1 != walk && -n ${OCHSEN:-} ]]; then args[3]=0; fi
        if [[ $1 == import ]]; then
            tools/heavy.sh "$exe" --headless "${args[@]}" --import
        else
            cp "$src/probe.gd" "$src/lehm.gd" "$project/"
            if [[ -n ${OCHSEN:-} ]]; then cp "$src/reflection.gd" "$project/"; fi
            if [[ $1 == measure* ]]; then args+=(--resolution 1920x1080); fi
            args+=(--script res://probe.gd --fixed-fps 60)
            if [[ $1 == walk ]]; then
                tools/heavy.sh "$exe" --headless "${args[@]}"
            else
                tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
                    "$exe" --display-driver x11 --rendering-method forward_plus --position 8000,8000 --disable-vsync --audio-driver Dummy "${args[@]}" -- view "$1"
            fi
        fi
        ;;
    *) echo "run.sh init | city | ochsen | rain | build | inspect | export | import | walk | view | sky | measure | measure_sky" >&2; exit 2 ;;
esac
