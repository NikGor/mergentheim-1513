"""Съёмные надстройки на общем настиле. Оси геометрии совпадают с осями воза."""
from math import cos, sin, pi
from mathutils import Vector
from parts import block, cylinder, moved, loft
from spec import DECK, RIDGE, BACK, FRONT


def rod(p,q,r,n=6):
    p,q=Vector(p),Vector(q)
    v=q-p
    return moved(cylinder(r,v.length,n),(p+q)/2,v.to_track_quat('Z','Y').to_matrix())


def rim(t):
    """Периметр в уровне t. В каждом углу единственная стойка."""
    a,b=1.36+.19*t,.370+.237*t
    z=DECK+t*(RIDGE-DECK)
    vs=[]
    for d in (1,-1):
        for j in range(11):
            vs.append(Vector((d*a*(1-2*j/11),d*b,z)))
        for j in range(3):
            vs.append(Vector((-d*a,d*b*(1-2*j/3),z)))
    return vs


def braid(t,index,n=4,edge=False):
    """Единый замкнутый ряд. Соседние прутья обходят одну стойку с разных сторон."""
    loop=rim(t)
    rows=[]
    for j,p in enumerate(loop):
        v=(loop[(j+1)%len(loop)]-p).normalized()+(p-loop[j-1]).normalized()
        normal=Vector((v.y,-v.x,0)).normalized()
        # Угловой выпуск учитывает наклон соседнего пролёта.
        offset=0 if edge else (-1)**(index+j)*(.031 if j%14 in (0,11) else .027)
        r,h=(.029,.025) if edge else (.011,.021)
        rows.append([p+normal*(offset+r*cos(2*pi*k/n))+Vector((0,0,h*sin(2*pi*k/n)))
                     for k in range(n)])
    return loft(rows,True)


def body(kind,level):
    """Шаг сборки, деталь, роль и сетка. level = -1 для разбора, 0…2 для игры."""
    fine=level<=0
    if level<2:
        for sign in (-1,1):
            for i,x in enumerate((BACK,0,FRONT)):
                yield 7,f'Brace_{sign}_{i}','support',rod(
                    (x,sign*.40,.866 if i!=1 else .971),
                    (x,sign*.548,1.411),.030,8 if fine else 4)
            yield 7,f'PoleRail_{sign}','support',rod(
                (-1.669,.590*sign,1.341),(1.669,.590*sign,1.341),.041,9 if fine else 4)
    if kind=='Leiter':
        for sign in (-1,1):
            for end in (0,1):
                y,z,a=(.387,1.109,1.53) if not end else (.682,1.778,1.79)
                yield 8,f'Rack_{sign}_{end}','hub',rod((-a,y*sign,z),(a,y*sign,z),.040,8 if fine else 4)
            for i in range(9 if level<2 else 3):
                x=2*i/(8 if level<2 else 2)-1
                yield 9,f'Rung_{sign}_{i}','board',rod((1.36*x,sign*.387,1.109),
                    (1.55*x,sign*.682,1.778),.027,6 if fine else 3)
        return
    if fine:
        for j,(p,q) in enumerate(zip(rim(0),rim(.986))):
            yield 8,f'Stake_{j:02}','hub',rod(p,q,.0175,7 if level<0 else 4)
        for i in range(22):
            yield 9,f'Weave_{i:02}','spoke',braid(.047+i*.043,i,7 if level<0 else 3)
        for j,t in enumerate((.023,.975)):
            yield 9,f'Lip_{j}','board',braid(t,0,8 if level<0 else 4,True)
    else:
        def panel(t,extra):
            a,b,z=rim(t)[0]
            return [(i*(a+extra),j*(b+extra),z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        yield 9,'Basket','spoke',loft([panel(0,0),panel(1,0),panel(1,-.043),panel(0,-.043)],True)
        if level==1:
            for t in (.04,.51,.958):
                yield 9,'Binding_'+str(t),'board',loft([panel(t,0),panel(t,.02),
                       panel(t+.04,.02),panel(t+.04,0)],True)
            for j,(p,q) in enumerate(zip(rim(0),rim(1))):
                if j%2==0:
                    yield 8,f'Stake_{j:02}','hub',rod(p,q,.025,4)
