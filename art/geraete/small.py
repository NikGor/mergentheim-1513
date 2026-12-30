"""Игровые уровни утвари. Размеры привязаны к остову, временные подпорки исключены."""
from math import cos, sin, sqrt, radians, atan, pi
from mathutils import Vector
from parts import loft, rx
from game_mesh import IRON,OAK,NEW,BOARD,STONE,DARK,ROPE
from spec import CHANNEL,BANK,THICK,DECKS,FALL


def barrel(m,water=False):
    if m.lod<0:
        m.bar((0,0,0),(0,0,.9),.324,OAK,10)
        return
    if m.lod==2:
        m.lathe((0,0,0),[(0,.255),(.45,.324),(.9,.255)],BOARD,6)
        return
    if m.lod==1:
        m.lathe((0,0,0),[(0,.26),(.45,.324),(.9,.26)],BOARD,9)
        for z in (.17,.73):
            m.ring((0,0,z),.275,.301,.053,OAK,7,wet=.32,tone=.71)
        if water:
            m.bar((0,0,.896),(0,0,.904),.223,'MAT_Water',6,wet=1.)
        return

    # Бок клёпки и фаска образуют шов. Снизу и за днищем скрытые грани сняты.
    n=18
    angles=[i*2*pi/n+.024*sin(7.97*i) for i in range(n)]
    def polar(i,r,z,offset=0):
        a=angles[i%n]+offset
        return (r*cos(a),r*sin(a),z)
    for i in range(n):
        grain=.0016*cos(5.41*i)
        top=.9+.004*sin(i*7.8)
        out=[]
        for z,r in ((0,.255),(.18,.295),(.45,.324),(.72,.295),(top,.255)):
            out.extend((polar(i,r-.008,z),polar(i,r+grain,z,.021),polar(i+1,r-.008,z)))
        fs=[(j,j+1,j+4,j+3) for j in range(12) if j%3!=2]
        out.extend((polar(i,.230,top),polar(i+1,.230,top),polar(i,.232,.775 if water else .855),
                    polar(i+1,.232,.775 if water else .855)))
        fs.extend(((12,13,14,16,15),(15,16,18,17)))
        m.add((out,fs),BOARD,2,age=.3+.23*sin(i*3.59),tone=.82+.4*((sin(i*13.8)*117)%1.),
              wet=.28 if water else .06)
    for z,mat in ((.002,BOARD),(.863,BOARD)) if not water else ((.002,BOARD),):
        m.add(([polar(i,.241,z) for i in range(n)],
               [tuple(range(n)) if z>.01 else tuple(reversed(range(n)))]),mat,0,wet=float(mat=='MAT_Water'))
    if water:
        m.bar((0,0,.782),(0,0,.794),.234,"MAT_Water",10,wet=1.)
    for i,z in enumerate((.09,.125,.23,.67,.775,.81)):
        r=.255+.040*min(z,.90-z)/.18 if min(z,.90-z)<.18 else .301
        bands=[]
        for j in range(n):
            t=z+.003*sin(4*angles[j]+39*z)
            bands.extend([polar(j,r+.012,t-.014),polar(j,r+.014,t+.014),polar(j,r-.009,t+.014)])
        faces=[]
        for j in range(0,n*3,3):
            k=(j+3)%(3*n)
            faces.append((j,k,k+1,j+1))
            if i in (1,2,3,5):
                faces.append((j+1,k+1,k+2,j+2))
        m.add((bands,faces),OAK,('hoop',Vector((0,0,1)),Vector((0,0,z))),
              tone=.70+.047*(i%3),age=.72,soot=.39,wet=.56)


