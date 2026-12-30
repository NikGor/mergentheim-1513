"""Одна ведомость тел для чертежей, двух сцен Blender и проверки примыканий.
На плане s проходит вдоль конька, t от одной продольной стены к другой.
Подсобные перегородки и обмазка не входят в разбор несущих рам.
"""
from math import hypot, sin, cos, pi, asin
from layout import BATHS
from art.rathaus.frame import box, prism, knee

GROUPS = ('Foundation','Masonry','Heat','Span','Floor','Upper','Ties','Stools','Roof','Scaffold')
COLORS = {'base':'#778995','stone':'#c4b498','cut':'#b77d52','oven':'#ad5032','beam':'#825033',
          'timber':'#ae774c','brace':'#217876','step':'#d99b48','roof':'#426480','lift':'#749250'}
OFFSETS = [(0,0,0),(0,0,3),(0,0,3),(0,0,6.1),(0,0,8.5),(0,0,11.8),
           (0,0,15),(0,0,17.5),(0,0,22),(0,-5,2.1)]


def stonework(b):
    h,w,d,a = b.plate,b.width/2,b.depth,b.wall
    for g,z,r,q in [(1,-1.55,0,'base'),(2,0,h,'stone')]:
        if g == 1:
            yield box('FootFront',g,q,-w,w,0,a,z,r)
        yield box(f'Back{g}',g,q,-w,w,d-a,d,z,r)
        for i,x in enumerate([-w,w-a]):
            yield box(f'End{g}_{i}',g,q,x,x+a,a,d-a,z,r)
    holes = [b.main,b.service,*b.windows()]
    left = -w
    for k,(x,width,sill,head) in enumerate(sorted(holes)):
        arch = b.upper and x==b.main[0]
        lo,hi = x-width/2,x+width/2
        q = .24 if arch else .14 if sill<1 else .09
        yield box('Wall_'+str(k),2,'stone',left,lo-q,0,a,0,h)
        if sill:
            yield box('Sill_'+str(k),2,'cut',lo-q,hi+q,0,a,0,sill)
        for j,edge in enumerate([lo-q,hi]):
            yield box(f'Jamb_{k}_{j}',2,'cut',edge,edge+q,0,a,sill,head)
        if arch:
            # Каменное кольцо сегментной арки. Заделка по верхнему контуру каждого клина.
            rise=.29
            R=(rise*rise+(width/2)**2)/(2*rise)
            theta=asin(width/(2*R))
            def arc(i,t):
                f = theta*(2*i/11-1)
                return (x+(R+t)*sin(f),head+(R+t)*cos(f)-(R-rise))
            for i in range(11):
                p0,p1=arc(i,0),arc(i+1,0)
                c0,c1=arc(i,q),arc(i+1,q)
                yield prism(f'Arch_{i:02}',2,'cut',1,0,a,[p0,p1,c1,c0])
                yield prism(f'Crown_{i:02}',2,'stone',1,0,a,[c0,c1,(c1[0],h),(c0[0],h)])
            for j,(end,u,v) in enumerate([(lo-q,arc(0,0),arc(0,q)),(hi+q,arc(11,0),arc(11,q))]):
                yield prism(f'Haunch_{j}',2,'stone',1,0,a,[(end,head),u,v,(v[0],h),(end,h)])
        else:
            yield box('Lintel_'+str(k),2,'cut',lo-q,hi+q,0,a,head,head+.21)
            yield box('Above_'+str(k),2,'stone',lo-q,hi+q,0,a,head+.21,h)
        left=hi+q
    yield box('Wall_end',2,'stone',left,w,0,a,0,h)


