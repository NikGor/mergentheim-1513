"""Хор, башня и пристройка. Пятна заданы в layout.py."""
from math import hypot, sin, cos, pi, sqrt
from mathutils import Vector

from parts import Wall, box, section, solid, strut
from layout import ANNA, APSE, TOWER, buttresses, BELTS, LEVELS, TOWER_LIGHTS

ROOT='01_Footings'
TURM='02_Tower'
BASE='03_Choir'
SPRING='03_Buttresses'
VAULT='04_Vault'
VAULT_TOP='04_Web'
ROOF='04_ChoirRoof'
TOP='14_Raise'
STOOL='14_BellFrame'
HELM='15_Helm'
ANNEX='16_Anna'


def vault(name,edges,center,rise=4.81,spring=7.85,group=VAULT,skin=VAULT_TOP,responds=True):
    """Распалубки имеют общие диагонали. Верхняя постель на 18 см выше нижней."""
    x,y=center
    for i,((ax,ay),(bx,by)) in enumerate(zip(edges,edges[1:]+edges[:1])):
        key=f'{name}_{i}'
        def point(r,t):
            # t между соседними пятами. r = 0 в замке.
            dz=rise*sqrt(max(0,1-r*r*(2*t-1)**2))-.25*r*r*(1-(2*t-1)**2)
            return (x+r*((1-t)*ax+t*bx-x),y+r*((1-t)*ay+t*by-y),spring+dz)
        vs=[point(0,0)]
        fs=[]
        curve=[0]+[sin(k*pi/16) for k in range(1,9)]
        for j,r in enumerate(curve[1:]):
            n=len(vs)
            vs+=[point(r,k/10) for k in range(11)]
            for k in range(n,n+10):
                fs.append((0,k,k+1) if not j else (k-11,k,k+1,k-10))
        m=len(vs)
        outer=[0]+list(range(1,80,11))+list(range(78,89))+list(range(77,10,-11))
        outer=list(dict.fromkeys(outer))
        sides=[(a,b,b+m,a+m) for a,b in zip(outer,outer[1:]+outer[:1])]
        solid(key+'_Web',skin,'vault',vs+[(a,b,h+.18) for a,b,h in vs],
              fs+[tuple(t+m for t in f) for f in fs]+sides)
        # Каменные рёбра с поперечными швами на нормалях к оси.
        dx,dy=ax-x,ay-y
        span=hypot(dx,dy)
        w=Vector((-dy,dx,0)).normalized()*.115
        rings=[]
        for j in range(9):
            theta=j*pi/16
            p=Vector(point(curve[j],0))
            down=Vector((-dx*sin(theta)*rise/span,-dy*sin(theta)*rise/span,-span*cos(theta))).normalized()
            rings.append([p-w,p+w,p+w+down*.25,p-w+down*.25])
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            from parts import prism
            prism(f'{key}_Rib{j}',group,'rib',a,b)
        # Одна пристенная опора на общую пяту двух ячеек.
        if not responds:continue
        if (name in ('Bay1','Anna1') and i in (0,3)) or (name=='Apse' and i in (0,5)):
            continue
        box(key+'_Respond',group,'cut',ax-.18,ay-.18,0,ax+.18,ay+.18,spring)
    box(name+'_Key',group,'rib',x-.21,y-.21,spring+rise-.35,x+.21,y+.21,spring+rise+.09)


CHOIR_EDGES=[((38,-4.93),(42.9,-4.93)),((42.9,-4.93),(46.48,-4.93)),
           ((46.48,-4.93),(49.23,-2.08)), ((49.23,-2.08),(49.23,2.08)),
           ((49.23,2.08),(46.48,4.93)), ((46.48,4.93),(42.90,4.93)),
           ((42.90,4.93),(37.20,4.93)),((37.2,4.93),(31.8,4.93))]

