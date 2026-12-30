#!/usr/bin/env bash
# batch.sh ПАПКА_ЧЕТВЁРКИ Spool Carter Hemp Shoe
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/relief
out=$(realpath "$1")
shift
if [[ "$out/" == "$PWD/"* || $# == 0 ]]; then exit 2; fi
project="$out/../studio"
city="${VORSCHAU_CITY:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/vorschau/current/game/assets/city}"
mkdir -p "$project" "$out/shots"
if [[ ! -d "$project/materials" ]]; then
    tools/heavy.sh art/materials/run.sh install "$project"
    python3 - "$project" <<'PY'
import sys
from pathlib import Path
for f in (Path(sys.argv[1])/"materials/maps").glob("*.png"):
    source=Path("art/materials/maps").resolve()/f.name
    assert source.read_bytes()==f.read_bytes()
    f.unlink()
    f.symlink_to(source)
PY
fi
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/materials/spuren/peel.gdshader "$project/materials/"
if [[ ! -e "$project/materials/maps/rubble_height.png" ]];then
    ln -s "$(realpath art/materials/maps/rubble_height.png)" "$project/materials/maps/rubble_height.png"
fi
for map in brass_color brass_normal horn_color horn_normal; do
    if [[ -f "art/materials/maps/$map.png" && ! -e "$project/materials/maps/$map.png" ]];then
        ln -s "$(realpath "art/materials/maps/$map.png")" "$project/materials/maps/$map.png"
    fi
done
cp art/materials/{library.gd,surface.gdshader,palette.json} "$project/materials/"
cp art/strassen/markt/finish.gd "$project/"
cp art/light/{day.tscn,summer.tres,afternoon.tscn,late.gd,cloudy.tres,clouds.jpg} "$dir"/../reihe/visit.gd "$dir"/{street,batch}.gd "$project/"
cp art/schmiede/{visit_shop,visit_hader,visit_courts,visit_homes,visit_addresses}.gd game/world/smoke.gd "$project/"
sed -i 's/lib.dress(child,.31,pos.z/lib.dress(child,row.get("house_tone",.31),pos.z/' "$project/visit.gd"
PYTHONPATH=art/light tools/heavy.sh "${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}" -B "$dir/batch.py" "$city" "$project" "$out" "$@" ${HOUSE_REVISION:+--revision}
if [[ " $* " == *" Wagoner "* ]]; then
    tools/heavy.sh "${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}" -B art/schmiede/cart_turn.py "$city" "$project/turn.txt"
fi
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep -E 'ERROR:|SCRIPT ERROR' "$out/import.log"; then exit 1; fi
tools/gpu.sh timeout 160 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --script res://batch.gd -- "$out/shots" >"$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
tail -6 "$out/gpu.log"
grep -q 'PASS street' "$out/gpu.log"
if grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$out/gpu.log"; then exit 1; fi
python3 "$dir/masks.py" "$out" "$@"
