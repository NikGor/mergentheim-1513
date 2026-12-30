"""Размеры пробной конструкции в метрах. X к верховью, Y от города, Z вверх."""
from math import atan, cos, sin, radians
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
L = 61.1856
D = 15.3287
BAY = L / 5
AXES = [i * BAY for i in range(6)]
PIER, END = 2.60, 2.60
SPANS = [(a + (END if i == 0 else PIER / 2),
          b - (END if i == 4 else PIER / 2)) for i, (a, b) in enumerate(zip(AXES, AXES[1:]))]
HALF, CLEAR = 1.825, 1.425
SP = -4.55
RING, N = .62, 25
WATER = -5.8215
BED, SOLE = -6.83, -7.46
NOSE, TAIL = 2.15, 1.30
GATE = L + 2.5
SHIFT = .80   # восточнее центра нынешнего прямоугольника, по профилю H16
BENTS = [.38, 4.15, 9.69, D-.38]
OLD_STEG = (55.19558, -243.26526, -.89641)   # Коробка до совмещения с Hadertor.
START_H = (47.23,-238.83)
ANGLE_H = 61.88791
# Договор с водотоком. Контрольная полоса без постройки самого жёлоба.
OUTLET = ((45.,-231.5,-1.57948),(44.056,-239.573,-2.060),(46.171,-243.534,-2.083))
DITCH_IN = (47.9,-245.2,-4.08)
SIDE_STRIP = (-3.15,-.840458,3.65,.60)  # X, начало, конец, полуширина
SITES = {  # центр коробки X, Z плана, поворот её длинной оси в Blender, верх, сдвиг полотна, длина
    'T': (162.18163, -637.5874, 68.30301, -1.52542, SHIFT, L),
    'H': (START_H[0]+D/2*cos(radians(ANGLE_H)), START_H[1]-D/2*sin(radians(ANGLE_H)),
          ANGLE_H, -.89995333, 0, D),
}


@dataclass(frozen=True)
class Crossing:
    asset: str
    gate: str
    replaces: tuple
    half: float
    bents: tuple
    count: int
    rise: float
    # Длина подхода и абсолютные высоты на его внешней кромке слева и справа.
    near: tuple
    far: tuple
    repairs: tuple

    @property
    def length(self):
        return self.bents[-1]+.38


BRIDGES = {
    'H':Crossing('HadertorSteg','hadertor',(4,),2.15,tuple(BENTS),54,0,
                 (1.60,-1.068,-1.074),(1.50,-1.011,-1.013),(25,26)),
    'M':Crossing('Muehlwehrsteg','muehlwehrtor',(1,),2.,(.38,4.87,9.86,14.37),55,.222,
                 (1.30,1.093,1.060),(1.40,1.382,1.327),(7,)),
    'O':Crossing('ObererSteg','oberes-tor',(6,),2.10,(.38,5.32,10.12,15.32),59,.79,
                 (1.55,2.675,2.569),(1.6,3.552,3.433),(42,43,44)),
    'B':Crossing('Burggassensteg','burggassentor',(8,),2.05,(.38,4.88,9.24,13.60,17.62),67,.585,
                 (1.90,2.649,2.743),(1.7,3.358,3.461),(52,)),
}
for key,u,v,angle,h in [('M',-238.497120,8.047103,-151.,1.220),
                         ('O',-10.600,197.,-93.814075,2.820),
                         ('B',235.920471,65.527112,-48.323161,2.865)]:
    length=BRIDGES[key].length
    SITES[key]=(u+length/2*cos(radians(angle)),v-length/2*sin(radians(angle)),angle,h,0,length)

GATE_Z=-.205
EXIT_Z=-.099
GATE_FALL=-.0129
PIVOT=1.4675
LEAF=1.455
HEAD=.066  # выступ головки заклёпки от оси полотна
CHAPEL_EDGE=((3.8362463,61.18694487),(3.47832547,68.57828390))


def map_to_site(k, p):
    x, z, angle, _, shift, length = SITES[k]
    c, s = cos(radians(angle)), sin(radians(angle))
    u, v = p[0] - x, p[1] - z
    return (u*s + v*c - shift, u*c - v*s + length/2)


def site_to_map(k, x, y):
    u, v, angle, _, shift, length = SITES[k]
    c, s = cos(radians(angle)), sin(radians(angle))
    return (u + (x+shift)*s + (y-length/2)*c, v + (x+shift)*c - (y-length/2)*s)


def deck(y, x=0):
    return min(y, L-y)*.012 - abs(x)*.025


def vault(i):
    """Центр окружности (Y,Z), радиус и угловой шаг от левой пяты к замку."""
    a, b = SPANS[i]
    rise = 3.46 if 0 < i < 4 else 3.10
    half = (b-a)/2
    radius = (half**2 + rise**2)/(2*rise)
    return (a+b)/2, SP+rise-radius, radius, 2*atan(rise/half)


def arc(i, extra=0):
    cy, cz, r, angle = vault(i)
    for j in range(N+1):
        t = angle*(2*j/N-1)
        yield cy+(r+extra)*sin(t), cz+(r+extra)*cos(t)


def pile_rows():
    return [-2.26, -1.13, 0, 1.13, 2.26]


def ledge(i):
    return i in (2, 3)


def ramp(k, north):
    if k == 'T':
        return (L,GATE,0,GATE_Z) if north else (-17,0,-2.041,0)
    spec=BRIDGES[k]
    d=spec.length
    a,u,v=spec.far if north else spec.near
    outside=.5*(u+v)-SITES[k][3]
    return (d,d+a,spec.rise,outside) if north else (-a,0,outside,0)
