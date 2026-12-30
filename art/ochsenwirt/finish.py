"""Доступные с улицы поверхности. У разборного образца остаются полные тела."""
from dataclasses import replace
from math import hypot, sin, cos, pi
from random import Random
from zlib import crc32

from frame import Part, box, D, RIDGE, PITCH, EAVE, LIME, TILE, OAK, BOARD, IRON, GLASS, DARK


def key(p):
    return crc32((p.group+'/'+p.name).encode())


def contour(p,f):
    return [p.points[i] for i in f]


def centre(ring):
    return tuple(sum(axis)/len(axis) for axis in zip(*ring))


def outside(p,face):
    """Плоскость фасада или видимый торец, включая нижнюю грань выноса."""
    ring = contour(p,face)
    x,y,z = centre(ring)
    u,v,w = (b-a for a,b in zip(*ring[:2]))
    i,j,k = (b-a for a,b in zip(ring[0],ring[2]))
    nx,ny,nz = v*k-w*j,w*i-u*k,u*j-v*i
    if abs(x)>3.59 and x*nx>0:
        return (1 if x>0 else -1,0,0)
    if y<.01 and ny<0 or y>D-.04 and ny>0:
        return (0,1 if y>1 else -1,0)
    if nz<0 and y<0 and z<3.01:
        return (0,0,-1)


def relief(p,ring,n):
    """Кромка остаётся на сопряжении, у дерева длинное ребро отколото неравномерно."""
    rng = Random(key(p))
    c = centre(ring)
    r = len(ring)
    def distance(a,b):
        return hypot(*(x-y for x,y in zip(a,b)))
    def shifted(a,h):
        return tuple(v+h*d for v,d in zip(a,n))
    def half(a,b):
        return tuple((x+y)*.5 for x,y in zip(a,b))
    rim,inner = [],[]
    split = n[1] and any(k in p.name for k in ('Brace','Post','Knee'))
    bow = rng.uniform(-.002,.003)
    for j,a in enumerate(ring):
        b = ring[(j+1)%r]
        d = ring[j-1]
        rim.append(a)
        def bevel(v):
            return rng.uniform(.003,.006)/distance(a,v)
        t,u = bevel(d),bevel(b)
        middle = tuple(x+t*(y-x)+u*(z-x) for x,y,z in zip(a,d,b))
        inner.append(shifted(middle,rng.uniform(.0018,.0048)))
        if split and distance(a,b)>1:
            rim.append(half(a,b))
            m = half(a,b)
            k = min(.28,rng.uniform(.006,.019)/distance(m,c))
            inner.append(shifted(tuple(x+(y-x)*k for x,y in zip(m,c)),.003+bow))
    m = len(rim)
    pts = rim+inner+[shifted(c,.0035+bow)]
    faces = []
    for a in range(m):
        b = (a+1)%m
        faces.extend(([a,b,m+b],[a,m+b,m+a],[m+a,m+b,m*2]))
    return replace(p,points=pts,faces=faces)


def keyed(p,ring,n):
    # За деревом припуск поля растёт от лицевой плоскости до глубины 12 мм.
    c = centre(ring)
    lip = [tuple(x+.014*(x-y)-.012*d for x,y,d in zip(a,c,n)) for a in ring]
    ring = [tuple(x+.008*(x-y)-.001*d for x,y,d in zip(a,c,n)) for a in ring]
    m = len(ring)
    faces = [list(range(m))]
    for i in range(m):
        j = (i+1)%m
        faces.append([i,m+i,m+j,j])
    return replace(p,points=ring+lip,faces=faces)


def shell(p):
    if p.group=='01_Base':
        yield p
        return
    if p.name.startswith(('Stop','Outrigger','Beam0_', 'Beam17_')):
        yield p
        return
    for f in p.faces:
        n = outside(p,f)
        ring = contour(p,f)
        if p.mat==LIME:
            if n and n[2]==0:
                yield keyed(p,ring,n)
            continue
        if n and n[2]==0 and p.group in ('02_Hall','04_Rooms','07_Roof') and 'Rail' not in p.name:
            yield relief(p,ring,n)
            continue
        # В откосе видны щеки косяка, у отлива и притолоки низ и верх.
        reveal = (p.group in ('02_Hall','04_Rooms','07_Roof') and
                  ('Post' in p.name or p.name.endswith(('Sill','Lintel')) or 'Gable' in p.name) and
                  max(v[1] for v in ring)-min(v[1] for v in ring)>.10 and
                  (max(v[1] for v in ring)<=.201 or min(v[1] for v in ring)>D-.201))
        if n or reveal:
            yield replace(p,points=ring,faces=[list(range(len(ring)))])


