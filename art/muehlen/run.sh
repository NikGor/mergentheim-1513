#!/usr/bin/env bash
# Запуск из корня проекта. Только чтение исходника при проверке, игра не меняется.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
src=art/muehlen
work="$HOME/.cache/hohenlohe1380/work/muehlen"
py="$HOME/.cache/hohenlohe1380/venv/bin/python"
mkdir -p "$work"
file=$src/muehlen.blend
mode=${1:-check}
blender_flags=(--factory-startup -b -t 3 --python-exit-code 1)
case "$mode" in
    build|check|verify|views|plates) ;;
    *) echo "art/muehlen/run.sh [build|check|verify|views|plates]" >&2; exit 2 ;;
esac
"$py" -B "$src/terrain.py" "$work/site.json"
"$py" -B "$src/survey.py"
if [[ $mode == build ]]; then
    out=$(mktemp -d "$work/model.XXXXXX")
    file=$out/muehlen.blend
    tools/heavy.sh blender "${blender_flags[@]}" -P "$src/build.py" -- "$file" "$work/site.json"
    printf 'Новая сборка %s\n' "$file"
fi
tools/heavy.sh blender "${blender_flags[@]}" "$file" -P "$src/check.py" -- "$work/contact.json"
if [[ $mode == plates ]]; then
    python3 "$src/plates.py"
    python3 "$src/contact.py" "$work/contact.json"
    tools/heavy.sh blender "${blender_flags[@]}" "$file" -P "$src/sections.py" -- "$src/views"
    tools/gpu.sh timeout 540 blender "${blender_flags[@]}" "$file" -P "$src/views.py" -- "$work/art"
    python3 "$src/publish.py" "$work/art"
    exit
fi
python3 -u "$src/review.py" export "$file"
"$py" -B "$src/fit.py"
python3 tools/build_city.py --inspect "$work/city.json"
if [[ $mode != build ]]; then
    cmp "$src/city.json" "$work/city.json"
fi
if [[ $mode == verify || $mode == views ]]; then
    python3 "$src/review.py" import
    python3 "$src/review.py" verify
fi
if [[ $mode == views ]]; then
    python3 "$src/review.py" views
    (cd "$work" && montage mill.jpg race.jpg engineer.jpg yard.jpg trestle.jpg outlet.jpg -geometry 768x480+0+0 -tile 2x -define jpeg:extent=566KB after.jpg)
fi
du -sh "$work"
