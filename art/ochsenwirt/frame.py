"""Разметка в метрах. Строительные части служат и чертежам, и сборке Blender."""
from dataclasses import dataclass
from functools import cache
from math import hypot, sin, cos, pi

X = (-3.52, -2.36, -.94, .42, 1.90, 3.52)
D = 11.86
Y = [-.14 + .70*i for i in range(18)]
Y[9] = 6.36                  # место для плеч в лазе на чердак
BAYS = (0, 3, 5, 7, 9, 11, 13, 15, 17)
DOOR = (.52, 1.80)
HATCH = (-1.52, -.35, 3.45, 4.67)
STAIR = (2.00, 3.02, 3.12, 6.27)
STAIR_OPEN = (*STAIR[:2],3.45,6.27)
LADDER = (-1.86, -.65, 5.55, 6.27)
PITCH = 1.28
FOOT = 5.78
INNER = 3.29
OUTER = 3.55
RIDGE = FOOT + OUTER*PITCH
COLLAR = 8.04
EAVE = (-3.84, 3.75)
TONE = sin(-127*17+41)  # Та же привязка оттенка, что в game/world/buildings.gd.
OAK, LIME, TILE, BOARD, IRON, GLASS, DARK, STONE = (
    "Oak_Old", "Lime", "Tile", "Board", "Iron", "Glass", "Dark", "Rubble")
AXES = ((1,0,0), (0,1,0), (0,0,1))


@dataclass
class Part:
    group: str
    name: str
    points: list
    faces: list
    mat: str
    grain: tuple
    # В игре остаётся наружный объём. Скрытые образцы и связи живут в разборе.
    use: str = "study"
    age: float = .44
    pivot: tuple = ()
    swing: float = 0


def extrusion(group, name, ring, delta, mat=OAK, grain=None, **extra):
    """Кольцо по периметру и перенос. Обход граней наружу даже у зеркальной детали."""
    # Сумма по контуру работает и на вогнутой кромке у перелома ската.
    t = sum(delta[i]*(u[i-2]*v[i-1]-u[i-1]*v[i-2])
            for u,v in zip(ring,ring[1:]+ring[:1]) for i in range(3))
    assert abs(t)>1e-10, name
    if t < 0:
        ring = ring[::-1]
    n = len(ring)
    verts = ring + [tuple(x+d for x,d in zip(p,delta)) for p in ring]
    faces = [list(range(n-1,-1,-1)),list(range(n,2*n))]
    faces.extend([i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n))
    return Part(group,name,verts,faces,mat,grain or delta,**extra)


def box(group, name, x0,x1,y0,y1,z0,z1, mat=OAK, axis=None, bevel=0, **extra):
    a,b = (x0,y0,z0), (x1,y1,z1)
    sizes = [h-l for l,h in zip(a,b)]
    assert min(sizes)>1e-6, (name,sizes)
    if axis is None:
        axis = sizes.index(max(sizes))
    i,j = (axis+1)%3,(axis+2)%3
    w,h = sizes[i], sizes[j]
    r = bevel
    outline = ([(r,0),(w-r,0),(w,r),(w,h-r),(w-r,h),(r,h),(0,h-r),(0,r)]
               if r else [(0,0),(w,0),(w,h),(0,h)])
    ring = []
    for u,v in outline:
        p = list(a)
        p[i] += u
        p[j] += v
        ring.append(tuple(p))
    return extrusion(group,name,ring,[e*sizes[axis] for e in AXES[axis]],mat,**extra)


def panel(group, name, poly, lo, hi, mat=OAK, side=False, grain=(1,0), **extra):
    """Профиль в XZ (в боковой стене YZ), включая грани, подрезанные по уклону."""
    g,h = grain
    ring = [(lo,x,z) if side else (x,lo,z) for x,z in poly]
    return extrusion(group,name,ring,(hi-lo,0,0) if side else (0,hi-lo,0),
                     mat,(0,g,h) if side else (g,0,h),**extra)


def spans(a,b,holes):
    for l,r in sorted(holes):
        if l > a+1e-6:
            yield a,l
        a = max(a,r)
    if b > a+1e-6:
        yield a,b