def clip(poly,k,bound,sign):
    out = []
    for a,b in zip(poly,poly[1:]+poly[:1]):
        p,q = (a[k]-bound)*sign,(b[k]-bound)*sign
        if p>=0:
            out.append(a)
        if p*q<0:
            out.append(tuple(x+(y-x)*p/(p-q) for x,y in zip(a,b)))
    return out


def glazing(p):
    # Шаг карты переплёта. Стёкла на разных уклонах. За ними тёмный откос
    # перехватывает редкие щели между выдутыми стёклами при взгляде сбоку.
    x,y,z = zip(*p.points)
    yield box('Inlay',p.name+'Depth',min(x),max(x),.192,.21,min(z),max(z),DARK)
    rng = Random(key(p))
    dx,dz = 1/16,1/12
    for i in range(-39,9):
        for j in range(10,28):
            if (i+j)%2:
                continue
            u,v = i*dx,j*dz
            polygon = [(u-dx,v),(u,v-dz),(u+dx,v),(u,v+dz)]
            for k,source in ((0,x),(1,z)):
                polygon = clip(clip(polygon,k,min(source),1),k,max(source),-1)
            if len(polygon)<3:
                continue
            sx,sz = rng.uniform(-.048,.048),rng.uniform(-.043,.043)
            ring = [(a,.158+(a-u)*sx+(b-v)*sz,b) for a,b in polygon]
            yield Part('Glass',p.name+f'_{i}_{j}',ring,[list(range(len(ring)))],GLASS,(1,0,0),
                       age=rng.uniform(.08,.38))


def finish(parts):
    for p in parts:
        if p.use=='shell':
            yield from shell(p)
        elif p.mat==GLASS:
            yield from glazing(p)
        elif p.group=='Cover' and p.name.startswith('Ridge'):
            # Нижняя выемка закрыта скатом, поперечные грани соседями.
            caps = p.faces[:1] if p.name=='Ridge0' else p.faces[1:2] if p.name=='Ridge35' else []
            yield replace(p,faces=caps+p.faces[2:9])
        elif p.group=='Inlay' and p.name.startswith(('B1_2','F1_3')) and 'Jamb' in p.name:
            continue
        elif p.group=='Inlay' and p.name.startswith(('B1_2','F1_3')) and 'Cross' in p.name:
            continue
        elif 'Eye' in p.name or 'Ring' in p.name:
            # Убрать только парные торцы смежных секторов.
            yield replace(p,faces=p.faces[:2]+p.faces[3::2] if 'Eye' in p.name else p.faces[2:])
        else:
            yield p
    yield from clay_edges()
    yield from vessels()
    yield from wall_marks()


def clay_edges():
    """Ступени у щипца и свеса. Поле кровли сохраняет общую карту рельефа."""
    rng = Random(1483)
    front,back = -.52,D+.25
    for s,edge in zip((-1,1),EAVE):
        z = RIDGE-3.25*PITCH-(abs(edge)-3.25)*.64+.104
        # По три видимые грани носка. Дальняя кромка входит в постель на скате.
        for j in range(64):
            a = front+(back-front)*j/64+.001
            b = front+(back-front)*(j+1)/64-.001
            reach = rng.uniform(.020,.044)
            rise = rng.uniform(.009,.021)
            def at(x,y,h):
                return (edge+s*x,y,z-.64*x+h)
            points = [at(-.11,a,.001),at(reach-.013,a,rise),at(reach,b,rise),at(-.11,b,.001),
                      at(reach-.013,a,rise-.023),at(reach,b,rise-.023),at(-.11,a,-.022),at(-.11,b,-.022)]
            faces = [[0,1,2],[0,2,3],[1,4,5,2],[6,7,5],[6,5,4]]
            yield Part('Lip',f'Edge{s}_{j}',points,faces if s==1 else [f[::-1] for f in faces],
                       TILE,(0,1,0),age=rng.uniform(.38,.57)+(.09 if s>0 else 0))
        for rear,y in enumerate((front,back)):
            for j in range(33):
                x = 3.25*j/33
                overlap = rng.uniform(.007,.017)
                def point(u,v,h):
                    return (s*u,y+v*(1 if rear else -1),RIDGE-u*PITCH+.104+h)
                b = x+3.25/33
                ring = [point(x,overlap,.001),point(b,overlap,.029),point(b,overlap,-.015),
                        point(x,overlap,-.039),point(x,-.1,.001),point(b,-.1,.029)]
                faces = [[0,1,2,3],[0,4,5,1]]
                yield Part('Lip',f'Verge{s}_{rear}_{j}',ring,faces if (s==1)==rear else [f[::-1] for f in faces],
                           TILE,(0,1,0),age=rng.uniform(.37,.63))


