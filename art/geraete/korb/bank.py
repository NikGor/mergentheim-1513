"""Локальные точки вокруг опоры, в осях предмета."""

from math import sin, cos, tau
from random import Random

FEET = [(-0.71, 0), (0, 1.14), (0, -1.14)]


def patches():
    rng = Random(513)
    for x, y, a, b in [
        (0, 0, 0.49, 1.5),
        (-0.39, -0.06, 0.53, 0.42),
        (0.18, -0.97, 0.34, 0.44),
        (0.22, 0.91, 0.26, 0.56),
    ]:
        yield [(x, y)] + [
            (x + a * cos(t) * rng.uniform(0.76, 1.07), y + b * sin(t) * rng.uniform(0.84, 1.12))
            for t in (tau * j / 17 for j in range(17))
        ]


def tufts():
    rng = Random(1513)
    for y, h, n in [
        (-3.11, 0.76, 9),
        (-2.39, 0.45, 6),
        (-1.51, 0.27, 4),
        (0.38, 0.47, 7),
        (1.60, 0.84, 11),
        (2.28, 0.56, 6),
    ]:
        for i in range(n):
            dy = y + rng.uniform(-0.31, 0.31)
            yield (0.702 - 0.30 * dy / 6.4 + rng.uniform(-0.26, 0.11), dy, h * rng.uniform(0.53, 1.24))
