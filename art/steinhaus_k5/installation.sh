#!/usr/bin/env bash
# Проверку вести в частной копии. Статус строки в исходнике не меняется.
set -euo pipefail
cd "$(dirname "$0")/../.."
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work"
mkdir -p "$cache"
out=$(mktemp -d "$cache/kemnate-city.XXXXXX")
trap 'echo "Копия в $out"' EXIT
export PYTHONDONTWRITEBYTECODE=1
src=art/steinhaus_k5
python3 tools/build_city.py --inspect "$src/city.json"
mkdir "$out/city"
cp -r game/* "$out/city/"
cp "$src/smoke.gd" "$out/city/world/"
cp art/light/{day.tscn,summer.tres} "$out/city/world/"
sed -i '/^            install(root,row,pieces,proxy)$/a\            preload("res://world/smoke.gd").attach(root)' "$out/city/world/city.gd"
sed 's/"trial"/"accepted"/' "$src/city.json" >"$out/list.json"
python3 tools/build_city.py --game "$out/city" --list "$out/list.json"
cp "$src/passage.gd" "$out/city/tests/"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/heavy.sh "$engine" --headless --path "$out/city" --script res://tests/passage.gd
cp "$src/streets.gd" "$out/city/tests/"
tools/gpu.sh timeout 180 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$out/city" --disable-vsync --resolution 1920x1080 \
    --script res://tests/streets.gd -- "$out" |& tee "$out/views.log"
if grep ERROR "$out/views.log" || ! grep -q 'Снято точек 3' "$out/views.log"; then exit 1; fi
