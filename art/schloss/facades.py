"""Наружные объёмы. Ведомость тел в осях моста. Уровни 0,1,2 и отдельная физика."""
from collections import defaultdict
from math import ceil, cos, sin, pi
import numpy as np
import frame as f
import scheme as s

ALL=(0,1,2)
MID=(0,1)
NEAR=(0,)
COL=(3,)
STONE="Rubble"
CUT="Ashlar"
OAK="Oak_Old"
LIME="Lime"
TILE="Tile"
BOARD="Board"
IRON="Iron"
DARK="Dark"
GLASS="Glass"
OUT=defaultdict(list)
PART={}
asset=None


def put(part,mat,lods=ALL):
    OUT[asset].append((part,mat,lods))


def make(op,mat,*args,lods=ALL):
    op("", "", mat, *args)
    put(f.PARTS.pop(),mat,lods)


def prism(poly,z,t,m=STONE,l=ALL):
    make(f.extrude,m,poly,z,t,lods=l)


def block(p,q,z,t,w,m=OAK,l=NEAR):
    prism(s.strip(p,q,w),z,t,m,l)


def bar(p,q,w,m=OAK,l=NEAR,h=None):
    make(f.beam,m,p,q,w,h or w,lods=l)


def cap(poly,h,H,m=TILE,l=ALL):
    f.mass_roof("",poly,h,H-h)
    put(f.PARTS.pop(),m,l)


def panel(a,b,h,H,m=TILE,l=ALL,fall=0.):
    # В порядке обхода вдоль карниза, затем обратно по верхней кромке.
    q=np.array([[*a[0],h],[*a[1],h],[*b[1],H],[*b[0],H]])
    q[[1,2],2]+=fall
    span=max(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[3]-q[2]))
    run=np.linalg.norm(q[3]-q[0])
    if span<6 or run<2 or 0 not in l or m!=TILE:
        make(f.loft,m,q-[0,0,.17],q,lods=l)
        return
    make(f.loft,m,q-[0,0,.17],q,lods=tuple(k for k in l if k!=0))
    # Разные участки одного ската обожжены и намокают неодинаково.
    # Четыре исходных кромки сохранены. Сетка даёт опорные точки маске Wear.
    nx,ny=ceil(span/1.36),ceil(run/1.38)
    cells=[]
    for j in range(ny+1):
        p,t=q[0]+(q[3]-q[0])*j/ny,q[1]+(q[2]-q[1])*j/ny
        cells.extend(np.linspace(p,t,nx+1))
    stride=nx+1
    faces=[]
    for j in range(ny):
        for i in range(nx):
            k=j*stride+i
            faces.append([k,k+1,k+1+stride,k+stride])
    boundary=[*range(nx),*(j*stride+nx for j in range(ny)),
              *(ny*stride+j for j in range(nx,0,-1)),*(j*stride for j in range(ny,0,-1))]
    count=len(cells)
    cells.extend(np.array(cells)[boundary]-[0,0,.17])
    for i,vert in enumerate(boundary):
        k=(i+1)%len(boundary)
        faces.append([vert,boundary[k],count+k,count+i])
    # Не оставляем n-угольник с коллинеарными точками при триангуляции.
    centre=len(cells)
    cells.append(q.mean(0)-[0,0,.17])
    faces.extend([[centre,count+i,count+(i+1)%len(boundary)] for i in range(len(boundary))])
    put(f.Piece("cover","slope",m,np.array(cells),faces,np.zeros(3)),m,NEAR)


def side(a,b):
    v=s.unit(np.subtract(b,a))
    return v,np.array([v[1],-v[0]])


def gable(q,h,rise,m=LIME,l=ALL,over=.39,detail=True):
    """Щипцы по коротким рёбрам, отлив за наружную стену."""
    a,b,c,d=np.asarray(q)
    if np.linalg.norm(b-a)>np.linalg.norm(d-a):
        a,b,c,d=b,c,d,a
    e,f1=(a+b)/2,(c+d)/2
    v=s.unit(f1-e)
    # Отдельный каменный или обмазанный щипец под кровельным листом.
    make(f.loft,m,[[*a,h],[*b,h],[*e,h+rise]],[[*d,h],[*c,h],[*f1,h+rise]],lods=l)
    x,y=e-v*over,f1+v*over
    for A,B in ((a,d),(b,c)):
        u=s.unit(A-e)
        p,t=A-v*over+u*over,B+v*over+u*over
        panel([p,t],[x,y],h+(.14-over*rise/np.linalg.norm(A-e)),h+rise+.2,TILE,l)
        if detail:
            tile_edge(np.r_[p,h+.149-over*rise/np.linalg.norm(A-e)],np.r_[t,h+.149-over*rise/np.linalg.norm(A-e)],np.r_[-u*.22,.22*rise/np.linalg.norm(A-e)])
            bar((*p,h-.2),(*t,h-.2),.155,OAK,MID)
            for i,j in ((p,x),(t,y)):
                bar((*i,h-.2),(*j,h+rise+.11),.185,OAK,MID)
    if detail:
        bar((*x,h+rise+.225),(*y,h+rise+.225),.21,TILE,MID)


def facade(a,b):
    # У ориентированного против часовой стрелки кольца y смотрит наружу.
    u,n=side(a,b)
    def part(x,z,w,h,m=OAK,y=.035,d=.07,l=NEAR):
        t=a+u*x+n*y
        block(t-u*w/2,t+u*w/2,z,z+h,d,m,l)
    return part


