#!/usr/bin/env bash
# Вызывает run.sh. Для повтора с новым светом можно передать уже собранный каталог.
set -euo pipefail
cd "$(dirname "$0")/../../.."
src=$PWD/art/buergerhaeuser/ochsengasse_13
out=$(realpath "$1")
base=$(realpath "${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/work/buergerhaeuser")
[[ $(dirname "$out") == "$base" && -e "$out/Context.glb" ]] || exit 2
project="$out/preview"
engine=${GODOT_BIN:-$(command -v godot || true)}
[[ -x $engine ]] || { echo "Укажи Godot 4.8 через GODOT_BIN." >&2; exit 2; }
if [[ ! -e "$project/.surface-preview" ]]; then
    mkdir "$project"
    touch "$project/.surface-preview"
    art/materials/run.sh install "$project"
fi
sed '/^run\/main_scene=/d' art/light/preview.cfg > "$project/project.godot"
cp art/light/afternoon.tscn art/light/late.gd art/light/cloudy.tres art/light/clouds.jpg "$src/visit.gd" "$out"/*.glb "$out/cameras.json" "$project/"
for file in "$project"/*.glb; do
    cat > "$file.import" <<'CFG'
[remap]
importer="scene"
type="PackedScene"

[params]
meshes/ensure_tangents=false
meshes/generate_lods=false
meshes/force_disable_compression=true
animation/import=false
CFG
done
cpu=$(python3 -c 'import os; print(",".join(map(str,sorted(os.sched_getaffinity(0))[:4])))')
tools/heavy.sh timeout 290 taskset -c "$cpu" bash -ec '
    [[ $("$1" --version) == 4.8.stable.* ]]
    "$1" --headless --path "$2" --import
    "$1" --headless --path "$2" --script res://visit.gd --quit-after 20
' _ "$engine" "$project" > "$out/import.log" 2>&1 || { tail -32 "$out/import.log"; exit 1; }
log() {
    if ! grep -Fq 'PASS O13' "$1" || grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR' "$1"; then
        tail -32 "$1"; exit 1
    fi
    tail -6 "$1"
}
log "$out/import.log"
[[ ${2:-views} == check ]] && exit 0
mkdir -p "$out/shots" "$out/views"
tools/gpu.sh timeout 240 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    taskset -c "$cpu" python3 tools/spielreife/display.py "$engine" --path "$project" \
    --disable-vsync --script res://visit.gd -- "$out/shots" > "$out/gpu.log" 2>&1 || { tail -30 "$out/gpu.log"; exit 1; }
log "$out/gpu.log"
for name in street step joint yard; do
    montage "art/ochsengasse_13/views/v3/$name.png" "$out/shots/${name}15.jpg" "$out/shots/${name}45.jpg" \
        -tile 3x1 -geometry '1130x1240+2+0' -background '#23211f' -define jpeg:extent=575KB -quality 91 "$out/views/$name.jpg"
done
