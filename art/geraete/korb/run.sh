#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/geraete/korb
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
out="$cache/work/korb"
project="$out/game"
mkdir -p "$project" "$out/shots"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
blender=(tools/heavy.sh timeout 235 blender -b --factory-startup -t 3 --python-exit-code 1)
if [[ ! -f "$project/Scene.glb" || "$dir/site.py" -nt "$project/Scene.glb" ]]; then
    "${blender[@]}" -P "$dir/site.py" -- "$out" >"$out/envlog" 2>&1 || { tail "$out/envlog"; exit 1; }
    cp "$out"/{Scene.glb,site.json} "$project/"
fi
if [[ ! -d "$project/materials" ]]; then art/materials/run.sh install "$project"; fi
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/light/{afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$project/"
if [[ ${1:-all} != site ]]; then
    tools/heavy.sh "${SITE_PYTHON:-$cache/venv/bin/python}" "$dir/model.py" "$out"
    "${blender[@]}" -P "$dir/build.py" -- "$out"
    cp "$out/Schandkorb.glb" "$dir"/{view,sway}.gd "$project/"
fi
tools/heavy.sh timeout 200 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log"; then exit 1; fi
if [[ ${1:-all} == site ]]; then exit 0; fi
tools/gpu.sh timeout 120 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://view.gd -- "$out/shots" >"$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
tail -14 "$out/gpu.log"
grep -q 'PASS Korb' "$out/gpu.log"
if grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log"; then exit 1; fi
tools/heavy.sh "${SITE_PYTHON:-$cache/venv/bin/python}" "$dir/sheets.py" "$out"
