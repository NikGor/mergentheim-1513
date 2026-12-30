"""След телеги с поворотной передней осью. Дышло остаётся на месте, лошади выведены."""
from math import sin,cos,pi,atan,tan,ceil
import sys
import numpy as np
import shapely as sh
from shapely import Polygon,LineString,Point
from siteplan import INN,GROOM,COOK,WINGS,HERE,STANDS,DRIVE,BORE,GATE,PASSAGE,BALCONY,STAIR,page

sys.path.insert(0,str(HERE.parent/"geraete"))
from spec import BASE,WIDTH,FRONT_R,REAR_R,FRONT,POLE,EYE,TURN,RIDGE,LENGTH

R=BASE/tan(TURN*pi/180)
PARK=33.70       # задняя ось, в сторону меньших Z
HEAD=atan(2.4/19.)
CHANGE=atan(-.15)
STOP=TURN*pi/180
STEP=.025


def axis_path(dest):
    """Первая дуга, наклонная прямая, вторая дуга и доворот оси на остановках."""
    x0=STANDS[0]-R*(1+sin(HEAD))
    p=(x0,40+(x0-6)*tan(HEAD),HEAD,0.)
    def interpolate(q):
        nonlocal p
        n=ceil(max(abs(a-b)*w for a,b,w in zip(p,q,(1,1,6,4)))/STEP)
        for i in range(1,n+1):
            yield tuple(a+(b-a)*i/n for a,b in zip(p,q))
        p=q
    def arc(stop):
        nonlocal p
        yield from interpolate((*p[:3],-STOP))
        x,z,a,_=p
        n=ceil((a-stop)*R/STEP)
        for h in np.linspace(a,stop,n+1)[1:]:
            p=x+R*(sin(a)-sin(h)),z+R*(cos(h)-cos(a)),h,-STOP
            yield p
        yield from interpolate((*p[:3],0.))
    start=p
    p=(*DRIVE[0],HEAD,0.)
    yield p
    yield from interpolate(start)
    if dest!=STANDS[0]:
        yield from arc(CHANGE)
        dx=dest-STANDS[0]
        yield from interpolate((p[0]+dx,p[1]+dx*tan(CHANGE),CHANGE,0.))
    yield from arc(-pi/2)
    assert abs(p[0]-dest)<1.e-6 and p[1]>=PARK
    yield from interpolate((dest,PARK,-pi/2,0.))


def bodies(poses):
    """Три огибающих по габариту. Кузов и колёса, поворотный ход, дышло вместе с кольцами."""
    x,z,a,b=np.asarray(poses).T
    def rect(x,z,a,l,r,w):
        t=np.array([l,r,r,l,l]);u=np.array([-w,-w,w,w,-w])
        c,s=np.cos(a)[:,None],np.sin(a)[:,None]
        return sh.polygons(np.stack([x[:,None]+c*t-s*u,z[:,None]+s*t+c*u],axis=-1))
    body=rect(x,z,a,-REAR_R,BASE+FRONT_R,WIDTH/2)
    x,z=x+BASE*np.cos(a),z+BASE*np.sin(a)
    return (body,rect(x,z,a+b,-FRONT_R,FRONT_R,WIDTH/2),
            rect(x,z,a+b,0.,POLE+EYE-FRONT,.45))


def hard():
    gap=BORE/2-.075
    return sh.union_all([Polygon(INN.rect(x,y,0,INN.d)) for x,y in
                         ((-INN.r,GATE-gap),(GATE+gap,INN.r))]+
                        [Polygon(w.footprint()) for w in (GROOM,COOK)]+
                        [Polygon(INN.rect(*p)) for p in (STAIR,BALCONY)])


def sweep(detail=False):
    guide=page()
    yard=Polygon(guide["kronenhof"][0][0])
    fixed=hard()
    assert abs(yard.area-459.87)<.01
    print("YARD",round(yard.area,3),"wheelbase",BASE,"R",round(R,3),"length",LENGTH)
    lane=LineString(DRIVE).buffer(PASSAGE/2)
    print("Lane cut by building",round(lane.intersection(fixed).area,4))
    occupied=[]
    values=[]
    for destination in reversed(STANDS):
        poses=list(axis_path(destination))
        shapes=bodies(poses)
        swept=sh.union_all([fixed,*occupied])
        stop=sh.union_all([body[-1] for body in shapes])
        gap=min(sh.distance(arr,swept).min() for arr in shapes)
        # Проверяем участок за выходом из-под дома. Для полосы между домами есть L65.
        overrun=stop.difference(yard).area
        tail=Polygon(guide["kronenhof-wagen"][STANDS.index(destination)][0])
        assert tail.contains(shapes[0][-1])
        env=sh.box(25.31,26.,48.,48.).difference(yard)
        room=min(sh.distance(arr,env).min() for arr in shapes)
        print(f"x={destination:.0f} N={len(poses)} hard={gap:.4f} yard={room:.4f} out={overrun:.4f} noseZ={stop.bounds[1]:.3f}")
        if detail and gap<=.03:
            for i,arr in enumerate(shapes):
                ids=np.flatnonzero(sh.intersects(arr,swept))
                if len(ids):
                    k=ids[0]
                    print(i,k,arr[k].intersection(swept).bounds,poses[k])
        values.append([destination,gap,room,overrun])
        occupied.append(stop)
    return values


if __name__=="__main__":
    sweep(True)
