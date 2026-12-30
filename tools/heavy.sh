#!/usr/bin/env bash
# Не больше двух тяжёлых процессов проекта сразу (Blender, Godot): память ноутбука общая.
#   tools/heavy.sh blender -b сцена.blend -P build.py
set -euo pipefail
dir="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$dir"
# На полном диске сохранение .blend обрывается посередине. Лучше отказать до запуска.
free=$(df --output=avail -m "$dir" | tail -1)
if (( free < 600 )); then
    echo "На диске ${free} МБ, запуск отменён. Удали свои рабочие файлы в $dir/work и сообщи координатору." >&2
    exit 75
fi
while :; do
    for slot in 1 2; do
        # Память: первому месту 1,5 ГБ, второму 4 ГБ. 30.12.2026 в 03:50 ноутбук завис и перезагрузился
        # при двух тяжёлых процессах и двух свободных гигабайтах.
        avail=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
        if (( avail < (slot == 2 ? 4000000 : 1500000) )); then continue; fi
        exec 9>"$dir/heavy$slot.lock"
        if flock -n 9; then exec "$@"; fi
    done
    sleep 2
done