def firebox(b):
    """Топка и короб для камней. Три отдельные арки и узкий дымовой стояк."""
    x,y=b.stove
    yield box('OvenFoot',1,'base',x-.9,x+.9,y-.86,y+.95,-1.55,0)
    yield box('Hearth',3,'oven',x-.85,x+.85,y-.75,y+.85,0,.26)
    for edge in [-1,1]:
        a= x-.85 if edge<0 else x+.55
        yield box(f'OvenWall_{edge}',3,'oven',a,a+.30,y-.75,y+.85,.26,1.04)
    yield box('Fireback',3,'oven',x-.55,x+.55,y+.60,y+.85,.26,1.04)
    for k in range(3):
        v=y-.74+k*.53
        for i in range(9):
            def arc(j,r):
                return x+r*cos(j*pi/9),1.04+r*sin(j*pi/9)
            yield prism(f'Rib{k}_{i}',3,'oven',1,v,v+.25,
                        [arc(i,.55),arc(i,.75),arc(i+1,.75),arc(i+1,.55)])
    # Загрузка камней и сбор дыма разделены по высоте. Раструб с переходом на 0,74 м.
    seat=1.04+.75*cos(pi/18)
    for k in range(3):
        v=y-.74+k*.53
        yield box(f'StoneBed_{k}',3,'oven',x-.78,x+.78,v,v+.25,seat,1.96)
    for j in [-1,1]:
        p=x+j*.69
        yield box(f'Hood_{j}',3,'oven',p-.09,p+.09,y-.74,y+.78,1.96,2.45)
    # Спереди чистка и топка. Заднее окно поддачи на стороне мокрой комнаты.
    yield box('HoodFront',3,'oven',x-.6,x+.6,y-.74,y-.58,1.96,2.45)
    for i,edge in enumerate((-.60,.29)):
        yield box(f'HoodJamb_{i}',3,'oven',x+edge,x+edge+.31,y+.61,y+.78,1.96,2.45)
    yield box('HoodLintel',3,'oven',x-.29,x+.29,y+.61,y+.78,2.32,2.45)
    for i,(l,r,s,t) in enumerate([(-.78,.78,-.74,-.19),(-.78,.78,.19,.78),
                                   (-.78,-.19,-.19,.19),(.19,.78,-.19,.19)]):
        yield box(f'HoodTop_{i}',3,'oven',x+l,x+r,y+s,y+t,2.45,2.66)
    top=b.attic+3.98
    for i,(l,r,s,t) in enumerate([(-.37,.37,-.37,-.19),(-.37,.37,.19,.37),
                                   (-.37,-.19,-.19,.19),(.19,.37,-.19,.19)]):
        yield box(f'Flue_{i}',3,'oven',x+l,x+r,y+s,y+t,2.66,top)


def heat(b):
    # Повернуть устье вдоль конька, поддавать через дальнюю щёку из парной.
    s,t=b.stove
    for piece in firebox(b):
        piece.vertices=[(s+y-t,t+x-s,z) for x,y,z in piece.vertices]
        piece.faces=[tuple(reversed(f)) for f in piece.faces]
        yield piece


def lengths(b,key,g,role,start,end,*rest):
    # Поперечные рамы совпадают с осями сёдел. Длина партии 5,2 / 4,6 м.
    xs=[start]+b.frames[8:-1:8]+[end]
    for j,(l,r) in enumerate(zip(xs,xs[1:])):
        yield box(f'{key}_{j}',g,role,l,r,*rest)


def span(b):
    t,h,l=b.span/2,b.plate,b.length/2
    for i,p in enumerate([.3,2*t-.3]):
        yield from lengths(b,f'Bond_{i}',4,'beam',-l,l,p-.13,p+.13,h,h+.2)
    for i,x in enumerate(b.frames[4:-1:4]):
        yield box(f'Pad_{i}',1,'base',x-.41,x+.41,t-.41,t+.41,-1.55,0)
        yield box(f'Pedestal_{i}',2,'cut',x-.29,x+.29,t-.29,t+.29,0,.4)
        yield box(f'Pier_{i}',4,'beam',x-.16,x+.16,t-.16,t+.16,.4,h-.36)
        yield box(f'Saddle_{i}',4,'timber',x-.59,x+.59,t-.16,t+.16,h-.36,h-.16)
        for j in [-1,1]:
            yield knee(f'Head_{i}_{j}',4,1,t,x+j*.16,h-.36,.33*j,-.58,.12)
    yield from lengths(b,'Spine',4,'beam',-l+b.wall,l-b.wall,t-.155,t+.155,h-.16,h+.2)
    for i,x in enumerate([-l+b.wall,l-b.wall-.32]):
        yield box(f'SpineSeat_{i}',2,'cut',x,x+.32,t-.21,t+.21,0,h-.16)


