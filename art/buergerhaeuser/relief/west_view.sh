#!/usr/bin/env bash
# Первый аргумент — отдельная рабочая папка, VORSCHAU_CITY — выпуск до листов 96–98.
set -euo pipefail
cd "$(dirname "$0")/../../.."
r=$(realpath art/buergerhaeuser/relief)
out=$(realpath "$1")
base=$(realpath "${VORSCHAU_CITY:?}/../..")
if [[ "$out/" == "$PWD/"* || "$out/" == "$base/"* ]]; then exit 2; fi
project="$out/scene"
mkdir -p "$project/.godot" "$out/shots"
for n in assets world player ui vorschau .godot/imported; do
    if [[ ! -e "$project/$n" ]]; then ln -s "$base/$n" "$project/$n"; fi
    [[ $(realpath "$project/$n") == "$base/$n" ]]
done
cp "$base/project.godot" "$r/west_view.gd" "$project/"
cp "$base"/.godot/{uid_cache.bin,global_script_class_cache.cfg} "$project/.godot/"
python3 -B - "$r" "$out" "$VORSCHAU_CITY" <<'PY'
import json, sys
from pathlib import Path
src, target, city = map(Path, sys.argv[1:])
sys.path.insert(0,str(src))
from east_sheet import ROWS
from cart_paths import SPITALSCHEUNE
prior = {key for page in (94,95) for line in ROWS[page] for key, _ in line}
# Восстанавливаем соседний ряд, если его ещё нет в выбранном выпуске.
rows = json.loads((src/"plots.json").read_text())
homes, routes = [], {}
for row in rows:
    key = row["asset"]
    spec = json.loads((src/(key+".json")).read_text())
    if row["id"].startswith("barn_"):
        routes[key] = [row["origin"][2], spec["door"]["width"], spec["door"]["path"]]
    if not (city/(row["id"]+".glb")).exists() or key in ("Clevis", "Wring"):
        homes.append(dict(row, prior=key in prior, previous=spec["previous"], current=(city/(row["id"]+".glb")).exists()))
# Отдельный каменный амбар госпиталя числится у каменщика.
plan = json.loads((src.parents[1]/"haeuser/stadt.json").read_text())
hospital = json.loads((src.parents[1]/"steinhaus_k1/city.json").read_text())
door = next(x["door"] for x in plan["buildings"] if x["id"] == hospital["id"])
routes[hospital["asset"]] = [hospital["origin"][2], door["width"], door["path"][:1] + SPITALSCHEUNE]
assert len(routes) == sum(x["kind"] == "barn" for x in plan["buildings"])
(target/"west.json").write_text(json.dumps(homes))
(target/"routes.json").write_text(json.dumps(routes))
PY
engine=${GODOT_BIN:-$(command -v godot || true)}
if [[ -z "$engine" ]]; then
    candidates=("$HOME"/.local/opt/*/Godot_v4.8-stable_linux.x86_64)
    engine=${candidates[0]}
fi
tools/gpu.sh timeout 200 env __NV_PRIME_RENDER_OFFLOAD=1 __VK_LAYER_NV_optimus=NVIDIA_only \
    python3 tools/spielreife/display.py "$engine" --path "$project" --disable-vsync --resolution 1920x1080 \
    --script res://west_view.gd -- "$out" "$r" >"$out/run.log" 2>&1 || { tail -12 "$out/run.log"; exit 1; }
grep '^PASS west ' "$out/run.log"
if grep -E 'ERROR:|SCRIPT ERROR|SHADER ERROR|^BLOCK' "$out/run.log"; then exit 1; fi
