"""Измерить учебную стену лучами в сохранённой сцене Blender, по координатам и оси DoorAxis."""

import argparse
import sys
from math import isclose

import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--lift", type=float, default=0, help="Сдвиг окна вверх в метрах")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
if not -0.25 <= args.lift <= 0.25:
    parser.error("В этом упражнении сдвиг окна ограничен диапазоном −0,25…0,25 м")

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
checks, issues = [], []


def probe(label, origin, axis, sign, expected):
    direction = [0, 0, 0]
    direction[axis] = sign
    start = tuple(round(v, 4) for v in origin)
    hit, point, _, _, obj, _ = scene.ray_cast(graph, origin, direction, distance=4)
    if not hit:
        issues.append(f"{label} из {start}. Нет поверхности")
        return
    actual = point[axis]
    checks.append(actual)
    if not isclose(actual, expected, abs_tol=0.001):
        issues.append(
            f"{label} из {start}. Ожидалось {expected:.3f}, получено {actual:.4f} м на {obj.name}. Отклонение {(actual - expected) * 1000:+.2f} мм"
        )


def thickness(label, x, z, front=0, back=0.2):
    probe(label + " · улица", (x, -0.4, z), 1, 1, front)
    probe(label + " · двор", (x, 0.4, z), 1, -1, back)


def opening(label, x, z, left, right, bottom, top, y):
    p = (x, y, z)
    for name, axis, sign, value in [
        ("слева", 0, -1, left),
        ("справа", 0, 1, right),
        ("снизу", 2, -1, bottom),
        ("сверху", 2, 1, top),
    ]:
        probe(label + " · " + name, p, axis, sign, value)
    print(f"{label} · проверяем просвет {right - left:.3f} × {top - bottom:.3f} м")


for x in (-2.90, -1.45, 0, 1.45, 2.90):
    thickness("Камень", x, -0.13, -0.045, 0.25)
    thickness("Обвязка", x, 0.21)
    for z in (0.48, 1.41, 2.4):
        thickness("Стойка", x, z)
    thickness("Верхний брус", x, 2.6)
for side in (-1, 1):
    for t in (0.1, 0.5, 0.9):
        thickness("Раскос", side * (1.78 + 1.02 * t), 0.30 + 1.88 * t)
    thickness("Нижнее поле", side * 2.50, 0.65, 0.004, 0.192)
    thickness("Верхнее поле", side * 1.95, 2.10, 0.004, 0.192)
h = args.lift
thickness("Под окном", -1, 0.56 + h / 2, 0.004, 0.192)
thickness("Над окном", -1, 2.31 + h / 2, 0.004, 0.192)
thickness("Над входом", 0.7, 2.38, 0.004, 0.192)
thickness("Нижний ригель", -1, 0.91 + h)
thickness("Верхний ригель", -1, 2.05 + h)
thickness("Перемычка", 0.7, 2.18)
# Передняя часть оконного проёма свободна от переплёта, вход проверяем перед упорами.
opening("Окно", -1, 1.32 + h, -1.35, -0.10, 0.98 + h, 1.98 + h, 0.03)
opening("Вход", 0.76, 1.20, 0.10, 1.35, 0, 2.10, 0.03)
thickness("Переплёт", -0.725, 1.33 + h, 0.062, 0.157)
probe("Притвор", (0.12, -0.4, 1.24), 1, 1, 0.063)
# Открой исходную сцену с произвольным углом, для замера закрой и верни угол.
pivot = bpy.data.objects["DoorAxis"]
angle = pivot.rotation_euler.z
try:
    pivot.rotation_euler.z = 0
    graph.update()
    thickness("Полотно", 0.71, 1.24, 0.095, 0.145)
finally:
    pivot.rotation_euler.z = angle
    graph.update()
if issues:
    raise RuntimeError("\n" + "\n".join(issues))
print(f"Проверено {len(checks)} координат поверхностей. Допуск 1 мм.")
