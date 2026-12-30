#!/usr/bin/env bash
# Приёмка Б по уже установленным в рабочую копию моделям. Ошибка одной стороны
# не скрывает измерений следующего здания или уровня.
set -euo pipefail
cd "$(dirname "$0")/../.."
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
w=$(realpath "${1:?Передай рабочую копию после trial.sh}")
[[ "$w" == "$cache"/work/* && "$(realpath "$w/game")" == "$w/game" ]] || exit 2
script=.agents/skills/fachwerk-construction/scripts/accept.py
result=0
for i in 1 3; do
    key=schloss_barn_$i
    for level in 0 1 2; do
        tools/heavy.sh "$cache/venv/bin/python" -B "$script" "$w/game/assets/city/$key.glb" \
            --lod "$level" --passport "$w/$key.json" --openings "$w/$key.csv" \
            --json "$w/check-$i-$level.json" || result=1
    done
done
exit "$result"
