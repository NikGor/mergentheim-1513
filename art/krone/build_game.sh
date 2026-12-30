#!/usr/bin/env bash
# Собирает заново только корпус 156. Не трогает ни игру, ни старый остов.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"/../..
src=art/krone
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="$cache/venv/bin/python"
mkdir -p "$cache/work"
if [[ $# -eq 1 ]]; then
    job=$1
    mkdir "$job"
else
    job=$(mktemp -d "$cache/work/krone-XXXXXX")
    trap 'rm -r -- "$job"' EXIT
fi
tools/heavy.sh nice -n 17 "$python" "$src/inn.py" "$job"
tools/heavy.sh nice -n 17 blender -b --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 -P "$src/blender_game.py" -- "$job"
"$python" "$src/check.py" "$job/Krone156.glb"
for lod in 0 1 2; do
  tools/heavy.sh nice -n 17 "$python" .agents/skills/fachwerk-construction/scripts/accept.py \
    "$job/Krone156.glb" --lod "$lod" --profile B --passport "$src/Krone156.json" \
    --openings "$src/openings.csv" --json "$job/test$lod.json"
done
if [[ $# -eq 0 ]]; then cp "$job/Krone156.blend" "$src/"; fi
python3 tools/build_city.py --inspect "$src/city.json"
