"""Стена собирается в сечении, отсчёт глубины от наружной щеки рамы."""
from math import hypot
from workshop import LIME,OAK


def rect(a,b,z,t):
    return [(a,z),(b,z),(b,t),(a,t)]


def half(poly,dist):
    """Отсечь выпуклую ячейку плоскостью щеки. Сохраняем общую линию торца."""
    result=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        d,h=dist(*p),dist(*q)
        if d>=-1.e-8:
            result.append(p)
        if min(d,h)<-1.e-8 and max(d,h)>1.e-8:
            result.append(tuple(a+(b-a)*d/(d-h) for a,b in zip(p,q)))
    return result


def brace(poly,x,z,dx,dz,size):
    # Ровно те же плечи и срезы по опоре, что у frame.knee.
    radius=size*.5*hypot(dx,dz)
    def distance(u,h):
        return dx*(h-z)+dz*(u-x)-dx*dz
    outside=[half(poly,lambda u,h:sign*distance(u,h)-radius) for sign in (-1,1)]
    timber=half(half(poly,lambda u,h:distance(u,h)+radius),lambda u,h:radius-distance(u,h))
    return timber,outside


def relief_field(f, outline, key, depth, profile):
    """Профиль D37 выпуклой ячейки. Работает и в штатном Python Blender."""
    import sys
    from pathlib import Path
    scripts = str(Path(__file__).resolve().parents[2] / ".agents/skills/fachwerk-construction/scripts")
    if scripts not in sys.path:
        sys.path.append(scripts)
    from wandprofil import level

    rim, core = level("edge", profile), level("core", profile)
    width = level("band", profile)
    f.poly(key, LIME, outline, -depth, rim)
    piece = f.s.pieces[-1]
    piece.outer = None  # отбор только самой дальней грани удалил бы скос
    solid = piece.solid
    face = int(f.sign > 0)
    outside = solid.faces[face]
    points = [(solid.vertices[k][1-f.i], solid.vertices[k][2]) for k in outside]
    sign = f.sign * (-1 if f.i else 1)
    sides = []
    for (x,y),(u,v) in zip(points, points[1:] + points[:1]):
        length = hypot(u-x, v-y)
        nx, ny = sign*(y-v)/length, sign*(u-x)/length
        sides.append((nx,ny,nx*x+ny*y))
    # Пересечение двух параллельно сдвинутых прямых у каждой вершины.
    for _ in range(14):
        inner = []
        for j,(x,y) in enumerate(points):
            a,b,_ = sides[j-1]
            c,d,_ = sides[j]
            t = width / max(1e-12, 1+a*c+b*d)
            inner.append((x+t*(a+c),y+t*(b+d)))
        if all(a*x+b*y >= e+width-1e-8 for x,y in inner for a,b,e in sides):
            break
        width *= .5
    else:
        raise ValueError(f"{key}: проверь выпуклость поля")
    start = len(solid.vertices)
    solid.vertices.extend(f.point(x,y,core) for x,y in inner)
    solid.faces[face] = tuple(range(start, start+len(inner)))
    for i,k in enumerate(outside):
        j = (i+1) % len(inner)
        solid.faces.append((k, outside[j], start+j, start+i))


def fill(f,poly,key="infill",knee=None,build=False,depth=.20,profile=None):
    profile = profile or getattr(f.s, "relief", None)
    fields=[poly]
    if knee:
        cut,fields=brace(poly,*knee)
        assert len(cut)>=3 and all(len(q)>=3 for q in fields),(key,poly,knee)
        if build:
            f.poly("gable-knee",OAK,cut,-depth,0)
    for outline in fields:
        if len(outline)>2:
            if profile and f.lod in (0, 1):
                relief_field(f, outline, key, depth, profile)
                continue
            if (f.lod and getattr(f.s,"market_house",False) and key!="gable-fill") or (not f.lod and key=="gable-fill"):
                # В щипце наружная грань обмазки на 4 мм за брусом.
                # Край заходит в паз, в том числе у коротких простенков около люка.
                # У плоских дальних щёк оставляем припуск за рамой против
                # субпиксельных щелей в Т-стыках. Окно лежит ещё глубже.
                cx,cy=(sum(row)/len(outline) for row in zip(*outline))
                distance=min(abs((x-cx)*(v-cy)-(y-cy)*(u-cx))/hypot(x-u,y-v)
                             for (x,y),(u,v) in zip(outline,outline[1:]+outline[:1]))
                scale=1+.004/distance
                outline=[(cx+(x-cx)*scale,cy+(y-cy)*scale) for x,y in outline]
                f.poly(key,LIME,outline,-depth,-.001 if f.lod else -.004)
            else:
                f.poly(key,LIME,outline,-depth,0 if f.lod else -.004)


