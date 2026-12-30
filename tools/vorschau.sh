#!/usr/bin/env bash
# Черновая прогулка по городу. Без параметров открывает последнюю удачную сборку.
#   tools/vorschau.sh              открыть (второй запуск поднимает окно)
#   tools/vorschau.sh update       пересобрать город из свежих черновиков
#   tools/vorschau.sh install      значок в меню приложений и на рабочем столе
#   tools/vorschau.sh uninstall    убрать значок
set -euo pipefail
here="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)/vorschau"
export PYTHONDONTWRITEBYTECODE=1
command=${1:-play}
case "$command" in
    play) shift || true; exec python3 -B "$here/launch.py" "$@" ;;
    update) shift; exec python3 -B "$here/build.py" "$@" ;;
    install|uninstall) shift; exec python3 -B "$here/install.py" "$command" "$@" ;;
    *) echo "Использование: tools/vorschau.sh [update [--window] | install | uninstall]" >&2; exit 2 ;;
esac
