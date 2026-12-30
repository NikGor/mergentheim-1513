#!/usr/bin/env bash
# Одна очередь для партии. Не берём тяжёлый слот повторно из Blender.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/relief
out=$(realpath "$1")
shift
python=${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}
export PYTHONDONTWRITEBYTECODE=1
if [[ -n ${HOUSE_PASSPORT:-} && $# != 1 ]]; then echo "Один паспорт на вызов" >&2; exit 2; fi
if [[ "$out/" == "$PWD/"* || $# == 0 ]]; then echo "Нужны рабочая папка вне проекта и имена моделей" >&2; exit 2; fi
mkdir -p "$out/game"
"$python" "$dir/approach.py" "$out" "$@"
tools/heavy.sh bash -eu -s -- "$python" "$dir" "$out" "$@" <<'RUN'
python=$1 dir=$2 out=$3
shift 3
date +%s >"$out/$1-start"
"$python" "$dir/house.py" "$out" "$@"
blender=(blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1)
"${blender[@]}" -P "$dir/bake.py" -- "$out" "$@" > "$out/$1-export.log" 2>&1 || { tail -32 "$out/$1-export.log"; exit 1; }
for name in "$@"; do
    year=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["years"]["frame"])' "$out/$name.json")
    "${blender[@]}" -P tools/kanten.py -- "$out/$name.glb" "$out/game/$name.glb" --year "$year" --budget 15000 --report "$out/$name-edges.json" >"$out/$name-edges.log" 2>&1 || { tail -16 "$out/$name-edges.log";exit 1; }
    tail -4 "$out/$name-edges.log"
done
date +%s >"$out/$1-end"
RUN
