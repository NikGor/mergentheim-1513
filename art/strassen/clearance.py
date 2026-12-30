"""Общий габарит воза для проверки прямого хода и поворота у ручья."""
from math import atan, atan2, cos, sin, tan, radians, degrees, pi, ceil
import numpy as np
from shapely import polygons, union_all, LineString
from layout import AXIS
from art.geraete import spec as wagon

# Основные размеры общей пробы. Зазоры наружных коробов по art/geraete/turn.py.
STEER = radians(wagon.TURN)
RADIUS = wagon.BASE/tan(STEER)


def direction(a):
    return np.array([cos(a),sin(a)])


def normal(d):
    return np.array([-d[1],d[0]])


def pose(p,heading,angle):
    """Положение задней оси, передней оси, рамы и дышла при вывороте angle."""
    d=direction(heading)
    f=direction(heading+angle)
    front=p+wagon.BASE*d
    def corners(o,v,a,b,r):
        return [o+v*x+normal(v)*y for x,y in [(a,-r),(b,-r),(b,r),(a,r)]]
    boxes=[corners(p,d,-wagon.REAR_R-.006,2.801,wagon.WIDTH/2),
           corners(front,f,-wagon.FRONT_R-.006,wagon.FRONT_R+.006,wagon.WIDTH/2),
           corners(front,f,0,3.314,.48)]
    wheels=[o+sign*wagon.HUB*normal(v) for o,v in ((p,d),(front,f)) for sign in (-1,1)]
    return boxes,wheels


def envelope(poses):
    shapes,centers=zip(*poses)
    vertices=np.array(shapes).reshape((-1,4,2))
    hull=union_all(polygons(vertices))
    lines=[LineString(s) for s in np.array(centers).transpose((1,0,2))]
    return hull,lines


def corner(start,side=-1,raw=False):
    """Поворот на 90°. Центр вращения на продолжении задней оси."""
    p=np.array([start,70.25])
    poses=[pose(p,0,a) for a in np.linspace(0,side*STEER,21)]
    for a in np.linspace(0,pi/2,181):
        q=p+RADIUS*np.array([sin(a),side*(1-cos(a))])
        poses.append(pose(q,side*a,side*STEER))
    poses.extend(pose(q,side*pi/2,a) for a in np.linspace(side*STEER,0,21))
    return poses if raw else envelope(poses)


def straight(raw=False):
    """Вписать дуги по 14 м в ломаную Ochsengasse и выпрямить на первом мостке."""
    path=np.array([*AXIS,(5.,70.25)],float)
    radius=14.
    p=path[0].copy()
    route=[]
    for i,pt in enumerate(path[1:],1):
        a=atan2(*(pt-p)[::-1])
        bend=0.
        if i<len(path)-1:
            bend=atan2(*(path[i+1]-pt)[::-1])-a
        t=radius*tan(abs(bend)/2)
        d=direction(a)
        end=pt-t*d
        for q in np.linspace(p,end,1+ceil(np.linalg.norm(end-p)/.05)):
            if q[0]>=-94.0:
                route.append(pose(q,a,0))
        if not bend:
            break
        sign=np.sign(bend)
        theta=sign*atan(wagon.BASE/radius)
        center=end+sign*radius*normal(d)
        route.extend(pose(end,a,w) for w in np.linspace(0,theta,16))
        for b in np.linspace(a,a+bend,1+ceil(abs(bend)*radius/.05)):
            p=center-sign*radius*normal(direction(b))
            route.append(pose(p,b,theta))
        route.extend(pose(p,b,w) for w in np.linspace(theta,0,16))
    print('poses',len(route),'max steering on lane',round(degrees(atan(wagon.BASE/radius)),3))
    return route if raw else envelope(route)


def pond_lane(raw=False):
    """Траектория западнее Wette с выходом вдоль стены Верхней бани."""
    from layout import OUTLINES
    from water import WETTE
    from shapely import Polygon
    a,b=np.asarray(POND_WAY)
    v=b-a
    poses=[pose(a+v*f,atan2(v[1],v[0]),0) for f in np.linspace(0,1,411)]
    hull,wheels=envelope(poses)
    banks=[Polygon(OUTLINES['block-16']),Polygon(WETTE).buffer(.72),Polygon(OUTLINES['obere-badstube'])]
    corridor=LineString(POND_WAY)
    width=min(corridor.distance(bank) for bank in banks)*2.
    print('Wette straight corridor m',round(width,4))
    assert width>=3.65
    margins=[hull.distance(bank) for bank in banks]
    print('Wette wagon to block, wet edge, bath',np.round(margins,4))
    assert min(margins)>.35
    return poses if raw else (hull,wheels)


POND_WAY=[[-26.47,140.],[-29.47,160.]]
