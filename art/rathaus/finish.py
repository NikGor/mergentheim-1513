"""Детали уличного уровня. Скосы по продольным рёбрам, выработка торцов и швы у капели."""
from math import hypot, sin
from random import Random
from frame import prism, Part
from workshop import OAK,NEW,BOARD,BLOCK,STONE,LIME,TILE,SIGN,axis


def runoff(p,drips,side,n,f,rand):
    """Ромб сырости с отвесным ребром от одного конца отлива. Часть окон сухие."""
    v=p.solid.vertices
    u=1-n
    a,b=min(q[u] for q in v),max(q[u] for q in v)
    z,t=min(q[2] for q in v),max(q[2] for q in v)
    e=v[f[0]][n]
    matches=[(h,x) for axis,datum,sign,h,l,r in drips
             if n==axis and side==sign and abs(e-datum)<.11 and abs(t-h)<.075
             for x in (l,r) if a+.14<x<b-.14]
    if not matches or rand.random()<.30:
        return False
    height,x=rand.choice(matches)
    width=rand.uniform(.068,.135)
    start=min(t-.004,height-.012)
    end=max(z+.04,start-rand.uniform(.25,.79))
    if start-end<.15:
        return False
    def pt(x,h,d=0.):
        point=[x,h]
        point.insert(n,e+side*d)
        return tuple(point)
    # Внутренние вершины. Периметр общий со щеками, шов не разрезан.
    corners=[pt(a,z),pt(b,z),pt(b,t),pt(a,t)]
    ring=[v.index(q) for q in corners]
    rev=(ring[1]!=f[(f.index(ring[0])+1)%4])
    i,j,k,l=ring
    y=start-(start-end)*.34
    v.extend((pt(x,start,.002),pt(x-width,y,.009),pt(x+width,y,.009),
              pt(x,end,.012),pt(x,y,.012)))
    faces=((i,j,11),(i,11,9),(i,9,l),(l,9,8),(l,8,k),(k,8,10),(k,10,j),(j,10,11),
           (9,11,12),(11,10,12),(10,8,12),(8,9,12))
    p.solid.faces.remove(f)
    p.solid.faces.extend(tri[::-1] if rev else tri for tri in faces)
    p.runoff={8:rand.uniform(.20,.34),12:rand.uniform(.08,.16)}
    return True


def field(p,rand,drips):
    """Тонкая выпуклость извести. Камень и дерево сохраняют свои плоскости опоры."""
    solid=p.solid
    if len(solid.vertices)<6:
        return
    v=solid.vertices
    a,b=solid.faces[:2]
    n=next(i for i in range(3) if v[0][i]!=v[len(a)][i])
    if n==2:
        return
    # Внешняя щека определяется близостью к фасаду или боковой стене.
    side=-1 if (n==1 and v[0][1]<1 or n==0 and v[0][0]<0) else 1
    f=b if side==1 else a
    if len({q[1-n] for q in v})==2 and len({q[2] for q in v})==2 and runoff(p,drips,side,n,f,rand):
        return
    point=[sum(v[j][i] for j in f)/len(f) for i in range(3)]
    k=len(v)
    # На поле после запила берём вершину внутри выпуклого многоугольника.
    if p.solid.key=="sill-field" and max(v[j][2] for j in f)>5.12:
        xs=[v[j][1-n] for j in f]
        for axis,datum,sign,h,l,r in drips:
            if axis==n and sign==side and abs(datum-v[f[0]][n])<.02 and abs(h-5.235)<.01:
                for x in (l,r):
                    if min(xs)<x<max(xs) and rand.random()<.42:
                        point[1-n]=.7*x+.3*point[1-n]
                        point[2]=5.03
                        p.runoff={k:rand.uniform(.12,.25)}
                        break
    point[n]+=side*rand.uniform(.003,.008)
    point[2]+=rand.uniform(-.01,.01)
    edges=list(zip(f,f[1:]+f[:1]))
    height=point[2]
    u=1-n
    cuts=[v[i][u]+(height-v[i][2])*(v[j][u]-v[i][u])/(v[j][2]-v[i][2])
          for i,j in edges if (v[i][2]<height)!=(v[j][2]<height)]
    assert len(cuts)==2,(solid.key,cuts)
    lo,hi=sorted(cuts)
    margin=min(.025,(hi-lo)*.2)
    point[u]=min(hi-margin,max(lo+margin,point[u]))
    areas=[(v[j][u]-v[i][u])*(height-v[i][2])-(v[j][2]-v[i][2])*(point[u]-v[i][u]) for i,j in edges]
    assert min(areas)>1e-8 or max(areas)<-1e-8,(solid.key,areas)
    v.append(tuple(point))
    solid.faces.remove(f)
    solid.faces.extend((u,w,k) for u,w in zip(f,f[1:]+f[:1]))


