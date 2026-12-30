"""Чертёжные листы. Печать SVG в натуральном соотношении осей. У каждого вида своя линейка."""
import sys
from pathlib import Path
from math import sin, cos, radians
from html import escape
import numpy as np
from layout import (L, D, BENTS, CLEAR, HALF, GATE, SP, SPANS, BED, WATER, PIER,
                    AXES, NOSE, TAIL, OLD_STEG, map_to_site, SITES, SIDE_STRIP, DITCH_IN, OUTLET)
from timber import plank_edges
from members import COLORS, wood, stone
from site_data import line, terrain, route, hadertor_bend

INK='#1b3440'
LIGHT='#758889'
PAPER='#fcf9f1'
RUST='#ad4827'
SEA='#187790'
RULE='#afbbb6'
BLUE='#d4e9e9'


class Page:
    def __init__(self,num,title,note,h=1200,w=1800):
        self.w,self.h=w,h
        self.out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                  '<title>'+escape(title)+'</title>',
                  '''<defs><pattern id="soil" width="11" height="11" patternUnits="userSpaceOnUse">
                  <path d="M0 11L11 0" fill="none" stroke="#dacaa8" stroke-width="2"/></pattern></defs>
                  <style>text{font-family:"DejaVu Sans",sans-serif}path{stroke-linejoin:round;stroke-linecap:round}</style>''']
        self.rect(0,0,w,h,PAPER)
        self.text(62,48,'MERGENTHEIM   /   ИЮЛЬ 1513     •     СЕВЕРНАЯ ДОРОГА',16,INK,bold=True)
        self.text(w-62,48,'МОСТЫ     /     РАЗБОРКА  I         '+num,17,RUST,'end',True)
        self.text(60,106,title,44,INK,bold=True)
        self.text(w-62,100,note,19,LIGHT,'end')
        self.rule(62,131,w-62,131,INK,2)

    def text(self,x,y,label,size=18,color=INK,anchor='start',bold=False,angle=0):
        rot=f' transform="rotate({angle} {x} {y})"' if angle else ''
        weight=700 if bold else 400
        self.out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" fill="{color}"{rot}>{escape(label)}</text>')

    def path(self,pts,fill='none',stroke=INK,width=1,dash='',closed=False):
        points=' L'.join(f'{x:.2f} {y:.2f}' for x,y in pts)
        ds=f' stroke-dasharray="{dash}"' if dash else ''
        end=' Z' if closed else ''
        self.out.append(f'<path d="M{points}{end}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{ds}/>')

    def rect(self,x,y,w,h,fill,stroke='none',width=1):
        self.out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def rule(self,x,y,u,v,col=RULE,width=1,dash=''):
        self.path([(x,y),(u,v)],'none',col,width,dash)

    def arrow(self,x,y,u,v,col=SEA,w=2):
        self.rule(x,y,u,v,col,w)
        dx,dy=u-x,v-y
        r=(dx*dx+dy*dy)**.5/11
        dx,dy=dx/r,dy/r
        self.path([(u-dx+.44*dy,v-dy-.44*dx),(u,v),(u-dx-.44*dy,v-dy+.44*dx)],col,col,1,'',True)

    def dot(self,x,y,col=RUST,r=3):
        self.out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>')

    def dim(self,x,u,y,label,ref=None):
        if ref is not None:
            for t in (x,u):
                self.rule(t,ref,t,y,RULE,.9)
        self.rule(x,y,u,y,LIGHT)
        for t in (x,u):
            self.rule(t-5,y+5,t+5,y-5,INK,1.4)
        self.text((x+u)/2,y-9,label,16,INK,'middle',True)

    def level(self,x,y,u,label,col=INK):
        self.dot(x,y,col)
        self.rule(x,y,u,y,col,1)
        self.text(u,y-7,label,16,col,'end' if u>x else 'start',True)

    def paragraph(self,x,y,title,lines,col=RUST,size=18):
        self.text(x,y,title,size+2,col,bold=True)
        for j,s in enumerate(lines):
            self.text(x,y+30+26*j,s,size)

    def bar(self,x,y,scale,n):
        for j in range(n):
            self.rect(x+scale*j,y,scale,6,INK if j%2==0 else PAPER,INK,1)
        self.text(x,y-8,'0',14)
        self.text(x+scale*n,y-8,str(n)+' м',14,INK,'end')

    def save(self,out,name,note):
        self.rule(62,self.h-66,self.w-62,self.h-66,INK,1.4)
        self.text(62,self.h-31,note,16)
        self.text(self.w-62,self.h-31,'C   /   ГЕОМЕТРИЧЕСКАЯ ГИПОТЕЗА',15,RUST,'end',True)
        dest=Path(out)/(name+'.svg')
        dest.write_text('\n'.join(self.out+['</svg>'])+'\n')
        print(dest.name, dest.stat().st_size)


