#!/usr/bin/env bash
# Сборка LOD0 до отделки. Передать пустой внешний рабочий каталог.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"/../..
src=art/berlichingen
out="${1:?нужна рабочая папка}"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python"
tools/heavy.sh nice -n19 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$src/context.py" -- "$out"
tools/heavy.sh nice -n19 "$python" "$src/hof.py" "$out"
tools/heavy.sh nice -n19 "$python" "$src/check_form.py" "$out"
tools/heavy.sh nice -n19 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$src/blender.py" -- "$out"

python3 tools/build_city.py --inspect "$src/city.json"
