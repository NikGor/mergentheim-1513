#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/teile
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
out="$cache/work/teile"
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
if [[ ! -f "$out/Context.glb" ]]; then
 tools/heavy.sh blender -b art/ochsengasse_13/Ochsengasse_13_v3.blend -t 4 --python-exit-code 1 -P art/buergerhaeuser/ochsengasse_13/build.py -- "$out" --set-only
fi
tools/heavy.sh "${SITE_PYTHON:-$cache/venv/bin/python}" "$dir/parts.py" "$out"
tools/heavy.sh blender -b --factory-startup -t 4 --python-exit-code 1 -P "$dir/export.py" -- "$out"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
project=$out/game
mkdir -p "$project" "$out/shots"
if [[ ! -d "$project/materials" ]]; then
    art/materials/run.sh install "$project"
fi
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/light/{afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$dir/look.gd" "$out"/{Context,Ochsengasse45,Teile}.glb "$project/"
cp "$out"/{Turn,Rope}.glb "$project/"
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log"; then exit 1; fi
tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://look.gd -- "$out/shots" >"$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
tail -25 "$out/gpu.log"
grep -q 'PASS visit' "$out/gpu.log" && ! grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log"
python3 "$dir/sheets.py" "$out"