def stones(s,p,rand):
    """Шесть тесаных столбов, без баз и капителей. До приёмки общей кладки только швы."""
    ring=[(x,y) for x,y,z in p.solid.vertices[:8]]
    cx,cy=[sum(q[i] for q in ring)/8 for i in (0,1)]
    def course(z,t,m,scale):
        xy=[(cx+(x-cx)*scale,cy+(y-cy)*scale) for x,y in ring]
        s.cut("ashlar",m,2,z,t,xy,age=rand.uniform(.44,.80))
    last=0.
    for j in range(7):
        z=2.82 if j==6 else (j+1)*2.82/7+rand.uniform(-.036,.036)
        if j:
            course(last,last+.012,STONE,.944)
        course(last+(.012 if j else 0.),z,BLOCK,rand.uniform(.987,1.008))
        last=z


def edges(s,r,d,z,peak,kind):
    """Первая чешуйка от свеса до ступени и отдельные края фронтонного ряда."""
    hall=kind=="Rathaus"
    hip=kind=="Tuchhaus"
    pitch=(peak-z)/r
    v=.25 if hall else .215
    edge=r+(.58 if hall else .22 if hip else .103)
    start=6.68 if hall else edge
    lip=peak+.105
    low=z+.125 if hall else lip-edge*pitch
    rng=Random(kind)
    for side in (-1,1):
        # Черепица у щипца идёт внахлёст. Малый клин кончается в сплошной плоскости.
        for back in (False,True) if hall else (False,):
            tip=2.60/pitch if hip and not back else 0
            n=round(hypot(1,pitch)*(start-tip)/(.214 if hall else .265))
            for j in range(n):
                x=tip+(start-tip)*j/n
                u=tip+(start-tip)*(j+1)/n
                h=lip-x*pitch
                t=lip-u*pitch
                a,b=(d+v-.236,d+v+rng.uniform(.012,.06)) if back else (-v-rng.uniform(.012,.060),-v+.236)
                s.cut("barge-tile",TILE,1,a,b,[(side*x,h-.010),(side*u,t-.025),
                      (side*u,t+rng.uniform(.037,.068)),(side*x,h+.006)],axis(1))
        if not hall:
            continue
        n=round((d+2*v)/.194)
        for j in range(n):
            x=edge+rng.uniform(.015,.056)
            a=-v+(d+2*v)*j/n
            b=-v+(d+2*v)*(j+1)/n-.003
            t=low-(x-edge)*.81
            h=low+.23*.81
            s.cut("drip-tile",TILE,1,a,b,[(side*(edge-.23),h-.022),(side*x,t-.013),
                  (side*x,t+rng.uniform(.019,.046)),(side*(edge-.23),h+.005)],axis(1))


def details(s,asset):
    hall=asset=="Rathaus"
    s.pieces=[p for p in s.pieces if p.solid.key!="eave-course"]
    if hall:
        # Насечка камня в тени галереи и заплата там, где у порога натирают ногами.
        f=s.wall(1,0,-1)
        f.box("sign-10",SIGN,-2.899,-1.901,1.105,2.105,.026,.030)
        for x,y in ((-6.97,.012),(-2.51,.005),(2.48,.006),(7.22,.011)):
            f.box("sign-11",SIGN,x-.284,x+.177,-.081,.254,y,y+.003)
        edges(s,7.50,18.75,8.,17.,asset)
    else:
        from form import Survey as House
        h=House(asset)
        f=s.wall(1,0,-1)
        # У угла торец тонкой карточки травы виден сбоку как светлая нить.
        # Оставляем один пучок в защищённом месте у порога.
        x=h.right+.43
        f.box("sign-11",SIGN,x-.231,x+.25,-.124,.296,.074,.078)
        f.box("threshold-step",STONE,h.left-.042,h.right+.042,-.16,.025,.048,.193)
        if h.cloth:
            f.box("sign-8",SIGN,-1.74,-.62,1.59,2.61,.009,.012)

    rand=Random(1513)
    old=s.pieces
    s.pieces=[]
    for p in old:
        key=p.solid.key
        if key.startswith("Pier_") and p.material==BLOCK:
            stones(s,p,rand)
            continue
        if hall and p.material==LIME and key in ("panel","head-field","sill-field","whitewash","infill","cheek"):
            field(p,rand,s.drips)
        s.pieces.append(p)
    from levels import handwork
    handwork(s,asset)
