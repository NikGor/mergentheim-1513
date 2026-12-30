#!/usr/bin/env bash
# Из корня проекта. Только новое имя в каталоге работы. В режиме check чтение принятого файла.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
asset=${1:-Krone}
action=${2:-check}
dir=${asset,,}
case "$asset" in Krone|Schoental) ;; *) exit 2 ;; esac
out="$HOME/.cache/hohenlohe1380/work/$dir"
mkdir -p "$out"
tmp=$(mktemp -d "$out/inspect-XXXXXXXX")
echo "WORK $tmp"
src="art/$dir/$asset.blend"
args=(tools/heavy.sh blender -b --factory-startup --disable-autoexec -t 3)
if [[ "$action" == build ]]; then
    src="$tmp/$asset.blend"
    "${args[@]}" --python-exit-code 1 -P art/krone/bench.py -- build "$asset" "$src"
elif [[ "$action" != check ]]; then
    exit 2
fi
"${args[@]}" "$src" --python-exit-code 1 -P art/krone/bench.py -- verify "$asset" "$tmp/mesh.json"
if [[ -f "art/$dir/proof.py" ]]; then
    "$HOME/.cache/hohenlohe1380/venv/bin/python" -B "art/$dir/proof.py" "$tmp/mesh.json"
fi
