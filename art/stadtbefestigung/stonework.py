"""Видимая верста по участкам. Оси вдоль кладки, в глубину, вверх. Размеры в метрах."""
import random
from mesh import CUT, V


def ashlar(b, a, c, lo, hi, front, back, rng, point=V, tone=None, age=.55, trim=True, key=CUT):
    """Тело одного камня. point принимает тройку, так же работают дуга и скошенный срез стены."""
    w, h = c-a, hi-lo
    if min(w,h,back-front) < .009:
        raise ValueError(f'Вырожденный блок {a}, {c}, {lo}, {hi}, {front}, {back}')
    edge = min(.087,h*.28,w*.18)
    k,j,p,q = [rng.uniform(.16,.91)*edge for _ in range(4)]
    if not trim:
        # Отклонение шва до 3 мм, без параллельного сдвига обоих торцов.
        shape = [(a,lo+k*.06),(c,lo),(c-.003*j/edge,hi-q*.06),(a+.003*p/edge,hi)]
    else:
        shape = [(a+k,lo),(c-j,lo+.18*j),(c,lo+j),(c-.05*p,hi-p),
                 (c-p,hi),(a+q,hi-.11*q),(a,hi-q),(a+.07*k,lo+k)]
    # Переднее ребро стёсывается, задняя часть остаётся по постели. Углы скола не повторяются.
    pts=[]
    bevel = min(.009 if key=="Limestone" else .018,h*.11,w*.075,(back-front)*.46)
    if not trim:
        bevel = 0.
    for x,z in shape:
        pts.append(point((x+(a+c-2*x)*bevel/w,front,z+(lo+hi-2*z)*bevel/h)))
    if trim:
        pts.extend(point((x,front+bevel,z)) for x,z in shape)
    pts.extend(point((x,back,z)) for x,z in shape)
    n = len(shape)
    m = len(pts)-n
    faces=[tuple(range(n)),tuple(reversed(range(m,m+n)))]
    for i in range(0,m,n):
        for j in range(n):
            l,k = i+j,i+(j+1)%n
            faces.append((l,l+n,k+n,k))
    # При обращении локальной оси в плоскости тыльной или полевой стены.
    v = [V(x) for x in pts]
    if (v[1]-v[0]).cross(v[2]-v[0]).dot(v[m]-v[0]) > 0:
        faces=[f[::-1] for f in faces]
    old = b.tone
    b.tone = tone if tone is not None else rng.uniform(.98,1.075)
    b.add(pts,faces,key,age=age)
    b.tone = old


def rubble(b, start, end, bed, levels, seed, point=V, face=0., back=.22, rich=True, fresh=False):
    """Разбить полосу на ряды. Расход ~24 тр./м вдоль редкого ряда, ~120 у ближней вычинки."""
    rng = random.Random(seed)
    old = []
    for row,h in enumerate(levels):
        here=[]
        x=start
        while end-x>.05:
            # Первый камень и тычковые связи короче, край захватки не оставлять на обломке.
            w = rng.uniform(.33,.86) if rich else rng.uniform(.48,.94)
            if row%2 and x==start:
                w *= .56
            if end-x-w<.23:
                w = end-x
            elif any(abs(t-x-w)<.115 for t in old):
                w = max(.24,w-.17) if w>.52 else min(end-x-.2,w+.21)
            if end-x-w<.17:
                w = end-x
            here.append(x+w)
            # Уровень постели задаётся на захватку. Отклонения подбиваются плоским осколком.
            shim = rich and h>.195 and w>.39 and rng.random()<.30
            dz = rng.uniform(.061,.083) if shim else 0
            depth=face-rng.uniform(.010,.030)
            age=rng.uniform(.14,.37) if fresh else rng.uniform(.57,.84)
            tone=rng.uniform(.93,1.01) if fresh else rng.uniform(.87,.96)
            ashlar(b,x+.009,x+w-.009,bed+.007,bed+h-.008-dz,depth,back,rng,
                   point,tone,age,False,'Limestone')
            if shim:
                ashlar(b,x+.015,x+w-.021,bed+h-dz+.004,bed+h-.007,depth+.01,back,rng,
                       point,tone+.04,age,False,'Limestone')
            x += w
        old = here[:-1]
        bed += h
    return bed
