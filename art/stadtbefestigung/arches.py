"""Опорные клинья. Ось Y проходит через стену к середине, X поперёк светового проёма."""
from math import cos, sin, acos, pi
from mesh import Batch, CUT, OAK, STONE, V, Y, frame
from outlet import TOP

SPRING, RADIUS, THICK = 2.85, 1.55, .76
BARREL, BORE = 3.60, 2.16
ARCH = .245
SKEW = 0
DECK_GATE = 6.85


def locus(r,z,t,offset=0):
    """t от -1 до +1 от западной пяты до восточной. Смещение центров задаёт стрелу."""
    arc=acos(offset/(r+offset))*(1-abs(t))
    x=(r+offset)*cos(arc)-offset
    return (x if t>=0 else -x, z+(r+offset)*sin(arc))


def head(b,r,spring,cap,depth,steps,offset=0,key=STONE):
    arc=[locus(r,spring,2*i/steps-1,offset) for i in range(steps+1)]
    b.profile(arc+[(r,cap),(-r,cap)],depth,key)


def ring(b,rad,spring,thick,steps,depth,offset=0,detail=True,shift=0):
    """Радиальный шов по всей глубине. Светлая постель заглублена на 11 мм."""
    def cut(i):
        # Одинаковые пяты и замок, неравная длина остальных дуг.
        return 2*(i+(.135*sin(i*2.7+shift) if i not in (0,steps,steps//2) else 0))/steps-1
    def wedge(t,d,r):
        x,z=locus(r,spring,t,offset)
        return x,d,z
    lo,hi=depth
    rim=[]
    for i in range(steps):
        a,c=cut(i),cut(i+1)
        if not detail:
            b.solid(*[[wedge(t,y,r) for y,r in ((lo,rad),(hi,rad),(hi,rad+thick),(lo,rad+thick))]
                     for t in (a,c)],CUT)
            continue
        rim.extend([a,(a+c)/2])
        face=lo-.002*(i%4)
        b.tone=.83+.19*((i*11+shift*7)%17)/16
        for t,u in ((a+(.00165 if i else 0),(a+c)/2),((a+c)/2,c-(.00165 if i+1<steps else 0))):
            b.solid(*[[wedge(v,y,r) for y,r in ((face,rad),(hi,rad),(hi,rad+thick),(face,rad+thick))]
                     for v in (t,u)],CUT,age=.65)
        # Раствор закрывает щель с обеих сторон и на софите.
        if i:
            b.tone=.69
            b.solid(*[[wedge(t,y,r) for y,r in ((-.004,rad+.004),(hi-.003,rad+.004),
                        (hi-.008,rad+thick),(0,rad+thick))] for t in (a-.0018,a+.0018)],STONE)
    b.tone=None
    return rim+[1.]


def gateway(b,field,lod,bed=.008):
    offset=SKEW if field else 0
    n=(33,14,10)[lod]
    # Зеркальная сторона поля. В локальных осях +X смотрит на запад.
    for sign in (-1,1):
        count=8 if not lod else 4
        for i in range(count):
            z=TOP+(SPRING-TOP)*i/count
            h=TOP+(SPRING-TOP)*(i+1)/count
            l,r=sorted((sign*RADIUS,sign*(RADIUS+ARCH)))
            y=-.014-.003*(i%3)
            if not lod:
                # Стёсанный нос косяка, пятовой камень крупнее.
                bevel=.026 if i else .029
                x=sign*RADIUS
                q=x+sign*ARCH
                line=[(x,THICK),(x,y+bevel),(x+sign*bevel,y),
                      (q-sign*.03,y),(q,y+.026),(q,THICK)]
                def row(height,shrink):
                    return [(u,v+shrink if v<0 else v,height) for u,v in line]
                b.solid(row(z,.005),row(h,0),CUT,age=.72)
            else:
                b.box((l,r),(y,THICK),(z,h),CUT)
    rim=ring(b,RADIUS,SPRING,ARCH,n,(-.012,THICK),offset,not lod)
    if lod:
        head(b,RADIUS+ARCH,SPRING,DECK_GATE-.23,(0,THICK),n,offset)
    else:
        # Та же разбивка, что на внешней кромке венца. Под клином 12 мм постели.
        r=RADIUS+ARCH-.012
        arc=[locus(r,SPRING,t,offset) for t in rim]
        b.profile(arc+[(RADIUS+ARCH,DECK_GATE-.23),(-RADIUS-ARCH,DECK_GATE-.23)],(bed,THICK-.008),STONE)
        for sign in (-1,1):
            x=sign*(RADIUS+ARCH)
            b.box((x-.02,x+.02),(.02,THICK-.02),(SPRING-.02,DECK_GATE-.25),STONE)


def passage(depth,lod,channel=True,asset="Hadertor"):
    """Свод сложен поперечными кольцами шириной 40–47 см. Снизу видны швы и марка клина."""
    b=Batch(asset+'_Vault',asset)
    run=THICK,depth-THICK
    for sign in (-1,1):
        x=sorted((sign*BORE,sign*(BORE+.44)))
        # Освобождаем паз у скошенной боковой кромки крышки канала перед устоем.
        start=-.29 if channel and sign<0 else -1.68
        b.box(x,run,(start,BARREL),STONE)
        if channel and sign<0:
            b.box(x,(run[0],run[1]-.57),(-1.68,start),STONE)
        if not lod:
            from stonework import rubble
            b.mat=frame((sign*BORE,depth/2,0),-sign*pi/2)
            half=depth/2-THICK
            rubble(b,-half,half,-.05,[.32,.22,.11,.235,.13,.19,.265,.116,.34,.122,.22,.11,.245,.21,.128,.26,.23,.14],188+sign)
            b.box((-half,half),(-.072,.022),(BARREL-.15,BARREL),CUT)
            b.mat=frame((0,0,0))
    if lod:
        head(b,BORE,BARREL,DECK_GATE-.23,run,14,key=CUT)
    else:
        n=11
        steps=18
        for row in range(n):
            l,r=[run[0]+(run[1]-run[0])*i/n for i in (row,row+1)]
            # Не допускать клиньев одной ширины вдоль проезда.
            divisions=steps if row%2 else steps+2
            # Проекция по длинной оси сохраняет рисунок на левой и правой половинах свода.
            # Пазуха под маршем сужается выше пяты. Край не пересекает настил.
            def outer(t):
                x,z=locus(BORE+.40,BARREL,t)
                limit=BORE+.038*abs(t)
                if abs(t)==1 or abs(x)<=limit:
                    return x,z
                return x*limit/abs(x),BARREL+(z-BARREL)*limit/abs(x)
            for k in range(divisions):
                a,c=[2*i/divisions-1 for i in (k,k+1)]
                def cross(t):
                    x,z=locus(BORE,BARREL,t)
                    u,h=outer(t)
                    return [(x,l,z),(x,r,z),(u,r,h),(u,l,h)]
                b.tone=.865+.12*((k*7+row*5)%13)/12
                b.soot=.12+.08*(1-abs(a+c)/2)
                b.solid(cross(a),cross(c),CUT,Y,.64+.035*((k+row)%6))
            b.soot=0.
            b.tone=None
            arc=[outer(2*i/divisions-1) for i in range(1,divisions)]
            b.profile(arc+[(2.198,DECK_GATE-.23),(-2.198,DECK_GATE-.23)],(l,r),STONE)
    b.finish()
