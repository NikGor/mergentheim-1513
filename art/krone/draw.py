"""Векторные обмерные листы из координат остова. Чертёж не зависит от видеокарты."""
from math import hypot,sin,cos
from pathlib import Path
import sys
import numpy as np
from shapely import Polygon
from siteplan import ROOT,HERE,WINGS,INN,GROOM,COOK,STAIR,BALCONY,TREADS,STALLS,GATE,BORE,PASSAGE,DRIVE,DOOR,STANDS,page,SECTIONS
from sheets import Sheet as Base,INK,SOFT,PAPER,JADE,BEIGE,BLUE,RUST,LINE
from yard import bodies,axis_path,PARK

YELLOW="#e4b571"
PALE="#e3eee8"
WATER="#87baca"
BRICK="#b25b40"
WOOD="#92633d"
WALL="#cfcbc0"


def fmt(x,n=2):
    return f"{x:.{n}f}".replace(".",",")


class Sheet(Base):
    def __init__(self,num,title,note,name="«КОРОНА»",w=1920,h=1370):
        super().__init__(num,title,note,w,h)
        self.s=[t.replace("УГОЛ РЫНКА",name).replace("BURGGASSE     /     ВТОРАЯ ПРИЁМКА","СТРОИТЕЛЬНАЯ ПРОБА     /     I") for t in self.s]

    def write(self,root,stem):
        path=Path(root)/"views"
        path.mkdir(exist_ok=True,parents=True)
        (path/(stem+".svg")).write_text("\n".join(self.s+["</g></svg>"])+"\n")

    def note(self,x,y,n,title,lines):
        self.disc(x+17,y-8,20,str(n))
        self.text(x+54,y,title,26,INK,b=True)
        self.block(x,y+47,lines,21,32,SOFT)

    def label(self,x,y,t,n=19,c=INK):
        w=len(t)*n*.63+17
        self.rect(x-w/2,y-n,w,n*1.52,PAPER)
        self.text(x,y,t,n,c,"middle",True)


