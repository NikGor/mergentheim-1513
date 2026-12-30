"""Рабочие чертежи. Планы и сечения режут те же призмы, которые идут в Blender."""
import math
import sys
from pathlib import Path
from html import escape

from frame import D, EDGE, COLORS, X, Y, SITES, BOTTOM, TOP, RUN, MARCH, WIDTH, parts

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"stadtmodell"))
from plan import read_plan

PAPER, INK, SOFT, LINE = "#fbf8ef", "#20383f", "#51686c", "#b2beb7"
JADE, RUST, BLUE, BEIGE = "#126f68", "#ae4224", "#356580", "#eee6d4"
PLAN = {e["id"]:e["subs"][0][0] for group in read_plan().values() for e in group if e["id"] in SITES}
BODY = list(parts())
OUT = Path(sys.argv[1]) if __name__=="__main__" and len(sys.argv)>1 else HERE/"views"


def fmt(v):
    return f"{v:.2f}".replace(".",",")


class Sheet:
    def __init__(self, number, title, caption, w=1920, h=1320):
        self.w,self.h = w,h
        self.s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                  f'<title>{escape(title)}</title><desc>{escape(caption)}</desc>',
                  '<g font-family="DejaVu Sans,sans-serif" stroke-linejoin="round" stroke-linecap="round">']
        self.rect(0,0,w,h,PAPER)
        self.rect(55,39,73,39,JADE)
        self.text(91,67,number,24,PAPER,"middle",True)
        self.text(150,66,"МЕРГЕНТХАЙМ    /    19 ИЮЛЯ 1513     •     УГОЛ РЫНКА",20,JADE,b=True)
        self.text(w-55,66,"BURGGASSE     /     ВТОРАЯ ПРИЁМКА",19,SOFT,"end",True)
        self.text(53,141,title,53,INK,b=True,serif=True)
        self.line(55,169,w-55,169,LINE,1.5)
        self.line(55,h-73,w-55,h-73,LINE,1.5)
        self.text(55,h-31,caption,20,SOFT)
        self.text(w-55,h-31,"РАЗМЕРЫ В МЕТРАХ",18,JADE,"end",True)

    def text(self,x,y,t,n=21,c=INK,a="start",b=False,serif=False,rot=0):
        family = ' font-family="DejaVu Serif,serif"' if serif else ""
        angle = f' transform="rotate({rot} {x} {y})"' if rot else ""
        self.s.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{a}" font-size="{n}" fill="{c}"'
                      f' font-weight="{700 if b else 400}"{family}{angle}>{escape(str(t))}</text>')

    def block(self,x,y,lines,n=20,spacing=30,c=SOFT):
        for i,t in enumerate(lines):
            self.text(x,y+spacing*i,t,n,c)

    def poly(self,pts,fill="none",stroke=INK,width=1,dash="",closed=True):
        points = " ".join(f"{x:.2f},{y:.2f}" for x,y in pts)
        tag = "polygon" if closed else "polyline"
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.s.append(f'<{tag} points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{ds}/>')

    def line(self,x,y,u,v,c=LINE,w=1,d=""):
        self.poly([(x,y),(u,v)],"none",c,w,d,False)

    def rect(self,x,y,w,h,fill,stroke="none",width=1):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],fill,stroke,width)

    def disc(self,x,y,r,t,c=RUST):
        self.s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
        self.text(x,y+.38*r,t,r*1.14,PAPER,"middle",True)

    def arrow(self,x,y,u,v,c=JADE,w=2.7,d="",tip=14):
        self.line(x,y,u,v,c,w,d)
        a = math.atan2(v-y,u-x)
        self.poly([(u,v)]+[(u-tip*math.cos(a+t),v-tip*math.sin(a+t)) for t in (.42,-.42)],c,c,1)

    def dim(self,x,y,u,v,t,n=19,c=JADE):
        self.line(x,y,u,v,c,1.4)
        for a,b in ((x,y),(u,v)):
            self.line(a-6,b+6,a+6,b-6,c,2)
        vertical = x==u
        self.text((x+u)/2-(10 if vertical else 0),(y+v)/2-(0 if vertical else 10),t,n,c,"middle",True,rot=-90 if vertical else 0)

    def scale(self,x,y,k):
        for i in range(5):
            self.rect(x+i*k,y,k,9,INK if i%2==0 else PAPER,INK)
        self.text(x,y-10,"0",17)
        self.text(x+5*k,y-10,"5 м",17,INK,"end")

    def save(self,name):
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/f"{name}.svg").write_text("\n".join(self.s+["</g></svg>"])+"\n")