def choir():
    # Забутовка и проёмы граней между контрфорсами.
    edges=CHOIR_EDGES
    walls=[Wall(a,b,.84) for a,b in edges]
    def turn(a,b):
        return (a.dx*b.dy-a.dy*b.dx)/(1+a.dx*b.dx+a.dy*b.dy)
    for i,w in enumerate(walls):
        w.miter=(turn(walls[i-1],w) if i else 0,
                 turn(w,walls[i+1]) if i+1<len(walls) else 0)
        tag=f'Choir{i}'
        w.rect(tag+'_Sole',ROOT,'foot',0,-2.05,w.n,0,0,1.30)
        window=2.40 if i==3 else 1.94 if i in (0,6,7) else 1.73
        mid=w.n/2
        l,r=w.opening(tag,BASE,mid,window,3.55,9.20,2.47,13.35,.20)
        w.rect(tag+'_Side1',BASE,'masonry',0,0,l,13.35)
        w.rect(tag+'_Side2',BASE,'masonry',r,0,w.n,13.35)
        w.tracery(tag,BASE,mid,window,9.2,2.47,3.55,count=3 if i==3 else 2)
        w.rect(tag+'_Seat',ROOF,'fir',0,13.35,w.n,13.54,0,.32)
    for i,((x,y),(a,b)) in enumerate(list(buttresses())+[((37.2,5.35),(0,1))]):
        # По точке пересечения внешних граней стен, а не по округлённой подоснове.
        before,after=walls[i],walls[i+1]
        x,y,_=before.p(before.n,0,-.42)
        a,b=before.dy+after.dy,-before.dx-after.dx
        q=hypot(a,b)
        w=Wall((x,y),(x+a/q,y+b/q),1.)
        tangent=turn(before,after)
        key=f'Buttress{i}'
        if tangent:
            # Две клиновидные постели заполняют зазор от прямой тыльной
            # грани контрфорса до двух стен. Внешняя кромка остаётся целой.
            for j,(base,cap,width) in enumerate([(0,3.51,1.),(3.51,8.29,.88),(8.29,11.75,.77)]):
                for sign in (-1,1):
                    from parts import prism
                    def ring(h):
                        return [w.p(u,h,v) for u,v in [(0,0),(0,sign*width/2),
                                (-tangent*width/2,sign*width/2)]]
                    prism(f'{key}_Bond{j}_{sign}',SPRING,'masonry',ring(base),ring(cap))
        w.rect(key+'_Toe',ROOT,'foot',-.22,-2.,1.61,0,0,1.26)
        w.form(key+'_Lower',SPRING,'masonry',[(0,0),(1.32,0),(1.32,3.16),(.98,3.51),(0,3.51)])
        w.form(key+'_Middle',SPRING,'masonry',[(0,3.51),(.98,3.51),(.98,7.90),(.69,8.29),(0,8.29)],0,.88)
        w.form(key+'_Upper',SPRING,'cut',[(0,8.29),(.69,8.29),(.69,10.87),(0,11.75)],0,.77)
    for i,(l,r) in enumerate(((31.8,37.20),(37.20,42.90))):
        vault(f'Bay{i}',[(l,-4.42),(r,-4.42),(r,4.42),(l,4.42)],((l+r)/2,0))
    vault('Apse',[(42.9,-4.42),(46.25,-4.42),(48.72,-1.89),(48.72,1.89),(46.25,4.42),(42.9,4.42)],(45,0))

    # Крыша над прямой частью. У башни разрываем южную плоскость.
    for i in range(13):
        x=32.55+1.01*i
        box(f'ChoirTie{i}',ROOF,'fir',x-.11,-4.05 if x<38 else -5.25,13.54,x+.11,5.25,13.83)
        for s in (-1,1):
            if x<38 and s<0:
                section(f'ChoirRafter{i}_{s}',ROOF,'fir',x,.15,
                        [(0,20.18),(-3.82,15.596),(-3.82,15.5),(-3.70,15.5),(0,19.94)])
                section(f'ChoirShoe{i}',ROOF,'cut',x,.26,
                        [(-4.05,13.07),(-3.79,13.34),(-3.79,13.54),(-4.05,13.54)])
                section(f'ChoirBracket{i}',ROOF,'cut',x,.26,[(-4.05,14.75),(-3.65,15.15),
                        (-3.65,15.35),(-3.97,15.35),(-3.97,15.20),(-4.05,15.20)])
                continue
            y=5.25
            section(f'ChoirRafter{i}_{s}',ROOF,'fir',x,.15,
                    [(0,20.18),(s*y,20.18-1.2*y),(s*y,13.83),(s*(19.94-13.83)/1.2,13.83),(0,19.94)])
    box('ChoirLedger',ROOF,'oak',31.80,-4.05,15.35,38,-3.70,15.50)
    from parts import drain
    drain('ChoirEastDrain',SHELL,31.8,38,3.82,15.716,15.66,15.57)
    for i,(s,l,r,y) in enumerate([(-1,31.8,38,3.82),(-1,38,44.30,5.74),(1,31.8,44.30,5.74)]):
        section(f'ChoirCover{i}',SHELL,'cover',(l+r)/2,r-l,
                [(s*v,z-v*1.2) for v,z in [(0,20.30),(y,20.30),(y,20.18),(0,20.18)]])
    peak=(44.30,0,20.30)
    eaves=[(44.30,-5.74),(46.87,-5.74),(50.04,-2.4),(50.04,2.4),(46.87,5.74),(44.30,5.74)]
    from parts import prism
    for i,(a,b) in enumerate(zip(eaves,eaves[1:])):
        tri=[peak,(*a,13.412),(*b,13.412)]
        prism(f'ApseRoof{i}',SHELL,'cover',tri,[(x,y,h-.12) for x,y,h in tri])
    for i,(x,y) in enumerate(eaves):
        strut(f'ApseHip{i}',ROOF,'fir',(peak[0],0,19.96),(x,y,13.23),.17,.23)


