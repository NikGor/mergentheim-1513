"""Размеры и контуры элементов. Метры, X вдоль рынка на юг, Y от рынка, Z вверх."""
from dataclasses import dataclass
from math import hypot

# Центры пола из Stadtmodell.blend в координатах плана, поворот его длинной оси.
SITES = {
    # X, Z, угол в плане, глубина, фасад, карниз, конёк, пол
    "altes-rathaus": (31.01252244, -19.61309792, .015956, 18.75, 15., 8., 17., .079368),
    "markt-4": (-26.005236, -10.462181, -.107428, 17.304565, 11.334281, 8.8, 17.300711, -.012431),
    "markt-8": (-24.765608, 12.703454, -.052583, 19.367929, 8.987561, 8.8, 15.540672, .131361),
}
X = (-7.16, -2.40, 2.40, 7.16)
D = SITES["altes-rathaus"][3]
JOISTS = [round(.34 + (D-.68) * i / 36, 7) for i in range(37)]
Y = JOISTS[::9]
MARCH, WIDTH = -4.78, 1.48        # ось лестницы и просвет между боковыми балками
EDGE = JOISTS[5] + .10
TOP = JOISTS[14] - .10           # у передней грани целой балки
RUN, RISE = .28, .20
BOTTOM = TOP - 19 * RUN
SLOPE = 1.2
RIDGE = 17.
INNER = RIDGE - .32              # нижняя плоскость стропильной ноги при x=0

GROUPS = (
    "Footings", "Hall", "Girders", "Floor", "Stair", "Council",
    "Ties", "LowerStools", "UpperStools", "Rafters", "Scaffold",
)
# Цвет служит только для разбора. Порядок задаётся группой, назначение цветом.
COLORS = dict(base="#75888e", stone="#acb9ba", girder="#994724", timber="#bf7640",
              brace="#20746d", stair="#c6472f", tie="#986542", roof="#3b637b",
              lift="#657d3d")
# Разнесение для параллельной проекции, в метрах. Подмости только на втором виде.
OFFSETS = ((0, 0, 0), (0, 0, 6.5), (0, 0, 13), (0, 0, 19.5), (-9, -5, 14.5),
           (0, 0, 26), (0, 0, 32.5), (0, 0, 39), (0, 0, 46), (0, 0, 53), (13, 0, 6.5))


@dataclass
class Part:
    key: str
    group: int
    role: str
    vertices: list
    faces: list


