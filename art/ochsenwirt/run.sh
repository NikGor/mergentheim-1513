#!/usr/bin/env bash
# Проверка с диска либо сборка в новом каталоге. Проект game/ не открывается.
set -euo pipefail
cd "$(dirname "$0")/../.."
src="$PWD/art/ochsenwirt"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
base="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/ochsenwirt"
mode=${1:-check}
# У проб с домом 13 одна рабочая область с местом под его уличный стенд.
if [[ $mode == views || $mode == review || $mode == all ]]; then
    base="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/buergerhaeuser"
fi
case "$mode" in
    check|build|views|review|all) ;;
    *) echo "run.sh [check|build|views|review|all]" >&2; exit 2 ;;
esac
mkdir -p "$base"
tmp=$(mktemp -d "$base/run.XXXXXX")
trap 'echo "Рабочая папка $tmp"' EXIT
out="$tmp/ochsenwirt"
mkdir "$out"
ln -s "$PWD/art/materials" "$tmp/materials"
blender_args=(--background --factory-startup --disable-autoexec -t 4 --python-exit-code 1)
if [[ $mode == build || $mode == all ]]; then
    tools/heavy.sh timeout 480 blender "${blender_args[@]}" -P "$src/build.py" -- "$out/Ochsenwirt.blend"
    tools/heavy.sh timeout 360 blender "${blender_args[@]}" "$out/Ochsenwirt.blend" \
        -P tools/spielreife/asset.py -- "$out/Ochsenwirt.glb" \
        '{"x":-127,"z":41,"sx":-127,"sz":50,"asset":"Ochsenwirt","kind":"house","freeze":true,"anchors":["ANCHOR_place__tavern_ox"]}'
    tools/heavy.sh python3 "$src/plates.py" "$out/views"
    source="$out"
else
    source="$src"
fi
tools/heavy.sh timeout 360 blender "${blender_args[@]}" "$source/Ochsenwirt.blend" -P "$src/inspect_scene.py"
python3 "$src/check_glb.py" "$source/Ochsenwirt.glb"
site_python="${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}"
for level in 0 1 2; do
    tools/heavy.sh "$site_python" .agents/skills/fachwerk-construction/scripts/accept.py \
        "$source/Ochsenwirt.glb" --lod "$level" --json "$tmp/accept$level.json"
done
if [[ $mode == build ]]; then exit 0; fi

engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ ! -x "$engine" || $(tools/heavy.sh "$engine" --version) != 4.8.stable.* ]]; then
    echo "Укажи Godot 4.8 stable через GODOT_BIN." >&2
    exit 2
fi
project="$tmp/preview"
mkdir "$project"
touch "$project/.surface-preview"
art/materials/run.sh install "$project"
sed '/^run\/main_scene=/d' art/light/preview.cfg > "$project/project.godot"
cp art/light/afternoon.tscn art/light/late.gd art/light/cloudy.tres art/light/clouds.jpg game/world/buildings.gd \
    "$src/visit.gd" "$src/light.gd" "$source/Ochsenwirt.glb" "$project/"
if [[ $mode == views || $mode == review || $mode == all ]]; then
    ref=${O13_DIR:-$tmp}
    if [[ -z ${O13_DIR:-} ]]; then
        tools/heavy.sh timeout 275 blender "${blender_args[@]}" art/ochsengasse_13/Ochsengasse_13_v3.blend \
            -P art/buergerhaeuser/ochsengasse_13/build.py -- "$ref" --set-only
    fi
    cp "$ref/Context.glb" "$ref/Ochsengasse45.glb" "$project/"
fi
cat >> "$project/project.godot" <<'CFG'
[physics]
3d/physics_engine="GodotPhysics3D"
CFG
for file in "$project"/*.glb; do
cat > "$file.import" <<'CFG'
[remap]
importer="scene"
type="PackedScene"

[params]
meshes/ensure_tangents=false
meshes/generate_lods=false
meshes/force_disable_compression=true
animation/import=false
CFG
done
run_logged() {
    local expected=$1
    shift
    if ! "$@" > "$tmp/engine.log" 2>&1 || grep -Eq 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$tmp/engine.log" ||
        ! grep -Fq "$expected" "$tmp/engine.log"; then
        cat "$tmp/engine.log"
        return 1
    fi
    if [[ $expected == PASS* ]]; then cat "$tmp/engine.log"; fi
}
cpu=$(python3 -c 'import os; print(",".join(map(str,sorted(os.sched_getaffinity(0))[:4])))')
headless=(tools/heavy.sh timeout 270 taskset -c "$cpu" "$engine" --headless --path "$project")
run_logged "Godot Engine" "${headless[@]}" --import
run_logged "PASS Ochsenwirt" "${headless[@]}" --script res://visit.gd --quit-after 20
if [[ $mode == views || $mode == review || $mode == all ]]; then
    mkdir "$tmp/shots"
    run_logged "PASS Ochsenwirt" tools/gpu.sh timeout 220 env __NV_PRIME_RENDER_OFFLOAD=1 \
        __VK_LAYER_NV_optimus=NVIDIA_only taskset -c "$cpu" python3 tools/spielreife/display.py \
        "$engine" --path "$project" --disable-vsync --script res://visit.gd -- "$tmp/shots" "$mode"
    run_logged "PASS masks" tools/gpu.sh timeout 120 env __NV_PRIME_RENDER_OFFLOAD=1 \
        __VK_LAYER_NV_optimus=NVIDIA_only taskset -c "$cpu" python3 tools/spielreife/display.py \
        "$engine" --path "$project" --disable-vsync --script res://light.gd -- "$tmp/shots"
    mkdir -p "$out/views"
    shots=(street)
    comparisons=(street close)
    if [[ $mode != review ]]; then
        shots+=(door rake evening court roof)
        comparisons+=(angle shade yard)
    fi
    for shot in "${shots[@]}"; do
        cp "$tmp/shots/$shot.jpg" "$out/views/"
    done
    pairs=()
    for shot in "${comparisons[@]}"; do
        pairs+=("$tmp/shots/sample_$shot.jpg" "$tmp/shots/ox_$shot.jpg")
    done
    MAGICK_THREAD_LIMIT=2 montage "${pairs[@]}" \
        -tile "2x${#comparisons[@]}" -geometry '860x630+2+2' -background '#231e1a' -define jpeg:extent=575KB -quality 91 \
        "$out/views/pairs.jpg"
    for label in {reference,switch}{46_0,46_1,145_1,145_2}; do
        convert "$tmp/shots/$label.jpg" -crop 360x360+780+350 +repage "$tmp/$label.png"
    done
    montage "$tmp/"{reference,switch}{46_0,46_1,145_1,145_2}.png -tile 4x2 -geometry +2+2 \
        -background '#231e1a' -quality 97 "$out/views/switches.jpg"
fi
# Убираем только что созданный проект, не затрагивая результат сборки и кадры.
python3 - "$base" "$tmp" "$mode" <<'PYTHON'
from pathlib import Path
import shutil
import sys
base, run = [Path(p).resolve() for p in sys.argv[1:3]]
if run.parent != base or not run.name.startswith("run.") or not (run/"preview/.surface-preview").is_file():
    raise ValueError("Неизвестный каталог проверки")
shutil.rmtree(run if sys.argv[3]=="check" else run/"preview")
PYTHON
if [[ $mode == check ]]; then trap - EXIT; fi
