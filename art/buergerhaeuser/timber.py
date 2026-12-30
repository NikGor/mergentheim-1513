"""Остов первой приёмки. Каждая заготовка — отдельное тело, без обшивки."""
from math import hypot, ceil
import sys
from layout import HERE
sys.path.insert(0,str(HERE.parent/'ochsenwirt'))
from frame import box, panel, spans, extrusion, BOARD, STONE


LIFT = dict(Footings=0.,Lower=1.36,Floor=3.12,Access=3.12,Upper=5.,Ties=7.,Roof=8.67,
            Gables=8.67,Hips=8.67,Stage=0.)


def cuts(plan):
    return [(o.left,o.right) for o in plan.openings[0,'F'].values() if o.kind in ('Gate','Door')]


def masonry(p):
    for side in ('F','B'):
        a,b = (0,.315) if side=='F' else (p.d-.315,p.d)
        for i,(l,r) in enumerate(spans(-p.h,p.h,cuts(p))):
            yield box('Footings',side+'Wall'+str(i),l,r,a,b,-1.56,p.sole,STONE)
        for o in p.openings[0,side].values():
            if o.kind in ('Door','Gate'):
                yield box('Footings',side+o.kind,o.left,o.right,a-.045,b+.045,-1.56,o.bottom,STONE)
        if p.stone:
            # Разбираем на простенки, подоконье, перемычку и клинья. Окно
            # сужено по сравнению с верхней ячейкой на толщину щёк.
            openings = list(p.openings[0,side].values())
            for i,(l,r) in enumerate(spans(-p.h,p.h,[(o.left,o.right) for o in openings])):
                yield box('Lower',side+'Pier'+str(i),l,r,a,b,p.sole,p.first,STONE)
            for i,o in enumerate(openings):
                if o.kind not in ('Gate','Door'):
                    yield box('Lower',side+'Below'+str(i),o.left,o.right,a,b,p.sole,o.bottom,STONE)
                if o.kind!='Gate':
                    yield box('Lower',side+'Head'+str(i),o.left,o.right,a,b,o.top,p.first,STONE)
                else:
                    # Пониженная арка на кружале. Сохраняется просвет и у пят.
                    for j in range(13):
                        def spring(n):
                            t = 2*n/13-1
                            return o.x+t*o.width/2,o.top+.264*(1-t*t)
                        left,right = spring(j),spring(j+1)
                        yield panel('Lower',side+'Arch'+str(j),[left,right,(right[0],p.first),
                                    (left[0],p.first)],a,b,STONE)
    for s in (-1,1):
        a,b = sorted((s*p.h,s*(p.h-.315)))
        yield box('Footings','Side'+str(s),a,b,.315,p.d-.315,-1.56,p.sole,STONE)
        if p.stone:
            yield box('Lower','Side'+str(s),a,b,.315,p.d-.315,p.sole,p.first,STONE)
    for j in p.support:
        x,y = p.spine,p.ys[j]
        yield box('Footings','Pad'+str(j),x-.195,x+.195,y-.195,y+.195,-1.56,.082,STONE)


def brace(group,name,a,b,bottom,top,l,r,old,reverse=False,side=False):
    """Два посадочных сечения. Старшая рама держится длинной связью,
    в молодой на том же месте короткий подкос от стойки к обвязке."""
    w = b-a
    run = min(w-.044,1.44 if old else .886)
    rise = min(top-bottom-.052,1.89 if old else 1.08)
    u = .13*hypot(run,rise)/rise
    v = u*rise/run
    if old:
        shape = [(0,bottom+rise),(0,bottom+rise-v),(run-u,bottom),(run,bottom)]
        grain = (run,-rise)
    else:
        shape = [(0,top-rise),(0,top-rise+v),(run-u,top),(run,top)]
        grain = (run,rise)
    if reverse:
        shape = [(b-x,z) for x,z in shape]
        grain = (-grain[0],grain[1])
    else:
        shape = [(a+x,z) for x,z in shape]
    return panel(group,name,shape,l,r,side=side,grain=grain)


