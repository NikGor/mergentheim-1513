"""Опорные точки, метры плана (x к востоку, z к югу). Все координаты C."""
from math import dist

INLET = [(-10.6, 197), (-10.497, 195.453), (-10, 190.5), (-9.25, 182)]
WEST = [INLET[-1], (-14, 178), (-14, 156), (-19, 132), (-19, 100),
        (-16, 80), (-16, 51), (-13, 20), (-14, 0), (-15, -17), (-30, -40),
        (-35.6, -59), (-37, -78), (-31, -95), (-26, -113), (-19, -143)]
EAST = [INLET[-1], (-4.5, 179), (-4.05, 144), (3.15, 127), (6, 102),
        (7.6, 80), (7.6, 51), (12.5, 35), (17, 3), (16, -14), (18, -43),
        (20, -60), (25, -85), (24, -106), (26, -120), (20, -125),
        (15, -128), (-9, -140), WEST[-1]]
STEG_NEAR = (47.23, -238.83)
STEG_FAR = (54.45285, -252.35033)
OUTLET = [WEST[-1], (-19, -173), (-12, -184), (7, -192), (23, -202.5),
          (35, -215), (43, -225), (45, -231.5), (44.056, -239.573), (46.171, -243.534)]
ROUTES = [INLET, WEST, EAST, OUTLET]
HALF = .30
CHEEK = .18
BOARD = .10
DEPTH = .36
MIN_FALL = .0015
GATE = (45, -231.5)
APSE = [(16.99, -65.1), (19.45, -69.7), (19.45, -74.7), (19.52, -85.7)]
# Открытые грязные лотки с глухими приёмниками до поперечной улицы.
# Ни соединения с ручьём, ни постулированной сети подземных труб.
DRAINS = [
    [(-17.5, 51), (-16.45, 40), (-15.65, 32)],
    [(-1.85, 51), (-1.85, 38), (-1.95, 20), (-2.05, 0), (-3.15, -17)],
    [(9.05, 51), (10.91, 45), (14.03, 35), (15.8, 22), (17.91, 7)]
]


def drain_profiles(land):
    """Три отдельные линии дна. Непрерывный спуск, даже если на рельефе бугор."""
    for pts,delta in zip(DRAINS, [.117,.097,.067]):
        h = land.boden(pts) - .11
        h[0] = datum(51) - delta
        for i, (a,b) in enumerate(zip(pts,pts[1:]),1):
            h[i] = min(h[i], h[i-1] - .003*dist(a,b))
        yield h


def datum(z):
    """Отметка подхода на рынке. Ноль по Land.null."""
    return .335 + .00575 * (z - 70.25)


def profiles(land):
    """Углублять дно по ходу воды, обе ветви с общим бьефом у слияния."""
    def bed(points, start=None):
        h = land.boden(points) - .348
        if start is not None:
            h[0] = start
        for i, (a, b) in enumerate(zip(points, points[1:]), start=1):
            if b[1] in (51, 80):
                h[i] = datum(b[1]) - .348
            h[i] = min(h[i], h[i - 1] - MIN_FALL * dist(a, b))
        return h
    inlet = bed(INLET, 2.348726)
    inlet[1] = 2.260
    west = bed(WEST, inlet[-1])
    east = bed(EAST, inlet[-1])
    west[-1] = east[-1] = min(west[-1], east[-1])
    outlet = bed(OUTLET, west[-1])
    outlet[-2:] = [-2.060, -2.083]
    return [inlet, west, east, outlet]


def station_vectors(path, successor=None):
    """В плане концы перпендикулярны оси, стыки идут по биссектрисе."""
    import numpy as np
    v = np.diff(np.asarray([*path, successor] if successor else path), axis=0)
    v /= np.linalg.norm(v, axis=1)[:,None]
    for i, p in enumerate(path):
        a,b = v[max(i-1,0)], v[min(i,len(v)-1)]
        m = (a+b)/(1+a@b)
        yield np.array([-m[1],m[0]])


def outlets(land):
    import numpy as np
    """От входного торца до внутренней стороны ворот и от города до жёлоба."""
    for k,i,name in [(0,0,'UpperGate'),(3,-4,'HaderGate')]:
        route = ROUTES[k][i:]
        h = profiles(land)[k][i:]
        ends = list(station_vectors(route, (47.9,-245.2) if k else None))
        if not k:
            ends[0]=ends[1]=(np.array([21.,1.4])/np.hypot(21,1.4))
        for a,b,l,r,x,y in zip(route,route[1:],h,h[1:],ends,ends[1:]):
            yield name, a, b, l, r, x, y

# Договор с gruen. Верх воды принадлежит саду. Здесь выемка и два чистых лотка.
WETTE = [(-24.3,143.4), (-19.,142.8), (-17.9,146.), (-17.6,152.4),
         (-20.4,153.4), (-24.2,152.6), (-24.9,148.2)]
WETTE_H = .875
WETTE_FLOOR = .315
# X, Z, h дна. Закрытые подвод и отвод до западной щеки. Съёмная крышка.
WETTE_IN = [(-14.625,153.,.842), (-15.36,152.75,.835), (-17.62,151.973333333,.808)]
WETTE_OUT = [(-19.,142.8,.875), (-18.26,142.02,.826), (-16.916666667,142.,.792)]
WETTE_HALF = .135
