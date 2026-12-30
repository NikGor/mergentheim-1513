"""Пересечение лотка strassen с полевой пятой. Только устои, клинья и съёмная решётка."""
from math import hypot, atan2, sqrt
from setting import DEPTH, FIELD, GRADE, gate_point
from mesh import Batch, CUT, STONE, IRON, V, frame

# Створы и высоты по 03_Water, проверяются по живой трассе при сдаче.
STATIONS = [(43.,-225.), (45.,-231.5), (44.056,-239.573), (46.171,-243.534)]
LEVELS = [-1.569275055,-1.579476157,-2.060,-2.083]
WIDTH=.74
SPRING=-.398
RISE=.157
R=(WIDTH**2+RISE**2)/(2*RISE)
TOP=-.095  # ниже колеи у полевого устья


def transverse():
    p=[V(gate_point(*v)) for v in STATIONS]
    a,b,c=[(v-u).normalized() for u,v in zip(p,p[1:])]
    return [V((u.y+v.y,-u.x-v.x))/(1+u.dot(v)) for u,v in ((a,b),(b,c))]


def section(y,offset):
    (x,u),(z,v)=[V(gate_point(*k))+offset*n for k,n in zip(STATIONS[1:3],transverse())]
    t=(y-u)/(v-u)
    return x+(z-x)*t, LEVELS[1]*(1-t)+LEVELS[2]*t-GRADE


def ceiling(x):
    return SPRING+RISE-R+sqrt(R**2-x*x)


def bridge(b, lod):
    run=(DEPTH-.76,DEPTH)
    centers=[section(y,0)[0] for y in run]
    n = 11 if not lod else 5
    def shape(c,y,q,extra):
        u=q*(WIDTH+.113*extra)
        return c+u,y,TOP if extra else ceiling(u)
    # Уступы срезаны по постели крайних клиньев. Под пятой нет сплошной подушки поперёк воды.
    for sign,outer in ((-1,-3.20),(1,-.60)):
        def pier(c,y):
            x=c+sign*WIDTH
            return [(outer,y,-1.68),(x,y,-1.68),shape(c,y,sign,0),shape(c,y,sign,1),(outer,y,TOP)]
        b.solid(*(pier(c,y) for c,y in zip(centers,run)),STONE)
    for i in range(n):
        def stone(c,y):
            return [shape(c,y,2*(i+k)/n-1,t) for k,t in ((0,0),(1,0),(1,1),(0,1))]
        b.tone=.92+.11*(i%4)/3
        b.solid(*(stone(c,y) for c,y in zip(centers,run)),CUT)
    b.tone=None


def grille(b):
    h=LEVELS[1]-GRADE
    normal=transverse()[0].normalized()
    b.mat=frame((0,DEPTH-FIELD,h),atan2(normal.y,normal.x))
    # Две крайние поперечины сидят в боковых пазах. 8 мм запаса у дна и доски.
    for z in (.018,.242):
        b.rod((-.339,0,z),(.339,0,z),.010,IRON,8)
    for i in range(6):
        x=(i-2.5)*.094
        b.rod((x,0,.018),(x,0,.242),.010,IRON,8)
    b.mat=frame((0,0,0))


def confirm():
    errors=[]
    for j in range(77):
        y=DEPTH-.76+j*.01
        center=section(y,0)[0]
        for k in range(-48,49):
            x,h=section(y,.01*k)
            # Учитываем плоскую хорду каждого клина с запасом на самый грубый уровень.
            sag=R-sqrt(R**2-(WIDTH/5)**2)
            errors.append(ceiling(x-center)-sag-h-.36)
    assert min(errors)>.012, min(errors)
    print(f'Лоток под пятой, {len(errors)} точек, от крышки до свода ≥ {min(errors)*1000:.1f} мм')