def door(a,b,z,w=1.5,h=2.65,x=None,hay=False):
    a,b=np.array(a),np.array(b)
    if x is None:
        x=np.linalg.norm(b-a)/2
    u,n=side(a,b)
    add=facade(a,b)
    add(x,z,w+.19,h+.09,DARK,.015,.04,MID)
    add(x,z+.04,w,h-.04,BOARD,.046,.048,MID)
    stone=OAK if hay else CUT
    for j in range(max(4,round(w/.20))):
        width=w/max(4,round(w/.20))
        add(x-w/2+(j+.5)*width,z+.05,width-.011,h-.06,OAK,.074,.028,NEAR)
    for d in (-1,1):
        add(x+d*(w/2+.088),z-.15,.18,h+.15,stone,.088,.24,MID)
        for t in (.20,.79):
            add(x+w*.33*d,z+t*h,w*.40,.082,IRON,.084,.04)
        add(x+w*.072*d,z+.42*h,.065,.30,IRON,.096,.04)
        p=a+(x+w*.072*d)*u+.172*n
        point=np.r_[p,z+.46*h]
        links(point,point+np.r_[0.,0.,.031],1,.073,.085,.014,horizontal=np.r_[u,0.])
    add(x,z+h,w+.53,.23,stone,.09,.31,MID)
    add(x,z-.11,w+.38,.16,stone,.16,.44)
    add(x,z+.04,.025,h-.04,DARK,.076,.018)
    # Откосные доски на двери амбара.
    if hay:
        for d in (-1,1):
            p=a+x*u+.11*n
            bar((*(p+.46*w*u*d),z+.21*h),(*(p+.06*w*u*d),z+.78*h),.085)


def light(a,b,x,z,w=.91,h=1.53,shutters=False,church=False):
    add=facade(a,b)
    u,n=side(a,b)
    add(x,z,w+.15,h+.12,DARK,.014,.058,MID)
    add(x,z+.06,w-.08,h-.09,GLASS,.05,.03,NEAR)
    for d in (-1,1):
        add(x+d*(w/2+.052),z,.115,h,CUT,.082,.18,NEAR)
        if shutters:
            add(x+d*(w*.76+.14),z+.035,w*.47,h-.055,BOARD,.066,.10)
            for k in (.19,.78):
                add(x+d*(w*.76+.14),z+h*k,w*.49,.052,IRON,.125,.025)
    add(x,z-.108,w+.4,.14,CUT,.108,.27,MID)
    add(x,z,.075,h,CUT if church else OAK,.096,.083,NEAR)
    add(x,z+h*.66,w,.085,OAK,.095,.075)
    if church:
        p=np.asarray(a)+x*u+n*.028
        tri=[(*(p+u*t),z+h+y) for t,y in ((-w/2,0),(w/2,0),(0,w*.84))]
        make(f.loft,DARK,tri,np.array(tri)+np.r_[n*.05,0],lods=MID)
        for d in (-1,1):
            bar((*(p+.10*n+u*d*(w/2+.05)),z+h),(*(p+.10*n),z+h+w*.9),.145,CUT,MID)
            for t in (-.11,.11):
                add(x+d*.25*w+t,z,.031,h,IRON,.088,.026)
        bar((*(p+.07*n),z+h),(*(p+.07*n),z+h+w*.7),.09,CUT,NEAR)
    else:
        add(x,z+h,w+.32,.156,CUT,.084,.21,NEAR)


def quoins(a,b,base,top):
    part=facade(a,b)
    k=ceil((top-base)/.47)
    h=(top-base)/k
    for j in range(k):
        width=.62 if j%2==0 else .39
        part(width*.5,base+j*h,width,h-.015,CUT,.022,.07)


def timber(a,b,h,t,sill=True):
    u,n=side(a,b)
    w=np.linalg.norm(np.subtract(b,a))
    add=facade(a,b)
    count=max(1,round(w/3.5))
    if sill:
        add(w*.5,h,w,.18,OAK,.075,.15,MID)
    add(w*.5,t-.17,w,.17,OAK,.075,.15,MID)
    for k in range(count+1):
        x=.12+(w-.24)*k/count
        add(x,h,.2,t-h,OAK,.09,.18,MID)
        if k in (0,count):
            p=a+x*u+n*.088
            bar((*p,t-.4),(*(p+u*(1 if k==0 else -1)*1.32),h+.25),.165,OAK,MID)
        if k<count:
            add(x+(w-.24)/count/2,h+.86,(w-.24)/count,.14,OAK,.068,.14)


def flue(p,h,H,l=ALL):
    x,y=p
    prism(s.rect(x-.45,y-.41,x+.45,y+.41),h,H,CUT,l)
    prism(s.rect(x-.54,y-.5,x+.54,y+.5),H-.16,H+.08,CUT,MID)
    prism(s.rect(x-.36,y-.31,x+.36,y+.31),H+.08,H+.1,DARK,NEAR)


def outer_gate(centre,u,v,z,w,d,H,rise):
    # Открытый проход для вьючной лошади и телеги. Крылья створок сложены в проезде.
    def p(x,y):
        return centre+u*x+v*y
    def q(a,b,c,e):
        return [p(x,y) for x,y in s.rect(a,b,c,e)]
    for k in (-1,1):
        a,b=sorted((k*1.6,k*w/2))
        prism(q(a,-d/2,b,d/2),z-1.8,z+H,STONE,(*ALL,3))
        x=k*1.54
        prism(q(x-.06,-d/2+.48,x+.06,-d/2+2.18),z+.03,z+2.87,BOARD,MID)
        for f0 in (.4,2.4):
            block(p(x,-d/2+.48),p(x,-d/2+1.93),z+f0,z+f0+.09,.15,IRON)
    prism(q(-1.6,-d/2,1.6,d/2),z+4.30,z+H,STONE,(*ALL,3))
    for k in (-1,1):
        y=k*d/2
        a,b=p(k*w/2,y),p(-k*w/2,y)
        for x in (-1.6,1.6):
            A,B=sorted((x,x+np.sign(x)*.39))
            prism(q(A,y-.14,B,y+.14),z-.16,z+2.75,CUT,MID)
            for zz in (.25,1.13,1.91):
                prism(q(A-.03,y-.17,B+.03,y+.17),z+zz,z+zz+.31,CUT,NEAR)
        arc=[np.array([1.6*cos(t),2.75+1.55*sin(t)]) for t in np.linspace(0,pi,18)]
        for i,(l,r) in enumerate(zip(arc,arc[1:])):
            def span(profile,start,end,mat,lods):
                make(f.loft,mat,*[ [(*p(x,j),z+h) for x,h in profile] for j in (start,end)],lods=lods)
            L,R=[(x*1.245,2.75+(h-2.75)*1.25) for x,h in (l,r)]
            span([l,r,R,L],y-.15,y+.15,CUT,MID)
            if i not in (0,16):
                span([l,r,(r[0],4.32),(l[0],4.32)],y,0,STONE,ALL)
        for x in (.23,.50,.77):
            light(a,b,w*x,z+H-2.31,.6,1.22)
        quoins(a,b,z-.3,z+H)
    for k in (-1,1):
        a,b=p(k*w/2,-k*d/2),p(k*w/2,k*d/2)
        for x in (.28,.72):
            light(a,b,x*d,z+H-2.24,.6,1.16)
        quoins(a,b,z-.3,z+H)
    upper=q(-w/2-.24,-d/2-.24,w/2+.24,d/2+.24)
    prism(upper,z+H,z+H+.29,CUT,ALL)
    cap(upper,z+H+.29,z+H+rise)
    for a,b in zip(upper,np.roll(upper,-1,axis=0)):
        bar((*a,z+H+.30),(*b,z+H+.30),.22,OAK,MID)
        for t in np.linspace(.08,.92,9):
            pt=a+t*(b-a)
            bar((*pt,z+H-.32),(*pt,z+H),.17,CUT,NEAR)