def plan(out):
    g=Page('01','Две переправы на одном пути','План   /   город слева, верховье Таубера внизу')
    def shape(poly,fill,stroke=INK,w=1.2,dash=''):
        g.path([(X(y),Y(x)) for x,y in poly],fill,stroke,w,dash,True)

    def area(x,h,a,b,c,edge=INK):
        shape([(x,a),(x,b),(h,b),(h,a)],c,edge)

    def north(x,y,k):
        a=radians(SITES[k][2])
        g.arrow(x,y,x+62*sin(a),y-62*cos(a),INK,2.4)
        g.text(x+71*sin(a),y-71*cos(a)+6,'С',17,INK,bold=True)

    def cut(y,num,y1,y2):
        g.rule(X(y),y1,X(y),y2,RUST,1.6,'14 4 2 4')
        for t in (y1-6,y2+17):
            g.text(X(y),t,num,17,RUST,'middle',True)

    def track(k,lo,hi):
        points=[(X(y),Y(x)) for x,y in route(k) if lo<y<hi]
        g.path(points,stroke=RUST,width=2,dash='6 5')
        for u,v in points:
            g.dot(u,v,RUST,3.8)
    def grid(x,y,s):
        return lambda p:x+p*s, lambda p:y+p*s
    g.text(62,181,'01    ТАУБЕР    /    TAUBERBRÜCKE',22,INK,bold=True)
    X,Y=grid(373,359,16.3)
    # Горизонтальные срезы условного русла H15 по обоим краям полосы плана.
    q=np.linspace(7,55,600)
    banks=[]
    for x in np.linspace(-9,12,22):
        wet=q[terrain('T',q,x)<-5.7]
        banks.append((x,wet[0],wet[-1]))
    shape([(x,a) for x,a,b in banks]+[(x,b) for x,a,b in banks[::-1]],BLUE,'none')
    for s in (25,36):
        g.arrow(X(s),Y(11),X(s-2),Y(6.3))
        g.arrow(X(s+6),Y(-5.95),X(s+5),Y(-8.5))
    g.text(X(33),Y(11),'Таубер',19,SEA,'middle',True)
    g.dim(X(0),X(L),193,'61,19  по пятну H25',Y(-5.6))
    shape(line('T','tauberbruecke'),'none',LIGHT,1.6,'6 4')
    shape(line('T','thorhaeuslein'),'none',LIGHT,1.8,'6 4')
    shape(line('T','st-wolfgang'),'#dae0d8',LIGHT)
    g.text(1435,537,'St. Wolfgang',17,INK,'middle',True,86)
    for i,y in enumerate(AXES[1:-1],1):
        h=PIER/2
        tail=[(-HALF-TAIL*cos(t*np.pi/14),y+h*sin(t*np.pi/14)) for t in range(-7,8)]
        shape([*tail,(HALF,y+h),(HALF+NOSE,y),(HALF,y-h)],'#6b9595')
        g.text(X(y)+ (26 if i==1 else 0),Y(-3.9),'P'+str(i),15,INK,'middle',True)
    for u,v in [(-17,0),(L,GATE)]:
        area(-HALF,HALF,u,v,'#ddd1b9')
    area(-HALF,HALF,0,L,'#73969c')
    area(-CLEAR,CLEAR,0,L,'#f3dbac')
    for y in AXES[2:4]:
        area(CLEAR,HALF+.85,y-.74,y+.74,'#73969c')
        area(CLEAR-.02,CLEAR+.85,y-.34,y+.34,'#f3dbac','none')
    for sign in (-1,1):
        area(*sorted([sign*1.55,sign*2.72]),GATE,GATE+5.44,'#73969c')
        for a,b in SPANS:
            u=(a+b)/2
            area(*sorted([sign*CLEAR,sign*(HALF+.3)]),u-.15,u+.15,SEA,SEA)
    shape([(2.72,68.04),(3.50,68.04),(3.48,68.53),(2.72,68.53)],'#73969c')
    g.rule(X(-17),Y(.04),X(GATE+6),Y(.04),INK,1.1,'12 3 2 3')
    g.text(X(-17)-14,Y(.04)+7,'А',19,INK,'end',True)
    g.text(X(GATE+6)+10,Y(.04)+7,'А',19,INK,bold=True)
    track('T',-17.1,74)
    cut(AXES[1]+.012,'Б',240,472)
    cut(L/2+.02,'В',254,464)
    g.text(94,294,'Подъём из города',17,bold=True)
    g.dim(X(-17),X(0),440,'17,00',Y(HALF))
    g.text(1518,275,'Thorhäuslein',19,bold=True)
    g.text(1518,300,'след на плане',17,LIGHT)
    g.path([(1510,293),(1475,293),(X(GATE+3),Y(-4.4))],stroke=LIGHT,width=1.3,dash='5 4')
    g.text(1568,358,'проход 3,10',17,bold=True)
    g.bar(67,540,16.3,10)
    north(285,543,'T')
    g.paragraph(420,535,'Верховой нос', ['Остриё смотрит навстречу воде.', 'На P2 и P3 над ним есть карман.'],size=17)
    g.paragraph(1032,535,'Камень XIV века', ['Пять арок условны. В 1792 году', 'описано семь, в 1880 году пять.'],size=17)
    g.text(1520,441,'1508–1510',18,INK,bold=True)
    g.text(1520,467,'часовня у выхода',17)
    g.rule(62,621,1314,621)
    g.text(62,663,'02    РОВ У HADERTOR    /    STEG_04',22,bold=True)
    X,Y=grid(477,871,24)
    # Бровки сухого рва по плану в локальных координатах настила.
    c=line('H','stadtgraben')
    a,b=min(zip(c,c[1:]),key=lambda row:np.linalg.norm(row[0])+np.linalg.norm(row[1]))
    slope=(b[1]-a[1])/(b[0]-a[0])
    def edge(x,s):
        return x,a[1]+(x-a[0])*slope+s*6*(1+slope**2)**.5
    shape([edge(-4,-1),edge(-4,1),edge(9,1),edge(9,-1)],'url(#soil)',RULE)
    facade=line('H','hadertor')
    shape(facade,'#ccd5cf')
    # Колея сквозь проезд существующей башни по её короткой оси.
    u=(facade[0]+facade[3])/2
    v=(facade[1]+facade[2])/2
    half=1.55*(facade[0]-facade[3])/np.linalg.norm(facade[0]-facade[3])
    shape([u+half,v+half,v-half,u-half],PAPER)
    tx,ty=(facade[2]+facade[3]+u+v-2*half)/4
    g.text(X(ty),Y(tx)+6,'Hadertor',20,INK,'middle',True,-11)
    tx,ty=map_to_site('H',OLD_STEG)
    shape([(tx-4,ty-D/2),(tx-4,ty+D/2),(tx+4,ty+D/2),(tx+4,ty-D/2)],'none',LIGHT,1.3,'6 4')
    area(-2.15,2.15,-1.6,D+1.5,'#ded1b2')
    edges=plank_edges('H')
    for a,b in zip(edges,edges[1:]):
        g.rect(X(a),Y(-2.15),(b-a)*24,4.30*24,'#edd19e',LIGHT,.7)
    for y in BENTS:
        g.rule(X(y),Y(-2.5),X(y),Y(2.5),LIGHT,2,'4 4')
    for sign in (-1,1):
        area(sign*2.24-.08,sign*2.24+.08,.165,D-.165,'#955b38')
    g.rule(X(-2),Y(.04),X(17.2),Y(.04),INK,1.1,'12 3 2 3')
    g.text(X(-2.2),Y(.04)+6,'Г',19,INK,'end',True)
    g.text(X(17.4),Y(.04)+6,'Г',19,INK,bold=True)
    cut(4.16,'Д',787,1068)
    g.rule(X(0),Y(0),X(D),Y(0),RUST,2,'6 5')
    bend,_=hadertor_bend()
    g.path([(X(y),Y(x)) for x,y in bend],stroke=SEA,width=2.8,dash='7 5')
    g.dim(X(0),X(D),735,'15,33  по оси дороги',Y(-2.15))
    north(94,1093,'H')
    g.bar(252,1102,24,5)
    g.rule(X(0),Y(0),X(0),Y(tx),SEA,2)
    fx,fa,fb,fw=SIDE_STRIP
    area(fx-fw,fx+fw,fa,fb,BLUE,SEA)
    g.text(X((fa+fb)/2),Y(fx-fw)-8,'1,20 м',15,SEA,'middle',True)
    dx,dy=map_to_site('H',DITCH_IN)
    g.dot(X(dy),Y(dx),SEA,5.5)
    g.arrow(X(dy),Y(dx),X(dy-.48),Y(dx-1.5),SEA,2)
    stream=[map_to_site('H',v) for v in (*OUTLET,DITCH_IN)]
    g.path([(X(y),Y(x)) for x,y in stream],stroke=SEA,width=3)
    for ox,oy in stream:
        g.dot(X(oy),Y(ox),SEA,4)
    for level in [0,tx]:
        g.dot(X(0),Y(level),SEA,4)
    g.text(X(-.45),Y(7.5),'4,94 м',17,SEA,'end',True)
    g.text(X(12),Y(7.7),'старое пятно',16,LIGHT,'middle')
    g.paragraph(1115,730,'Как читать план', ['Пунктир серого цвета показывает', 'границы на плане и пятна макета.', 'Рыжая линия — проверяемая ось.', 'Голубая полоса даёт русло макета.', 'Штриховка показывает сухой ров.'])
    g.paragraph(1115,950,'На оси ворот', ['Новый порог  X 47,23   Z −238,83.', 'Ширина по доскам 4,30, в воротах 3,10.', 'Синий пунктир — проба с радиусом 14 м.', 'Старое пятно показано справа от оси.'])
    g.text(1115,1097,'Сбоку оставлено 1,20 м для жёлоба. Приём воды показан стрелкой.',16,SEA)
    g.save(out,'plan','План города и высоты обобщены.   Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0   •   ALKIS, LGL-BW 2026')


