#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/badstuben
r=art/buergerhaeuser/relief
out=$(realpath "$1")
if [[ "$out/" == "$PWD/"* ]];then exit 2;fi
city="${VORSCHAU_CITY:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/vorschau/current/game/assets/city}"
project="$out/../studio"
mkdir -p "$out/shots" "$project"
if [[ ! -d "$project/materials" ]];then
    tools/heavy.sh art/materials/run.sh install "$project"
fi
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/materials/spuren/peel.gdshader "$project/materials/"
cp art/materials/{library.gd,surface.gdshader,palette.json} "$project/materials/"
cp art/strassen/markt/finish.gd "$project/"
cp art/light/{day.tscn,summer.tres,afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$r/../reihe/visit.gd" "$r"/{street,batch}.gd "$d/square.gd" "$project/"
sed -i 's/lib.dress(child,.31,pos.z/lib.dress(child,row.get("house_tone",.31),pos.z/' "$project/visit.gd"
PYTHONPATH=art/light tools/heavy.sh "${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}" -B "$d/square.py" "$city" "$out"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]];then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log";then exit 1;fi
tools/gpu.sh timeout 160 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://square.gd -- "$out/shots" >"$out/gpu.log" 2>&1
grep 'PASS street' "$out/gpu.log"
if grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log";then exit 1;fi
python3 "$r/masks.py" "$out" Oberbad
