#!/usr/bin/env bash
# Первым аргументом передаётся рабочая папка, рядом с ней лежит road/Hafner.glb.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=art/badstuben
out=$(realpath "$1")
if [[ "$out/" == "$PWD/"* ]];then exit 2;fi
mkdir -p "$out/game"
py="${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}"
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -s "$out/../road/Hafner.glb" ]];then
    PYTHONPATH=art/buergerhaeuser/relief "$py" -c 'from approach import export_road,Path,sys;export_road(Path(sys.argv[1]).parent,"torweg")' "$out"
fi
tools/heavy.sh "$py" "$d/oberbad.py" "$out"
tools/heavy.sh blender -t 4 -b "$d/Oberbad.blend" --disable-autoexec --python-exit-code 1 -P "$d/exterior.py" -- "$out"
"$py" "$d/place.py" "$out"
cp "$d/Oberbad-openings.csv" "$out/"
art/buergerhaeuser/relief/measure.sh "$out" Oberbad
