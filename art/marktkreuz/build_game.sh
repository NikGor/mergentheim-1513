#!/usr/bin/env bash
# Исходник в город передаётся только после повторного открытия и обмера игрового GLB.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"/../..
src=art/marktkreuz
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="$cache/venv/bin/python"
mkdir -p "$cache/work"
job=$(mktemp -d "$cache/work/marktkreuz-XXXXXX")
trap 'rm -r -- "$job"' EXIT
tools/heavy.sh nice -n 17 blender -b --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 -P "$src/build.py" -- "$job/Marktkreuz.blend"
tools/heavy.sh nice -n 17 blender -b --disable-autoexec -t 2 "$job/Marktkreuz.blend" \
  --python-exit-code 1 -P tools/spielreife/asset.py -- "$job/marktkreuz.glb" \
  '{"asset":"Marktkreuz","kind":"complex","anchors":[],"freeze":true,"city":true}'
"$python" "$src/check.py" "$job/marktkreuz.glb"
cp "$job/Marktkreuz.blend" "$src/"
python3 tools/build_city.py --inspect "$src/city.json"