def plan():
    s=Sheet("01","Пять возов за одной аркой","План X, Z   /   север вверху   •   целые дома C, границы хозяйства и движение F   •   серый контур — L70")
    svg=page()
    k=26.
    def pt(x,z): return (70+(x-5)*k,217+(z-21)*k)
    def poly(pts,*args):
        s.poly([pt(*p) for p in pts],*args)
    def line(p,q,*args):
        s.line(*pt(*p),*pt(*q),*args)
    def mark(w,a,b,c,d,fill,stroke=INK,r=.9):poly(w.rect(a,b,c,d),fill,stroke,r)
    for x in range(5,50,5):
        line((x,21),(x,60),"#ebe6dc",1)
        s.text(*pt(x,20.56),str(x),15,SOFT,"middle")
    for z in range(25,61,5):
        line((5,z),(46,z),"#ebe6dc",1)
        s.text(*pt(4.5,z),str(z),15,SOFT,"end")
    s.arrow(*pt(6,29),*pt(6,24),INK,2)
    s.text(*pt(6,23.5),"С",21,INK,"middle",True)
    poly(svg["kronenhof"][0][0],PALE,JADE,2.1,"8 6")
    poly([(14.2,23.),(12.5,35),(7.6,51),(7.6,58)],"none",WATER,.60*k,"",False)
    s.text(*pt(9.48,35.6),"Восточный ручей",18,BLUE,"middle",True,rot=-74)
    for x,z,w in ((10.784,40.604,4),(10.25,42.347,1.2),(7.6,52.6,1.2)):
        poly([(x+dx-.179*dz,z+dz+.126*dx) for dx,dz in ((-.86,-w/2),(.86,-w/2),(.86,w/2),(-.86,w/2))],YELLOW,WOOD,1.2)
    poly(DRIVE,"none","#f1dfb6",PASSAGE*k,"",False)
    for w in WINGS:
        r,d=w.r,w.d
        poly(w.footprint(),BEIGE,LINE,2)
        wall=.44 if w==INN else .24
        for a in (-r,r-wall):
            mark(w,a,a+wall,0,d,WALL)
        for y in (0,d-wall):
            mark(w,-r,r,y,y+wall,WALL)
        if w==INN:
            mark(w,GATE-BORE/2,GATE+BORE/2,0,d,"#f1dfb6","none")
            for x in (GATE-BORE/2-.23,GATE+BORE/2):
                mark(w,x,x+.23,0,d,WALL)
            mark(w,DOOR-.58,DOOR+.58,0,wall,PAPER,"none")
        elif w==GROOM:
            mark(w,-3.32,-.5,d-.3,d,PAPER,"none")
            for x in STALLS:
                mark(w,x-.082,x+.082,d-5.96,d-2.48,WOOD)
            for x in STALLS[:-1]:
                mark(w,x+.26,x+1.44,d-5.8,d-5.35,YELLOW)
            mark(w,-1.55,-.39,0,wall,PAPER,"none")
        else:
            mark(w,-.58,.58,0,wall,PAPER,"none")
            mark(w,.8,2.16,d-wall,d,PAPER,"none")
            mark(w,1.3,3.8,2.35,4.0,"#c59772")
    mark(INN,*BALCONY,"#b6d2c8",JADE)
    mark(INN,*STAIR,BEIGE,WOOD)
    for j in range(TREADS):
        y=STAIR[2]+j*.267
        line(INN.plan(STAIR[0],y),INN.plan(STAIR[1],y),WOOD,1)
    s.arrow(*pt(*INN.plan(3.69,15.78)),*pt(*INN.plan(3.69,11.38)),JADE,2)
    for i,x in enumerate(STANDS):
        poly(svg["kronenhof-wagen"][i][0],"#f8f2dd",INK,1)
        route=list(axis_path(x))
        poly([(a,b) for a,b,*_ in route[::7]]+[(x,PARK)],"none",JADE,1.65,"",False)
        for body in bodies(route[-1:])[::-1]:
            poly(list(body[0].exterior.coords),YELLOW,WOOD,1.15)
        s.disc(*pt(x,31.9),16,str(i+1),INK)
    s.arrow(*pt(6.7,40.09),*pt(19.2,41.67),JADE,3.2)
    for w,t in ((INN,"156   ·   Постой"),(COOK,"173   ·   Кухня"),(GROOM,"157   ·   Конюх")):
        s.label(*pt(*w.plan(1.72 if w==INN else 1.1 if w==GROOM else .15,5.1 if w==INN else 2.45 if w==GROOM else 4.4)),t,18)
    for w,i,v,t in SECTIONS:
        p,q=(((v,-.82),(v,16.75)) if i==0 else ((-w.r-.5,v),(w.r+.5,v)))
        if w==GROOM: q=(v,11.3)
        p,q=w.plan(*p),w.plan(*q)
        line(p,q,RUST,1.2,"12 5 2 5")
        for a in (p,q):
            s.disc(*pt(*a),12,t[0],BRICK)
    # Отдельная площадка ожидания у выхода на рынок, к северу от оси.
    poly([(6.35,29.3),(8.85,29.3),(8.85,36.3),(6.35,36.3)],"none",SOFT,1.5,"6 4")
    s.disc(*pt(7.6,32.75),16,"4",RUST)
    s.label(*pt(37.8,25.9),"Дышла  ·  28,082",18)
    s.label(*pt(37.55,48.1),"Двор 459,87 м²",20,JADE)
    s.disc(*pt(11.25,39.6),16,"1")
    s.disc(*pt(27.29,44.88),16,"2")
    s.disc(*pt(26.4,53.35),16,"3")
    s.scale(*pt(39.8,59),k)
    s.line(1186,210,1186,1265,LINE,1.4)
    s.note(1236,244,1,"От рынка",["Перед воротами переезд 4,00 м.","Соседняя узкая дорожка ведёт к двери.","Линия проезда задана на L65. В арке","свободна полоса 2,80 м, с учётом петель.","X 14,650   Z 42,950   h +0,248."])
    s.note(1236,504,2,"Галерея у зала",["Овёс разгружают под навесом. Вдали","от арки 18 подъёмов к двери зала.","Под галереей ждут гонец и свидетели.","Слева за проездом есть выход к кухне.","Пол +3,68 м над порогом."])
    s.note(1236,769,3,"Конюшня и сеновал",["Пять секций с шагом 1,70 м.","Проход идёт по земле за стойлами.","Подача сена с востока через верхний люк.","Хлев отделён от кухни проездом."])
    s.note(1236,1007,4,"Очередь и поворот",["До ворот воз ждёт сбоку от колеи (F).","Во дворе без упряжи, дышло на месте.","Последовательность 5 → 1. Радиус следа","задней оси 6,154 м, поворот до 20°.","Отдельно проверены оси, дышло и кузов."])
    s.write(HERE,"plan")



