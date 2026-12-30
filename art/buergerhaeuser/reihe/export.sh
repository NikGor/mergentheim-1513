#!/usr/bin/env bash
set -euo pipefail
out=$1; shift
k=art/buergerhaeuser/konstruktor
python="${SITE_PYTHON:-$HOME/.cache/hohenlohe1380/venv/bin/python}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
tools/heavy.sh blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P "$k/export.py" -- "$out" "$@"
paths=()
for asset in "$@"; do paths+=("$out/$asset.glb"); done
for lod in 0 1 2; do
    tools/heavy.sh "$python" .agents/skills/fachwerk-construction/scripts/accept.py --lod "$lod" --json "$out/$1-$lod.json" "${paths[@]}"
done