SHELL='13_RoofPlanes'



def tower():
    x,y,r,t=TOWER
    mid,lat=(x+r)/2,(y+t)/2
    box('TowerFoundation',ROOT,'foot',x-.45,y-.45,-2.58,r+.45,t+.45,0)
    # Восток, юг, запад, север. Внутренний просвет 4,70 м.
    walls=[Wall((r-.55,y),(r-.55,t),1.1),Wall((x+1.1,y+.55),(r-1.1,y+.55),1.1),
           Wall((x+.55,y),(x+.55,t),1.1),Wall((x+1.1,t-.55),(r-1.1,t-.55),1.1)]
    joists=[32.62,33.33,34.04,35.06,35.77,36.48]
    deck,roof=BELTS[-2:]
    seat=deck-.34
    for j,(floor,cap) in enumerate(LEVELS):
        g=TURM if j<4 else TOP
        crown=cap
        for i,wall in enumerate(walls):
            cap=seat if j==4 and i in (1,3) else crown
            key=f'Tower{j+1}_'+'ESWN'[i]
            col='masonry' if j<4 else 'tier'
            u=wall.n/2
            if (i==0 and j==0):
                l,b=wall.opening(key,g,u-.75,1.32,0,2.0,1.02,cap)
            elif j<4 and i not in (0,1):
                wall.rect(key+'_Core',g,col,0,floor,wall.n,cap)
                continue
            else:
                w,base,h,a=TOWER_LIGHTS[j]
                l,b=wall.opening(key,g,u,w,base,h,a,cap,.22,j>=4,col,bottom=floor)
                if j==3:wall.foil(key+'_Leaf',g,u,h,w/2,a)
                if j==4:wall.tracery(key,g,u,w,h,a,base)
            wall.rect(key+'_Wall1',g,col,0,floor,l,cap)
            wall.rect(key+'_Wall2',g,col,b,floor,wall.n,cap)
        cap=crown
        for i,v in enumerate((y,t-1.1)):
            if j==4:
                # Над замками оставлен ряд под балки и уступы внутри пояса.
                a,b=(y,y+.76) if i==0 else (t-.76,t)
                m,n=(b,y+1.1) if i==0 else (t-1.1,a)
                key=f'Course5_{i}'
                box(key,g,'cut',x-.08,a-.08*(1-i),cap,r+.08,b+.08*i,cap+.15)
                box(key+'_Header',g,'tier',x+1.1,a,seat,r-1.1,b,cap)
                for k,(u,d) in enumerate(zip([x+1.1]+[q+.115 for q in joists],
                                             [q-.115 for q in joists]+[r-1.1])):
                    box(key+f'_Filler{k}',g,'tier',u,m,seat,d,n,cap)
                for k,(u,d) in enumerate(zip([x-.08]+[q+.115 for q in joists],
                                             [q-.115 for q in joists]+[r+.08])):
                    box(key+f'_Block{k}',g,'cut',u,m-.08*i,cap,d,n+.08*(1-i),cap+.15)
                continue
            box(f'Course{j+1}_{i}',g,'cut',x-.08,v-.08,cap,r+.08,v+1.18,cap+.15)
        for i,u in enumerate((x,r-1.10)):
            box(f'Course{j+1}_{i+2}',g,'cut',u-.08,y+1.18,cap,u+1.18,t-1.18,cap+.15)
    for i,u in enumerate(joists):
        box(f'BelfryTie{i}',STOOL,'oak',u-.115,y+.76,seat,u+.115,t-.76,deck)
    for i,v in enumerate((lat-1.20,lat+1.20)):
        key=f'Belfry{i}'
        box(key+'_Sill',STOOL,'oak',mid-2.06,v-.15,deck,mid+2.06,v+.15,deck+.25)
        box(key+'_Plate',STOOL,'oak',mid-2.06,v-.15,deck+3.14,mid+2.06,v+.15,deck+3.44)
        for s in (-1,1):
            u=mid+s*1.4
            box(f'{key}_Post{s}',STOOL,'oak',u-.14,v-.14,deck+.25,u+.14,v+.14,deck+3.14)
            Wall((mid,v),(mid+s*2,v),.21).form(f'{key}_Brace{s}',STOOL,'oak',
                [(.04,deck+.25),(.26,deck+.25),(1.26,deck+2.67),(1.26,deck+3.14),(1.23,deck+3.14)])
        box(key+'_Across',STOOL,'oak',mid+(i-.5)*2.8-.13,lat-1.47,deck+3.44,
            mid+(i-.5)*2.8+.13,lat+1.47,deck+3.67)
    for i in range(7):
        u=mid+(i-3)*1.10
        box(f'HelmTie{i}',HELM,'fir',u-.12,y,roof,u+.12,t,roof+.31)
    points=[(mid-3.77,lat-3.77),(mid+3.77,lat-3.77),(mid+3.77,lat+3.77),(mid-3.77,lat+3.77)]
    for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        from parts import prism
        # Накосная нога с горизонтальной пятой. Четыре вершины у шипа
        # проходят под обшивкой, верх у короткого центрального столбика.
        sx,sy=(1 if a[0]>mid else -1),(1 if a[1]>lat else -1)
        def end(q,h):
            return [(mid+sx*(q+dx),lat+sy*(q+dy),h) for dx,dy in
                    [(-.09,-.09),(.09,-.09),(.09,.09),(-.09,.09)]]
        prism(f'HelmRafter{i}',HELM,'fir',end(3.30,roof+.31),end(.09,roof+7.48))
        tri=[(*a,roof+.11),(*b,roof+.11),(mid,lat,roof+8)]
        prism(f'HelmPlane{i}',HELM,'cover',tri,[(u,v,h-.12) for u,v,h in tri])