def inner_gate():
    finish_portal()
    # Низ и свод обмерной сцены остаются видны в проходе.
    for name,p in PART.items():
        i=int(p.group[:2])
        if i in (9,10,11,12) or i==13 and name.startswith(("watch_gap","watch_sill","watch_head","flank","chain_slot")):
            m=dict(masonry=STONE,gear=IRON,iron=IRON,trim=CUT,voussoir=CUT,oak=BOARD,bedding=STONE)[p.color]
            put(p,m,(1,) if name in ("chain_1","chain_-1") else NEAR if i==12 else MID)
    for d in (-1,1):
        x,X=sorted((1.6*d,4.6*d))
        prism(s.rect(x,0,X,11.6),-5.0,0,STONE,ALL)
        prism(s.rect(x,0,X,11.6),0,s.WATCH,STONE,(2,))
        prism(s.rect(x,0,X,11.6),-1.7,s.WATCH,STONE,COL)
        for z in (1.20,):
            for y in (11.60,):
                a,b=sorted((1.6*d,2.10*d))
                prism(s.rect(a,y,b,y+.146),z-.26,z+.24,CUT,NEAR)
        for i in range(3):
            y=(0 if d<0 else 11.6)
            a,b=([-4.6,y],[4.6,y]) if d<0 else ([4.6,y],[-4.6,y])
            for t in (-2.4,0,2.4):
                z=7.01+i*4.48
                w=.42+i*.28
                add=facade(a,b)
                add(t+4.6,z,w,1.50,DARK,-.15,.058,MID)
                add(t+4.6,z-.16,w+.39,.16,CUT,.09,.28,MID)
                add(t+4.6,z+1.50,w+.24,.15,CUT,.045,.17,NEAR)
                add(t+4.6,z,.055,1.5,OAK,-.08,.055,NEAR)
                if i==2:
                    add(t+4.6,z+.95,w,.075,OAK,-.08,.055,NEAR)
        for y in [2.4,5.8,9.2]:
            a,b=(d*4.6,0),(d*4.6,11.6)
            if d<0:
                a,b=b,a
            light(a,b,y,16.0,.73,1.45)
    prism(s.rect(-1.6,0,1.6,11.6),3.0,s.WATCH,STONE,COL)
    prism(s.rect(-1.6,0,1.6,11.6),4.3,s.WATCH,STONE,(2,))
    for y in (0,11.6):
        a,b=([-4.6,y],[4.6,y]) if y==0 else ([4.6,y],[-4.6,y])
        quoins(a,b,0,19.2)
        # Клиновидный обклад, видимый на фоне грубой кладки.
        for j,t in enumerate(np.linspace(0,pi,16)[:-1]):
            xy=[(r*cos(t+u),2.7+r*sin(t+u)) for r,u in
                ((1.60,0),(2.05,0),(2.05,pi/15),(1.60,pi/15))]
            make(f.extrude,CUT,xy,y-.11,y+.11,1,lods=NEAR)
    for h in (10.13,14.61,18.96):
        prism(s.rect(-4.77,-.17,4.77,11.77),h-.12,h+.12,CUT,MID)
    for y,Y in ((-.37,4.70),(11.97,6.90)):
        q=[(-4.97,y),(4.97,y),(0,Y)]
        make(f.loft,TILE,[[*p,19.30] for p in q[:2]]+[[*q[2],25.92]],
             [[*p,19.50] for p in q[:2]]+[[*q[2],26.12]],lods=ALL)
    for d in (-1,1):
        panel([(d*4.97,-.37),(d*4.97,11.97)],[(0,4.7),(0,6.9)],19.5,26.12)
        for y,Y in ((-.37,4.7),(11.97,6.9)):
            bar((d*4.97,y,19.49),(0,Y,26.12),.20,TILE,MID)
    prism(s.rect(-4.96,-.36,4.96,11.96),19.16,19.40,OAK,ALL)
    bar((0,4.55,26.14),(0,7.05,26.14),.22,TILE,ALL)
    for y in (4.65,6.95):
        make(f.rod,IRON,(0,y,26),(0,y,27.15),.065,8,lods=MID)


