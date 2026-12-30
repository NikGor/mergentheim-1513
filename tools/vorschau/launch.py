"""Открыть последнюю удачную сборку сразу. Второй запуск поднимает уже открытое окно."""
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402


class ClientMessage(c.Structure):
    # XClientMessageEvent внутри объединения XEvent размером 24 long.
    _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send_event", c.c_int),
                ("display", c.c_void_p), ("window", c.c_ulong), ("message_type", c.c_ulong),
                ("format", c.c_int), ("data", c.c_long * 5)]


def raise_window(pid):
    """Просит оконный менеджер показать окно процесса pid (_NET_ACTIVE_WINDOW)."""
    try:
        lib = c.CDLL("libX11.so.6")
    except OSError:
        return False
    lib.XOpenDisplay.restype = c.c_void_p
    display = lib.XOpenDisplay(None)
    if not display:
        return False
    d, window, atom = c.c_void_p(display), c.c_ulong, c.c_ulong
    lib.XDefaultRootWindow.argtypes = [c.c_void_p]
    lib.XDefaultRootWindow.restype = window
    lib.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
    lib.XInternAtom.restype = atom
    lib.XGetWindowProperty.argtypes = [c.c_void_p, window, atom, c.c_long, c.c_long, c.c_int, atom,
                                       c.POINTER(atom), c.POINTER(c.c_int), c.POINTER(c.c_ulong),
                                       c.POINTER(c.c_ulong), c.POINTER(c.c_void_p)]
    lib.XFree.argtypes = [c.c_void_p]

    def values(target, name):
        kind, form, count, rest, data = atom(), c.c_int(), c.c_ulong(), c.c_ulong(), c.c_void_p()
        lib.XGetWindowProperty(d, target, lib.XInternAtom(d, name, 0), 0, 4096, 0, 0,
                               c.byref(kind), c.byref(form), c.byref(count), c.byref(rest), c.byref(data))
        if not data.value:
            return []
        result = list(c.cast(data, c.POINTER(c.c_ulong))[:count.value]) if form.value == 32 else []
        lib.XFree(data)
        return result

    root = lib.XDefaultRootWindow(d)
    found = False
    for target in values(root, b"_NET_CLIENT_LIST"):
        if values(target, b"_NET_WM_PID") == [pid]:
            message = (c.c_long * 24)()
            event = c.cast(message, c.POINTER(ClientMessage)).contents
            event.type, event.send_event, event.format = 33, 1, 32
            event.window = target
            event.message_type = lib.XInternAtom(d, b"_NET_ACTIVE_WINDOW", 0)
            event.data[0] = 2  # запрос от панели задач: менеджер окон не крадёт фокус молча
            lib.XSendEvent.argtypes = [c.c_void_p, window, c.c_int, c.c_long, c.c_void_p]
            lib.XSendEvent(d, root, 0, (1 << 20) | (1 << 19), message)
            lib.XFlush.argtypes = [c.c_void_p]
            lib.XFlush(d)
            found = True
    lib.XCloseDisplay.argtypes = [c.c_void_p]
    lib.XCloseDisplay(d)
    return found


def find_engine(saved):
    if os.environ.get("GODOT_BIN") or not (saved and os.access(saved, os.X_OK)):
        # Общий поиск движка проекта; он же проверяет версию.
        sys.path.insert(0, str(HERE.parent))
        from export_to_game import engine
        return engine()
    return saved


def main(arguments):
    common.prepare_environment()
    common.HOME.mkdir(parents=True, exist_ok=True)
    handle = common.lock(common.GAME_LOCK)
    if not handle:
        info = common.read_json(common.GAME_LOCK) or {}
        raised = info.get("pid") and raise_window(info["pid"])
        common.notify("Прогулка уже открыта" + ("" if raised else ". Найди её окно на панели задач."))
        return 0
    build = common.current_build()
    if not build:
        handle.close()
        if common.lock(common.UPDATE_LOCK) is None:
            common.dialog("info", "Город ещё собирается. Открой ярлык, когда появится окно с итогом.")
            return 1
        common.notify("Готовой сборки ещё нет: собираю город, это займёт несколько минут")
        if subprocess.run([sys.executable, "-B", HERE / "build.py", "--window"]).returncode != 0:
            return 1
        return main(arguments)
    info = common.read_json(build / "build.json") or {}
    try:
        engine = find_engine(info.get("engine"))
    except Exception:
        set_by_hand = os.environ.get("GODOT_BIN")
        common.dialog("error", "Не найден Godot 4.8 stable.\n\n"
                      + (f"Переменная GODOT_BIN указывает на {set_by_hand}, это не тот движок или его нет."
                         if set_by_hand else
                         "Распакуй официальную Linux-сборку в ~/.local/opt/<папка>/ или задай переменную GODOT_BIN."))
        return 1
    handle.seek(0)
    handle.truncate()
    json.dump({"pid": os.getpid(), "build": str(build)}, handle)
    handle.flush()
    os.set_inheritable(handle.fileno(), True)  # замок живёт, пока открыта игра
    log = open(common.HOME / "game.log", "w")
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    env = common.nvidia(dict(os.environ))
    try:
        os.execve(engine, [engine, "--path", str(build / "game"), *arguments], env)
    except OSError as exc:
        common.dialog("error", f"Godot не запустился: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