def section(g,parts,axis,at,x,y,s):
    for p in parts:
        for path in p.section(axis,at):
            g.path([(x+a*s,y-b*s) for a,b in path],'#'+COLORS[p.role],INK,.85,'',True)


def ground(g,k,x,y,s,lo,hi):
    xs=np.linspace(lo,hi,401)
    levels=terrain(k,xs,.04)
    ref=[(x+s*u,y-s*v) for u,v in zip(xs,levels)]
    g.path(ref,stroke=LIGHT,width=1.5,dash='6 5')


def longitudinal(out):
    g=Page('02','Вдоль хода колёс','Разрезы А и Г   /   4 см от оси к верховью')
    g.text(62,179,'А — А    /    ЧЕРЕЗ ТАУБЕР',21,bold=True)
    x,y,s=375,300,17.4
    X=lambda a:x+s*a
    Z=lambda h:y-s*h
    g.rect(X(2.6),Z(WATER),s*(L-5.2),s*(WATER-BED),BLUE)
    g.rect(X(0),Z(BED),s*L,3.98*s,'url(#soil)')
    g.rule(X(2.6),Z(WATER),X(L-2.6),Z(WATER),SEA,1.3)
    # За разрезом виден противоположный косяк с опорой крыши.
    g.path([(X(GATE),Z(-2.14)),(X(GATE),Z(3.77)),(X(GATE+5.44),Z(3.77)),
            (X(GATE+5.44),Z(-2.14))],'#e8e8de',LIGHT,1,'4 4',True)
    for j in range(5):
        station=GATE+.15+j*1.285
        g.rule(X(station),Z(3.77),X(station),Z(6.42),LIGHT,1.45,'3 3')
    section(g,stone(),0,.04,x,y,s)
    ground(g,'T',x,y,s,-17,73)
    g.level(X(0),Z(0),155,'±0,00')
    g.level(X(30.59),Z(.367),X(30.59)-136,'+0,37')
    g.path([(X(42.8),Z(-1.10)),(X(44),254),(X(49),254)],stroke=INK)
    g.text(X(49),245,'−1,10',16,INK,'end',True)
    g.level(X(GATE+3),Z(-.15),1735,'−0,15')
    g.level(X(2.6),Z(SP),93,'−4,55')
    g.level(X(2.6),Z(WATER),93,'−5,82',SEA)
    g.level(X(11),Z(-7.46),93,'−7,46')
    g.level(X(L-2.6),Z(BED),1735,'−6,83')
    g.text(96,251,'С юга  •  12,0 %',17,INK,bold=True)
    g.text(1486,178,'Запор у часовни',17,INK,bold=True)
    g.text(797,179,'Камень  /  пять сводов',18,LIGHT,'middle')
    for j,(a,b) in enumerate(SPANS):
        g.dim(X(a),X(b),530,('8,34' if j in (0,4) else '9,64'),Z(-7.1))
        g.text(X((a+b)/2),Z(-3.95),str(j+1),17,INK,'middle',True)
    g.dim(X(0),X(L),579,'61,19  •  два устоя и четыре быка по 2,60',Z(-7.55))
    g.bar(80,575,s,10)
    g.text(1496,524,'Пунктир — макет',17,INK,bold=True)
    g.text(1496,550,'вода и откосы H15.',17)
    g.text(1496,578,'Заливка — проба C.',17)
    g.rule(62,626,1738,626)
    g.text(62,675,'Г — Г    /    ПО СРЕДНЕМУ ПРОГОНУ',21,bold=True)
    x,y,s=184,811,63
    ground(g,'H',x,y,s,-1.7,D+1.6)
    for u in BENTS[1:3]:
        g.rect(X(u-.17),Z(-.80),s*.34,s*3.75,'#e8e8de',LIGHT)
    for a,b in [BENTS[1:3],BENTS[2:0:-1]]:
        g.rule(X(a),Z(-2.75),X(b),Z(-.99),RULE,7)
    section(g,wood(),0,.04,x,y,s)
    for i,(a,b) in enumerate(zip(BENTS,BENTS[1:])):
        g.dim(X(a),X(b),753,f'{b-a:.2f}'.replace('.',','),Z(.04))
    for j,t in enumerate(BENTS):
        g.text(X(t-1.10 if j==1 else (t+1.93 if j==2 else t)),Z(-1.49) if j in (1,2) else Z(-2.28),['Лежень','Рама 1','Рама 2','Лежень'][j],16,INK,'middle',True)
    g.level(X(12.9),Z(-.10),X(16.92),'−0,100')
    g.bar(78,1098,s,3)
    g.text(644,1046,'дно сухого рва',17,LIGHT,'middle')
    g.text(644,1075,'≈ −3,15',17,LIGHT,'middle')
    g.paragraph(1304,702,'Разные нули высот',['Таубер     −1,525 от рынка','Настил    −0,900 от рынка','Уровень оси на ближнем торце.'],size=17)
    g.paragraph(1304,858,'Что пересекла плоскость',['На своде видна сердцевина.', 'Щёки и парапет за сечением.', 'Балки настила опираются на', 'насадки. Опоры за разрезом', 'показаны светлым контуром.'],size=17)
    g.save(out,'length','Все отметки в метрах.   Подошва дна под водой условна.   Рельеф H15 • Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0')