def foundation():
    # Лента прерывается по косякам, оси кладки и обвязок совпадают.
    for face,lo,hi in [('F',-.035,.28), ('B',D-.28,D+.035)]:
        for i,(l,r) in enumerate(spans(-3.62,3.62,[DOOR])):
            yield box('01_Base',face+'Wall'+str(i),l,r,lo,hi,-1.55,.16,STONE,use='shell')
        yield box('01_Base',face+'Step',*DOOR,lo-.075,hi+.075,-1.55,.035,STONE,use='shell')
    for s in (-1,1):
        cx = s*3.48
        yield box('01_Base','Long'+str(s),cx-.14,cx+.14,.28,D-.28,-1.55,.16,STONE,use='shell')
    for i in (5,11):
        y = Y[i]
        yield box('01_Base','Pier'+str(i),.22,.62,y-.2,y+.2,-2.45,.09,STONE)
    # Обособленный подпол с опиранием торцов балок на продольные стенки.
    for name,l,r in [('West',-3.62,-3.34), ('East',-.07,.22)]:
        yield box('Cellar',name,l,r,.28,7.40,-2.45,-.24 if name=='East' else -1.55,STONE)
    for name,l,r in [('South',0,.28), ('North',7.4,7.68)]:
        yield box('Cellar',name,-3.34,.22,l,r,-2.45,-1.55 if l==0 else -.04,STONE)
    yield box('Cellar','Seat',-3.34,-3.10,.28,7.40,-2.36,-.24,STONE)
    yield box('Cellar','Ground',-3.34,-.07,.28,7.4,-2.46,-2.36,STONE)


def strip_frame(level):
    group = '02_Hall' if level==0 else '04_Rooms'
    front,sill,low,top,plate = [(0,.16,.34,2.52,2.72),(-.24,2.96,3.14,5.34,5.54)][level]
    # Половинки стыка в углах чередуются по высоте.
    for i,(z0,z1) in enumerate(((sill,low),(top,plate))):
        for j,(b,t) in enumerate(((z0,(z0+z1)/2),((z0+z1)/2,z1))):
            for face,ya,yb in [('F',front,front+.2), ('B',D-.2,D)]:
                for k,(l,r) in enumerate(spans(-3.62+.2*j,3.62-.2*j,[DOOR] if not i+level else [])):
                    yield box(group,f'{face}Rail{i}_{j}_{k}',l,r,ya,yb,b,t,use='shell')
            for x in (-3.52,3.52):
                yield box(group,f'LongRail{i}_{j}_{x}',x-.1,x+.1,front+.2*(1-j),D-.2*(1-j),b,t,use='shell')
    for face,ya,yb in [('F',front,front+.2),('B',D-.2,D)]:
        for i,x in enumerate(X):
            yield box(group,f'{face}Post{i}',x-.1,x+.1,ya,yb,low,top,use='shell')
    for s in (-1,1):
        x = 3.52*s
        for i in BAYS[1:-1]:
            yield box(group,f'S{s}Post{i}',x-.1,x+.1,Y[i]-.10,Y[i]+.10,low,top,use='shell')
    girder_z = plate-.28
    yield box(group,'Spine',.31,.53,front+.2,D-.2,girder_z,plate)
    for i in (5,11):
        y = Y[i]
        yield box(group,'King'+str(i),.31,.53,y-.11,y+.11,.09 if level==0 else 2.96,girder_z)
        for s in (-1,1):
            a = y+s*.11
            rise = .46 if not level and i==5 and s==1 else .80
            yield panel(group,f'Knee{i}_{s}',[(a,girder_z-rise),(a,girder_z-rise+.22),
                                 (a+s*(rise-.22),girder_z),(a+s*rise,girder_z)],.34,.5,side=True,grain=(s,1))


@cache
def drawing():
    import json, os, subprocess
    from pathlib import Path
    base = Path(os.environ.get("XDG_CACHE_HOME",Path.home()/".cache"))
    python = os.environ.get("SITE_PYTHON",base/"hohenlohe1380/venv/bin/python")
    return json.loads(subprocess.check_output([python,"-B",Path(__file__).with_name("drawing.py")]))


