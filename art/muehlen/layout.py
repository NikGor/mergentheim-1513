"""Параметры постройки. Метры. x вдоль фасада, y по потоку, z вверх."""
from math import hypot, pi

# Положение серой коробки SM_pfaffenmuehle, снято в Stadtmodell.blend.
CX, CZ, LEVEL = 102.415695, -558.872498, -3.520672
UX, UZ = 6.563393 / 24, -23.085144 / 24
NORM = hypot(UX, UZ)
UX, UZ = UX / NORM, UZ / NORM
HALF, DEPTH, EAVES, RIDGE = 12, 11, 5.5, 12.65
XROWS = (-11.86, -9, -6, -3, 0, 3, 6, 9, 11.86)
YROWS = (.14, 5.50, 10.86)
WX, WY, WZ = -1.60, 3.10, -2.30
RADIUS, WIDTH, FLOATS = 1.94, 1.56, 24
BED, UP, DOWN, GATE, OPEN = -4.31, -2.90, -4.05, -5.9, .32
CROWN, PITCH, TEETH, STAVES = 1.64, 1.44, 72, 8
PX, PZ, PINION = 2.04, WZ + PITCH, PITCH * STAVES / TEETH
RPM, FPS = 10, 48
TURN = 60 * FPS // RPM
RATIO = TEETH / STAVES
VELOCITY = 2 * pi * RADIUS * RPM / 60


def site(x, y):
    """Фасад → план SVG (восток, юг)."""
    return CX + x * UX + (y - DEPTH/2) * UZ, CZ + x * UZ - (y - DEPTH/2) * UX


def local(e, s):
    """План SVG → метры в плоскости пола."""
    return (e - CX) * UX + (s - CZ) * UZ, (e - CX) * UZ - (s - CZ) * UX + DEPTH/2

# Версия C от оси Wachbach до стыка с уличным лотком у Oberes Tor.
# Высоты дна на стыках по art/strassen/water.py от 27.12.2026.
FEED = ((-370.13, 314.16), (-313, 286), (-226, 275), (-157, 250),
        (-125, 238), (-82, 233), (-47, 224), (-12, 218), (-10.6, 197))
STREAM_DEPTH = .105
TAP_FROM_GATE = 29.
TAP_DROP = .175
END_LEVEL = 2.348726 + STREAM_DEPTH
OUTFLOW = ((46.171,-243.534), (47.9,-245.2))
OUT_BED=-2.083
IN_CUT=(.997785158,.066519011)
OUT_CUT=(.807679722,.610437477)
OUT_LEVEL, OUT_WIDTH = -4.08, .80
INLET_Y, OUTLET_Y = -9., 10.
PORT = (-4.65,.85)
GATE_TRAVEL = .49
DOOR_X = 7.5  # Игровой порог над сушей. В центре фасада порог оказался бы над сбросом.


def intake_profile():
    """Вдоль нашей ломаной с шагом не более полуметра, плюс все её вершины."""
    import sys
    from pathlib import Path
    import numpy as np

    city = Path(__file__).resolve().parents[1] / "stadtmodell"
    sys.path.insert(0, str(city))
    from land import Land
    from plan import read_plan

    ground = Land(city / "gelaende.npz", read_plan())
    path = np.array(FEED)
    chain = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    dist = np.union1d(np.arange(0,chain[-1],.5), chain)
    pts = np.column_stack([np.interp(dist, chain, x) for x in path.T])
    start = ground.hoehe(path[:1])[0]
    level = np.interp(dist, [0.,chain[-1]], [start, END_LEVEL])
    return dist, pts, level, ground.hoehe(pts)