def links(a,b,count,wide=.047,long=.093,wire=.015,horizontal=None):
    # Эллиптический контур кованого звена с круглым сечением, поворот через одно.
    axis=s.unit(b-a)
    u,v=f.ends(a,b)
    if horizontal is not None:
        u,v=np.cross(horizontal,axis),horizontal
    for i,centre in enumerate(np.linspace(a,b,count)):
        radial=u if i%2 else v
        face=v if i%2 else u
        vertices=[]
        sides=[]
        for j,t in enumerate(np.arange(12)*pi/6):
            point=centre+long*cos(t)*axis+wide*sin(t)*radial
            out=s.unit(wide*cos(t)*axis+long*sin(t)*radial)
            for k,ang in enumerate(np.arange(6)*pi/3):
                vertices.append(point+wire*(cos(ang)*out+sin(ang)*face))
                p=j*6+k
                q=j*6+(k+1)%6
                sides.append([p,q,(q+6)%72,(p+6)%72])
        make(f.mesh,IRON,vertices,sides,lods=NEAR)


def weathered_board(p,i):
    # По длинным кромкам сняты фаски. Лицо истёрто в двух колеях.
    a,b,c=p.vertices.min(0)
    A,B,C=p.vertices.max(0)
    left=.009+.005*sin(i*1.27)
    right=.010+.004*cos(i*3.1)
    rings=[]
    for j,x in enumerate((a,-1.34,-.85,-.37,.37,.85,1.34,A)):
        h=-.009 if j in (2,5) else -.002*cos(i+j)
        rings.append([(x,b,c),(x,B,c),(x,B,h-.014),(x,B-right,h),(x,b+left,h),(x,b,h-.013)])
    faces=[[5,4,3,2,1,0],[42,43,44,45,46,47]]
    for j in range(7):
        for k in range(6):
            a=6*j+k
            b=6*j+(k+1)%6
            faces.append([a,b,b+6,a+6])
    make(f.mesh,"Oak_Fresh" if i==42 else OAK,np.vstack(rings),faces,lods=NEAR)


def tile_edge(p,q,up,count=None):
    v=np.subtract(q,p)
    count=count or ceil(np.linalg.norm(v)/.21)
    for i in range(count):
        a,b=p+v*(i+.022)/count,p+v*(i+.974)/count
        drop=(.032+.021*sin(i*21.31))*s.unit(up)
        z=.011*cos(i*8.15)
        face=np.array([a-drop,b-drop,b+up,a+up])+[0,0,z]
        make(f.loft,TILE,face-[0,0,.061],face,lods=NEAR)


def finish_portal():
    rng=np.random.default_rng(42)
    for d in (-1,1):
        for j in range(7):
            a,b=sorted((d*1.593,d*(2.07+.10*(j%2))))
            h=j*2.7/7
            t=h+2.7/7-.011
            deep=.12+rng.random()*.032
            outline=[(a+.029,h),(b-.026,h+.003),(b,h+.028),(b,t-.043),(b-.026,t),
                     (a+.051,t-.002),(a,t-.021),(a,h+.024)]
            make(f.extrude,CUT,outline,-deep,.052,1,lods=NEAR)
        for t in (1.89,2.4,6.12,8.78):
            for j in (.38,1.3,2.19):
                make(f.rod,IRON,(d*2.49,t,j),(d*2.55,t,j),.059,8,lods=NEAR)
        # Каменные обкладки окон, решётки, ось и щека блока.
        x=d*1.86
        for y in (-.31,):
            for t in (-1,1):
                u=x+.19*t
                make(f.rod,IRON,(u-.073,y,6.45),(u+.073,y,6.45),.085,12,lods=NEAR)
                prism(s.rect(u-.054,-.51,u+.054,.032),6.12,6.77,OAK,NEAR)
        for x,t in ((d*2.4,0),(d*2.4,1),(d*2.4,2)):
            z=7.01+t*4.48
            prism(s.rect(x-.21-t*.14,-.048,x+.21+t*.14,.021),z+.96,z+1.04,OAK,NEAR)
    for x in np.linspace(-1.43,1.43,19):
        h=2.69+np.sqrt(1.59**2-(abs(x)+.078)**2)
        prism(s.rect(x-.072,1.38,x+.072,1.50),2.71,h,OAK,NEAR)
    for j in range(10):
        for d in (-1,1):
            y=1.65+j*.164
            prism(s.rect(1.63*d-.081,y,1.63*d+.081,y+.153),.06,2.67,OAK,NEAR)
    prism(s.rect(-1.61,1.34,1.61,1.57),2.685,2.87,OAK,NEAR)
    for j in range(20):
        x=-4.6+.46*j
        prism(s.rect(x+.006,-.221,x+.453,.045),9.962,10.272,CUT,NEAR)
    for d in (-1,1):
        t=PART[f"chain_{d}"].vertices.reshape(2,-1,3).mean(axis=1)
        links(t[0],t[1],50)



def bridge():
    plank=0
    for k,p in PART.items():
        i=int(p.group[:2])
        if i not in range(4,9) or k=="ramp":
            continue
        if k.startswith(("plank_","moving_plank_")):
            plank+=1
            weathered_board(p,plank)
            put(p,BOARD,(1,))
            continue
        put(p,dict(iron=IRON,gear=IRON,oak=OAK,grill=OAK,pile=OAK,board=BOARD,foot=STONE,bedding=CUT)[p.color],MID)
    prism(s.rect(-2.54,-17.8,2.54,-4.7),-.40,0,BOARD,(2,3))
    prism(s.rect(-2.08,-4.70,2.08,0),-.4,0,BOARD,(2,3))
    for d in (-1,1):
        x=d*2.6
        block((x,-17.6),(x,-4.7),0,1.15,.14,OAK,(2,3))
        block((1.86*d,-4.65),(1.86*d,0),0,.87,.10,OAK,COL)
    for d in (-1,1):
        x=d*1.86
        prism(s.rect(x-.142,-4.57,x+.142,-4.19),.021,.045,IRON,NEAR)
        for y in np.arange(-4.3,0,.4):
            make(f.rod,IRON,(x,y,.018),(x,y,.056),.033,8,lods=NEAR)
    for y in s.PIERS:
        for x in (-2,0,2):
            prism(s.rect(x-.15,y-.15,x+.15,y+.15),s.BED,-.4,OAK,(2,))
        for x in (-2.25,-1.5,-.75,0,.75,1.5,2.25):
            for t in np.arange(0,3.8,.538):
                make(f.rod,IRON,(x,y-.122-t,0),(x,y-.122-t,.014),.028,6,lods=NEAR)