def cut(p, axis, at):
    """Точное пересечение выдавленного полигона плоскостью осевого сечения."""
    m = len(p.vertices)//2
    face = p.vertices[:m]
    depth = next(i for i in range(3) if p.vertices[0][i]!=p.vertices[m][i])
    remove = lambda v: tuple(x for i,x in enumerate(v) if i!=axis)
    if depth == axis:
        if face[0][depth] < at < p.vertices[m][depth]:
            yield list(map(remove,face))
        return
    other = 3-depth-axis
    edge = []
    for a,b in zip(face,face[1:]+face[:1]):
        if (a[axis] < at) != (b[axis] < at):
            t = (at-a[axis])/(b[axis]-a[axis])
            edge.append(a[other]+t*(b[other]-a[other]))
    edge.sort()
    assert len(edge)%2 == 0
    for a,b in zip(edge[::2],edge[1::2]):
        u,v = face[0][depth],p.vertices[m][depth]
        yield [(x,y) if other<depth else (y,x) for x,y in [(a,u),(b,u),(b,v),(a,v)]]


def section(sheet,mapping,axis,pos):
    for p in BODY:
        for poly in cut(p,axis,pos):
            sheet.poly([mapping(x,y) for x,y in poly],COLORS[p.role],INK,.84)


def local(point,key="altes-rathaus"):
    cx,cz,a,d,*_ = SITES[key]
    x,z = point[0]-cx,point[1]-cz
    c,s = math.cos(a),math.sin(a)
    direction = 1 if key=="altes-rathaus" else -1
    return (direction*(z*c-x*s), d/2+direction*(x*c+z*s))


# Участок оси в art/strassen/water.py. Снимок для воспроизводимости листа.
EAST = [(17,3),(16,-14),(18,-43)]


def stream(x):
    for p,q in zip(EAST,EAST[1:]):
        a,b = local(p),local(q)
        if b[0]<=x<=a[0]:
            return a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
    raise ValueError(x)


