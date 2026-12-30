#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/relief
out=$(realpath "$1")
project="$out/game"
city="${VORSCHAU_CITY:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/vorschau/current/game/assets/city}"
mkdir -p "$project" "$out/shots"
if [[ ! -d "$project/materials" ]]; then
    art/materials/run.sh install "$project"
fi
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/light/{day.tscn,summer.tres,afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$dir"/../reihe/visit.gd "$dir"/street.gd "$out"/*.pose "$project/"
python3 "$dir/stage.py" "$city" "$project"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log"; then exit 1; fi
tools/gpu.sh timeout 160 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://street.gd -- "$out/shots" >"$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
tail -6 "$out/gpu.log"
grep -q 'PASS street' "$out/gpu.log" && ! grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log"
