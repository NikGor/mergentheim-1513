#!/usr/bin/env bash
# Игровой экспорт K5. Вывод только в новом каталоге пользовательского кеша.
set -euo pipefail
cd "$(dirname "$0")/../.."
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
out=$(mktemp -d "$cache/work/kemnate.XXXXXX")
trap 'echo "Результат в $out"' EXIT
src=art/steinhaus_k5
project="$out/game"
mkdir "$project"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
python="${SITE_PYTHON:-$cache/venv/bin/python}"
blender_cmd=(tools/heavy.sh blender -b --factory-startup --disable-autoexec -t 3)
tools/heavy.sh "$python" "$src/house.py" "$out"
"${blender_cmd[@]}" --python-exit-code 1 -P "$src/blender.py" -- "$out"
tools/heavy.sh "$python" "$src/check.py" "$out"
if [[ ${1:-} == check ]]; then exit 0; fi

engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
"${blender_cmd[@]}" art/ochsengasse_13/Ochsengasse_13_v3.blend --python-exit-code 1 \
    -P art/buergerhaeuser/ochsengasse_13/build.py -- "$out" --set-only
mv "$out"/{Context,Ochsengasse45}.glb "$project/"
tools/heavy.sh art/materials/run.sh install "$project"
sed '/^run\/main_scene=/d' art/light/preview.cfg >"$project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$src/visit.gd" "$src/smoke.gd" "$out/ages.json" \
    art/buergerhaeuser/konstruktor/Turn.glb "$project/"
tools/heavy.sh timeout 240 "$engine" --headless --path "$project" --import >"$out/import.log" 2>&1
if grep ERROR "$out/import.log"; then exit 1; fi
tools/gpu.sh timeout 160 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync \
    --script res://visit.gd -- "$out" |& tee "$out/gpu.log"
if grep ERROR "$out/gpu.log" || ! grep -q 'PASS visit' "$out/gpu.log"; then exit 1; fi