def plans():
    s = Sheet("01","Рынок внизу, совет наверху",
              "Положение задано макетом. Открытый низ и мостки C. Расстановка лавок F. Срезы показаны по остову.")
    k = 37
    for level,x0 in enumerate([402,1126]):
        xy = lambda x,y: (x0+k*x,1000-y*k)
        P = lambda pts,*args: s.poly([xy(*p) for p in pts],*args)
        T = lambda x,y,t,*args,**kw: s.text(*xy(x,y),t,*args,**kw)
        L = lambda x,y,u,v,*args: s.line(*xy(x,y),*xy(u,v),*args)
        s.text(x0-328,219,("НИЗ   /   ±0,00","ЗАЛ   /   +4,00")[level],24,JADE,b=True)
        s.text(x0+285,217,("срез +1,20","срез +5,60")[level],19,SOFT,"end")
        P([(-7.5,0),(7.5,0),(7.5,D),(-7.5,D)],"#f1eadb",LINE)
        if level==0:
            P(list(map(local,PLAN["altes-rathaus"])),"none",BLUE,1.8,"8 6")
            for x in (-8.05,8.05):
                L(x,.26,x,D-.25,BLUE,2,"2 5")
                s.arrow(*xy(x,18),*xy(x,.48),BLUE,1.7,"7 7")
            T(8.89,10.05,"BURGGASSE    →    К ЗАМКУ",17,SOFT,"middle",True,rot=-90)
        for x in X:
            L(x,-.25,x,D+.72,LINE,1.1,"8 5")
        for a,b in zip(X,X[1:]):
            s.dim(*xy(a,D+.83),*xy(b,D+.83),fmt(b-a))
        for i,y in enumerate(Y):
            L(-7.9,y,7.9,y,LINE,1.15,"8 5")
            if level==1:
                s.disc(*xy(8.42,y),13,i+1,JADE)
        if not level:
            s.dim(*xy(-8.68,0),*xy(-8.68,D),"18,75")
            P([(2.95,1.15),(6.60,1.15),(6.60,2.1),(2.95,2.1)],"#d8ab73",RUST)
            P([(5.55,5.96),(6.5,5.96),(6.5,9.20),(5.55,9.20)],"#d8ab73",RUST)
            T(4.77,3.04,"ХЛЕБ",21,RUST,"middle",True)
            T(0,13,"К BURGGASSE",19,INK,"middle",True)
            T(.08,17.4,"Крытая часть рынка",22,INK,"middle",True)
            s.arrow(*xy(0,-1.62),*xy(0,11.62),JADE,3,"11 7",19)
            s.arrow(*xy(0,11.62),*xy(7.82,11.62),JADE,3,"11 7",19)
            s.arrow(*xy(4.8,-1.8),*xy(4.8,.85),JADE)
            s.arrow(*xy(-4.78,-1.7),*xy(-4.78,1.14),JADE)
            water = [xy(x,stream(x)) for x in (-8.4,local(EAST[1])[0],8.4)]
            for width,color in ((.96,"#91a6aa"),(.60,BLUE)):
                s.poly(water,"none",color,width*k,"",False)
            for x,w in ((-4.78,1.72),(0,3.2),(4.78,1.72)):
                P([(x+u,stream(x+u)+v) for u,v in ((-w/2,-.63),(w/2,-.63),(w/2,.63),(-w/2,.63))],
                  "#e5c597",INK,1)
                L(x,stream(x)+.63,x,-1.62,JADE,1.9,"8 6")
            s.arrow(*xy(-2.04,stream(-2.04)),*xy(-3.73,stream(-3.73)),PAPER,1.9,"",12)
            T(-7.5,-6.47,"Мостки  ·  восточный ручей C",18,BLUE)
            T(7.5,-6.47,"РЫНОК",19,INK,"end",True)
        else:
            for a,b in zip(Y,Y[1:]):
                s.dim(*xy(-8.14,a),*xy(-8.14,b),fmt(b-a),18)
            T(0,15.77,"ЗАЛ СОВЕТА",26,INK,"middle",True)
            T(0,13.89,"два ряда стоек под крышей",19,SOFT,"middle")
            T(4.80,2.7,"Свет",19,JADE,"middle",True)
            for x in (-1.09,1.09,4,5.6):
                s.arrow(*xy(x,-.18),*xy(x,1.72),JADE,2.2)
            s.dim(*xy(-7.5,-1.01),*xy(7.5,-1.01),"15,00")
            T(-7.5,-2.5,"Торец на рынок",19,SOFT)
            s.scale(*xy(2.5,-2.48),k)
        section(s,xy,2,(1.2,5.6)[level])
        for i in range(19):
            y = BOTTOM+i*RUN
            if level and y+RUN<EDGE:
                continue
            p = [(MARCH+d*WIDTH/2,y+t*RUN) for d,t in [(-1,0),(1,0),(1,1),(-1,1)]]
            P(p,"#f4c7a6",RUST,.94)
        s.arrow(*xy(MARCH,BOTTOM if not level else EDGE),*xy(MARCH,TOP+.38),RUST,2.5)
        if level:
            T(-4.78,10.94,"Дверь",19,RUST,"middle",True)
            L(-5.52,9.057,-4.04,9.057,RUST,5)
        else:
            T(-4.22,7.93,"К совету",18,RUST,"start",True)
        for a,b,label in [((-7.56,D/2),(7.56,D/2),"А"),((MARCH,-.57),(MARCH,D+.25),"Б")]:
            L(*a,*b,RUST,1.4,"14 5 2 5")
            for pt in (a,b):
                s.disc(*xy(*pt),15,label)
    s.line(1480,193,1480,1207)
    s.text(1520,221,"ПЯТНО УГЛА",22,JADE,b=True)
    s.block(1520,271,["A   Адрес Burgstraße 1.","C   Контур позднего дома","      даёт 362,19 м². Под ним","      неизвестен план 1513 г."])
    s.line(1520,403,1578,403,BLUE,2,"8 6")
    s.text(1594,410,"контур из SVG",19)
    s.rect(1520,438,56,19,"#f1eadb",INK)
    s.text(1594,455,"остов 281,25 м²",19)
    s.text(1520,529,"КАК ЧИТАТЬ",22,JADE,b=True)
    s.block(1520,574,["А   Поперёк, Y = 9,375.","Б   По маршу, X = −4,78.","     Оси 1–5 через 4,52."])
    s.block(1520,699,["Вдоль двух улиц стоят","каменные столбы.","В середине шесть стоек","из дуба на камне.","Стены в тылу и с севера","оставлены глухими."])
    s.block(1520,939,["Восточный ручей идёт","к северу. Входы на мостках","и край скамей показаны","условно, только на плане."],19)
    s.arrow(1630,1153,1530,1153,INK,2.5)
    s.text(1580,1134,"СЕВЕР",16,INK,"middle",True)
    s.text(1660,1160,"+X → ЮГ",18,INK,b=True)
    s.text(1520,1198,"+Y ↑ НА ВОСТОК",17,SOFT)
    s.save("plan")


