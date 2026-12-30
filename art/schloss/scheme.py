"""Размеры учебного участка. Локальные x вправо от ворот, y в проезд, h вверх."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CITY = HERE.parent / "stadtmodell"
# У макета есть собственный audit.py. Не затеняем им проверку замка.
sys.path.insert(1, str(CITY))
from land import Land, versatz
from plan import read_plan

PLAN = read_plan()
SITE = Land(CITY / "gelaende.npz", PLAN)
BY_ID = {o["id"]: o["subs"][0][0] for layer in PLAN.values() for o in layer if o["id"] and o["subs"]}
MOAT, HALF = SITE.burg
LEVEL = float(SITE.boden([MOAT.mean(axis=0)])[0])
WATER = SITE.burg_pegel - LEVEL
BED = -6.25
b = np.array(BY_ID["burgbruecke"])
BASE = np.array([150.5,-27.])
DY = np.array([4.,-1.])/np.sqrt(17)
# Ортоснимок смещает ось на 15 м к югу по фасаду. Все внешние точки
# остаются в координатах исходной карты. Начало местных осей следует за порогом.
DX = np.array([-DY[1], DY[0]])
OFFSET = 15.
END = BASE+31*DY+OFFSET*DX
START = END-24*DY
BASIS = np.array([DX, DY])
ORIGIN = END
APPROACH = -.57  # верх насыпи у конца поворота, подход поднимается до неё

def old(p):
    return np.asarray(p)-[OFFSET,0.]


def local(p):
    return (np.asarray(p)-ORIGIN) @ BASIS.T


def city(p):
    return np.asarray(p) @ BASIS + ORIGIN


def strip(a, b, w):
    a, b = np.array(a), np.array(b)
    d = (b-a) / np.linalg.norm(b-a)
    t = np.array([-d[1], d[0]])*w/2
    return np.array([a-t, b-t, b+t, a+t])


def rect(x, y, X, Y):
    return [(x,y), (X,y), (X,Y), (x,Y)]


def path(name):
    return local(BY_ID[name])


def bank(k):
    return local(versatz(MOAT, -k, True))


# Пять направлений обхода. У восточного выступа отдельное место под хор.
ISLAND = list(map(tuple,old([(-26,0),(39.6,0),(39.6,21),(19,64),(0,68),(0,73),(-9,73),(-9,64),
          (-14,61),(-19,46),(-29,33),(-31,20),(-26,8)])))
BERG = (-25,28)
RADIUS = 4.75
TOWER = rect(-4.6,0,4.6,11.6)
HALL = rect(4.6,0,24.6,11.6)
WEST = rect(-41,0,-4.6,11.6)
SOUTH = [(10.45,11.6),(24.6,11.6),(24.6,21),(14.6,43),(1.2,43),(10.45,21)]
# В юго-восточном углу сохраняется стена до пристройки 1599–1605.
RETURN = [(24.6,21),(14.6,43),(4,64),(-15,68)]

NORTH = old([(-26,11.6),(-31,20),(-29,33),(-19,46),(-13,40),(-20,30),(-21,21),(-16,11.6)])
CHAPEL = [rect(-9,43,0,63), rect(-8.5,63,-.5,73),rect(-13.5,43,-9,61)]
CHURCH = [old(q) for q in CHAPEL]
WALLS = [RETURN[1:], ISLAND[7:9]]
CHAPTER = old([(-19,46),(-14,61),(-13.5,61),(-13.5,43),(-9,43),(-13,40)])
BARNS = [path(f"wirtschaft-{i}") for i in (1,2,3)]
SECTIONS = (.015,13.61)
PIERS = (-13.3,-9.0,-4.7)
GARDEROBES = (7.4,21.8)
ARCADE = (12.94,13.87,15.33,16.26)
SLITS = (6.6,9.6,12.6,16.6,19.6,22.6)
JOISTS = tuple(np.linspace(5.66,23.54,23))
WALL_HEAD = 8.6
RIDGE = 15.7
WATCH = 19.2
TIP = 25.8
FORECOURT = path("aeusserer-schlosshof")
GATE = path("schlosstor")
GATE_FLOOR = float(SITE.boden(city(GATE.mean(0)))[0]) - LEVEL


if __name__ == "__main__":
    print("Вход в координатах плана", ORIGIN, "оси", BASIS)
    print("Порог, вода от рынка", LEVEL, WATER+LEVEL, "от порога", WATER)
    print("Контур перехода", local(b), "центр башни", city((0,5.8)))
    print("Смещение башни", city((0,5.8))-[188,-34], "длина продолжения", np.linalg.norm(END-ORIGIN))
    print("Внешние ворота", city(GATE.mean(0)), GATE_FLOOR)
    print("Высота берега у начала", APPROACH)
    print("Линия воды на сечениях")
    for x in SECTIONS:
        for a,b in zip(bank(11.8),np.roll(bank(11.8),-1,axis=0)):
            if min(a[0],b[0]) <= x < max(a[0],b[0]):
                print(x,a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]))

# Через ворота Vorburg поворачиваем вдоль берега. Линия и датировка хода — C.
SHIELD = [local((154.01992,-75.14205)),(-43.8,-22.3),(-31.4,-24.4),(-25.8,-27.5),
          (-18.5,-40.5),(-10,-42.8),(4.5,-42.8),(18.2,-26),(24.5,-20.4),
          (46,-17.5),(56,-13.7),local((200,18.5))]
SHIELD = [SHIELD[0],*old(SHIELD[1:-1]),SHIELD[-1]]
APPROACH_ROUTE = [(-49.95,-32),(-49.85,-17)]
APPROACH_ROUTE += [(-45.95-3.90*np.cos(t),-11.2+3.90*np.sin(t)) for t in np.linspace(0,np.pi,19)]
APPROACH_ROUTE += [(-41.5,-14),(-40,-17.6),(-37,-19.5),(-27,-22.3),(-22.8,-26.2),
                   (-17,-34.5),(-13,-37)]
# Дуга с касательной от предыдущей прямой до насыпи. По полному кузову
# проверяем и боковины у щек, и отступ от боевого хода.
APPROACH_ROUTE[-1]=(-10.,-36.)
APPROACH_ROUTE=old(APPROACH_ROUTE).tolist()
TURN=np.array([-5.,-24.])
ray=APPROACH_ROUTE[-1]-TURN
start_angle=np.arctan2(ray[1],ray[0])+np.arccos(5/np.linalg.norm(ray))
APPROACH_ROUTE += [(TURN+5*np.array([np.cos(t),np.sin(t)])).tolist()
                   for t in np.linspace(start_angle,0,16)]
APPROACH_ROUTE += [(0,-17.6),(0,0),(0,17)]
EAST_AT = local((345.51,-79.86))
EAST_DIR = np.array([-3,108]) @ BASIS.T / np.hypot(3,108)
EAST_OUT = np.array([-EAST_DIR[1],EAST_DIR[0]])
EAST_Z = float(SITE.boden(city(EAST_AT))[0])-LEVEL
CITY_IN = np.array([.966786,-.255588]) @ BASIS.T
CITY_IN /= np.linalg.norm(CITY_IN)
CITY_X = np.array([CITY_IN[1],-CITY_IN[0]])
CITY_AT = local((153,-79))
GATE = np.array([CITY_AT+CITY_X*x+CITY_IN*y for x,y in rect(-3.99049,-4.53055,3.99049,4.53055)])
OUTER = [local([(150,-178),(178,-153.5),(273,-216.5),(291,-225.5),(348,-169.5),(345.604406,-83.258689)]),
         local([(345.415594,-76.461311),(345,-61.5),(350,-19.5),(298,23.5),(248,58.5),(236.70569,58.13379)]),
         local([(200,18.5),(230.58037,54.35284)]), np.array(SHIELD)]
CUTS = [(None,EAST_OUT),(EAST_OUT,[.664929,.746907] @ BASIS.T),
        (None,[.746907,-.664929] @ BASIS.T),(CITY_IN,None)]
AXIS = (0.,-.22,0.)
# Уклон от ворот к сборному лотку на востоке, без уступа на пороге.
def court(p):
    return -.006*np.maximum(0,np.asarray(p)[...,1]-11.6)


def unit(a):
    return np.asarray(a)/np.linalg.norm(a)


def mitres(line, start=None, end=None):
    """Поперечники до угла. Знаки обеспечивают единый обход полосы."""
    n = np.asarray([unit([-d[1],d[0]]) for d in np.diff(line,axis=0)])
    cuts = [n[0] if start is None else start]
    cuts.extend(a+b for a,b in zip(n,n[1:]))
    cuts.append(n[-1] if end is None else end)
    return np.array([a/(a @ b) for a,b in zip(cuts,[*n,n[-1]])])


common=unit(OUTER[3][-1]-OUTER[3][-2])+unit(OUTER[2][1]-OUTER[2][0])
joint=np.array([-common[1], common[0]])
CUTS[3]=(CITY_IN,joint)
CUTS[2]=(joint,CUTS[2][1])
SEAMS=[mitres(line,*pair) for line,pair in zip(OUTER,CUTS)]
# Западный порог мостка на наружной щеке ворот. Продолжение до сухого берега.
FOOT_END=float(SITE.boden(city(EAST_AT+EAST_OUT*22))[0])-LEVEL
EXTRA=[local(rect(211,-141,225,-133)),local(rect(239,-125,259,-118))]
def land_ring():
    b=bank(13)
    # Обойти насыпь вместе с плечами. Узлы на оси подхода выравниваем в натуре.
    def at(x):
        for a,c in zip(b[10:12],b[11:13]):
            if c[0] <= x <= a[0]:
                return [x,a[1]+(c[1]-a[1])*(x-a[0])/(c[0]-a[0])]
        raise ValueError(x)
    # Полоса перед поворотом тоже входит в вырез. Её границу возвращаем на
    # существующий город, чтобы выйти из поворота без поперечной ступени.
    return np.array([*b[:11],at(3.55),[3.55,-25.1],[-3.4,-32.5],[-14,-35.6],
                     [-14,-18.7],at(-14),*b[12:]])
