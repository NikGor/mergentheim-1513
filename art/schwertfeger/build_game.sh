#!/usr/bin/env bash
# Собирает заново мастерскую оружейника во временной папке.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"/../..
src=art/schwertfeger
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="$cache/venv/bin/python"
mkdir -p "$cache/work"
job=$(mktemp -d "$cache/work/schwertfeger-XXXXXX")
trap 'rm -r -- "$job"' EXIT
tools/heavy.sh nice -n 17 "$python" "$src/workshop.py" "$job"
tools/heavy.sh nice -n 17 blender -b --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 -P "$src/blender_game.py" -- "$job"
"$python" "$src/check.py" "$job/Schwertfeger.glb"
for lod in 0 1 2; do
  tools/heavy.sh nice -n 17 "$python" .agents/skills/fachwerk-construction/scripts/accept.py \
    "$job/Schwertfeger.glb" --lod "$lod" --profile B --passport "$src/Schwertfeger.json" \
    --openings "$src/openings.csv" --json "$job/test$lod.json"
done
cp "$job/Schwertfeger.blend" "$src/"
python3 tools/build_city.py --inspect "$src/city.json"