def sections():
    s = Sheet("02","От конька до основания",
              "Плоскости режут детали остова. Серым в Б показаны ближайшие опоры за срезом. Пунктиром дан уровень пола.")
    k = 38
    for i,x0 in enumerate([407,994]):
        at = MARCH if i else D/2
        length = D if i else 15
        xy = lambda x,z:(x0+x*k,949-z*k)
        left,right = ((0,D) if i else (-7.5,7.5))
        s.text(924 if i else 56,222,
               ("А — А    •    ЧЕРЕЗ СТОЛБЫ    /    Y = 9,375","Б — Б    •    ВДОЛЬ МАРША    /    X = −4,78")[i],23,JADE,b=True)
        s.rect(xy(left-.5,0)[0],949,(length+1)*k,1.55*k,"#e8e2d4")
        for z in (0,4,8,11.14,13.61,17):
            s.line(*xy(left-1,z),*xy(right+1,z),LINE,1.1,"9 6")
            if not i or z in (0,4,8,17):
                s.text(*xy(right+1.12,z-.16),("±" if z==0 else "+")+fmt(z),18,SOFT)
        if i:
            # Вид за плоскостью среза. Передний край X = −2,40.
            for p in BODY:
                if p.key.startswith(("Post_1_","Pier_1_","Cap_1_","Plinth_1_","Pad_1_",
                                     "Saddle_1_","Summer_1_","Foot_1_","Plate_1_",
                                     "LongHead_1_","StoolHead_0_-1_","Chair_0_-1_",
                                     "Sleeper_0_-1_", "StoolRail_0_-1_")):
                    for poly in cut(p,0,-3.64 if p.group==8 else -2.40):
                        s.poly([xy(y,z) for y,z in poly],"#d6dbd5","#aab8b6",.75)
            for p in BODY:
                if p.key=="Stringer_1":
                    for poly in cut(p,0,MARCH+WIDTH/2-.12):
                        s.poly([xy(y,z) for y,z in poly],"#d4c6b7","#957760",.8)
            for y in Y:
                s.line(*xy(y,-1.62),*xy(y,10.9),LINE,1,"8 6")
                s.disc(*xy(y,-1.98),13,Y.index(y)+1,JADE)
            # Уровень конька виден за срезом.
            s.line(*xy(.25,17),*xy(D-.25,17),SOFT,1.5)
            s.text(*xy(10,15.55),"Конёк за плоскостью среза",19,SOFT,"middle")
        section(s,xy,1-i,at)
        s.line(*xy(left-.45,0),*xy(right+.45,0),INK,1.8)
        if i:
            s.line(*xy(TOP,4),*xy(D-.34,4),RUST,1.65,"5 5")
            s.dim(*xy(BOTTOM,-.84),*xy(TOP,-.84),"5,32")
            s.text(*xy(12.41,1.46),"Торговый низ",18,INK,"middle",True)
            s.line(*xy(9.057,4),*xy(9.057,6.20),RUST,4)
            s.text(*xy(11.55,5.34),"Дверь",19,RUST,"middle",True)
            s.arrow(*xy(10.73,5.10),*xy(9.12,4.80),RUST,2)
            s.text(*xy(10,12.58),"Срез парных стропил",19,BLUE,"middle",True)
            s.text(*xy(0,-2.98),"РЫНОК",16,JADE,"middle",True)
            s.text(*xy(D,-2.98),"ТЫЛ",16,JADE,"middle",True)
        else:
            for a,b in zip(X,X[1:]):
                s.dim(*xy(a,-1.96),*xy(b,-1.96),fmt(b-a))
            s.dim(*xy(-8.63,0),*xy(-8.63,17),"17,00")
            s.text(*xy(0,5.43),"Совет",20,INK,"middle",True)
            s.text(*xy(0,1.33),"Проход",19,INK,"middle")
            for x in (-2.4,2.4):
                for top,bottom in ((7.12,4.25),(2.85,.40)):
                    s.arrow(*xy(x+.48,top),*xy(x+.48,bottom),RUST,2.6)
            s.text(*xy(0,12.00),"II",20,INK,"middle",True)
            s.text(*xy(0,9.23),"I",20,INK,"middle",True)
            s.arrow(*xy(5.3,11.32),*xy(8.07,8.23),BLUE)
            s.text(*xy(-7.5,-2.98),"СЕВЕР",16,JADE,b=True)
            s.text(*xy(7.5,-2.98),"BURGGASSE",16,JADE,"end",True)
    s.line(884,204,884,1082)
    s.line(55,1093,1865,1093)
    s.text(55,1135,"А     Два яруса опор под ригелями",22,JADE,b=True)
    s.block(55,1176,["По затяжкам усилие передаётся на четыре продольных бруса.",
                     "Стойки зала стоят над дубовыми опорами. Запас вниз 1,55 м."],19)
    s.text(924,1135,"Б     Лестница в северном нефе",22,JADE,b=True)
    s.block(924,1176,["20 подъёмов по 0,20 и 19 проступей по 0,28.",
                      "Проём от Y 2,950 до 7,267. Дверь на Y 9,057."],19)
    s.scale(1649,1182,k)
    s.save("sections")