def vessels():
    """На скамье мерка и две чаши, у двора небольшая бочка и ушат на колоде."""
    from exterior import rod
    def vessel(name,x,y,z,profile,mats,n=12):
        # Одна клёпка между соседними образующими. Сверху видны срез, стенка и дно.
        for i in range(n):
            def ring(a,r,h):
                return (x+r*cos(a*2*pi/n),y+r*sin(a*2*pi/n),z+h)
            for j,(a,b) in enumerate(zip(profile,profile[1:])):
                points = [ring(i,*a),ring(i+1,*a),ring(i+1,*b),ring(i,*b)]
                yield Part('Vessel',f'{name}_{i}_{j}',points,[[0,1,2,3]],mats[j],(0,0,1),
                           age=.19+(i%4)*.085)
        points = [ring(i,*profile[-1]) for i in range(n)]
        yield Part('Vessel',name+'Base',points,[list(range(n))],OAK,(1,0,0))
    for j,(x,y,r,h) in enumerate(((-.77,-.36,.108,.286),(-1.09,-.291,.07,.108),(-.535,-.28,.071,.104))):
        profile = [(r,0),(r*1.065,h*.72),(r*1.086,h*.82),(r*1.06,h),
                   (r*.95,h),(r*.85,h*.24)]
        yield from vessel('Cup'+str(j),x,y,.489,profile,[OAK,IRON,OAK,OAK,DARK],10)
    for j,(x,y) in enumerate(((2.69,D+.452),(-3.10,D+.31))):
        edges = [(.278,0),(.309,.08),(.317,.134),(.348,.449),(.315,.774),(.309,.821),
                 (.286,.91),(.25,.91),(.25,.856)]
        profile = edges if not j else [(r*.75,h*.56) for r,h in edges[:-1]]+[(.175,.17)]
        yield from vessel('Cask'+str(j),x,y,-.022,profile,[OAK,IRON,OAK,OAK,IRON,OAK,OAK,DARK],14)
        if not j:
            yield rod('Vessel','Spigot',(x,y+.328,.245),(x,y+.478,.245),.029,OAK,8)
            yield rod('Vessel','Tap',(x,y+.439,.185),(x,y+.439,.34),.014,OAK,6)


def wall_marks():
    """Малые следы на поле обмазки из нижнего ряда общего атласа."""
    for j,(tile,x,y,z,w,h) in enumerate([
            (8,-1.79,-.011,.516,.341,.31),(9,-.167,-.25,3.535,.497,.315),
            (9,2.25,-.011,2.096,.387,.508),
            (8,-.157,D+.011,.549,.32,.271),(9,1.30,D+.011,3.52,.438,.375)]):
        face = [(x+u*w,y,z+v*h) for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
        yield Part('Stamp',f'{tile}_{j}',face if y<0 else face[::-1],[[0,1,2,3]],
                   'Sign',(1,0,0),age=.48)


def atlas(p):
    if p.group!='Stamp':
        from exterior import OX_UV
        return OX_UV
    n = int(p.name.split('_')[0])
    x,y = n%4,3-n//4
    return [((x*512+16+u*480)/2048,(y*512+16+v*480)/2048) for u,v in ((0,0),(1,0),(1,1),(0,1))]
