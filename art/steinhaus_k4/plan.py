"""Размеры модели в метрах. Стены обходятся снаружи против часовой стрелки."""

from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "buergerhaeuser/konstruktor"))
from houses import Plot
import houses
from frame import unit, Z

ID = "house_522_-187"
rows = json.loads((HERE.parent / "haeuser/stadt.json").read_text())["buildings"]
row = next(b for b in rows if b["id"] == ID)
outline = np.array(row["outline"])
site = Plot(row, outline)
xy = site.xy
camera = (np.array([52.0, -6.0]) - site.origin) @ site.axes
eaves, pitch, thick = 7.13, 1.23, 0.91
houses.EAVE = eaves
floors = (3.53, 6.94)
supports = (4.72, 9.56)
posts = (-4.65, -0.95, 2.92, 5.57)
stairs = (1.44, 5.64, 6.32, 7.44)
# Поворот участка на четверть оборота. У конструктора щипец всегда первый.
rotated = np.roll(outline, -1, axis=0)
roof = Plot(dict(row, width=row["depth"], depth=np.linalg.norm(outline[3] - outline[2])), rotated)
roof.pitch, roof.jet, roof.rope = pitch, 0, True  # без выноса этажа и без трубы
transform = np.eye(3)
transform[:2, :2] = site.axes.T @ roof.axes
offset = np.r_[((roof.origin - site.origin) @ site.axes), 0.0]
edges = np.roll(xy, -1, axis=0) - xy
length = np.linalg.norm(edges, axis=1)
axes = np.column_stack((unit(edges), np.zeros(4)))
normals = np.cross(Z, axes)
origins = np.column_stack((xy + edges / 2, np.zeros(4)))


from stone import level

peak = 16.0


def top(p):
    x, y, _ = (np.asarray(p) - offset) @ transform
    return level(roof, eaves, peak, y, min(roof.z(x, y, s) for s in (-1, 1)))


def profile(i):
    """Пересечение скатов и наружной плоскости стены."""
    w = length[i] / 2
    pts = [-w, w]
    if i % 2:
        x, y, _ = (origins[i] - offset) @ transform
        dx, dy, _ = axes[i] @ transform
        pts.insert(1, (roof.m * y - x) / (dx - roof.m * dy))
    return [(u, top(origins[i] + u * axes[i])) for u in pts]


# id, вид, ось вдоль стены, ширина, низ, верх, дата, помещение / смысл
openings = (
    [
        ("A", "arch", -4.91, 2.62, 0.49, 2.91, "1338 → 1414", "прилавок лавки"),
        ("B", "bar", -4.55, 0.42, 1.08, 1.88, "1414", "счётная"),
        ("C", "fill", -2.06, 1.00, -0.40, 1.66, "1338 → 1414", "прежний вход"),
        ("D", "door", 0, 0.94, 0, 2.06, "1414", "сени"),
        ("E", "slit", 3.19, 0.25, 1.46, 2.06, "1338", "приёмка"),
        ("F", "slit", 5.86, 0.31, 1.49, 2.02, "1338", "приёмка"),
        ("G", "pair", -5.37, 1.04, 4.52, 5.57, "1414", "приказчик"),
        ("H", "hatch", 0.99, 1.44, 3.62, 5.63, "1509", "подъём тюков"),
        ("J", "fill", 5.18, 1.14, 3.74, 5.42, "1414 → 1509", "старый подъём"),
    ],
    [
        ("K", "slit", 0.23, 0.27, 2.04, 2.68, "1414", "лестница"),
        ("L", "slit", 0.38, 0.29, 5.31, 5.94, "1414", "лестница"),
        ("M", "vent", -1.32, 0.30, 8.52, 9.25, "1509", "просушка"),
        ("N", "vent", 0.16, 0.19, 11.48, 11.93, "1509", "верх стропил"),
    ],
    [
        ("P", "door", -4.70, 1.04, 0, 2.04, "1414", "во двор"),
        ("Q", "bar", -1.97, 0.41, 1.35, 2.15, "1414", "упаковка"),
        ("R", "slit", 4.02, 0.29, 1.52, 2.14, "1338", "тара"),
        ("S", "bar", 3.23, 0.48, 4.98, 5.72, "1414", "полки"),
        ("T", "slit", -3.63, 0.24, 5.17, 5.78, "1414", "сукно"),
    ],
    [
        ("U", "vent", -1.43, 0.24, 8.07, 8.66, "1509", "просушка"),
        ("V", "vent", -0.91, 0.24, 8.07, 8.66, "1509", "просушка"),
        ("W", "vent", 0.64, 0.21, 10.76, 11.32, "1509", "верх стропил"),
    ],
)

if __name__ == "__main__":
    print(xy, camera)
    for i in range(4):
        print(i, profile(i))
