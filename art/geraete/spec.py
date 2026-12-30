"""Размеры учебного образца, м. Ось X направлена от задка к дышлу."""
from math import hypot, radians, tan, asin

BASE = 2.24
BACK, FRONT = -BASE / 2, BASE / 2
TRACK = 1.58
HUB = TRACK / 2
WIDTH = 2.06
REAR_R, FRONT_R = .62, .59
BED = 3.28
DECK = 1.075
RIDGE = 2.075
CROSSES = (-1.48, -.74, 0., .74, 1.48)
POLE = 4.42
EYE = .078
TURN = 20
STOP_R, STOP_PIN = .34, .013
ARC = radians(TURN) + asin(STOP_PIN/STOP_R)
CHANNEL = .60
BANK = .18
DECKS = (1.20, 4.00)
THICK = .10
FALL = .00575
LEFT = BACK - REAR_R
LENGTH = POLE + EYE - LEFT


def turn_radii(degrees=TURN):
    """Мгновенный центр на продолжении задней оси. Без бокового скольжения."""
    rear = BASE / tan(radians(degrees))
    front = hypot(rear, BASE)
    return rear, front, max(hypot(front + .45, POLE - FRONT),
                            hypot(front + .37, POLE + EYE - FRONT))
