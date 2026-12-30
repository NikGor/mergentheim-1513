#!/usr/bin/env bash
# game.sh рабочая_папка каталог_города_с_GLB [85|86|87|88|89|90|91|91a]
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$(realpath "$1")
city=$(realpath "$2")
[[ "$d/" != "$PWD/"* && -f "$city/manifest.json" ]]
mkdir -p "$d/game"
case "${3:-85}" in
  85) names=(Smithy Wright) ;;
  86) names=(Wagoner Bakehouse) ;;
  87) names=(Vintner Brewer) ;;
  88) names=(Tanner Weaver) ;;
  89) names=(Carpenter Midwife Greta Kin) ;;
  90) names=(Escort Steam) ;;
  91a) names=(Suetzel Steam) ;;
  91) names=(Receiver Factor Suetzel) ;;
  *) exit 2 ;;
esac
export PYTHONDONTWRITEBYTECODE=1
tools/heavy.sh bash -eu -s -- "$d" "$city" "${names[@]}" <<'RUN'
d=$1
names=("${@:3}")
p=${SITE_PYTHON:-${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380/venv/bin/python}
b=(blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1)
if [[ $3 == Smithy ]]; then
    "${b[@]}" art/schmiede/Schmiede.blend -P art/schmiede/read_frame.py -- "$d/frame.json"
    "$p" art/schmiede/workshops.py "$d" "$2"
elif [[ $3 == Wagoner ]]; then
    "$p" art/schmiede/hader.py "$d" "$2"
elif [[ $3 == Escort || $3 == Receiver || $3 == Suetzel ]]; then
    PYTHONPATH=. "$p" art/schmiede/addresses.py "$d" "$2" "${names[@]}"
elif [[ $3 == Carpenter ]]; then
    "$p" art/schmiede/homes.py "$d" "$2" "${names[@]}"
else
    "$p" art/schmiede/courts.py "$d" "$2" "${names[@]}"
fi
"${b[@]}" -P art/buergerhaeuser/relief/bake.py -- "$d" "${names[@]}" >"$d/export.log" 2>&1 || { tail -22 "$d/export.log";exit 1; }
for key in "${names[@]}"; do
    year=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["years"]["frame"])' "$d/$key.json")
    "${b[@]}" -P tools/kanten.py -- "$d/$key.glb" "$d/game/$key.glb" --year "$year" --budget 60000 --report "$d/$key-edges.json" >"$d/$key-edges.log" 2>&1 || { tail -20 "$d/$key-edges.log";exit 1; }
    tail -4 "$d/$key-edges.log"
done
RUN
