#!/usr/bin/env bash
# Временная копия Godot. Журнал и снимки остаются только в новом внешнем каталоге.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/stadtbefestigung
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
mode=${1:-check}
dir=${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/steinbau
py="${dir%/work/steinbau}/venv/bin/python"
mkdir -p "$dir"
out=$(mktemp -d "$dir/review-XXXXXX")
echo "Рабочая папка $out"
model=${STONE_MODEL:-"$PWD/$d/Hadertor.blend"}
run_blender() {
    local script="$1"
    shift
    tools/heavy.sh blender --background --factory-startup -t 4 "$model" --python-exit-code 1 -P "$d/$script.py" -- "$@"
}
case "$mode" in
    west-build|west-check|west-physics|west-views)
        export STONE_WEST=1
        model=${STONE_MODEL:-"$PWD/$d/Muehlwehrtor.blend"}
        [[ "$mode" == west-views || "$mode" == west-physics ]] && mode=${mode#west-}
        ;;
esac
case "$mode" in
    west-build)
        tools/heavy.sh blender --background --factory-startup -t 4 --python-exit-code 1 -P "$d/west.py" -- "$out/Muehlwehrtor.blend"
        ;;
    west-check)
        run_blender construction/west_check
        "$py" -B "$d/construction/game.py" city "$out/city"
        for name in gate_west gate_west_keeper; do
            for level in 0 1 2; do
                tools/heavy.sh "$py" -B .agents/skills/fachwerk-construction/scripts/accept.py "$out/city/$name.glb" --lod "$level"
            done
        done
        python3 -B tools/check_project.py "$d"
        ;;
    build)
        tools/heavy.sh blender --background --factory-startup -t 4 --python-exit-code 1 -P "$d/build.py" -- "$out/Hadertor.blend" --manifest "$out/placement.json"
        ;;
    check)
        python3 -B "$d/construction/fit.py"
        run_blender check --glb "$out/models"
        for script in audit survey verify; do run_blender "construction/$script"; done
        # Проверяем по актуальному макету даже до установки нового stadt.glb в игру.
        if [[ -z "${STONE_CITY:-}" ]]; then
            export STONE_CITY="$out/base"
            mkdir -p "$STONE_CITY/assets"
            tools/heavy.sh blender --background --factory-startup -t 4 art/stadtmodell/Stadtmodell.blend --python-exit-code 1 -P tools/export_rundgang.py -- "$STONE_CITY/assets"
        fi
        "$py" -B "$d/construction/game.py" city "$out/city"
        for level in 0 1 2; do
            tools/heavy.sh "$py" .agents/skills/fachwerk-construction/scripts/accept.py "$out/city/gate_north_keeper.glb" --lod "$level"
        done
        python3 -B tools/check_project.py "$d"
        ;;
    cart)
        "$py" -B "$d/construction/game.py" cart "$out"
        engine=$("$py" -B -c 'import sys; sys.path.insert(0,"tools"); from export_to_game import engine; print(engine())')
        tools/heavy.sh "$engine" --headless --path "$out/game" --script res://cart.gd --quit-after 150
        ;;
    views|physics)
        engine=${GODOT_BIN:-$(command -v godot || true)}
        [[ -x "$engine" ]] || { echo "Укажи Godot 4.8 через GODOT_BIN" >&2; exit 2; }
        project="$out/project"
        mkdir "$project" "$out/views"
        sed '/run\/main_scene/d' art/light/preview.cfg >"$project/project.godot"
        cp art/light/{day.tscn,summer.tres} "$d/preview.gd" "$d/construction/cart.gd" "$project/"
        cp "$d/placement.json" "$d/west.json" "$project/"
        art/materials/run.sh install "$project"
        "$py" -B "$d/construction/game.py" bridge "$project"
        run_blender render "$project"
        tools/heavy.sh "$engine" --headless --path "$project" --import
        tools/heavy.sh "$engine" --headless --path "$project" --script res://preview.gd --quit-after 140
        if [[ "$mode" == views ]]; then
            tools/gpu.sh "$engine" --path "$project" --resolution 1920x1080 --max-fps 60 --script res://preview.gd --quit-after 800 -- "$out/views"
        fi
        ;;
    *) echo "run.sh [build|check|cart|physics|views|west-{build,check,physics,views}]" >&2; exit 2 ;;
esac