def footbridge():
    def p(x,y,h):
        return (* (s.EAST_AT+s.EAST_OUT*(3+y)+s.EAST_DIR*x),
                s.EAST_Z+y/19*(s.FOOT_END-s.EAST_Z)+h)
    for i in range(72):
        y=i*19/72
        bar(p(-1.92,y+.132,-.05),p(1.92,y+.132,-.05),19/72-.008,BOARD,NEAR,.1)
    for d in (-1,1):
        x=d*2.01
        bar(p(x,0,1),p(x,19,1),.16,OAK,ALL)
        bar(p(x,0,.47),p(x,19,.47),.14,OAK,MID)
        bar(p(x,0,.5),p(x,19,.5),.14,OAK,COL,1)
    for y in np.linspace(.13,18.87,9):
        for d in (-1,1):
            x=d*2.01
            bar(p(x,y,-.37),p(x,y,1),.14,OAK,MID)
            bar(p(x*.78,y,-4.65),p(x*.78,y,-.42),.29,OAK,ALL)
        bar(p(-2.18,y,-.54),p(2.18,y,-.54),.28,OAK,ALL,.28)
    for x in np.linspace(-1.54,1.54,5):
        bar(p(x,0,-.25),p(x,19,-.25),.21,OAK,ALL,.30)
    bar(p(0,0,-.05),p(0,19,-.05),3.86,BOARD,(1,2,3),.10)

