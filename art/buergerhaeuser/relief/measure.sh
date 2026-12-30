#!/usr/bin/env bash
# Одна очередь для серии. Обмеры сохраняются в рабочей папке, включая все точки возврата.
set -eu
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/relief
out=$(realpath "$1")
shift
python=${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}
export PYTHONDONTWRITEBYTECODE=1
tools/heavy.sh bash -eu -c '
    dir=$1
    out=$2
    python=$3
    shift 3
    result=0
    for name in "$@"; do
        rays="$out/$name-openings.csv"
        if [[ ! -s "$rays" ]]; then rays="$dir/openings.csv";fi
        for lod in 0 1 2; do
            "$python" .agents/skills/fachwerk-construction/scripts/accept.py --passport "$out/$name.json" --lod "$lod" --openings "$rays" --json "$out/$name-$lod.json" "$out/game/$name.glb" || result=1
        done
    done
    exit "$result"
' measure "$dir" "$out" "$python" "$@"
