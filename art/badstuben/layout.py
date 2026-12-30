"""Два адреса. Локальные метры Blender, начало посередине восточного фасада."""
from dataclasses import dataclass
from math import hypot
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))


@dataclass(frozen=True)
class Bath:
    key: str
    plan: str
    place: str
    origin: tuple
    front: tuple  # направление +X в плане, к северному углу
    width: float
    depth: float
    main: tuple   # ось, просвет, пол над общим порогом, пята
    service: tuple
    intake: tuple
    upper: bool

    def world(self, x, y):
        a,b = self.front
        n = hypot(a,b)
        return (self.origin[0]+(x*a+y*b)/n, self.origin[1]+(x*b-y*a)/n)

    @property
    def length(self):
        return self.width if self.upper else self.depth

    @property
    def span(self):
        return self.depth if self.upper else self.width

    @property
    def wall(self):
        return .54 if self.upper else .46

    @property
    def plate(self):
        return 3.52 if self.upper else 2.92

    @property
    def floor(self):
        return self.plate + .20 + .26 + .05

    @property
    def attic(self):
        return self.floor + 2.56 + .26 if self.upper else self.floor-.05

    @property
    def slope(self):
        return 1.32 if self.upper else 1.12

    @property
    def frames(self):
        n = 32 if self.upper else 16
        xs = [round((self.length-.6)*(i/n-.5),6) for i in range(n+1)]
        # Оставить по 220 мм до трубы, не сдвигая несущие рамы через четыре пары.
        for sign in (-1,1):
            xs[self.stack+sign]=round(xs[self.stack]+.68*sign,6)
        return xs

    @property
    def stack(self):
        return 10 if self.upper else 6

    @property
    def stove(self):
        return self.frames[self.stack], 2.14

    def local(self, s,t,z):
        """От первой опорной стены по коньку s, поперёк t. У нижней поворот на 90°."""
        return (s,t,z) if self.upper else (self.span/2-t, self.length/2+s,z)

    def peak(self):
        return self.attic + (self.span/2-.35)*self.slope + .28

    def drain(self):
        """Нижние отметки корыта и съёмной приёмной бочки, местные метры."""
        if self.upper:
            return [(1,5.7,-.02),(-2.65,8.5,-.10),(-2.65,10.36,-.16)]
        return [(-.55,5.45,-.02),(1.8,7.15,-.09),(5.32,7.15,-.17)]

    def windows(self):
        # Ось, чистая ширина, подоконник, перемычка
        if self.upper:
            return [(-8.90,.34,2.24,2.84),(-3.48,.42,2.14,2.93),(-.95,.36,2.14,2.93),
                    (1.85,.44,2.14,2.93),(4.20,.52,1.57,2.56),(8.56,.74,1.57,2.56)]
        return [(-3.62,.45,1.55,2.19),(.03,.38,1.83,2.37),(1.55,.4,1.83,2.37)]

    def room_lines(self):
        # Границы, разрыв для двери, название помещения после перегородки
        if self.upper:
            return [('x',3.3,.54,9.36,2.,3.2,'change'), ('x',-4.,.54,9.36,6.6,7.68,'fire'),
                    ('y',6.9,3.39,10.16,4.02,5.18,'stair')]
        return [('y',3.6,-4.44,4.44,-2.62,-1.45,'steam'),
                ('x',1.04,.46,3.51,2.15,3.11,'fire'),
                ('x',1.04,3.69,9.34,6.9,7.92,'wash')]


UPPER = Bath('Oberbad','obere-badstube','place.barber_surgeon',(-17,167.25,1.4),(1,-22.3),
             21.4,9.9,(6.25,1.36,0.,1.98),(-5.85,1.04,.25,2.33),(-14.48,171),True)
LOWER = Bath('Unterbad','untere-badstube','place.lower_bath',(-37.6,-105.95,-.575),(-.4,-10.7),
             9.8,9.8,(-1.95,1.06,0.,2.05),(3.22,.94,0.,2.09),(-29.554,-102),False)
BATHS = [UPPER, LOWER]
POND_WALK = [(-29.,154.65),(-12.,154.65)]
WAGON = [(-26.47,140.),(-29.47,160.)]
