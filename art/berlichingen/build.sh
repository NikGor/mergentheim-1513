#!/usr/bin/env bash
# Из корня проекта, путь к временному каталогу вне проекта.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"/../..
src=art/berlichingen
out="${1:?нужна рабочая папка}"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python"
blender_step() {
    tools/heavy.sh nice -n19 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$src/$1.py" -- "$out"
}
if [[ ! -f "$out/Lane.npy" ]]; then blender_step context; fi
tools/heavy.sh nice -n19 "$python" "$src/dress.py" "$out"
tools/heavy.sh nice -n19 "$python" "$src/check_form.py" "$out" --court
blender_step export_game
