#!/usr/bin/env bash
# Очередь на видеокарту: tools/gpu.sh команда [аргументы]. Ждёт другие задачи проекта, затем место в tools/heavy.sh.
set -euo pipefail
dir="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$dir"
exec flock --verbose "$dir/gpu.lock" "$(dirname "$(readlink -f "$0")")/heavy.sh" "$@"