def well(m):
    if m.lod<0:
        m.bar((0,0,0),(0,0,.86),.51,STONE,12)
        for s in (-1,1):
            m.box((s*.58,0,.875),(.14,.20,1.75))
        m.box((0,0,1.53),(1.54,.22,.22))
        m.box((.754,0,1.38),(.18,.12,.36))
        return
    close=m.lod==0
    if m.lod==2:
        m.bar((0,0,0),(0,0,.86),.51,STONE,8)
    elif close:
        for j in range(4):
            for i in range(12):
                a=(i+j*.5)*pi/6
                rows=[]
                for b in (a+.003,a+pi/6-.003):
                    lo=.76 if j==3 else .25333*j
                    hi=.86 if j==3 else lo+.25333
                    outside=(.51 if j==3 else .485)+.003*sin(i*3+j*5)
                    rows.append([(r*cos(b),r*sin(b),h) for h,r in
                            ((lo,.354),(lo,outside-.006),(lo+.009,outside),
                             (hi-.008,outside),(hi,outside-.005),(hi,.354))])
                m.add(loft(rows),STONE,('hoop',Vector((0,0,1)),Vector()),wet=.58 if j in (0,3) else .14)
        m.bar((0,0,.18),(0,0,.185),.36,DARK,12)
    else:
        m.ring((0,0,.38),.36,.485,.76,STONE,12,wet=.43)
        m.ring((0,0,.81),.35,.51,.10,STONE,24 if close else 12,wet=.73,age=.31)
        m.bar((0,0,.18),(0,0,.185),.36,DARK,12)
    for s in (-1,1):
        m.box((s*.584,0,.875),(.120,.17,1.75),OAK,wet=.22)
        if m.lod<2:
            m.box((s*.584,0,.062),(.171,.62,.124),OAK,wet=.64)
            for d in (-1,1):
                m.bar((s*.584,d*.27,.124),(s*.584,d*.085,.44),.049,OAK,4)
    if m.lod<2:
        m.bar((-.69,0,1.53),(.735,0,1.53),.043,OAK,12 if close else 6)
    m.bar((-.505,0,1.53),(.505,0,1.53),.106,BOARD,(20,10,6)[m.lod],age=.34)
    m.box((.698,0,1.39),(.07,.08,.36))
    if m.lod<2:
        m.bar((.733,0,1.25),(.842,0,1.25),.025,NEW if close else BOARD,8 if close else 5,age=.07)
        m.lathe((0,-.115,.50),[(0,.093),(.215,.12),(.215,.106),(.015,.081)],BOARD,
                12 if close else 7,wet=.87)
        for side in (-1,1):
            m.bar((side*.12,-.115,.703),(0,-.115,.838),.006,OAK,4)
    if close:
        turns=[((j/14-7)*.020,-.115*cos(pi*j/7),1.53-.115*sin(pi*j/7)) for j in range(99)]
        m.cord([*turns,(0,-.115,.838)],.009,6,wet=.48)
        for z,r in ((.543,.103),(.676,.119)):
            m.ring((0,-.115,z),r-.009,r+.004,.019,OAK,12,wet=.55)
    else:
        m.bar((0,-.115,1.53),(0,-.115,.838),.011,ROPE if m.lod==1 else OAK,3)


def bench(m):
    if m.lod<0:
        m.box((0,0,.235),(1.68,.37,.47))
        return
    m.box((0,0,.442),(1.68,.37,.056),BOARD,age=.24)
    for s in (-1,1):
        m.box((s*.638,0,.207),(.062,.32,.414))
        if m.lod==0:
            m.box((s*.638,0,.036),(.107,.36,.072),OAK,wet=.4)
            m.box((s*.684,0,.198),(.032,.053,.085),NEW)
    if m.lod<2:
        m.box((0,0,.198),(1.38,.062,.105))


def trough(m):
    if m.lod<0 or m.lod==2:
        m.box((0,0,.265),(1.836,.54,.53),BOARD)
        return
    shell=[(-.19,.12),(.19,.12),(.27,.53),(.205,.53),(.146,.19),(-.146,.19),(-.205,.53),(-.27,.53)]
    m.add(loft([[(x,y,z) for y,z in shell] for x in (-.87,.87)]),BOARD,0,wet=.65)
    for d in (-1,1):
        m.box((d*.597,0,.060),(.123,.645,.12),OAK,wet=.73)
        end=[(-.19,.12),(.19,.12),(.27,.53),(-.27,.53)]
        m.add(loft([[(d*.894+x,y,z) for y,z in end] for x in (-.024,.024)]),OAK,2,wet=.55)
        if m.lod==0:
            m.box((d*.54,.004,.137),(.064,.41,.035),IRON)
            for s in (-1,1):
                m.box((d*.54,s*.233,.323),(.064,.021,.41),IRON,rx(-s*.195))
    m.box((0,0,.31),(1.731,.347,.015),'MAT_Water',wet=.94)