def houses():
    from form import Survey as House
    s = Sheet("03","Два дома на западной стороне рынка",
              "Рыночные фасады показаны в общем масштабе. Контуры участков по SVG даны отдельно, с видом сверху.")
    for i,(name,x0) in enumerate([("markt-4",329),("markt-8",1270)]):
        cx,cz,a,dep,_,eave,ridge,base = SITES[name]
        house=House(("Tuchhaus","Gewuerz")[i])
        r,d,w=house.r,house.d,house.w
        eave,ridge=house.floors[-1],house.ridge
        k = 32
        xy = lambda x,z:(x0+x*k,918-z*k)
        P = lambda pts,*args: s.poly([xy(*p) for p in pts],*args)
        L = lambda x,z,u,v,*args: s.line(*xy(x,z),*xy(u,v),*args)
        def panel(l,z,r,h,c=BEIGE,line=INK):
            P([(l,z),(r,z),(r,h),(l,h)],c,line,1.4)
        s.text(62+i*935,224,["MARKTPLATZ 4    /    СУКНО","MARKTPLATZ 8    /    ПРЯНОСТИ"][i],24,JADE,b=True)
        s.text(62+i*935,257,["A    1433/34   ·   датировка дерева","A    1511   ·   надпись"][i],20,SOFT)
        for z in (0,*house.floors,ridge):
            L(-r-.62,z,r+.33,z,LINE,1,"7 6")
            s.text(*xy(r+.42,z-.16),fmt(z),16,SOFT)
        panel(-r,0,r,house.floors[0],"#c4cfcf")
        panel(-r,house.floors[0],r,eave,"#f3ead4")
        P([(-r,eave),(0,ridge),(r,eave)],"#f3ead4",INK,1.3)
        for z in house.floors:
            L(-r,z,r,z,"#884927",7)
        for side in (-1,1):
            L(0,ridge,side*r,eave,BLUE,7)
        if not i:
            P([(-1.76,ridge-2.92),(0,ridge),(1.76,ridge-2.92)],"#7493a0",BLUE,3)
        panel(house.left,0,house.right,2.42 if i else 2.58,"#41616a")
        a,b,u,v=house.shop
        panel(a,u,b,v,"#41616a")
        for piece in house.exterior(0).pieces:
            q=piece.solid
            if q.key not in ("stud","rail","gable-knee","arched-knee","gable-rail","gable-stud","room-light","mullion"):
                continue
            if max(t[1] for t in q.vertices)>.23:
                continue
            face=[(x,z) for x,y,z in q.vertices[:len(q.vertices)//2]]
            color=BLUE if q.key=="room-light" else JADE if "knee" in q.key else "#905028"
            P(face,color,color,.45)
        L(-r-.50,0,r+.50,0,INK,2)
        s.dim(*xy(-r,-.89),*xy(r,-.89),fmt(w))
        k2 = 15
        offset = 746 + i*920
        plan = lambda x,y: (offset+x*k2,552-y*k2)
        s.poly([plan(-r,0),plan(r,0),plan(r,d),plan(-r,d)],BEIGE,LINE)
        inset=(dep-d-.108)/2
        s.poly([plan(x,y-inset) for x,y in (local(p,name) for p in PLAN[name])],"none",BLUE,2.1,"8 5")
        s.line(*plan(-r,0),*plan(r,0),RUST,6)
        s.text(offset,585,"К РЫНКУ ↓",17,RUST,"middle",True)
        s.text(offset,625,f"{fmt(w)} × {fmt(d)}",21,INK,"middle",True)
        s.text(offset,654,["180,56 м² по SVG","166,44 м² по SVG"][i],19,SOFT,"middle")
        s.text(offset-139,717,"C   ПРЕДПОЛОЖЕНИЯ",20,JADE,b=True)
        lines = (["Каменный низ,","полувальма, окна,","место склада выше","торгового этажа."],
                 ["Нижняя стена из камня,","широкий прилавок,","парные дуги под","двускатной крышей."])[i]
        s.block(offset-139,756,lines,20)
        s.text(offset-139,916,["F   Люк и блок","F   Лавка пряностей"][i],20,RUST,b=True)
    s.line(956,199,956,1176)
    s.line(54,991,1866,991)
    for i,(title,rows) in enumerate([
        ("1791   /   ЧТО СНЯТО",["Классицистический фасад, пилястры, медальоны, фриз.",
                                "H01 описывает переделанный цокольный этаж. H18",
                                "датирует ядро, граница уцелевшей части не установлена."]),
        ("ОКОЛО 1600 И ПОЗЖЕ   /   ЧТО СНЯТО",["Фигурный фронтон и симметричный декор 1751 года.",
                                            "Нет аптеки, известной с 1655. Три нынешние арки",
                                            "не перенесены без отдельной датировки."])]):
        s.text(63+i*935,1038,title,21,JADE,b=True)
        s.block(63+i*935,1079,rows,20,32)
    s.text(63,1212,"H01   /   с. 101 и 104       •       H18   /   LAD 101441502 и 101441915",19,SOFT)
    s.scale(1000,1212,32)
    s.text(1210,1212,"фасады",18,SOFT)
    s.scale(1520,1212,15)
    s.text(1620,1212,"планы",18,SOFT)
    s.save("markt")


def room_sheet():
    """Назначение помещений — гипотеза. След проёмов взят с внешней оболочки."""
    from form import Survey as House
    import hall
    s=Sheet("04","Комнаты и свет с рынка",
            "F   /   Планы условны. Синим показаны проёмы, рыжим пунктиром их отражение. Фасады в одном масштабе.")
    for i,(name,title,span) in enumerate([("Rathaus","РАТУША",15),("Tuchhaus","СУКНО",10.214),("Gewuerz","ПРЯНОСТИ",8.34)]):
        cx=346+614*i
        s.text(cx,220,title,24,JADE,"middle",True)
        house=None if not i else House(name)
        d=D if not i else house.d
        r=span/2
        shop=hall.exterior(0) if not i else house.exterior(0)
        lights=[]
        for p in shop.pieces:
            if p.solid.key!="room-light":
                continue
            x,y,z=zip(*p.solid.vertices)
            lights.append((min(x),max(x),min(y),max(y),min(z),max(z)))
        for j in range(1 if not i else 2):
            k=22
            x0=cx if not i else cx+(j-.5)*285
            Y0=695
            def pos(x,y):
                return x0+x*k,Y0-y*k
            def wall(x,y,u,v):
                s.line(*pos(x,y),*pos(u,v),INK,1.6)
            def label(x,y,t):
                s.text(*pos(x,y),t,15,INK,"middle")
            s.rect(*pos(-r,d),span*k,d*k,BEIGE,INK,2)
            if not i:
                wall(-2.4,0,-2.4,d)
                wall(-2.4,9.375,r,9.375)
                label(-4.83,4.35,"Лестница")
                label(-4.83,13,"Сени")
                label(2.5,4.5,"Зал совета")
                label(2.5,14,"Писарская")
            else:
                front,back=house.rows[1],house.rows[-3]
                wall(-r,front,r,front)
                wall(-r,back,r,back)
                if not j:
                    split=-.77 if i==1 else -2.42
                    wall(split,0,split,front)
                    label((split-r)/2,front*.42,"Stube" if i==1 else "Стол")
                    label((split+r)/2,front*.42,"Камора" if i==1 else "Stube")
                    s.disc(*pos(split+(-.58 if i==1 else .58),front-.55),8,"",RUST)
                    wall(0,back,0,d)
                    for side,t in enumerate(("Кухня","Камора") if i==1 else ("Камора","Кухня")):
                        label((side-.5)*r,(back+d)/2,t)
                else:
                    if i==2:
                        for x in (-.63,1.14):
                            wall(x,0,x,front)
                        label(-2.45,1.2,"Камора")
                        label(2.62,1.2,"Запас")
                        label(.23,1.2,"К.")
                    else:
                        label(0.,1.43,"Склад сукна")
                    wall(0,back,0,d)
                    label(-r/2,(back+d)/2,"Трап" if i==1 else "Камора")
                    label(r/2,(back+d)/2,"Склад")
                label(.9,(front+back)/2,"Сени")
                s.rect(*pos(house.x0,house.beams[house.gap[1]]),(house.x1-house.x0)*k,
                       (house.beams[house.gap[1]]-house.beams[house.gap[0]])*k,"#ccb886",RUST)
            for l,u,a,b,z,t in lights:
                if not ((3<z<8) if not i else (house.floors[j]<z<house.floors[j+1])):
                    continue
                if a<1 and b<1 or a>d-1:
                    y=0 if a<1 else d
                    s.line(*pos(l,y),*pos(u,y),JADE,5)
                else:
                    x=-r if l<0 else r
                    s.line(*pos(x,a),*pos(x,b),JADE,7)
            s.text(x0,730,["НАД РЫНКОМ","ВЕРХ"][j],16,SOFT,"middle",True)
        k=34
        s.line(cx-r*k,1205,cx+r*k,1205,INK,2)
        s.line(cx,777,cx,1221,LINE,2,"7 7")
        for l,u,a,b,z,t in lights:
            if b<1 and t<16:
                s.rect(cx+l*k,1320-t*k,(u-l)*k,(t-z)*k,BLUE)
        for l,u,a,b,z,t in lights:
            if b<1 and t<16:
                x,y=cx-u*k,1320-t*k
                w,h=(u-l)*k,(t-z)*k
                s.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],"none",RUST,2,"4 4")
    s.text(60,768,"Зелёный штрих — окно или люк. Круг — печь. К. — малая камора. Рынок внизу.",17,SOFT)
    s.save("rooms")


if __name__=="__main__":
    plans()
    sections()
    houses()
    room_sheet()