def chapel():
    x,y,r,t=ANNA
    box('Anna_Foot',ROOT,'foot',x-.2,y-.26,-1.78,r+.14,y+.94,0)
    w=Wall((x,y+.36),(r,y+.36),.72)
    last=0
    for i,u in enumerate((1.81,5.91)):
        key=f'Anna{i}'
        l,b=w.opening(key,ANNEX,u,1.78,1.95,4.79,1.65,6.74,.17,False,'new')
        w.rect(key+'_Leaf',ANNEX,'new',last,0,l,6.74)
        w.tracery(key,ANNEX,u,1.78,4.79,1.65,1.95)
        last=b
    w.rect('Anna_East',ANNEX,'new',last,0,r-x,6.74)
    for i,u in enumerate((x+.36,r-.36)):
        box(f'Anna_Foot{i}',ROOT,'foot',u-.52,y+.94,-1.78,u+.52,t,0)
        section(f'Anna_Return{i}',ANNEX,'new',u,.72,[(y+.72,0),(t,0),(t,9.0),(-10.76,8.5176),(y+.72,7.056)])
    # Габарит сетчатого свода, без фиксации конкретного рисунка сети.
    for i,(a,b) in enumerate(((23.37,26.85),(26.85,30.38))):
        vault(f'Anna{i}',[(a,-13.21),(b,-13.21),(b,-10.31),(a,-10.31)],
              ((a+b)/2,-11.76),1.58,4.56,ANNEX,ANNEX)


def build():
    choir()
    tower()
    chapel()
