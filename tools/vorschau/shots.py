"""Кадры интерфейса или замер наборов графики на готовой черновой сборке, в окне за краем экрана.

    python3 tools/vorschau/shots.py shots <каталог вне проекта> [--size 2560x1440]
    python3 tools/vorschau/shots.py bench <файл.csv>

Настройки пользователя не трогаются: на время прогона свой XDG_DATA_HOME. X11, очередь tools/gpu.sh.
"""
import argparse
import ctypes as c
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402
from spielreife.display import Attributes  # noqa: E402


def hidden(width, height, command, env):
    """Личное окно X11 за краем рабочего стола, как в tools/spielreife/display.py, но любого размера."""
    lib = c.CDLL("libX11.so.6")
    lib.XOpenDisplay.restype = c.c_void_p
    display = lib.XOpenDisplay(None)
    if not display:
        sys.exit("Не найден дисплей X11")
    d, window = c.c_void_p(display), c.c_ulong
    lib.XDefaultRootWindow.argtypes, lib.XDefaultRootWindow.restype = [c.c_void_p], window
    lib.XCreateSimpleWindow.argtypes = [c.c_void_p, window, c.c_int, c.c_int, c.c_uint, c.c_uint,
                                        c.c_uint, c.c_ulong, c.c_ulong]
    lib.XCreateSimpleWindow.restype = window
    lib.XChangeWindowAttributes.argtypes = [c.c_void_p, window, c.c_ulong, c.POINTER(Attributes)]
    lib.XMapWindow.argtypes = [c.c_void_p, window]
    lib.XSync.argtypes = [c.c_void_p, c.c_int]
    owner = lib.XCreateSimpleWindow(d, lib.XDefaultRootWindow(d), -12000, -10000, width, height, 0, 0, 0)
    attributes = Attributes(override_redirect=1)
    lib.XChangeWindowAttributes(d, owner, 1 << 9, c.byref(attributes))
    lib.XMapWindow(d, owner)
    lib.XSync(d, 0)
    try:
        return subprocess.call([command[0], "--wid", str(owner), "--display-driver", "x11",
                                "--audio-driver", "Dummy", *command[1:]], env=env)
    finally:
        lib.XCloseDisplay.argtypes = [c.c_void_p]
        lib.XCloseDisplay(d)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("shots", "bench", "window"))
    parser.add_argument("target", type=Path)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--build", type=Path, help="каталог сборки, по умолчанию последняя удачная")
    args = parser.parse_args()
    common.prepare_environment()
    build = (args.build or common.current_build())
    if not build:
        sys.exit("Нет готовой сборки: tools/vorschau.sh update")
    target = args.target.resolve()
    if target.is_relative_to(common.ROOT):
        sys.exit("Кадры и таблицы складывай вне проекта")
    width, height = map(int, args.size.split("x"))
    info = common.read_json(build / "build.json") or {}
    if args.action != "window":
        (target if args.action == "shots" else target.parent).mkdir(parents=True, exist_ok=True)
        # Очередь на видеокарту берём снаружи: внутри остаётся один процесс Godot с нашим окном.
        command = [common.ROOT / "tools/gpu.sh", sys.executable, "-B", Path(__file__).resolve(),
                   "window", target, "--size", args.size, "--build", build]
        os.environ["SHOTS_ACTION"] = args.action
        return subprocess.call(command)
    action = os.environ["SHOTS_ACTION"]
    with tempfile.TemporaryDirectory(dir=common.HOME) as data:
        env = common.nvidia(dict(os.environ, XDG_DATA_HOME=data))
        user = ["--" + action, str(target), f"--size={width}x{height}"]
        if width != 1920:
            user.append("--wide")
        command = [info["engine"], "--path", str(build / "game"), "--disable-vsync",
                   "--resolution", f"{width}x{height}", "--", *user]
        return hidden(width, height, command, env)


if __name__ == "__main__":
    sys.exit(main())