def fields(level, clay=False):
    """Каждый пролёт разбит на взаимно дополнительные многоугольники."""
    group = ('02_Hall','04_Rooms')[level]
    front = -.24*level
    for face,a,b in [('F',front,front+.20),('B',D-.20,D),('W',-3.62,-3.42),('E',3.42,3.62)]:
        side = face in 'WE'
        for name,mat,poly,grain in drawing()[str(level)+face]:
            if clay or mat!=LIME:
                age = .16 if name=="0F2field0" else .45
                yield panel("06_Daub" if mat==LIME else group,name,poly,a,b,mat,side,grain,use="shell",age=age)


def window(level,face,i):
    if not level and i==3:
        return 0,2.16
    if not level and face=='B' and i==1:
        return 1.94,2.38
    return (3.91,5.01) if level else (.92,2.12)


def floor(layer,deck=False):
    # Поперечные балки и продольные доски. Проёмы задают те же разрывы в обоих наборах.
    group = ['Cellar','03_Floor','05_Ties'][layer]
    left,right = [(-3.29,.12),(-3.62,3.62),(-3.62,3.62)][layer]
    z,h = [(-.24,-.04),(2.72,2.96),(5.54,5.78)][layer]
    u,v,a,b = HATCH if layer==0 else STAIR_OPEN if layer==1 else LADDER
    for x in [u-.08,v+.08]:
        yield box(group,'Trimmer'+str(x),x-.08,x+.08,a,b,z,h)
    for i,y in enumerate(Y):
        if (layer<2 and i==0) or (layer==0 and i>10):
            continue
        cuts = [(u-.16,v+.16)] if layer!=2 and a<y<b else []
        for j,(l,r) in enumerate(spans(left,right,cuts)):
            yield box(group,f'Beam{i}_{j}',l,r,-.24 if i==0 else y-.09,D if i==17 else y+.09,z,h,axis=0,use='shell' if layer else 'study')
    if layer==1:
        # Балки консоли заделаны внутрь до первой поперечной балки.
        centers = sorted([*X,*[(l+r)/2 for l,r in zip(X,X[1:])]])
        for i,x in enumerate(centers):
            yield box(group,f'Outrigger{i}',x-.10,x+.10,-.24,Y[1]-.09,z,h,use='shell')
        for i,(l,r) in enumerate(zip(centers,centers[1:])):
            yield box(group,f'Stop{i}',l+.1,r-.1,-.154,0,z,h,BOARD,use='shell')
    if layer:
        for x in (-3.52,3.52):
            for i,(l,r) in enumerate(zip(Y,Y[1:])):
                if layer==1 and i==0:
                    continue
                yield box(group,f'Block{x}_{i}',x-.1,x+.1,l+.09,r-.09,z,h,BOARD,use='shell')
    if layer==0:
        for i,(l,r) in enumerate(((.28,.47),(7.10,7.40))):
            yield box(group,f'End{i}',-3.29,.12,l,r,z,h)
    if not deck:
        return
    lo,hi = [(-3.34,-.07),(-3.42,3.42),(-3.25,3.25)][layer]
    beg,end = [(.28,7.4),(-.04,D-.2),(-.06,D-.18)][layer]
    cut = [(u,v,a,b)]
    if layer:
        cut += [(.31,.53,Y[i]-.11,Y[i]+.11) for i in (5,11)]
    bounds = sorted({lo,hi,*[p for hole in cut for p in hole[:2]]})
    n = 0
    for l,r in zip(bounds,bounds[1:]):
        m = max(1,round((r-l)/.24))
        for j in range(m):
            for c,d in spans(beg,end,[(a,b) for u,v,a,b in cut if l>=u and r<=v]):
                yield box('Deck',f'P{layer}_{n}',l+j*(r-l)/m,l+(j+1)*(r-l)/m,c,d,h,h+.04,BOARD,axis=1)
                n += 1


