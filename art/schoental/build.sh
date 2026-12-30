#!/bin/bash
# Три исходника, пробный экспорт и проверка. Ведомость и прогулка остаются без изменений.
set -euo pipefail
src="$(dirname "$(realpath "$0")")"
cd "$src/../.."
work="$(realpath "${1:?Укажи рабочий каталог вне проекта}")"
[[ "$work" != "$PWD" && "$work" != "$PWD/"* ]]
mkdir -p "$work"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python"
"$python" "$src/hof.py"
"$python" "$src/haul.py"
tools/heavy.sh nice -n 17 "$python" "$src/form.py" "$work"
tools/heavy.sh nice -n 17 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$src/blender.py" -- "$work"
tools/heavy.sh nice -n 17 "$python" "$src/check.py" "$work"
