#!/usr/bin/env bash
# Пересборка во временной мастерской. Ни один поставленный файл не заменяется.
set -euo pipefail
cd "$(dirname "$0")/../../.."
dir=art/buergerhaeuser/konstruktor
cooper=art/buergerhaeuser/ochsengasse_13
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
python="${SITE_PYTHON:-$cache/venv/bin/python}"
check=.agents/skills/fachwerk-construction/scripts/accept.py
mode=${1:-check}
case "$mode" in check|all|bay) ;; *) echo 'run.sh [check|all|bay]' >&2; exit 2 ;; esac
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
mkdir -p "$cache/work/konstruktor"
out=$(mktemp -d "$cache/work/konstruktor/build.XXXXXX")
trap 'echo "Результат в $out"' EXIT
blender=(tools/heavy.sh timeout 290 blender -b --factory-startup --disable-autoexec -t 4)
if [[ $mode == bay ]]; then
    names=(Bay)
    tools/heavy.sh "$python" "$dir/bay.py" "$out"
else
    names=(Weber Narrow Wide Turn Rope)
    tools/heavy.sh "$python" "$dir/weber.py" "$out" Weber Narrow Wide
    tools/heavy.sh "$python" "$dir/houses.py" "$out"
fi
"${blender[@]}" --python-exit-code 1 -P "$dir/export.py" -- "$out" "${names[@]}"
python3 "$dir/check.py" "$out" "${names[@]}"
for level in 0 1 2; do
    tools/heavy.sh "$python" "$check" --lod "$level" --json "$out/lod$level.json" "$out"/*.glb
done
if [[ $mode != bay ]]; then
    tools/heavy.sh "$python" "$dir/regress.py" "$out"
fi
if [[ $mode != check ]]; then
    "${blender[@]}" art/ochsengasse_13/Ochsengasse_13_v3.blend --python-exit-code 1 \
        -P "$cooper/build.py" -- "$out" --set-only
    if [[ $mode == all ]]; then
        mkdir "$out/orig"
        cp "$out"/Ochsengasse*.glb "$out/orig/"
        tools/heavy.sh "$python" "$cooper/distance.py" "$out"
        "${blender[@]}" "$cooper/Ochsengasse13.blend" --python-exit-code 1 \
            -P "$cooper/replace.py" -- "$out"
        python3 "$cooper/verify.py" "$out"
        tools/heavy.sh "$python" "$dir/regress.py" "$out" profiles
        python3 "$dir/check.py" "$out" Ochsengasse15 Ochsengasse45
        tools/heavy.sh "$python" "$cooper/landing.py" "$out"
        for level in 1 2; do
            tools/heavy.sh "$python" "$check" --lod "$level" --json "$out/house$level.json" \
                "$out"/Ochsengasse*.glb
        done
    fi
    "$dir/look.sh" "${names[0]}" "$out"
    if [[ $mode == all ]]; then
        mv "$out/gpu.log" "$out/weber.log"
        "$dir/look.sh" Turn "$out"
        python3 "$dir/report.py" "$out"
    fi
fi
