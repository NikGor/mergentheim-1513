#!/usr/bin/env bash
# Изолированный импорт. Только views оставляет результат для осмотра.
set -euo pipefail
if [[ ${1:-} == install ]]; then
    [[ $# == 2 ]] || { echo "run.sh install <временный проект Godot>" >&2; exit 2; }
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
    exec python3 -B "$(dirname "$0")/stage.py" --install "$2"
fi
cd "$(dirname "$0")/../.."
src="$PWD/art/materials"
mode="${1:-check}"
case "$mode" in
    cube|check|broken|views) ;;
    *) echo "run.sh [cube|check|broken|views|install <каталог>]" >&2; exit 2 ;;
esac
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    if [[ ${#candidates[@]} == 1 ]]; then engine=${candidates[0]}; fi
fi
if [[ ! -x "$engine" || $(tools/heavy.sh "$engine" --version) != 4.8.stable.* ]]; then
    echo "Нужен Godot 4.8 stable. Укажи исполняемый файл в GODOT_BIN." >&2
    exit 2
fi
base="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/materialien"
mkdir -p "$base"
out=$(mktemp -d "$base/run.XXXXXX")
cleanup_preview() {
    python3 - "$base" "$out" <<'PYTHON'
from pathlib import Path
import shutil
import sys
base, run = [Path(p).resolve() for p in sys.argv[1:]]
if run.parent == base and run.name.startswith("run.") and (run/"preview/.surface-preview").is_file():
    shutil.rmtree(run)
PYTHON
}
trap cleanup_preview EXIT
project=$out/preview
mkdir "$project"
touch "$project/.surface-preview"
blender_opts=(-b --factory-startup -t 4 --python-exit-code 1)
godot_opts=(--headless --path "$project")

# Godot иногда возвращает 0 даже после ошибки скрипта.
run_logged() {
    local expected=$1
    shift
    "$@" > "$out/engine.log" 2>&1 || { cat "$out/engine.log"; return 1; }
    if grep -Eq 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/engine.log" ||
        ! grep -Fq "$expected" "$out/engine.log"; then
        cat "$out/engine.log"
        return 1
    fi
    if [[ "$expected" == PASS* ]]; then cat "$out/engine.log"; fi
}

cp "$src/preview.cfg" "$project/project.godot"
cp "$src/cube.gd" "$project/"
tools/heavy.sh blender "${blender_opts[@]}" -P "$src/cube.py" -- "$project/cube.glb"
run_logged "Godot Engine" tools/heavy.sh "$engine" "${godot_opts[@]}" --import
run_logged "PASS cube" tools/heavy.sh "$engine" "${godot_opts[@]}" --script res://cube.gd --quit-after 5
if [[ "$mode" == cube ]]; then exit 0; fi

ln -s "$src/maps" "$out/maps"
tools/heavy.sh blender "${blender_opts[@]}" -P "$src/build.py" -- "$project"
if [[ "$mode" == broken ]]; then
    # Меняем одно имя атрибута в копии, длина блока GLB остаётся прежней.
    python3 - "$project/Used.glb" "$out/broken.glb" <<'PY'
from pathlib import Path
import sys
raw = Path(sys.argv[1]).read_bytes()
Path(sys.argv[2]).write_bytes(raw.replace(b'"TANGENT"', b'"missing"', 1))
PY
    python3 "$src/check.py" "$project" "$out/broken.glb"
    exit 0
fi
python3 "$src/check.py" "$project"
python3 "$src/stage.py" "$project"
run_logged "Godot Engine" tools/heavy.sh "$engine" "${godot_opts[@]}" --import
run_logged "PASS wall" tools/heavy.sh "$engine" "${godot_opts[@]}" --script res://preview.gd --quit-after 5
if [[ "$mode" == views ]]; then
    shots=(Kept_front Used_front Worn_front Used_near Worn_near)
    mkdir "$out/views"
    run_logged "PASS wall" tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 \
        __VK_LAYER_NV_optimus=NVIDIA_only "$engine" --path "$project" --disable-vsync \
        --script res://preview.gd -- "$out/views" "${shots[@]}" walk tone
    tools/gpu.sh timeout 480 blender "${blender_opts[@]}" "$out/Wall.blend" \
        -P "$src/render.py" -- "$out/views" "${CYCLES_DEVICE:-gpu}" "${shots[@]}"
    for shot in "${shots[@]}"; do
        for app in blender godot; do
            test -s "$out/views/${app}_${shot,,}.jpg"
        done
    done
    trap - EXIT
    echo "Готово. Исходник и кадры в $out"
fi