def prism(key, group, role, axis, low, high, outline):
    """Выдавить сечение YZ, XZ или XY по оставшейся оси. Торцы остаются плоскими."""
    assert high > low, key
    n = len(outline)
    area = sum(p[0]*q[1] - p[1]*q[0] for p, q in zip(outline, outline[1:] + outline[:1]))
    assert abs(area) > 1e-8, key
    if (area < 0) != (axis == 1):
        outline = list(reversed(outline))
    vertices = [p[:axis] + (a,) + p[axis:] for a in (low, high) for p in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces.extend((i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n))
    return Part(key, group, role, vertices, faces)


def box(key, g, role, x1, x2, y1, y2, z1, z2):
    assert x1 < x2 and y1 < y2, key
    return prism(key, g, role, 2, z1, z2, [(x1,y1),(x2,y1),(x2,y2),(x1,y2)])


def post(key, g, role, x, y, d, z1, z2):
    return box(key,g,role,x-d/2,x+d/2,y-d/2,y+d/2,z1,z2)


def knee(key, g, axis, center, edge, beam, dx, dz, size=.14):
    """Концы по щеке столба и плоскости балки вместо пересечения двух параллелепипедов."""
    s = .5 * size * hypot(dx, dz) / abs(dz)
    t = s * dz / dx
    return prism(key, g, "brace" if g != 11 else "lift", axis, center-size/2, center+size/2,
                 [(edge,beam+dz+t), (edge+dx+s,beam), (edge+dx-s,beam), (edge,beam+dz-t)])


def hall():
    # Север и тыл. Открытый фронт и продольная галерея опираются на отдельные столбы.
    yield box("NorthStrip",1,"base",-7.5,-6.82,0,D,-1.55,0)
    yield box("RearStrip",1,"base",-6.82,7.5,D-.68,D,-1.55,0)
    yield box("NorthWall",2,"stone",-7.5,-6.82,0,D,0,3.02)
    yield box("RearWall",2,"stone",-6.82,7.5,D-.68,D,0,3.02)
    for i,x in enumerate(X):
        for j,y in enumerate(Y):
            k = f"{i}_{j}"
            if i and j < 4:
                yield post("Pad_"+k,1,"base",x,y,.94,-1.55,0)
                if j==0 or i==3:
                    # Шесть уличных столбов. Небольшой скос ребра без базы и капители.
                    q = [(x+dx,y+dy) for dx,dy in ((-.315,-.28),(-.28,-.315),(.28,-.315),
                         (.315,-.28),(.315,.28),(.28,.315),(-.28,.315),(-.315,.28))]
                    yield prism("Pier_"+k,2,"stone",2,0,2.82,q)
                else:
                    yield post("Plinth_"+k,2,"stone",x,y,.64,0,.38)
                    yield post("Pier_"+k,2,"timber",x,y,.40,.38,2.82)
                yield box("Cap_"+k,3,"timber",x-.33,x+.33,max(0,y-.45),min(D,y+.45),2.82,3.02)
            lo,hi = max(0,y-.83), min(D,y+.83)
            yield prism("Saddle_"+k,3,"timber",0,x-.25,x+.25,
                        [(lo+.14,3.02),(hi-.14,3.02),(hi,3.20),(lo,3.20)])
        for j,(a,b) in enumerate([(0,D/2),(D/2,D)]):
            yield box(f"Summer_{i}_{j}",3,"girder",x-.19,x+.19,a,b,3.20,3.62)


def floor():
    left, right = MARCH-WIDTH/2, MARCH+WIDTH/2
    for i,y in enumerate(JOISTS):
        if 5 < i < 14:
            intervals = [(-7.32,left-.18),(right+.18,7.32)]
        else:
            intervals = [(-7.32,7.32)]
        for j,(a,b) in enumerate(intervals):
            half = .19 if i in (9,18,27) else .10
            yield box(f"Joist_{i:02}_{j}",4,"timber",a,b,y-half,y+half,3.62,3.95)
    for i,x in enumerate([left-.09,right+.09]):
        yield box(f"Trimmer_{i}",4,"girder",x-.09,x+.09,EDGE,TOP,3.62,3.95)
        # Постель под концами и в середине обрамления. Столбики вне габарита марша.
        sign = -1 if i==0 else 1
        for n,y in enumerate((EDGE+.09,Y[1],TOP-.09)):
            k = f"{i}_{n}"
            yield post("TrimmerBase_"+k,1,"base",x,y,.21,-1.55,0.)
            yield post("TrimmerStone_"+k,2,"stone",x,y,.21,0,.21)
            yield post("TrimmerStand_"+k,3,"timber",x,y,.18,.21,3.38)
        yield box(f"TrimmerSeat_{i}",3,"girder",x-.09+min(0,.1*sign),x+.09+max(0,.1*sign),
                  EDGE-.10,TOP+.10,3.38,3.62)
    yield box("StairFoot",1,"stone",left,right,BOTTOM,BOTTOM+.42,-.45,0)
    yield box("StairHead",4,"girder",left,right,TOP-.18,TOP,3.35,3.555)
    for i,x in enumerate((left+.12,right-.12)):
        yield post(f"HeadStone_{i}",1,"base",x,TOP-.09,.21,-.54,0.)
        yield post(f"HeadStand_{i}",4,"timber",x,TOP-.09,.16,0,3.35)
    # Верхние торцы тетив примыкают к поперечной балке. Ступени встают на вырезы.
    z = lambda i: (i+1)*RISE-.055
    line = []
    for i in range(19):
        a,b = BOTTOM+i*RUN,BOTTOM+(i+1)*RUN
        line.extend([(a,z(i)),(b,z(i))])
        yield box(f"Step_{i+1:02}",5,"stair",left+.025,right-.025,a,b,z(i),z(i)+.055)
    line += [(TOP,3.555),(TOP-.18,3.555),(BOTTOM+(.19+RISE-z(0))*RUN/RISE,0),(BOTTOM,0)]
    for i,x in enumerate([left+.07,right-.17]):
        yield prism(f"Stringer_{i}",5,"stair",0,x,x+.10,line)
    yield box("Landing",5,"stair",left-.18,right+.18,TOP,TOP+.20,3.95,4.0)


def council_stock():
    for i,x in enumerate(X):
        for j,y in enumerate(Y):
            k = f"{i}_{j}"
            if i in (1,2) and j not in (0,4):
                yield post("Foot_"+k,6,"timber",x,y,.38,3.95,4.18)
            yield post("Post_"+k,6,"timber",x,y,.28,4.18,7.36)
            for s in (-1,1):
                if 0 <= j+s <= 4:
                    yield knee(f"LongHead_{k}_{s}",6,0,x,y+s*.14,7.36,s*.76,-.66,.16)
                    if i in (0,3):
                        yield knee(f"LongFoot_{k}_{s}",6,0,x,y+s*.14,4.18,s*.87,.82)
        for j,(a,b) in enumerate([(0,D/2),(D/2,D)]):
            if i in (0,3):
                yield box(f"Sill_{i}_{j}",6,"girder",x-.16,x+.16,a,b,3.95,4.18)
            yield box(f"Plate_{i}_{j}",6,"girder",x-.16,x+.16,a,b,7.36,7.68)
        if i in (0,3):
            for j,(a,b) in enumerate(zip(Y,Y[1:])):
                m = (a+b)/2
                yield post(f"SideStud_{i}_{j}",6,"timber",x,m,.18,4.18,7.36)
                for n,(u,v) in enumerate([(a+.14,m-.09),(m+.09,b-.14)]):
                    yield box(f"SideRail_{i}_{j}_{n}",6,"timber",x-.08,x+.08,u,v,5.13,5.29)
    for j in (1,2,3):
        y = Y[j]
        for i,(a,b) in enumerate(zip(X,X[1:])):
            yield box(f"CrossPlate_{i}_{j}",6,"girder",a+.14,b-.14,y-.15,y+.15,7.08,7.36)
            for n,(edge,sign) in enumerate(((a+.14,1),(b-.14,-1))):
                yield knee(f"MidBrace_{i}_{j}_{n}",6,1,y,edge,7.08,sign*.77,-.73)
    for j in (0,4):
        y = Y[j]
        for i,(a,b) in enumerate(zip(X,X[1:])):
            m = (a+b)/2
            yield box(f"CrossSill_{i}_{j}",6,"girder",
                      a+(.16 if i==0 else 0),b-(.16 if i==2 else 0),y-.16,y+.16,3.95,4.18)
            yield box(f"CrossPlate_{i}_{j}",6,"girder",a+.14,b-.14,y-.15,y+.15,7.08,7.36)
            yield post(f"Stud_{i}_{j}",6,"timber",m,y,.18,4.18,7.08)
            for n,(u,v) in enumerate([(a+.14,m-.09),(m+.09,b-.14)]):
                yield box(f"Rail_{i}_{j}_{n}",6,"timber",u,v,y-.08,y+.08,5.13,5.29)
                s = 1 if n==0 else -1
                edge = u if n==0 else v
                yield knee(f"EndHead_{i}_{j}_{n}",6,1,y,edge,7.08,s*.48,-.435)
                yield knee(f"EndFoot_{i}_{j}_{n}",6,1,y,edge,4.18,s*.77,.74)


def council():
    """Снаружи рама зала заканчивается на X ±7,32 и Y 0,18 от торца.
    Положение щёк основных стоек сохраняет врубки поперечных брусьев.
    """
    from infill import through
    for p in council_stock():
        key,i,j,*_=p.key.split("_")
        i,j=int(i),int(j)
        if key=="Post":
            if i in (0,3):
                x=X[i]
                through(p,0,x-(.16 if i==0 else .14),x+(.16 if i==3 else .14))
            if j in (0,4):
                y=Y[j]
                through(p,1,y-(.16 if j==0 else .14),y+(.16 if j==4 else .14))
        if key in ("SideRail","SideStud","LongFoot","LongHead") and i in (0,3):
            x=X[i]
            through(p,0,x-.16 if i==0 else x-.06,x+.16 if i==3 else x+.06)
        if key in ("Stud","EndHead","EndFoot","Rail","CrossPlate") and j in (0,4):
            y=Y[j]
            through(p,1,y-.16 if j==0 else y-.06,y+.16 if j==4 else y+.06)
        yield p


def roof():
    for n,y in enumerate(JOISTS):
        # Две постели глубиной 60 мм с наружным упором. За каждой остаётся 190 мм дерева.
        heel=(INNER-7.94)/SLOPE
        shoulders=[(7.69,8),(7.5,8),(7.5,7.94),(heel,7.94),((INNER-8.)/SLOPE,8.)]
        shape=[(-7.69,7.68),(7.69,7.68)]+shoulders+[(-x,z) for x,z in reversed(shoulders)]
        yield prism(f"Tie_{n:02}",7,"tie",1,y-.11,y+.11,shape)
        for s in (-1,1):
            # Нижняя плоскость даёт площадку на конце затяжки. Конёк подрезан отвесно.
            shape = [(s*7.5,7.94),(s*7.5,8),(0,RIDGE),(0,INNER),(s*heel,7.94)]
            yield prism(f"Rafter_{n:02}_{s}",10,"roof",1,y-.085,y+.085,shape)
            # Дополнительная кобылка меняет уклон у капели, её пятка выведена наружу.
            shape = [(s*u,h) for u,h in ((6.68,8.984),(6.92,8.696),(8.05,7.82),(8.05,8.02))]
            yield prism(f"Tail_{n:02}_{s}",10,"roof",1,y-.067,y+.067,shape)
        for level,(bottom,top) in enumerate(((10.92,11.14),(13.42,13.61))):
            a,b = (INNER-bottom)/SLOPE,(INNER-top)/SLOPE
            yield prism(f"Collar_{level}_{n:02}",8+level,"tie",1,y-.08,y+.08,
                        [(-a,bottom),(a,bottom),(b,top),(-b,top)])
    # Лежни, стойки, продольные связи двух ярусов. Несущий поперечник через каждые 9 пар.
    for l,(x,z,h) in enumerate(((3.64,8,10.92),(1.72,11.14,13.42))):
        for s in (-1,1):
            u = s*x
            for j,(a,b) in enumerate(((.22,D/2),(D/2,D-.22))):
                yield box(f"Sleeper_{l}_{s}_{j}",8+l,"tie",u-.125,u+.125,a,b,z,z+.18)
                yield box(f"StoolRail_{l}_{s}_{j}",8+l,"girder",u-.12,u+.12,a,b,h-.23,h)
            for j,y in enumerate(Y):
                yield post(f"Chair_{l}_{s}_{j}",8+l,"tie",u,y,.22,z+.18,h-.23)
                for d in (-1,1):
                    if 0 <= j+d <= 4:
                        yield knee(f"StoolHead_{l}_{s}_{j}_{d}",8+l,0,u,y+d*.11,h-.23,d*.84,-.81)
                yield knee(f"StoolCross_{l}_{s}_{j}",8+l,1,y,u-s*.11,h,-s*.85,-.95)
    # Средние стойки щипцов между затяжкой и первым ригелем. Выше — между ригелями.
    for j in (0,4):
        for l,(z,h) in enumerate(((8,10.92),(11.14,13.42))):
            if l:
                yield post(f"Gable_{l}_{j}",8+l,"timber",0,Y[j],.18,z,h)
                continue
            # В нижней раме доступ через люк. Средняя стойка начиналась внутри его проёма.
            for sign in (-1,1):
                yield post(f"HatchPost_{j}_{sign}",8,"timber",sign*.68,Y[j],.18,z,h)
            for k,base in enumerate((8.16,9.93)):
                yield box(f"HatchRail_{j}_{k}",8,"timber",-.59,.59,Y[j]-.09,Y[j]+.09,base,base+.16)


def scaffold():
    # Объём одного рабочего пролёта рядом с опорами. Кладку не детализируем.
    for j,y in enumerate(Y[:2]):
        for i,x in enumerate((7.84,9.00)):
            yield post(f"StagePost_{i}_{j}",11,"lift",x,y,.14,0,3.36)
        yield box(f"Ledger_{j}",11,"lift",7.69,9.15,y-.10,y+.10,3.36,3.51)
    for i in range(5):
        a = 7.7+.28*i
        yield box(f"Board_{i}",11,"lift",a,a+.265,0,5.5,3.51,3.58)
    yield prism("Raker",11,"lift",0,9.07,9.19,[(.27,.2),(.41,.2),(Y[1]+.07,3.24),(Y[1]-.07,3.24)])


def parts(temporary=False):
    for phase in (hall,floor,council,roof):
        yield from phase()
    if temporary:
        yield from scaffold()