def stairs():
    l,r,a,b = STAIR
    for i in range(15):
        z = (i+1)*3/16
        yield box('Access',f'Step{i}',l+.055,r-.055,a+.21*i,a+.21*(i+1),z-.045,z,BOARD)
    for i,x in enumerate((l,r-.055)):
        yield panel('Access','String'+str(i),[(a,0),(a,.24),(b,3.0525),(b,2.8125)],x,x+.055,side=True,grain=(.21,.1875))
    u,v,a,b = LADDER
    for i,y in enumerate((a+.04,b-.1)):
        yield panel('Access','Ladder'+str(i),[(u,3),(u+.06,3),(v,5.70),(v,5.82),(v-.06,5.82)],y,y+.06,grain=(v-u-.06,2.82))
    for j in range(10):
        z = 3+(j+1)*2.82/11
        x = u+.03+(v-u-.06)*(j+1)/11
        yield box('Access','Rung'+str(j),x-.024,x+.024,a+.1,b-.1,z-.027,z+.027,BOARD)


def roof(clay=False):
    group = '07_Roof'
    for i,y in enumerate(Y):
        a,b = (-.24 if i==0 else y-.08),(D if i==17 else y+.08)
        for s in (-1,1):
            yield panel(group,f'Leg{s}_{i}',[(s*INNER,FOOT),(s*OUTER,FOOT),(0,RIDGE),(0,FOOT+INNER*PITCH)],
                        a,b,grain=(s,-PITCH),use='shell' if i in (0,17) else 'study')
        w = INNER-(COLLAR-FOOT)/PITCH
        yield panel(group,f'Collar{i}',[(-w,COLLAR),(w,COLLAR),(w-.16/PITCH,COLLAR+.16),(-w+.16/PITCH,COLLAR+.16)],
                    a,b,use='shell' if i in (0,17) else 'study')
    yield box(group,'RidgePlate',.32,.52,-.24,D,7.84,COLLAR)
    for i in (5,11):
        y = Y[i]
        yield box(group,'Stool'+str(i),.31,.53,y-.11,y+.11,FOOT,7.84)
        for s in (-1,1):
            a = y+s*.11
            yield panel(group,f'Thrust{i}_{s}',[(a,7.1),(a,7.31),(a+s*.53,7.84),(a+s*.74,7.84)],
                        .34,.5,side=True,grain=(s,1))
    for f,y in enumerate((Y[0],Y[-1])):
        a,b = (-.24,y+.08) if not f else (y-.08,D)
        for j,x in enumerate((-.61,.61)):
            yield box(group,f'Gable{f}_{j}',x-.085,x+.085,a,b,FOOT,COLLAR,use='shell')
        yield box(group,f'HatchRail{f}',-.525,.525,a,b,7.40,7.54,use='shell')
        for s in (-1,1):
            def face(tag,polygon,mat=OAK,grain=(1,0)):
                return panel('06_Daub' if mat==LIME else group,f'G{f}_{s}{tag}',[(s*x,z) for x,z in polygon],
                             a,b,mat,grain=(grain[0]*s,grain[1]),use='shell')
            for name,mat,poly,grain in drawing()["gable"]:
                if clay or mat!=LIME:
                    yield face(name,poly,mat,grain)
            tip = FOOT+(INNER-.085)*PITCH
            if clay:
                yield face('Peak',[(.085,8.2),(w-.16/PITCH,8.2),(.085,tip)],LIME)
        yield panel(group,f'Finial{f}',[(-.085,8.2),(.085,8.2),(.085,tip),(0,FOOT+INNER*PITCH),(-.085,tip)],
                    a,b,grain=(0,1),use='shell')
        yield box(group,f'Cripple{f}',.32,.525,a,b,7.54,7.84,use='shell')
        if clay:
            yield box('06_Daub',f'GTop{f}',-.525,.32,a,b,7.54,7.84,LIME,use='shell')
            yield box('06_Daub',f'GCheek{f}',-.525,.32,a,b,7.84,COLLAR,LIME,use='shell')
            yield box('06_Daub',f'GFillet{f}',.52,.525,a,b,7.84,COLLAR,OAK,use='shell')


def frame(finished=False):
    yield from foundation()
    for i in (0,1):
        yield from strip_frame(i)
        yield from fields(i,finished)
    for i in range(3):
        yield from floor(i,finished)
    yield from stairs()
    yield from roof(finished)