def wings():
    # Палас. Каменные откосы и четыре арки видны с моста. За проёмами глухие рамы.
    for k,p in PART.items():
        i=int(p.group[:2])
        if i in (14,16,17) and not k.startswith(("post","pad","strut")):
            mat=dict(voussoir=CUT,masonry=STONE if i==14 else LIME,bedding=STONE,roof=TILE,trim=CUT)[p.color]
            put(p,mat,MID)
        if k.startswith("eave_"):
            put(p,OAK,NEAR)
    prism(s.HALL,-5,0,STONE,ALL)
    prism(s.HALL,0,s.WALL_HEAD,LIME,(2,))
    prism(s.HALL,-2,s.WALL_HEAD,STONE,COL)
    for a,b in ((-26,-4.6),(4.6,38)):
        for j in range(4):
            x=a
            while x<b-.12:
                X=min(b,x+.64+.51*abs(sin(29.33*x+j)))
                z=s.WATER-.1+j*.31
                prism(s.rect(x,-.067-.026*sin(x*2.76),X-.011,.025),z,z+.30,CUT,NEAR)
                x=X
    for x in s.SLITS:
        prism(s.rect(x-.35,.40,x+.35,.54),1.06,2.08,DARK,MID)
    for j,x in enumerate(s.GARDEROBES):
        prism(s.rect(x-.075,-1.578,x+.075,-1.53),5.24,5.86,DARK,NEAR)
        tile_edge(np.array([x-1,-1.69,6.56]),np.array([x+1,-1.69,6.56]),np.array([0,.31,.066]))
    for x in s.ARCADE:
        prism(s.rect(x-.44,.17,x+.44,.23),5.12,6.83,GLASS,MID)
        for t in (-.18,.18):
            prism(s.rect(x+t-.023,.12,x+t+.023,.18),5.12,6.74,IRON,NEAR)
        prism(s.rect(x-.44,.09,x+.44,.18),6.12,6.19,OAK,NEAR)
        for d in (-1,1):
            prism(s.rect(x+d*.462-.075,-.12,x+d*.462+.075,.08),5.12,6.37,CUT,MID)
        prism(s.rect(x-.59,-.19,x+.59,.15),4.97,5.12,CUT,MID)
    for x in (8,12,16,20,24):
        prism(s.rect(x-.69,11.36,x+.69,11.45),5.12,6.95,GLASS,MID)
        add=facade((28.6,11.6),(4.6,11.6))
        for d in (-1,1):
            add(28.6-x+d*.74,5.10,.14,1.85,CUT,.06,.19,MID)
            add(28.6-x+d*1.16,5.15,.62,1.74,BOARD,.074,.115,NEAR)
            for h in (5.38,6.62):
                add(28.6-x+d*1.12,h,.63,.064,IRON,.15,.04,NEAR)
        add(28.6-x,5.12,.10,1.84,CUT,-.09,.16,MID)
        add(28.6-x,6.27,1.42,.09,CUT,-.09,.16,MID)
        for z in (4.94,6.95):
            add(28.6-x,z,1.95,.18,CUT,.064,.26,MID)
    door((28.6,11.6),(4.6,11.6),-.03,2.43,2.58)
    for x in (7.5,11.5,21.5,25.5):
        light((28.6,11.6),(4.6,11.6),28.6-x,1.48,.65,.78)
    # Конструктивный излом ската над пристенными кобылками.
    for y,t in ((-.69,1.3),(12.29,10.30)):
        tile_edge(np.array([4.62,y,8.74]),np.array([28.92,y,8.74]),np.array([0,(t-y)*.14,.238]))
        panel([(4.62,y),(28.92,y)],[(4.62,t),(28.92,t)],8.72,10.38)
        panel([(4.62,t),(28.92,t)],[(4.62,5.8),(28.92,5.8)],10.38,15.90)
        bar((4.63,y,8.52),(28.91,y,8.52),.18,OAK,MID)
    bar((4.66,5.8,15.95),(29,5.8,15.95),.25,TILE,MID)
    for x in (9.5,23.1):
        flue((x,4.35),12.8,16.75)
    for j,(q,h,r) in enumerate(((s.WEST,10.2,6.55),(s.SOUTH,9.8,6.1))):
        prism(q,-5,h,LIME,(*ALL,3))
        mid=np.mean(q,axis=0)
        prism(mid+(np.asarray(q)-mid)*1.004,-5,2.9,STONE,MID)
        a,b,c,d=np.asarray(q)
        gable(q,h,r)
        front,back=((a,b),(c,d)) if not j else ((b,c),(d,a))
        for n,(p,t) in enumerate((front,back)):
            length=np.linalg.norm(t-p)
            for i in range(6):
                x=(i+.52)*length/6
                if n==0 or i not in (2,3):
                    light(p,t,x,1.46,.30,.86)
                for k,z in enumerate((4.01,h-2.42)):
                    light(p,t,x,z,.81,1.32,bool(n and (k+i)%3!=2))
            if n:
                door(p,t,-.08,1.95,2.6)
            quoins(p,t,0,h)
            block(p,t,3.00,3.17,.32,CUT,MID)
        p,t=(d,a) if not j else (c,d)
        for z in (4.01,h-2.42,h+1.32):
            for x in (.34,.66):
                light(p,t,np.linalg.norm(t-p)*x,z,.71 if z<h else .41,1.24)
        if j:
            for x in (2.1,4.7,7.3):
                light(a,b,x,4.31)
                light(a,b,x,7.18)
            quoins(a,b,0,h)
        flue(q[0]+np.array([6,4.4] if not j else [4.4,14]),h+3,h+r+1.42)
    # Корпус повторяет излом острова. Конёк непрерывен.
    prism(s.NORTH,-5,8.25,LIME,(*ALL,3))
    for j in range(3):
        a,b,d,c=np.array([s.NORTH[j],s.NORTH[j+1],s.NORTH[-2-j],s.NORTH[-1-j]])
        x,y=(a+c)/2,(b+d)/2
        for p,q in ((a,b),(c,d)):
            p=p+.45*s.unit(p-x)
            q=q+.45*s.unit(q-y)
            panel([p,q],[x,y],8.17,13.65)
            bar((*p,8.09),(*q,8.09),.2,OAK,MID)
        bar((*x,13.69),(*y,13.69),.23,TILE,MID)
        for k,(p,t) in enumerate(((b,a),(c,d))):
            w=np.linalg.norm(t-p)
            for i in range(3):
                light(p,t,w*(.16+.33*i),5.6,1.02,1.57,k==1)
                if i!=1:
                    light(p,t,w*(.16+.33*i),1.22,.42,.90)
            if k:
                door(p,t,s.court((p+t)/2)-.08)
            block(p,t,3.81,3.99,.23,CUT,MID)
        if j==2:
            make(f.loft,LIME,[[*b,8.24],[*d,8.24],[*y,13.45]],
                 np.array([[*b,8.24],[*d,8.24],[*y,13.45]])-np.r_[s.unit(y-x)*.35,0])
            light(b,d,4.2,9.13,.53,1.22)
    flue((-26.4,25.1),10.7,14.61)
    # Лоток в шве мощения. Короткие бортовые камни с потемнением и зазорами.
    for j in range(64):
        for x in (4.997,5.676):
            y=11.72+j*.84
            h=s.court((x,y))
            prism(s.rect(x-.08,y,x+.084,y+.823),h-.092,h+.051+.009*sin(j*2.7),CUT,NEAR)
    # Прясла острова, каменный бруствер и накрытый черепицей гребень.
    for line in s.WALLS:
        for a,b in zip(line,line[1:]):
            length=np.linalg.norm(np.subtract(a,b))
            if b==(0,68):
                mid=np.array([5.34,68.-5.34*4/19])
                u=s.unit(np.subtract(b,a))
                block(a,mid-.33*u,s.BED,6.35,1.75,STONE,ALL)
                block(mid+.33*u,b,s.BED,6.35,1.75,STONE,ALL)
                block(mid-.33*u,mid+.33*u,.24,6.35,1.75,STONE,ALL)
                block(mid-.33*u,mid+.33*u,s.BED,-.42,1.75,STONE,ALL)
                block(mid-.54*u,mid+.54*u,.21,.53,2.,CUT,MID)
                block(mid-.49*u,mid+.49*u,-.52,-.37,3.54,CUT,MID)
                block(a,b,s.BED,6.35,1.75,STONE,COL)
            else:
                block(a,b,s.BED,6.35,1.75,STONE,(*ALL,3))
            block(a,b,6.26,6.48,1.99,CUT,ALL)
            u,n=side(a,b)
            for d in (-1,1):
                panel([a+d*1.1*n,b+d*1.1*n],[a,b],6.52,7.18)
            for x in np.arange(2,length,4.9):
                for d in (-1,1):
                    p=a+u*x+n*d*.886
                    block(p-u*.093,p+u*.093,4.64,5.63,.045,DARK,MID)


