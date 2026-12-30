"""Ограда у полевых ворот. Прямые до поворотов L60, две починки верха и закладка D32."""
import numpy as np
import shapely as sh
from core_wall import Panel


WALLS=("schloss_feldwest","schloss_feldost")
# Высоты от пола ворот. Ход и зубцы в этот участок не добавляем.
SILL=-.135
SPRING=1.485
RADIUS=.662
ARCH=.928
DOOR=8.78


def wicket(p,x):
    """Бывшая калитка. Обе щеки на одной оси, кладка закладки отступает от края."""
    lod=p.lod
    n=11 if lod!="2" else 7
    a=np.linspace(0,np.pi,n+1)
    def curve(r):
        return np.column_stack((x+r*np.cos(a),SPRING+r*np.sin(a)))
    def opening(r):
        return sh.Polygon([(x-r,SILL),(x+r,SILL),*curve(r)])
    field=opening(RADIUS)
    # Внутренние грани клиньев и косяков доходят за забутовку.
    if lod=="2":
        p.face("Rubble",field,.085,"fill")
        p.reveal(field,0,.088,"Rubble")
        return field
    p.face("Rubble",field,.132,"fill")
    p.block("Limestone",x-ARCH,SILL-.13,x+ARCH,SILL,-.067,.31)
    for i,(l,r) in enumerate(zip(a,a[1:])):
        outward=-.074 if i==n//2 else -.029-.017*np.cos(5.3*i)
        def end(t):
            return [(x+u*np.cos(t),SPRING+u*np.sin(t)) for u in (RADIUS,ARCH)]
        u,v=end(l),end(r)
        # Камень с боковой фаской, без сквозного шва в замке арки.
        if lod=="0":
            A,B=end(l+.013),end(r-.013)
            p.m.loft("Limestone",p.project([*u,*v[::-1]],outward+.016),
                     p.project([*A,*B[::-1]],outward),lod)
        else:
            outward-=.016
        p.slab("Limestone",[*u,*v[::-1]],outward+.016,.29)
    cut=opening(ARCH)
    for side in (-1,1):
        for i,(lo,hi) in enumerate(zip(np.linspace(SILL,SPRING,6),np.linspace(SILL,SPRING,6)[1:])):
            u,v=sorted([x+side*RADIUS,x+side*(ARCH+(.116 if (i+side//2)%2 else 0))])
            cut|=sh.box(u,lo,v,hi)
            p.block("Limestone",u,lo,v,hi,-.022-.016*np.cos(side+4.4*i),.31)
    return cut|sh.box(x-ARCH,SILL-.13,x+ARCH,SILL)


def gate_bed(west,d):
    phase=1.42 if west else -1.81
    sag=(.158*np.exp(-((d-12.65)/3.03)**2)+.133*np.exp(-((d-33.04)/4.21)**2)
         if west else .196*np.exp(-((d-18.47)/4.4)**2))
    return (5.006 if west else 4.971)-sag+.058*np.sin(.39*d)+.028*np.sin(.95*d)*np.cos(phase+.24*d)


def section(m,west):
    key,asset,index=("schlossmauer","FeldWest",0) if west else ("schlossmauer-ost-sued","FeldOst",1)
    path=np.array(m.C[key]["path"])
    a,b=path[-2:] if west else path[:2]
    u=m.unit(b-a)
    out=np.array([u[1],-u[0]])
    L=np.linalg.norm(b-a)
    turn=m.unit(a-path[-3]) if west else m.unit(path[2]-b)
    corner=m.unit(out+[turn[1],-turn[0]])
    gate=m.unit(np.diff(m.C["schloss-east"]["axis"],axis=0)[0])
    cuts=np.array([corner,gate] if west else [gate,corner])
    floor=m.GROUND.height(m.C["schloss-east"]["axis"][0])
    # Локальный X по L60, Y в сторону рва. Начало каждого корня по центру прясла.
    mid=(a+b)*.5
    m.frame(WALLS[index],asset,"wall",[],a,out,floor,
            origin=[*mid,floor],street=(mid-4*out).tolist(),path=[a.tolist(),b.tolist()],
            cuts=cuts.tolist(),width=1.2,walk_height=None,length_m=L,house_tone=.65)
    def top(x):
        return gate_bed(west,L-x if west else x)
    def repaired(x):
        return (L-13.53<x<L-10.63) if west else (18.94<x<20.85)
    # Коллизия на всю толщину до плоскости щипца и усов поворота.
    m.box("Rubble",0,-.6,-1.62,L,.6,5.12,"3")
    for lod in "012":
        count=round(L/(.56 if lod=="0" else 1.33 if lod=="1" else 3.64))
        xx=np.linspace(0,L,count+1)
        zz={"0":[-1.6,-.13,.18,.52,.86,1.42,2.38,3.98,4.62,5.3],
            "1":[-1.6,.02,.66,1.64,4.46,5.3],"2":[-1.6,5.3]}[lod]
        cells=sh.box(xx[:-1],np.array(zz[:-1])[:,None],xx[1:],np.array(zz[1:])[:,None]).ravel()
        line=np.column_stack([xx,top(xx)+.046])
        face=sh.Polygon([(0,-1.6),(L,-1.6),*line[::-1]])
        for side in (-1,1):
            # Выбираем место под закладку в самой оболочке стены.
            p=Panel(m,np.array([0.,side*.626]),np.array([L,side*.626]),-side,lod)
            polygon=face-wicket(p,L-DOOR) if west else face
            pieces=sh.intersection(cells,polygon)
            p.face("Rubble",pieces,0,"curtain")
        for x in (0.,L):
            end=[(x,-.626,-1.6),(x,.626,-1.6),(x,.626,top(x)+.046),(x,-.626,top(x)+.046)]
            m.add("Rubble",end,[[0,1,2,3] if x else [3,2,1,0]],lod,"skin/end")
        coping(m,lod,0.,L,top,repaired)
    # Пучки только отдельными пятнами вдоль сочащегося основания.
    from feldtor import verge
    rng=np.random.default_rng(1482+index)
    points=[]
    for side in (-1,1):
        for c in rng.uniform(.98,L-.98,round(L*.67)):
            for x in rng.normal(c,.68,13):
                if .86<x<L-.81:
                    points.append((x,side*(.682+rng.exponential(.205))))
    verge(m,points,1492+index,scale=.86)
    shear=(cuts@u)/(cuts@out)
    for mat,points,faces,lods,tag in m.parts:
        v=np.asarray(points)
        x,y,z=v.T
        if tag.startswith("skin/bed/curtain"):
            # Цоколь чуть шире стены и опирается на грунт. Неровности лица
            # исчезают у проёма и торцов, где встречаются два среза.
            pad=np.minimum(np.minimum(x,L-x),abs(x-(L-DOOR)) if west else L)
            amp=np.clip((pad-1.16)*1.6,0,1)
            y+=np.sign(y)*amp*(.081*np.clip((.78-z)*1.59,0,1)+.012*np.cos(3.21*x+z)*np.sin(2.2*z))
        x+=y*(shear[0]*np.clip(1.-x/1.53,0,1)+shear[1]*np.clip(1.-(L-x)/1.53,0,1))
        x-=L*.5
        points[:]=v.round(7).tolist()


def coping(m,lod,start,end,top,repaired):
    # Непрерывная подушка, сверху два ската и выпуклый конёк. На среднем
    # уровне отдельные плиты заменяет общий профиль того же сечения.
    steps=max(1,round((end-start)/(.698 if lod=="0" else 1.39 if lod=="1" else 4.03)))
    edges=np.linspace(start,end,steps+1)
    for l,r in zip(edges,edges[1:]):
        def course(x,profile):
            return [[x,y,top(x)+z] for y,z in profile]
        if lod!="2":
            bed=[(-.691,-.028),(.691,-.028),(.691,.128),(-.691,.128)]
            m.loft("Limestone",course(l,bed),course(r,bed),lod,"coping")
        roof=[(-.751,.098),(.751,.098),(.751,.172),(0.,.363),(-.751,.172)]
        if lod=="0":
            # Поверхность ската слегка вогнута. Кромки отдельных рядов
            # заданы общей картой высот, не режем поперёк чешуек.
            slope=[(.751,.174),(.704,.189),(.423,.247),(.161,.315)]
            roof=roof[:2]+slope+[(0.,.365)]+[(-y,z) for y,z in reversed(slope)]
        if lod=="2":
            roof=[(-.75,-.04),(.75,-.04),(.75,.169),(0.,.364),(-.75,.169)]
        fresh=repaired((l+r)*.5)
        m.loft("Tile",course(l,roof),course(r,roof),lod,"patch" if fresh else "crest")
        if lod!="0":
            continue
        t=np.linspace(0.,np.pi,7)
        roll=np.column_stack((.119*np.cos(t),.322+.113*np.sin(t)))
        m.loft("Tile",course(l+.003,roll),course(r-.003,roll),lod,"ridge_new" if fresh else "ridge")