def walls(p,k):
    group = 'Upper' if k else 'Lower'
    low,high,front = (p.upper,p.second,-p.jet) if k else (p.sole,p.first,0)
    if k or not p.stone:
        bottom = low+.168
        top = high-.19
        # В угловом замке по половине высоты с каждой стороны.
        for i,(z,h) in enumerate(((low,bottom),(top,high))):
            for j,(u,v) in enumerate(((z,.5*(z+h)),(.5*(z+h),h))):
                for side,a,b in [('F',front,front+.18),('B',p.d-.18,p.d)]:
                    omit = cuts(p) if not k+i else []
                    for m,(x0,x1) in enumerate(spans(-p.h+.18*j,p.h-.18*j,omit)):
                        yield box(group,f'{side}Rail{i}_{j}_{m}',x0,x1,a,b,u,v)
                for s in (-1,1):
                    l,r = sorted((s*p.h,s*(p.h-.18)))
                    yield box(group,f'SideRail{i}_{j}_{s}',l,r,front+.18*(1-j),p.d-.18*(1-j),u,v)
        for side,a,b in [('F',front,front+.18),('B',p.d-.18,p.d)]:
            grid = p.frames[k,side]
            for i,x in enumerate(grid):
                yield box(group,side+'Post'+str(i),x-.09,x+.09,a,b,bottom,top)
            for i,(x,y) in enumerate(zip(grid,grid[1:])):
                l,r = x+.09,y-.09
                tag = side+str(i)
                o = p.openings[k,side].get(i)
                if o:
                    if o.kind not in ('Gate','Door'):
                        yield box(group,tag+'Sill',l,r,a,b,o.bottom-.119,o.bottom)
                    depth = .202 if o.kind=='Gate' else .121
                    yield box(group,tag+'Lintel',l,r,a,b,o.top,o.top+depth)
                elif i in (0,len(grid)-2):
                    yield brace(group,tag+'Brace',l,r,bottom,top,a,b,p.old,bool(i))
                else:
                    yield box(group,tag+'Bar',l,r,a,b,bottom+.792,bottom+.913)
        for s in (-1,1):
            l,r = sorted((s*p.h,s*(p.h-.18)))
            line = [front+.09]+[p.ys[j] for j in p.bays[1:]]
            for j,y in enumerate(line[1:-1],1):
                yield box(group,f'S{s}Post{j}',l,r,y-.09,y+.09,bottom,top)
            for j,(u,v) in enumerate(zip(line,line[1:])):
                a,b = u+.09,v-.09
                if j in (0,len(line)-2) or (p.old and j==2):
                    yield brace(group,f'S{s}Brace{j}',a,b,bottom,top,l,r,p.old,j!=0,True)
                else:
                    yield box(group,f'S{s}Bar{j}',l,r,a,b,bottom+.77,bottom+.892)
    # Средняя ось передаёт нагрузки поверх поперечной балки на отдельные подушки.
    bearing = .315 if p.stone and not k else .18
    girder = high-(.284 if p.w>8.3 else .25)
    x = p.spine
    yield box(group,'Spine',x-.108,x+.108,front+bearing,p.d-bearing,girder,high)
    for j in p.support:
        y = p.ys[j]
        yield box(group,'King'+str(j),x-.104,x+.104,y-.104,y+.104,p.upper if k else .082,girder)
        # Не спускать подкос в створ ворот.
        for s in (-1,1):
            start = y+s*.104
            extent = min(.68,abs(start-front)-.34,p.d-start-.34)
            shape = [(start,girder-extent),(start,girder-extent+.174),
                     (start+s*(extent-.174),girder),(start+s*extent,girder)]
            yield panel(group,f'Strut{j}_{s}',shape,x-.072,x+.072,side=True,grain=(s,1))


def joists(p,k):
    group = 'Ties' if k else 'Floor'
    z,h = (p.second,p.foot) if k else (p.first,p.upper)
    l,r,a,b = p.hatch if k else p.stair
    for i,x in enumerate((l-.148,r)):
        yield box(group,f'Header{i}',x,x+.148,a,b,z,h)
    for j,y in enumerate(p.ys):
        if not k and not j:
            continue
        gap = [(l-.148,r+.148)] if a<y<b else []
        for i,(u,v) in enumerate(spans(-p.h,p.h,gap)):
            yield box(group,f'Beam{j}_{i}',u,v,y-.09,y+.09,z,h,axis=0)
    if k:
        return
    # Вставные балки врубаются в первую поперечную. На каждом столбе верхней
    # рамы собственный конец, между ними поддержана нижняя обвязка.
    grid = p.frames[1,'F']
    ends = sorted(grid+[(x+y)*.5 for x,y in zip(grid,grid[1:])])
    for i,x in enumerate(ends):
        yield box(group,'Jet'+str(i),x-.09,x+.09,-p.jet,p.ys[1]-.09,z,h,axis=1)


def access(p):
    # Две наклонные тетивы. Выход за последней проступью на верхний пол.
    l,r,a,b = p.stair
    height = p.upper+.035
    count = ceil(height/.195)
    step = (b-a)/(count-1)
    for x,tag in [(l,'L'),(r-.055,'R')]:
        shape = [(a,0),(a,.173),(b,height+.01),(b,height-.163)]
        yield panel('Access','String'+tag,shape,x,x+.055,BOARD,True,grain=(b-a,height))
    for j in range(count-1):
        top = (j+1)*height/count
        yield box('Access','Tread'+str(j),l+.055,r-.055,a+j*step,a+(j+1)*step,top-.041,top,BOARD)
    l,r,a,b = p.hatch
    # Лестница под лазом идёт поперёк широкой ячейки между затяжками.
    rise = p.foot-p.upper
    for j,y in enumerate((a+.031,b-.089)):
        yield panel('Access','Ladder'+str(j),[(l,p.upper),(l+.057,p.upper),
                    (r,p.foot),(r-.057,p.foot)],y,y+.058,BOARD,grain=(r-l-.057,rise))
    for j in range(9):
        t = (j+1)/10
        x,z = l+.029+t*(r-l-.057),p.upper+rise*t
        yield box('Access',f'Rung{j}',x-.019,x+.019,a+.089,b-.089,z-.018,z+.018,BOARD)


