"""Контрольные линии западного фасада K2 и подбор камеры для кадра Tilman2007.

Пиксели отсчитываются сверху слева по снимку LAD 1191076, уменьшенному до 790 × 1183.
Запуск системным python3 с SciPy. Полученные координаты камеры в visit.gd.
"""

import numpy as np
from scipy.optimize import least_squares

# Подошва и карниз на концах западной стены, вершина щипца и восточный край.
photo = np.array([[84, 696], [84, 531], [511, 770], [503, 291], [614, 146], [697, 391], [710, 721]])
# Локальные метры от юго-западного угла. Восток, высота, север.
landmarks = np.array(
    [
        [0, 0, 23.65],
        [0, 8.31, 23.65],
        [0, 0, 0],
        [0, 8.31, 0],
        [4.47, 14.31, 0],
        [8.95, 8.31, 0],
        [8.95, 0, 0],
    ]
)
windows = [
    [101, 551],
    [118, 540],
    [135, 532],
    [156, 521],
    [181, 507],
    [215, 490],
    [254, 478],
    [296, 456],
    [353, 437],
    [433, 408],
]
door = [211, 660]
gable = [(600, 418), (665, 453), (602, 295), (644, 334), (617, 221)]


def unit(x):
    return x / np.linalg.norm(x)


def project(q, points):
    x, y, z, yaw, pitch, roll, f = q
    view = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch)])
    right = unit(np.cross([0, 1, 0], view))
    right = np.cos(roll) * right + np.sin(roll) * np.cross(view, right)
    up = np.cross(view, right)
    r = np.asarray(points) - [x, y, z]
    return [395, 591.5] + f * (r @ np.array([right, -up]).T) / (r @ view)[:, None]


def error(q):
    # Меньшие веса для углов за машинами и переходом.
    return np.r_[
        (project(q, landmarks) - photo).flatten() * np.repeat([0.3, 1, 0.95, 1, 1, 0.51, 0.22], 2),
        (q[1] - 1.65) * 10,
    ]


def solve():
    q = least_squares(error, [-8, 1.7, -9, 0.61, 0.215, 0.0, 950]).x
    print("Residual px", np.linalg.norm(project(q, landmarks) - photo, axis=1).round(1))
    for pt in [*windows, door]:
        s, h = least_squares(lambda v: project(q, [[0, v[1], v[0]]])[0] - pt, [10, 4]).x
        print(pt, "from north", round(23.65 - s, 2), "z", round(h, 2))
    for sx, sy in gable:
        u, h = least_squares(lambda v: project(q, [[v[0], v[1], 0]])[0] - [sx, sy], [3, 6]).x
        print("south", sx, sy, round(u, 2), round(h, 2))
    base = np.array([29.0, -73.9])
    n = unit(np.array([2.7, -23.5]))
    e = np.array([-n[1], n[0]])
    x, y, z, yaw, pitch, roll, f = q
    a, b = base + e * x + n * z
    v = unit(e * np.sin(yaw) + n * np.cos(yaw)) * np.cos(pitch)
    print(
        "eye",
        a,
        y - 0.460262,
        b,
        "direction",
        v,
        np.sin(pitch),
        "roll",
        roll,
        "fov",
        np.degrees(2 * np.arctan(591.5 / f)),
    )


def controls():
    # Одни и те же линии без подгонки под модель, включая этаж, торец и портал.
    for i, j in [(0, 1), (1, 3), (2, 3), (3, 4), (4, 5), (5, 6)]:
        yield photo[i], photo[j], "outline"
    yield [180, 437], [614, 146], "ridge"
    yield [82, 590], [508, 513], "belt"
    for x, y in windows:
        h = (x + 75) * 0.111
        yield [x, y - h], [x + 1, y + h], "axis"
    for x, y in gable:
        yield [x - 2, y - 35], [x + 2, y + 32], "axis"
    for a, b in [
        ([199, 712], [199, 635]),
        ([199, 635], [222, 631]),
        ([222, 631], [223, 709]),
        ([211, 627], [211, 713]),
    ]:
        yield a, b, "door"


if __name__ == "__main__":
    solve()
