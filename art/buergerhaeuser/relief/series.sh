#!/usr/bin/env bash
# Одна четвёрка без записи в прогулку или в каталог принятых моделей.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/relief
out=$(realpath "$1")
shift
if [[ "$out/" == "$PWD/"* || $# == 0 ]]; then
    echo "Укажи рабочий каталог вне проекта и имена моделей" >&2
    exit 2
fi
python=${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}
export PYTHONDONTWRITEBYTECODE=1
"$dir/build.sh" "$out" "$@"
"$dir/measure.sh" "$out" "$@"
tools/heavy.sh "$python" "$dir/roof_clearance.py" "$out" "$@"
if [[ " $* " == *" Poise "* && " $* " == *" Dray "* && " $* " == *" Bore "* ]]; then
    tools/heavy.sh "$python" "$dir/gate_cart.py" "$out"
fi
if [[ " $* " == *" Saline "* ]]; then "$python" "$dir/close_row.py" "$out"; fi
if [[ " $* " == *" Sliver "* && " $* " == *" Herbs "* ]]; then "$python" "$dir/close_row.py" "$out" --drip; fi
"$dir/batch.sh" "$out" "$@"
tools/heavy.sh "$python" "$dir/verify.py" "$out" "$@"
"$python" "$dir/placement.py" "$out" "$@"
python3 "$dir/record.py" "$out" "$@"
if [[ -z ${HOUSE_REVISION:-} ]]; then
    python3 "$dir/sheet.py" "$out" "$@"
fi