def sections():
    s=Sheet("02","Над воротами и во дворе","А, Б и В на плане   •   наружная арка в свету 3,08 м   •   точки сечения и отметки в местной системе каждого корпуса",w=2420,h=1450)
    def plot(w,i,x,y,k):
        def p(a,b):return x+k*a,y-k*b
        def slab(a,b,z,t,c):
            s.rect(*p(a,t),(b-a)*k,(t-z)*k,c,INK,.98)
        def poly(q,c):
            s.poly([p(a,b) for a,b in q],c,INK,1)
        def line(a,z,b,t,c=INK,d=1.5):
            s.line(*p(a,z),*p(b,t),c,d)
        r=w.r
        d=w.d
        z=w.deck
        t=w.tie
        h=w.peak
        l,u=(-r,r) if i==0 else (0,d)
        end=u if i!=1 else STAIR[3]
        line(l-.3,0,end+.4,0,INK,2)
        for v in (0,z,t,h):
            a,b=p(l-.48,v)
            s.text(a,b-6,("+" if v else "")+fmt(v),17,JADE,"end",True)
            s.line(a,b,x+k*end,b,LINE,1,"7 7")
        for a,b in ((l,l+.44),(u-.44,u)):
            slab(a,b,-1.55,0,"#a4a89e")
            slab(a,b,0,z-.30,WALL if w==INN else BEIGE)
            slab(a,b,t-.44,t-.24,WOOD)
        if i==0:
            # Внутренняя и наружная дуги. Клинья выкладываются по кружалу.
            for j in range(13):
                q=[]
                for a,diff in ((j,0),(j+1,0),(j+1,.25),(j,.25)):
                    q.append((GATE+(.5*BORE+diff)*cos(a*np.pi/13),2.34+(.66+diff)*sin(a*np.pi/13)))
                poly([q[2],q[3],(q[3][0],z-.30),(q[2][0],z-.30)],WALL)
                poly(q,YELLOW)
            for a,b in ((l+.44,GATE-BORE/2),(GATE+BORE/2,DOOR-.58),(DOOR+.58,2.1),(3.65,r-.44)):
                slab(a,b,0,2.34,WALL)
            slab(2.1,3.65,0,1.04,WALL)
            slab(DOOR-.58,r-.44,2.34,z-.30,WALL)
            slab(l+.44,GATE-BORE/2-.25,2.34,z-.30,WALL)
            slab(GATE+BORE/2+.25,DOOR-.58,2.34,z-.30,WALL)
            for d0 in (-1,1):
                line(0,h,d0*r,t,WOOD,10)
                line(d0*r,t,d0*(r+.18),t-.24,INK,3)
                line(d0*2.35,t,d0*2.35,t+2.74,WOOD,9)
            line(-2.44,t+2.74,2.44,t+2.74,WOOD,9)
            line(-1.6,h-2.22,1.6,h-2.22,JADE,3)
            s.dim(*p(GATE-BORE/2,.83),*p(GATE+BORE/2,.83),"3,08")
            s.dim(*p(-r,-2.),*p(r,-2.),fmt(w.w))
        else:
            top=z+2.36
            line(0,t,d,t,WOOD,8)
            for a in w.frames:
                slab(a-.10,a+.10,t,min(t+2.86,h-1.),WOOD)
            slab(0,d,t+2.86,t+3.06,WOOD)
            line(w.hip,h,d,h,WOOD,8)
            if w.hip: line(0,h-2.28,w.hip,h,WOOD,8)
            for a in [0,d]:
                line(a,t,a,h-(2.28 if a==0 and w.hip else 0),INK,4)
            if i==1:
                b=STAIR[2]
                slab(d,b,z-.23,z,YELLOW)
                slab(b-.18,b,0,z-.23,WOOD)
                slab(b-.25,b+.08,-1.55,0,WALL)
                line(d,top+.53,b+.18,top+.04,WOOD,9)
                line(b-.08,z,b-.08,top+.08,WOOD,7)
                for j in range(17):
                    v=z*(17-j)/18
                    a=b+.267*j
                    slab(a,a+.267,v-.062,v,YELLOW)
                line(b,z-.20,STAIR[3],.04,WOOD,7)
                s.dim(*p(b,-.9),*p(STAIR[3],-.9),"17 × 0,267",17)
                s.text(*p(d+.85,7.24),"18 × 0,2044",18,JADE,b=True)
            else:
                slab(d-5.96,d-2.48,.18,1.18,YELLOW)
                line(d-5.95,0,d-5.95,z-.3,WOOD,6)
                line(d-2.48,0,d-2.48,z-.3,WOOD,6)
                s.label(*p(d*.415,4.63),"Сеновал",16)
                s.dim(*p(d-2.48,-.78),*p(d,-.78),"2,48",15)
            s.dim(*p(0,-2.),*p(d,-2.),fmt(w.d))
        slab(l,u,z-.3,z,WOOD)
        slab(l,u,t-.24,t,WOOD)
        for a in np.linspace(l+.11,u-.11,5):
            slab(a-.1,a+.1,z,t-.24,WOOD)
        for a,dx in ((l+.18,1.03),(u-.18,-1.03)):
            line(a,t-1.42,a+dx,t-.25,WOOD,6)
    for j,(w,i,v,text) in enumerate(SECTIONS):
        x,y,k=[(405,1063,55),(892,1063,55),(670,0,0)][j]
        if j==2:
            x,y,k=1979,849,36
        s.text([60,784,1886][j],234,text,[24,24,21][j],JADE,b=True)
        plot(w,j,x,y,k)
    s.text(1900,1004,"Стойла внутри корпуса",22,INK,b=True)
    s.block(1900,1040,["Под сенным люком свободен","поперечный проход. Уклон земли","учтён от отдельной отметки","порога южного корпуса."],19)
    s.line(54,1218,2366,1218,LINE)
    s.text(55,1269,"Порог гостиницы +0,248    •    конюшни +0,306    •    кухни +0,187",24,INK,b=True)
    s.text(55,1318,"Схемы проходов до раскладки дерева. Пунктир показывает уровни. Ряды ригелей и толщины связей уточняются в остове.",21,SOFT)
    s.write(HERE,"sections")


if __name__=="__main__":
    plan()
    sections()