def chapel():
    nave,choir,aisle=s.CHURCH
    for i,(q,h,rise) in enumerate(((nave,10.,6.8),(choir,9.5,5.7),(aisle,6.1,2.7))):
        if i==0:
            # Глухая дверь глубже лицевой стены на 238 мм. Грубые LOD и COL замкнуты.
            prism(q,-4.8,h,LIME,(2,3))
            prism(s.rect(-9,43.39,0,63),-4.8,h,LIME,MID)
            for x,X in [(-9,-5.65),(-3.35,0)]:
                prism(s.rect(x,43,X,43.39),-4.8,h,LIME,MID)
            prism(s.rect(-5.65,43,-3.35,43.39),2.96,h,LIME,MID)
        else:
            prism(q,-4.8,h,LIME,(*ALL,3))
        a,b,c,d=np.asarray(q)
        if i<2:
            gable(q,h,rise)
        else:
            panel([a+[-.39,-.27],d+[-.39,.27]],[b+[0,-.27],c+[0,.27]],6.12,8.83)
            for p,t in ((a,b),(d,c)):
                make(f.loft,LIME,[[*p,6.1],[*t,6.1],[*t,8.68]],
                     np.array([[*p,6.1],[*t,6.1],[*t,8.68]])+[0,.15 if p is a else -.15,0],lods=ALL)
        for p,t in ((a,b),(b,c),(c,d),(d,a)):
            segments=[(p,t)]
            if np.allclose(p,a) and np.allclose(t,b) and i!=1:
                half=1.28 if i==0 else .80
                segments=[(p,(p+t)/2-[half,0]),((p+t)/2+[half,0],t)]
            for left,right in segments:
                block(left,right,-4.8,.78,.26,STONE,MID)
                block(left,right,.78,.97,.35,CUT,MID)
            quoins(p,t,.96,h)
        if i==0:
            import closeup
            closeup.entrance()
            closeup.traces()
            light(a,b,4.5,4.29,1.78,3.18,church=True)
            light(a,b,4.5,10.56,.75,1.67,church=True)
            # Коньковый крест без барочной главки.
            bar((-4.5,43,16.73),(-4.5,43,18.75),.11,IRON,ALL)
            bar((-5.02,43,18.09),(-3.98,43,18.09),.11,IRON,ALL)
        if i==1:
            for x in (2.05,4.,5.95):
                light(c,d,x,2.31,1.04,4.76,church=True)
        for p,t in ([(b,c)] if i==0 else [(d,a)] if i==2 else [(b,c),(d,a)]):
            w=np.linalg.norm(t-p)
            count=(4,2,4)[i]
            u,n=side(p,t)
            for j in range(count):
                light(p,t,(j+.5)*w/count,1.81,1.35 if i!=2 else .86,4.81 if i!=2 else 2.45,church=True)
            for j in range(count+1):
                centre=p+j*w/count*u
                for z,Z,d0 in ((-.61,1.25,1.04),(1.25,h*.52,.83),(h*.52,h*.80,.60)):
                    block(centre,centre+d0*n,z,Z,.70,CUT if z<0 else STONE,MID)
                    block(centre,centre+(d0+.08)*n,Z-.05,Z+.08,.82,CUT,MID)
        if i==2:
            door(a,b,-.24,1.32,2.27)
    prism(s.rect(-5.96,42.34,-3.04,43),-.50,-.14,CUT,(1,))


def keep():
    import closeup
    closeup.keep()
    x,y=s.BERG
    def shell(r,z,H,m,n=32,l=ALL):
        make(f.rod,m,(x,y,z),(x,y,H),r,n,lods=l)
    shell(s.RADIUS,-2.5,21.5,STONE,32,(*ALL,3))
    shell(4.98,-2.5,2.42,CUT)
    shell(4.88,2.42,2.67,CUT,32,MID)
    shell(4.97,20.72,21.46,CUT)
    shell(5.15,21.46,21.67,OAK)
    for i in range(24):
        t=i*pi/12
        n=np.array([cos(t),sin(t)])
        u=n[::-1]*[-1,1]
        p=np.asarray(s.BERG)+4.766*n
        block(p-.18*n,p+.36*n,20.12,20.83,.29,CUT,MID)
        if i%3==0:
            for h in (7.11,12.7,18.1):
                if i==18 and h==7.11:
                    door(p-u*1.85,p+u*1.85,6.41,1.23,2.20)
                    for d in (-1,1):
                        block(p+u*.56*d,p+u*.56*d+n*.85,6.10,6.41,.27,CUT,MID)
                else:
                    light(p-u*1.0,p+u*1.0,1.,h,.26 if h<16 else .59,1.24)
    ring=[(x+5.23*cos(i*pi/16),y+5.23*sin(i*pi/16),21.67) for i in range(32)]
    make(f.mesh,TILE,[*ring,(x,y,29.52)],[list(range(32))]+[[i,(i+1)%32,32] for i in range(32)])
    for p in ring[::4]:
        bar(p,(x,y,29.52),.115,TILE,MID)
    shell(.074,29.40,30.80,IRON,8,MID)
    # Открытый подступ к верхней двери и полог козырька.
    prism(s.rect(-11.0,21.85,-9.0,23.45),6.23,6.41,BOARD,MID)
    panel([(-11.1,21.79),(-8.9,21.79)],[(-11.1,23.51),(-8.9,23.51)],8.82,9.76)
    for x in (-10.66,-9.34):
        bar((x,18.3,-.24),(x,22.02,6.38),.155,OAK,MID)
        bar((x,21.9,6.4),(x,21.9,8.74),.17,OAK,MID)
        bar((x,21.9,6.23),(x,23.45,4.84),.21,OAK,MID)
    for j in range(23):
        y=18.41+3.53*j/22
        z=-.04+6.33*j/22
        prism(s.rect(-10.68,y-.105,-9.32,y+.105),z-.082,z,BOARD,MID)



def wall(i):
    line=s.OUTER[i]
    levels=s.SITE.boden(s.city(line))-s.LEVEL
    for j,(a,b) in enumerate(zip(line,line[1:])):
        z,Z=levels[j:j+2]
        n,m=s.SEAMS[i][j:j+2]
        def band(l,r,h,H,mat,lods):
            q=np.array([a+l*n,b+l*m,b+r*m,a+r*n])
            t=np.array([z,Z,Z,z])
            make(f.loft,mat,np.column_stack([q,t+h]),np.column_stack([q,t+H]),lods=lods)
        band(-.60,.60,-3,5.0,STONE,ALL)
        band(-.60,.60,-3,5.24 if i==3 else 5.,STONE,COL)
        band(-.71,.71,4.88,5.15,CUT,MID)
        band(-.68,.68,-2.1,.42,CUT,NEAR)
        w=np.linalg.norm(b-a)
        if i==3:
            band(-.77,1.31,5.,5.23,OAK,ALL)
            band(-.77,-.46,5.23,6.32,BOARD,MID)
            band(1.17,1.31,5.94,6.09,OAK,MID)
            for d in (-1,1):
                edge=.25+1.42*d
                panel([a+edge*n,b+edge*m],[a+.25*n,b+.25*m],z+7.13,z+8.05,TILE,MID,fall=Z-z)
            for t in np.arange(.16,w-.08,2.56):
                l=t/w
                p=(1-l)*a+l*b
                n0=(1-l)*n+l*m
                h=(1-l)*z+l*Z
                bar((*(p-.61*n0),h+5.06),(*(p+1.35*n0),h+5.06),.20,OAK,NEAR)
                for r in (-.59,1.16):
                    bar((*(p+r*n0),h+5.23),(*(p+r*n0),h+7.29),.17,OAK,MID)
                    bar((*p,h+4.22),(*(p+r*n0),h+5.08),.19,OAK,NEAR)
                bar((*(p-.82*n0),h+7.25),(*(p+1.34*n0),h+7.25),.15,OAK,NEAR)
        else:
            for t in np.arange(1.25,w-.71,4.6):
                u=t/w
                centre=(1-u)*a+u*b
                h=(1-u)*z+u*Z
                for d in (-1,1):
                    p=centre+d*.615*((1-u)*n+u*m)
                    p1=s.unit(b-a)
                    block(p-p1*.078,p+p1*.078,h+3.46,h+4.35,.055,DARK,NEAR)
            band(-.75,.75,5.14,5.23,TILE,MID)