def transverse(out):
    g=Page('03','Поперёк пути','Разрезы Б, В и Д   /   взгляд из города')
    g.text(62,183,'Б — Б   /   БЫК P1',21,bold=True)
    g.text(902,183,'В — В   /   ЛОТОК НАД ЗАМКОМ',21,bold=True)
    g.rule(849,159,849,1102)
    x,y,s=414,341,63
    X=lambda a:x+s*a
    Z=lambda h:y-s*h
    g.rect(78,Z(WATER),695,(WATER-BED)*s,BLUE)
    g.rect(78,Z(BED),695,256,'url(#soil)')
    g.rule(78,Z(WATER),773,Z(WATER),SEA,1.6)
    section(g,stone(),1,AXES[1]+.012,x,y,s)
    g.dim(X(-HALF),X(HALF),246,'3,65 по краям',Z(.91))
    g.dim(X(-CLEAR),X(CLEAR),287,'2,85',Z(.8))
    g.level(X(-HALF),Z(-.23),83,'−0,23')
    g.level(X(-HALF),Z(SP),83,'−4,55')
    g.level(X(-HALF-TAIL),Z(WATER),83,'−5,82',SEA)
    g.level(X(3.35),Z(-7.46),780,'−7,46')
    g.arrow(778,646,681,646)
    g.text(730,625,'поток',17,SEA,'middle',True)
    g.text(132,520,'Спинка',17,bold=True)
    g.text(661,509,'Ледорез',17,INK,'middle',True)
    g.text(412,473,'забутовка',17,INK,'middle')
    g.text(412,694,'бык',17,INK,'middle',True)
    g.dim(X(-HALF-TAIL),X(HALF+NOSE),1050,'7,10  по подошве')
    g.bar(79,1100,s,3)
    g.text(776,1100,'Сечение по среднему ряду свай',16,LIGHT,'end')
    x,y,s=1286,418,126
    section(g,stone(),1,L/2+.02,x,y,s)
    g.dim(X(-CLEAR),X(CLEAR),222,'2,85  в свету',Z(1.15))
    g.level(X(HALF),Z(1.17),1731,'+1,17')
    g.level(X(HALF+.3),Z(.28),1731,'+0,28',SEA)
    g.level(X(-HALF),Z(-.477),890,'−0,48')
    g.level(X(HALF),Z(-1.096),1729,'−1,10')
    for j in [-1,1]:
        g.arrow(X(.12*j),Z(.53),X(j*1.36),Z(.47))
        g.text(X(.8*j),Z(.61),'2,5 %',16,SEA,'middle',True)
    g.text(x,Z(-.365),'набор над сводом',15,INK,'middle')
    g.text(x,Z(-.812),'замковая полоса  0,62',18,PAPER,'middle',True)
    g.text(904,609,'Проём в нижнем ряду даёт выпуск на 0,30 м за щёку.',17)
    g.bar(1536,607,s,1)
    g.rule(903,642,1738,642)
    g.text(902,690,'Д — Д   /   РАМА НАД РВОМ',21,bold=True)
    x,y,s=1274,798,66
    g.rect(X(-3.64),Z(-3.15),s*7.28,1.47*s,'url(#soil)')
    for u in [-2.24,2.24]:
        g.rect(X(u-.075),Z(.94),.15*s,.94*s,'#e8e8de',LIGHT)
    section(g,wood(),1,4.16,x,y,s)
    g.dim(X(-2.15),X(2.15),746,'4,30  поперечная доска',Z(.06))
    g.level(X(2.26),Z(1.08),1730,'+1,08')
    g.level(X(2.15),Z(0),1730,'±0,00')
    g.level(X(-2.28),Z(-.80),903,'−0,80')
    g.level(X(1.36),Z(-4.55),1730,'−4,55')
    g.text(x,Z(-1.80),'2,72',17,INK,'middle',True)
    g.dim(X(-1.36),X(1.36),Z(-2.22),'по осям')
    g.bar(903,1100,s,2)
    g.text(1730,1003,'дно ≈ −3,15',16,LIGHT,'end')
    g.save(out,'cross','Синий — сток, охра — заполнение, красный — замок.   Светлым показаны стойки ограждения за плоскостью.')


if __name__=='__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    plan(dest)
    longitudinal(dest)
    transverse(dest)