def joists(b, ceiling):
    h=b.attic if ceiling else b.floor-.05
    g=7 if ceiling else 5
    label='Tie' if ceiling else 'Joist'
    for i,x in enumerate(b.frames):
        if i==b.stack:
            continue
        if not ceiling and 23<i<29:
            yield box(f'{label}_{i}',g,'timber',x-.09,x+.09,-.09,7.38,h-.26,h)
            yield box(f'Tail_{i}',g,'timber',x-.09,x+.09,8.68,b.span+.09,h-.26,h)
        else:
            yield box(f'{label}_{i}',g,'timber',x-.09,x+.09,-.09,b.span+.09,h-.26,h)
    # Обрезанные балки упираются торцами в обмены между целыми.
    x,t=b.stove
    for j,(a,c) in enumerate(((t-.78,t-.6),(t+.60,t+.78))):
        yield box(f'{label}Exchange_{j}',g,'beam',x-.59,x+.59,a,c,h-.26,h)
    for j,(a,c) in enumerate(((-.09,t-.78),(t+.78,b.span+.09))):
        yield box(f'{label}Short_{j}',g,'timber',x-.09,x+.09,a,c,h-.26,h)
    if not ceiling:
        for i,y in enumerate([7.38,8.50]):
            yield box(f'Header_{i}',g,'beam',b.frames[23]+.09,b.frames[29]-.09,y,y+.18,h-.26,h)


def flight(b):
    start,top=b.frames[29]-.09,b.floor
    n=21
    pitch=.242
    for i in range(n-1):
        x=start-(n-1-i)*pitch
        z=(i+1)*top/n
        yield box(f'Tread_{i:02}',5,'step',x,x+pitch,7.63,8.43,z-.062,z)
    for i,y in enumerate([7.56,8.43]):
        x=start-(n-1)*pitch
        yield prism(f'Carriage_{i}',5,'beam',1,y,y+.07,[(x,0),(x,top/n),(start,top),(start,top-.23)])


def upper_frame(b):
    h,d=b.floor,b.depth
    for j,y in enumerate([.3,d-.3]):
        for k,r in enumerate([h,h+2.36]):
            yield from lengths(b,f'Rail_{j}_{k}',6,'beam',-b.width/2,b.width/2,y-.10,y+.10,r-(.05 if k==0 else 0),r+.20)
        for i,x in enumerate(b.frames[::4]):
            yield box(f'Post_{j}_{i}',6,'timber',x-.10,x+.10,y-.10,y+.10,h+.2,h+2.36)
            if i<8:
                v=b.frames[i*4+4]
                if i in (0,3,7):
                    side=1 if i!=7 else -1
                    edge=(x+.1 if side==1 else v-.1)
                    yield knee(f'Brace_{j}_{i}',6,1,y,edge,h+2.36,1.55*side,-1.76,.20)
                else:
                    for m,z in enumerate([h+.89,h+1.94]):
                        yield box(f'WindowRail_{j}_{i}_{m}',6,'timber',x+.1,v-.1,y-.10,y+.10,z,z+.135)
    for i,x in enumerate(b.frames[::4]):
        if not i or i==8:
            for j,z in enumerate([h,h+2.36]):
                for k,(a,c) in enumerate(((.4,d/2),(d/2,d-.4))):
                    yield box(f'GableRail_{i}_{j}_{k}',6,'beam',x-.10,x+.10,a,c,z-(.05 if j==0 else 0),z+.20)
            for k,y in enumerate([2.62,d-2.62]):
                yield box(f'GablePost_{i}_{k}',6,'timber',x-.10,x+.10,y-.10,y+.10,h+.2,h+2.36)
                m=1 if not k else -1
                yield knee(f'GableKnee_{i}_{k}',6,0,x,y+m*.1,h+2.36,1.38*m,-1.54,.20)
        yield box(f'AxialPost_{i}',6,'timber',x-.10,x+.10,d/2-.10,d/2+.10,h+.20,h+2.36)
    yield from lengths(b,'CentralSill',6,'beam',b.frames[0]+.10,b.frames[-1]-.10,d/2-.10,d/2+.10,h-.05,h+.20)
    yield from lengths(b,'Purlin',6,'beam',b.frames[0]+.10,b.frames[-1]-.10,d/2-.10,d/2+.10,h+2.36,h+2.56)


