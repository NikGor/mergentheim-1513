#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/konstruktor
out=$(realpath "$2")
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
cp art/light/{afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$dir/look.gd" "$out"/{Context,Ochsengasse45,"$1"}.glb "$project/"
if [[ -f "$out/Turn.glb" ]]; then cp "$out"/{Turn,Rope}.glb "$project/"; fi
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log"; then exit 1; fi
tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://look.gd -- "$out/shots" "$1" >"$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
tail -25 "$out/gpu.log"
grep -q 'PASS visit' "$out/gpu.log" && ! grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log"
