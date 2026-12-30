#!/usr/bin/env bash
# Из корня проекта. Собирает листы и сцену за пределами рабочей копии.
set -euo pipefail
case "${1:-}" in
  dominikaner) asset=Dominikaner ;;
  spital) asset=Spital ;;
  *) echo 'study.sh dominikaner|spital [каталог вне проекта]' >&2; exit 2 ;;
esac
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
out="${2:-$(mktemp -d "$cache/work/$1.XXXXXXXX")}"
py="$cache/venv/bin/python"
mkdir -p "$out/views"
echo "$out"
python3 art/kirchen/siting.py "art/$1" "$out/views/plan.svg"
tools/heavy.sh blender --factory-startup -b -t 4 --python-exit-code 1 \
    -P art/kirchen/study.py -- "art/$1" "$out"
"$py" "art/$1/check.py" "$out/geometry.json" "$out"
tools/gpu.sh blender --factory-startup -b -t 4 "$out/$asset.blend" --python-exit-code 1 \
    -P art/kirchen/study_views.py -- "art/$1" "$out/views"