def through(p,i,lo,hi):
    """Только глубина бруса. Ось, грани и запилы в сечении остаются на месте."""
    def point(q):
        return q[:i]+(lo if q[i]<(lo+hi)*.5 else hi,)+q[i+1:]
    p.vertices=[point(v) for v in p.vertices]
    assert len(set(p.vertices))==len(p.vertices)
    return p


def distant(f,axes,z,t,windows,skip_last=False):
    """На дальнем уровне сохраняем ячейки стены и укрупняем проёмы."""
    for x in axes:
        f.box("upright",OAK,x-.11,x+.11,z,t,-.2,0)
    for a,b in zip(axes,axes[1:]):
        if skip_last and b==axes[-1]:
            continue
        for i in range(2):
            lo=z+i*(t-z)/2
            hi=lo+(t-z)/2
            f.box("band",OAK,a+.106,b-.106,lo,lo+.21,-.2,-.0005)
            fill(f,rect(a+.11,b-.11,lo+.21,hi))
            if windows:
                f.box("shutter",OAK,a+.45,b-.45,lo+.97,lo+1.98,-.004,.006)


def paired(f,a,b,z,wood):
    """Два плеча к одной стойке. Обе половины сходятся по короткому ригелю."""
    for lo,hi,base,dz in ((.18,1.22,.18,.83),(1.36,2.4,2.4,-.83)):
        cut,fields=brace(rect(a,b,z+lo,z+hi),a,z+base,.44,dz,.125)
        if wood:
            f.poly("side-brace" if f.i==0 else "inclined",OAK,cut,-.22,0)
        else:
            for field in fields:
                fill(f,field)
    if wood:
        f.box("side-belt" if f.i==0 else "rail",OAK,a,b,z+1.22,z+1.36,-.22,0)


def long_bay(f,a,b,wood,floors=(3.2,6.,8.8)):
    """Сквозной подкос. Пояс подрезан по обеим длинным кромкам."""
    lo,mid,hi=floors
    base,top=lo+.18,hi-.40
    cut,fields=brace(rect(a,b,base,top),a,base,(b-a)*.84,top-base-.50,.17)
    if wood:
        f.poly("side-brace",OAK,cut,-.22,0)
    for outline in fields:
        for lo,hi in ([(mid-.22,mid)] if wood else [(base,mid-.22),(mid,top)]):
            poly=half(half(outline,lambda x,y:y-lo),lambda x,y:hi-y)
            if wood:
                f.poly("side-belt",OAK,poly,-.22,0)
            else:
                fill(f,poly)


def bowed(f,poly,cut,segments):
    """Парные дуги щипца. Поперечные резы общие у древесины и заполнения."""
    x,z,dx,dz,width=cut
    length=hypot(dx,dz)
    def u(a,b):
        return ((a-x-dx)*(-dx)+(b-z)*dz)/length
    def v(a,b):
        return ((a-x-dx)*dz+(b-z)*dx)/length
    # Парный распил. У комля шире, изгиб круче у головы.
    from math import copysign
    rise=copysign(.07*length,dx)
    def rib(t,side):
        bend=4*rise*t*(1-t)*(.56+.88*t)
        slope=4*rise*(.56+.64*t-2.64*t*t)/length
        return bend+side*width*.5*(1.26-.46*t)*hypot(1,slope)
    for j in range(segments):
        a,b=j/segments,(j+1)/segments
        strip=poly
        if j:
            strip=half(strip,lambda p,q:u(p,q)-a*length)
        if j<segments-1:
            strip=half(strip,lambda p,q:b*length-u(p,q))
        def edge(p,q,side):
            t=(u(p,q)/length-a)/(b-a)
            return v(p,q)-((1-t)*rib(a,side)+t*rib(b,side))
        timber=half(half(strip,lambda p,q:edge(p,q,-1)),lambda p,q:-edge(p,q,1))
        f.poly("arched-knee",OAK,timber,-.20,0)
        slope=(rib(b,0)-rib(a,0))/((b-a)*length)
        f.s.pieces[-1].grain=(-dx+slope*dz,0,dz+slope*dx)
        for side in (-1,1):
            fill(f,half(strip,lambda p,q:side*edge(p,q,side)),"gable-fill")
