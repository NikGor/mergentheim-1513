#!/usr/bin/env bash
# Результат только в новом пустом каталоге вне проекта.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/markt
out=$(realpath -m "${1:?Нужна новая рабочая папка}")
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export SITE_PYTHON="${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}"
[[ "$out/" != "$PWD/"* ]]
mkdir -p "$out"
[[ -z $(ls -A "$out") ]] || { echo "Папка занята" >&2; exit 1; }
names=(Vintner Salt Spinner)
tools/heavy.sh "$SITE_PYTHON" "$dir/build.py" "$out"
"$dir/../reihe/export.sh" "$out" "${names[@]}"
tools/heavy.sh python3 "$dir/../konstruktor/check.py" "$out" "${names[@]}"
for n in 0 1 2; do mv "$out/Vintner-$n.json" "$out/result$n.json"; done
"$SITE_PYTHON" "$dir/verify.py" "$out"
# prepare сама занимает очередь для каждого экспорта из Blender.
"$SITE_PYTHON" "$dir/placement.py" "$out"
"$dir/visit.sh" "$out"
tools/heavy.sh python3 "$dir/gallery.py" "$out"
