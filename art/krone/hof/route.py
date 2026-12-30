"""Двор 156. Оси по плану в метрах. Манёвр поворотным ходом без бокового сноса."""

from pathlib import Path
import math as m
import sys
import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import inn as i
from yard import bodies, STOP, R, STEP

YARD = next(q for q in i.CITY["yards"] if q["id"] == "yard_house_196_436_1")
PLOT = sh.Polygon(*YARD["polygon"])
BAYS = [sh.Polygon(*t) for t in YARD["stalls"]]
CENTRES = [round(b.centroid.x) for b in BAYS]
DECK = 3.68
GROUND = 0.034 + 0.0066 * (i.D - 0.444)
POSTS = (-4.39, 0.985, 1.78, 3.54, 4.421)
STAIR = (2.01, 3.37)
LIP = 1.56
RUN = 5.28
RISE = DECK - GROUND


def plan(u, v):
    a, b = i.shape(u, i.D)
    return i.ORIGIN + a * i.U + (b + v) * i.V


def rect(a, b, c, d):
    return sh.Polygon([plan(x, y) for x, y in [(a, c), (b, c), (b, d), (a, d)]])


START = plan(i.GATE, 0)
AXIS = (START - i.ORIGIN - i.U * i.GATE) / i.D
ANGLE = m.atan2(AXIS[1], AXIS[0])


def poses(dest, x0, cut=0):
    # Две касательные дуги с перекладкой руля при остановке.
    # На тесном месте между ними осаживаем задним ходом, не снимая дышла.
    p = np.array([*START, ANGLE, 0.0])

    def line(q):
        nonlocal p
        n = max(1, int(np.ceil(max(abs(q - p) * [1, 1, 7, 4]) / STEP)))
        yield from np.linspace(p, q, n + 1)[1:]
        p = q

    def arc(stop, sign):
        nonlocal p
        yield from line(np.r_[p[:3], sign * STOP])
        x, z, a, _ = p
        for t in np.linspace(a, stop, 1 + m.ceil(abs(stop - a) * R / STEP))[1:]:
            p = np.array(
                [x + sign * R * (m.sin(t) - m.sin(a)), z + sign * R * (m.cos(a) - m.cos(t)), t, sign * STOP]
            )
            yield p
        yield from line(np.r_[p[:3], 0])

    entry = START - 6 * AXIS
    yield np.r_[entry, ANGLE, 0]
    yield from np.linspace(np.r_[entry, ANGLE, 0], p, 245)[1:]
    yield from line(np.r_[START + (x0 - START[0]) * AXIS / AXIS[0], ANGLE, 0.0])
    offset = x0 + R * (1 + m.sin(ANGLE)) - dest
    if offset > 0.00001:
        stop = m.asin(m.sin(cut) - offset / (2 * R))
        yield from arc(cut, -1)
        yield from arc(stop, 1)
    if offset < -0.00001:
        yield from arc(cut, -1)
        yield from line(p + np.array([-offset, -offset * m.tan(cut), 0.0, 0.0]))
    yield from arc(-m.pi / 2, -1)
    assert abs(p[0] - dest) < 1e-5
    yield from line(np.array([dest, 33.79, -m.pi / 2, 0.0]))


def obstacles():
    parts = [rect(-i.R, i.L + 0.14, -i.D, 0), rect(i.H - 0.14, i.R, -i.D, 0), rect(*STAIR, LIP, LIP + RUN)]
    parts += [rect(x - 0.17, x + 0.17, 0.80, 1.14) for x in POSTS]
    parts += [
        sh.box(x - 0.09, z - 0.09, x + 0.09, z + 0.09) for x in np.arange(30.5, 46, 3) for z in [29.25, 34.36]
    ]
    parts += [
        sh.box(30.34, 27.27, 45.66, 27.43),
        sh.box(45.69, 27.5, 45.89, 43.32),
        sh.box(30.04, 27.44, 30.23, 37),
    ]
    parts += [sh.Point(t["at"]).buffer(t["radius"]) for t in YARD["fixtures"]]
    return parts


MOVES = {
    32: (30.7, -0.49),
    35: (30.2, -0.01),
    38: (38 - R * (1 + m.sin(ANGLE)), 0.0),
    41: (31.23, -0.16),
    44: (31.85, -0.25),
}


def sample():
    paths = {d: np.array(list(poses(d, *MOVES[d]))) for d in CENTRES}
    parked = {x: sh.union_all([a[-1] for a in bodies(q)]) for x, q in paths.items()}
    for d, q in paths.items():
        hard = obstacles() + [parked[x] for x in PARKED if x != d]
        surfaces = bodies(q)
        closest = np.array([sh.distance(o, np.concatenate(surfaces)).min() for o in hard])
        print(
            d,
            len(q),
            round(closest.min(), 4),
            np.flatnonzero(closest < 0.01),
            parked[d].difference(PLOT).area,
        )
        assert closest.min() > 0.025 and PLOT.covers(parked[d])
        assert BAYS[CENTRES.index(d)].contains(surfaces[0][-1])
    return paths


PARKED = (35, 41)
if __name__ == "__main__":
    sample()
