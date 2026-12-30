#!/usr/bin/env bash
# Два варианта из одного файла. Содержимое art/ и game/ не перезаписываем.
set -euo pipefail
cd "$(dirname "$0")/../../.."
src=$PWD/art/buergerhaeuser/ochsengasse_13
original=$PWD/art/ochsengasse_13
mode=${1:-check}
base="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/buergerhaeuser"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MAGICK_THREAD_LIMIT=2
mkdir -p "$base"
args=()
case "$mode" in
    build|all) ;;
    check|views) args+=(--set-only);;
    *) echo 'run.sh [build|all|check|views]' >&2; exit 2;;
esac
out=$(mktemp -d "$base/run.XXXXXX")
trap 'echo "Результат в $out"' EXIT
if [[ ${#args[@]} == 0 ]]; then
    tools/heavy.sh "${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}" "$src/distance.py" "$out"
fi
tools/heavy.sh timeout 275 blender -b --factory-startup --disable-autoexec -t 4 \
    "$original/Ochsengasse_13_v3.blend" --python-exit-code 1 -P "$src/build.py" -- "$out" "${args[@]}"
python3 "$src/verify.py" "$out"
site_python="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python"
"${SITE_PYTHON:-$site_python}" "$src/landing.py" "$out"
if [[ $mode == build ]]; then exit 0; fi
"$src/preview.sh" "$out" "$mode"
python3 - "$base" "$out" "$mode" <<'PY'
from pathlib import Path
import shutil
import sys
base, out = [Path(p).resolve() for p in sys.argv[1:3]]
if out.parent!=base or not out.name.startswith("run.") or not (out/"preview/.surface-preview").is_file():
    raise ValueError("Неизвестный каталог проверки")
shutil.rmtree(out if sys.argv[3]=="check" else out/"preview")
PY
if [[ $mode == check ]]; then trap - EXIT; fi
