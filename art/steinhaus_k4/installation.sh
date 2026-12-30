#!/usr/bin/env bash
# Проверку вести в частной копии. Статус строки в исходнике не меняется.
set -euo pipefail
cd "$(dirname "$0")/../.."
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work"
mkdir -p "$cache"
out=$(mktemp -d "$cache/tuchlager-city.XXXXXX")
trap 'echo "Копия в $out"' EXIT
export PYTHONDONTWRITEBYTECODE=1
src=art/steinhaus_k4
python3 tools/build_city.py --inspect "$src/city.json"
mkdir "$out/city"
cp -r game/* "$out/city/"
sed 's/"trial"/"accepted"/' "$src/city.json" >"$out/list.json"
python3 tools/build_city.py --game "$out/city" --list "$out/list.json"
cp "$src/passage.gd" "$out/city/tests/"
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/heavy.sh "$engine" --headless --path "$out/city" --script res://tests/passage.gd