def wood(m):
    if m.lod<0 or m.lod==2:
        m.box((0,0,.298),(1.64,.57,.596),OAK)
        if m.lod==2:
            m.box((0,0,.69),(1.07,.57,.188),BOARD)
        return
    for d in (-1,1):
        m.box((0,d*.184,.042),(1.725,.09,.084),wet=.49)
        m.box((d*.82,0,.356),(.056,.068,.712))
    if m.lod==1:
        r=.079
        for row in range(5):
            z=.084+r+sqrt(3)*r*row
            m.box((0,0,z),((10-row)*2*r,.57,.155),BOARD if row%2 else OAK,grain=1)
        return
    # Наклон постели ищем по двум точкам касания с предыдущим рядом.
    previous=[]
    for row in range(5):
        current=[]
        for j in range(10-row):
            k=11*row+17*j
            x=(j-(9-row)/2)*.158
            y=.033*sin(k)
            left,right=-.048,.048
            def seat(slope):
                levels=[]
                for side in (-1,1):
                    edge=previous[j+(side+1)//2]
                    candidates=[]
                    for (u,z),(v,w) in zip(edge,edge[1:]):
                        u+=side*.079;v+=side*.079
                        for q in [max(left,u),min(right,v)]:
                            if max(left,u)<=q<=min(right,v):
                                candidates.append(z+(q-u)*(w-z)/(v-u)-slope*q)
                    levels.append(max(candidates))
                return levels
            slope=0.
            base=.084
            if row:
                lo,hi=-1.,1.
                for _ in range(26):
                    slope=(lo+hi)/2
                    l,r=seat(slope)
                    if l<r:lo=slope
                    else:hi=slope
                assert abs(l-r)<1e-6
                base=max(l,r)
            peak=.084+.134*(row+1)+.016*cos(k*2+.4)
            dl=.029*sin(k*1.71+row+.8)
            # Длинные грани скола, излом у наружной дуги.
            top=[(-.076,peak-.057-.013*sin(k)),(-.041,peak-dl),(.041,peak+dl),(.076,peak-.054+.015*cos(k))]
            current.append(top)
            shape=[(left,base+slope*left),(right,base+slope*right),*top[::-1]]
            rings=[]
            for s in ([-1,0,1] if row==4 or (row==3 and j%2==0) else [-1,1]):
                rings.append([(x+u+(.0024 if s==0 and i==2 else 0),max(-.318,min(.318,y+s*.285+.009*cos(k+2*i+s))),v) for i,(u,v) in enumerate(shape)])
            fresh=j<2 and row<3
            age=.09 if fresh else .38+.135*row
            m.split_log(rings,(1,3,4)[(row+j)%3],age=age,tone=1.04 if fresh else .88+.08*cos(k))
        previous=current

def ladder(m):
    a=radians(12)
    center=2.76*cos(a)/2+.008
    if m.lod<0:
        m.box((0,0,center),(.54,.083,2.76),OAK,rx(-a))
        return
    for sign in (-1,1):
        m.box((sign*.235,0,center),(.069,.077,2.76),BOARD,rx(-a))
    for i in range(9):
        z=.273+i*.278
        yy,zz=(z-1.38)*sin(a),z*cos(a)+.008
        if m.lod==2:
            if i in (0,4,8):
                m.add(([(-.23,yy,zz),(.23,yy,zz),(.23,yy,zz+.05),(-.23,yy,zz+.05)],[(0,1,2,3)]),OAK)
        else:
            m.bar((-.264,yy,zz),(.264,yy,zz),.024,OAK,8 if m.lod==0 else 4,age=.19)


def stall(m):
    if m.lod<0:
        m.box((0,-.577,.897),(1.590,1.17,.16))
        return
    for s in (-1,1):
        m.box((s*.864,.048,1.12),(.128,.216,2.24))
        if m.lod<2:
            m.box((s*.665,-.585,.906),(.070,1.04,.054))
            m.bar((s*.861,-.05,.395),(s*.665,-.999,.879),.037,OAK,4)
            m.bar((s*.70,-.024,.955),(s*.938,-.024,.955),.015,IRON,6)
    m.box((0,.10,.858),(1.60,.14,.136))
    m.box((0,.10,2.173),(1.6,.16,.134))
    n=5 if m.lod==0 else 1
    for j in range(n):
        m.box((0,.008-(j+.5)*1.18/n,.955),(1.59,1.18/n-.002,.044),BOARD,age=.18+j*.08)


def crossing(m,width):
    # Ноль у опоры на камне. Планки висят в просвете, верх доски на +100 мм.
    angle=rx(-atan(FALL))
    count=round(width/.2) if m.lod==0 else 1
    def board(x,y,z,size,mat):
        m.box(angle@Vector((x,y,z)),size,mat,angle,wet=.45)
    for i in range(count):
        board(0,(i+.5)*width/count-width/2,THICK/2,
              (CHANNEL+2*BANK,width/count-(.004 if count>1 else 0),THICK),BOARD)
    if m.lod in (0,1):
        for d in (-1,1):
            board(d*(CHANNEL/2-.035),0,-.024,(.062,width-.018,.048),OAK)
            if m.lod==0:
                for j in range(count):
                    x,y=d*.265,(j+.5)*.2-width/2
                    pegs=[angle@Vector((x+dx,y+dy,.1007)) for dx,dy in
                          ((-.007,-.007),(.007,-.007),(.007,.007),(-.007,.007))]
                    m.add((pegs,[(0,1,2,3)]),OAK,2,wet=.58)