def truss(b):
    z,t,k=b.attic,b.span/2,b.slope
    # Нижняя кромка в плоскости пятки, верхняя параллельна ей.
    def foot(q):
        return z+k*(q-.35)
    collar=foot(2.82)
    for j,p in enumerate([2.98,b.span-2.98]):
        yield from lengths(b,f'Runner_{j}',8,'beam',b.frames[0]-.08,b.frames[-1]+.08,p-.1,p+.1,
                  collar-.25,collar)
        for i,x in enumerate(b.frames[::4]):
            yield box(f'Stool_{j}_{i}',8,'timber',x-.08,x+.08,p-.09,p+.09,z,collar-.25)
            for m in (-1,1):
                if (m<0 and i==0) or (m>0 and i==len(b.frames[::4])-1):
                    continue
                yield knee(f'Stiff_{j}_{i}_{m}',8,1,p,x+m*.08,collar-.25,.76*m,-1.05,.125)
    x,y=b.stove
    for j,(u,v) in enumerate(((y-.77,y-.59),(y+.59,y+.77))):
        yield prism(f'RoofExchange_{j}',9,'roof',0,x-.606,x+.606,
                    [(u,foot(u)),(v,foot(v)),(v,foot(v)+.28),(u,foot(u)+.28)])
    for i,x in enumerate(b.frames):
        if i==b.stack:
            u,v=y-.77,y+.77
            yield prism('PitchLow',9,'roof',0,x-.074,x+.074,
                        [(.17,z),(.35,z),(u,foot(u)),(u,foot(u)+.28),(.17,foot(.17)+.28)])
            yield prism('PitchHigh',9,'roof',0,x-.074,x+.074,
                        [(v,foot(v)),(t,foot(t)),(t,foot(t)+.28),(v,foot(v)+.28)])
        for j in ([1] if i==b.stack else [0,1]):
            section=[(.17,z),(.35,z),(t,foot(t)),(t,foot(t)+.28),(.17,foot(.17)+.28)]
            if j:
                section=[(b.span-u,h) for u,h in section]
            yield prism(f'Rafter_{i}_{j}',9,'roof',0,x-.074,x+.074,section)
        yield prism(f'Collar_{i}',9,'timber',0,x-.068,x+.068,
                    [(2.82,collar),(b.span-2.82,collar),(b.span-2.82-.18/k,collar+.18),(2.82+.18/k,collar+.18)])
        if i in (0,len(b.frames)-1):
            yield box(f'King_{i}',9,'beam',x-.07,x+.07,t-.09,t+.09,z,collar)
            for m in [-1,1]:
                yield knee(f'GableBrace_{i}_{m}',9,0,x,t+.09*m,collar,1.31*m,-1.72)


def scaffold(b):
    for i,x in enumerate([-2,0,2]):
        for j,y in enumerate([-1.83,-.75]):
            yield box(f'Pole_{i}_{j}',10,'lift',x-.06,x+.06,y-.06,y+.06,-.12,4.14)
        yield box(f'Cross_{i}',10,'lift',x+.06,x+.16,-1.95,-.63,2.41,2.54)
    for j in range(4):
        y=-1.76+j*.24
        yield box(f'Walk_{j}',10,'lift',-2.25,2.25,y,y+.227,2.54,2.60)
    for j,z in enumerate([3.11,3.57]):
        yield box(f'Guard_{j}',10,'lift',-2.08,2.08,-1.94,-1.89,z,z+.11)
    yield prism('Scissor',10,'lift',1,-1.99,-1.94,[(-2,0),(-2,.13),(2,2.51),(2,2.38)])


def parts(b, explode=False):
    yield from stonework(b)
    for gen in [heat(b),span(b),joists(b,not b.upper),truss(b)]:
        for part in gen:
            part.vertices=[b.local(*pt) for pt in part.vertices]
            yield part
    if b.upper:
        yield from flight(b)
        yield from upper_frame(b)
        yield from joists(b,True)
    if explode:
        yield from scaffold(b)
