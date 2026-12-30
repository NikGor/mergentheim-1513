"""Общее для черновой прогулки: где лежит готовая копия, сообщения пользователю, замки."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "hohenlohe1380"
HOME = CACHE / "vorschau"
BUILDS = HOME / "builds"
CURRENT = HOME / "current"
GAME_LOCK = HOME / "game.lock"
UPDATE_LOCK = HOME / "update.lock"
TITLE = "Мергентхайм 1513"


def prepare_environment():
    """Ярлык стартует из сеанса GNOME с коротким PATH: добавляем обычные места программ."""
    extra = ["/snap/bin", str(Path.home() / ".local/bin"), "/usr/local/bin"]
    parts = os.environ.get("PATH", "/usr/bin:/bin").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(parts + [p for p in extra if p not in parts])
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")


def nvidia(env):
    """Те же переменные, что в tools/rundgang.sh: на гибридном ноутбуке рисует RTX."""
    probe = shutil.which("nvidia-smi")
    try:
        found = probe and subprocess.run([probe, "-L"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        found = False
    if found:
        env.setdefault("__NV_PRIME_RENDER_OFFLOAD", "1")
        env.setdefault("__VK_LAYER_NV_optimus", "NVIDIA_only")
    return env


def notify(text, urgent=False, title=TITLE):
    print(text, flush=True)
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", TITLE, "-i", "mergentheim1513",
                        "-u", "critical" if urgent else "normal", title, text],
                       check=False, capture_output=True)


def dialog(kind, text, title=TITLE, wait=True):
    """Окно zenity с итогом или ошибкой. Без графики остаётся вывод в терминал."""
    print(text, file=sys.stderr if kind == "error" else sys.stdout, flush=True)
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return
    if not shutil.which("zenity"):
        notify(text, urgent=kind == "error", title=title)
        return
    command = ["zenity", f"--{kind}", f"--title={title}", "--width=520", "--no-markup", f"--text={text}"]
    if wait:
        subprocess.run(command, check=False, capture_output=True)
    else:
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def lock(path, shared=False):
    """Открытый файл с захваченным замком или None, если замок занят."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+")
    try:
        fcntl.flock(handle, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def read_json(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def current_build():
    """Каталог последней удачной сборки (не ссылка: запущенной игре путь не должен меняться)."""
    if not CURRENT.exists():
        return None
    build = CURRENT.resolve()
    return build if (build / "game/project.godot").is_file() and (build / "build.json").is_file() else None


def running_build():
    """Каталог сборки открытой прогулки, если она открыта."""
    handle = lock(GAME_LOCK)
    if handle:
        handle.close()
        return None
    info = read_json(GAME_LOCK) or {}
    return Path(info["build"]) if info.get("build") else None
