"""Личное окно X11 за краем экрана для прогона на занятом рабочем столе.

Запускается из run.py под блокировкой GPU. Для Godot это обычное окно Vulkan.
"""
import ctypes as c
import subprocess
import sys


class Attributes(c.Structure):
    # XSetWindowAttributes из Xlib.h. Меняем только override_redirect.
    _fields_ = [
        ("background_pixmap", c.c_ulong), ("background_pixel", c.c_ulong),
        ("border_pixmap", c.c_ulong), ("border_pixel", c.c_ulong),
        ("bit_gravity", c.c_int), ("win_gravity", c.c_int), ("backing_store", c.c_int),
        ("backing_planes", c.c_ulong), ("backing_pixel", c.c_ulong), ("save_under", c.c_int),
        ("event_mask", c.c_long), ("do_not_propagate_mask", c.c_long), ("override_redirect", c.c_int),
        ("colormap", c.c_ulong), ("cursor", c.c_ulong),
    ]


def main():
    lib = c.CDLL("libX11.so.6")
    display, window, integer = c.c_void_p, c.c_ulong, c.c_int

    def x11(name, result, *args):
        method = getattr(lib, name)
        method.argtypes = [display, *args]
        method.restype = result
        return lambda *values: method(connection, *values)

    lib.XOpenDisplay.restype = display
    connection = lib.XOpenDisplay(None)
    if not connection:
        sys.exit("Не найден дисплей X11. Проверь DISPLAY или запусти без --offscreen.")
    try:
        root = x11("XDefaultRootWindow", window)()
        create = x11("XCreateSimpleWindow", window, window, integer, integer, c.c_uint, c.c_uint,
                     c.c_uint, c.c_ulong, c.c_ulong)
        owner = create(root, -12000, -10000, 1920, 1080, 0, 0, 0)
        attr = Attributes(override_redirect=1)
        x11("XChangeWindowAttributes", integer, window, c.c_ulong, c.POINTER(Attributes))(owner, 1 << 9, c.byref(attr))
        x11("XMapWindow", integer, window)(owner)
        x11("XSync", integer, integer)(0)
        return subprocess.call([sys.argv[1], "--wid", str(owner), "--display-driver", "x11",
                                "--audio-driver", "Dummy", *sys.argv[2:]])
    finally:
        x11("XCloseDisplay", integer)()


if __name__ == "__main__":
    sys.exit(main())
