#!/usr/bin/env bash
# Запуск в собственном пустом каталоге. Без --write выдача остаётся в кеше.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/reihe
out=$(realpath -m "$1")
python="${SITE_PYTHON:-$HOME/.cache/hohenlohe1380/venv/bin/python}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
names=(Linen Last Rush Flax Store Vine Chest Beam Rod Stable Lodge Corn Pass)
mkdir -p "$out"
if [[ -n $(ls -A "$out") ]]; then echo "Нужна пустая папка для новой пробы" >&2; exit 1; fi
"$python" "$dir/stage.py" "$out"
tools/heavy.sh "$python" "$dir/row.py" "$out" {0..12}
"$dir/export.sh" "$out" "${names[@]}"
tools/heavy.sh python3 "$dir/../konstruktor/check.py" "$out" "${names[@]}"
tools/heavy.sh "$python" "$dir/regression.py" "$out"
"$python" "$dir/pack.py" "$out" --check
"$python" "$dir/prepare.py" "$out" full "${names[@]}"
"$dir/visit.sh" "$out"
"$python" "$dir/prepare.py" "$out" details Vine Corn
"$dir/visit.sh" "$out"
if [[ ${2:-} == --write ]]; then
    tools/heavy.sh python3 "$dir/gallery.py" "$out"
    "$python" "$dir/pack.py" "$out" --write
fi