def farm(i,extra=False):
    a,b,c,d=poly=np.array([*s.BARNS,*s.EXTRA][i])
    # Для всех продольных фасадов сохраняем наружную нормаль.
    if np.linalg.det([b-a,d-a])<0:
        poly=poly[::-1]
    if np.linalg.norm(poly[1]-poly[0])<np.linalg.norm(poly[3]-poly[0]):
        poly=np.roll(poly,-1,axis=0)
    a,b,c,d=poly
    z=float(s.SITE.boden(s.city(poly.mean(0)))[0])-s.LEVEL
    eave=z+[4.6,6.1,5.3,3.5,3.2][i]
    rise=[6,6.7,6,4.2,3.5][i]
    # Навес открыт с длинной стороны, без сплошной коллизии поперёк.
    if i!=4:
        prism(poly,z-2,eave,LIME,(*ALL,3))
        for p,t in zip(poly,np.roll(poly,-1,axis=0)):
            width=np.linalg.norm(t-p)
            u=s.unit(t-p)
            entries=[width*.5]
            if i==0 and width>20:
                n=ceil(width/4.0)
                entries=[width*(k+.5)/n for k in (n//4,n//2,n*3//4)]
            elif width>18:
                n=ceil(width/4.0)
                entries=[width*(n//2+.5)/n]
            for l,r in zip([0]+[x+1.36 for x in entries],[x-1.36 for x in entries]+[width]):
                block(p+l*u,p+r*u,z-1.6,z+.66,.23,STONE,MID)
                block(p+l*u,p+r*u,z+.66,z+.86,.29,CUT,NEAR)
                timber(p+l*u,p+r*u,z+.84,eave)
            block(p,t,eave-.15,eave,.31,OAK,MID)
        for p,t in ((a,b),(c,d)):
            length=np.linalg.norm(t-p)
            n=ceil(length/4.0)
            for k in range(n):
                x=length*(k+.5)/n
                if k==n//2 or (i==0 and k in (n//4,n*3//4)):
                    door(p,t,z-.16,2.36 if i else 2.50,3.27,x,True)
                else:
                    light(p,t,x,z+2.10,.97 if not i else .56,1.01,not i)
                if i==1:
                    light(p,t,x,z+4.22,.54,.78)
        for p,t in ((b,c),(d,a)):
            x=np.linalg.norm(t-p)*.5
            door(p,t,z-.08,2.48,2.9,x,True)
            door(p,t,eave+.18,1.35,1.95,x,True)
            for d0 in (-1,1):
                light(p,t,x+d0*2.35,z+1.61,.71,.94)
            block(p,t,eave-.15,eave+.13,.34,OAK,MID)
        if i==3:
            flue(poly.mean(0)+[1.,0.],eave+.5,eave+rise+1.48)
    else:
        for p,t in ((a,b),(c,d)):
            bar((*p,eave-.15),(*t,eave-.15),.25,OAK,ALL)
            for k in range(6):
                pt=p+k/5*(t-p)
                block(pt-.13*s.unit(t-p),pt+.13*s.unit(t-p),z-1.62,eave,.26,OAK,(*ALL,3))
                block(pt-.24*s.unit(t-p),pt+.24*s.unit(t-p),z-.62,z+.27,.48,CUT,MID)
                for delta in (-1,1):
                    if 0<=k+delta<=5:
                        bar((*pt,eave-1.12),(*(pt+delta*s.unit(t-p)),eave-.19),.14,OAK,MID)
        for p,t in ((d,a),(b,c),(c,d)):
            block(p,t,z-.25,eave,.18,BOARD,(*ALL,3))
    gable(poly,eave,rise)


def design(parts):
    global PART,asset
    PART={p.name:p for p in parts}
    OUT.clear()
    asset="SchlossInner"
    inner_gate()
    asset="Schloss"
    wings()
    chapel()
    # Выносная лестница занимает землю двора, не меняет порог самой башни.
    block((-10.,18.43),(-10.,22.0),-.35,6.35,1.33,OAK,COL)
    asset="SchlossKeep"
    keep()
    asset="Schlosstor"
    outer_gate(s.CITY_AT,s.CITY_X,s.CITY_IN,s.GATE_FLOOR,7.98098,9.06110,10,5.5)
    asset="SchlossEast"
    outer_gate(s.EAST_AT,s.EAST_DIR,s.EAST_OUT,s.EAST_Z,6.8,6,7.1,3.8)
    asset="SchlossFootbridge"
    footbridge()
    asset="Burgbruecke"
    bridge()
    for i,name in enumerate(("North","South","City","Walk")):
        asset="SchlossWall"+name
        wall(i)
    for i in range(3):
        asset="SchlossBarn"+str(i+1)
        farm(i)
        if i in (0,2):
            farm(3 if i==0 else 4,True)
    return OUT