def truss(p):
    """Обвязка чердака, пятки, ригели и продольная рама. У полувальмы
    крайние две пары укорочены, от верхнего прогона поднимаются три ноги."""
    w = p.run
    inside = w-.222
    for j,y in enumerate(p.ys):
        m = p.roof_slope(j)
        end = min(j,p.n-j)
        tip = 0.
        if p.hip and end<2:
            # Срез по плоскости двух накосных ног. Короткая нога доведена до ребра.
            tip = (w-(p.rim-p.foot)/m)*(2-end)/2
        for sign in (-1,1):
            shape = [(sign*w,p.foot),(sign*inside,p.foot),
                    (sign*tip,p.foot+(inside-tip)*m),(sign*tip,p.foot+(w-tip)*m)]
            yield panel('Roof',f'Leg{sign}_{j}',shape,y-.082,y+.082,grain=(sign,-m))
        half = inside-(p.collar-p.foot)/m
        width = half-.16/m
        yield panel('Roof',f'Collar{j}',[(-half,p.collar),(half,p.collar),(width,p.collar+.16),
                    (-width,p.collar+.16)],y-.082,y+.082)
        if not end:
            # Проём под подъём мешков. Верхний коротыш передаёт на ригель
            # только при полном щипце, в полувальме нагрузку держат рёбра.
            neck = .52 if p.wealth else .39
            for sign in (-1,1):
                x = sign*(neck+.074)
                yield box('Gables',f'Post{j}_{sign}',x-.074,x+.074,y-.082,y+.082,p.foot,p.collar)
                a,b = neck+.148,min(1.59,inside-.18)
                t = min(1.35,m*(inside-a)-.24)
                yield panel('Gables',f'Knee{j}_{sign}',[(sign*a,p.foot+t),(sign*a,p.foot+t-.211),
                            (sign*(b-.136),p.foot),(sign*b,p.foot)],y-.082,y+.082,grain=(sign*(b-a),-t))
            if not p.hip:
                z = p.foot+(inside-.08)*m
                yield panel('Gables','Peak'+str(j),[(-.08,p.collar+.16),(.08,p.collar+.16),(.08,z),
                            (0,p.foot+inside*m),(-.08,z)],y-.08,y+.08,grain=(0,1))
            else:
                yield box('Gables','Cap'+str(j),-tip,tip,y-.082,y+.082,p.rim-.188,p.rim)
                j1 = 2 if not j else p.n-2
                d = 1 if not j else -1
                start = y+d*.082
                run = p.ys[j1]-d*.082-start
                z = p.foot+inside*p.roof_slope(j1)
                for i in (-1,0,1):
                    x = (tip-.102)*i
                    ring = [(x-.05,start,p.rim-.175),(x+.05,start,p.rim-.175),
                            (x+.05,start,p.rim),(x-.05,start,p.rim)]
                    yield extrusion('Hips',f'Hip{j}_{i}',ring,(-x+.13*i,run,z-p.rim-.02))
    x = .21
    yield box('Roof','Plate',x-.092,x+.092,p.ys[0]+.082,p.ys[-1]-.082,p.collar-.188,p.collar)
    for j in p.support:
        y = p.ys[j]
        yield box('Roof','Stool'+str(j),x-.089,x+.089,y-.089,y+.089,p.foot,p.collar-.188)
        for s in (-1,1):
            a = y+s*.089
            yield panel('Roof',f'Knee{j}_{s}',[(a,p.collar-.892),(a,p.collar-.697),
                        (a+s*.509,p.collar-.188),(a+s*.704,p.collar-.188)],
                        x-.074,x+.074,side=True,grain=(s,.999))


def assemble(p):
    yield from masonry(p)
    for k in (0,1):
        yield from walls(p,k)
        yield from joists(p,k)
    yield from access(p)
    yield from truss(p)


def staging(p):
    # Временные подмости отдельной коллекцией. Доски лежат на поперечинах.
    ends = (-p.h+.37,0,p.h-.37)
    for j,x in enumerate(ends):
        for i,y in enumerate((-1.875,-.707)):
            yield box('Stage',f'Pole{j}_{i}',x-.054,x+.054,y-.054,y+.054,-.02,3.8,BOARD)
        yield box('Stage',f'Ledger{j}',x-.14,x-.054,-1.95,-.617,1.88,2,BOARD)
    for j in range(4):
        yield box('Stage',f'Deck{j}',-p.h,p.h,-1.78+j*.242,-1.547+j*.242,2,2.053,BOARD)
    for i,(a,b) in enumerate(zip(ends,ends[1:])):
        yield panel('Stage','Diagonal'+str(i),[(a,.215),(a,.349),(b,1.82),(b,1.686)],-1.998,-1.929,BOARD,grain=(b-a,1.471))


if __name__=='__main__':
    from layout import read
    for p in read():
        print(p.name,len(list(assemble(p))))
