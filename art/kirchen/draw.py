"""План и проектные разрезы в SVG. Также общая графика листов приёмки."""
import sys
from pathlib import Path
from html import escape

sys.dont_write_bytecode = True
from layout import (ANNA, APSE, AXES, CUT_A, CUT_B, END, ENTRY, FRAMES, HALF, NORTH,
                    PIER, SOUTH, TOWER, buttresses)

INK, MUTED, FAINT, PAPER = '#203b48', '#566974', '#c4ccca', '#faf9f4'
STONE, CHOIR, WOOD, ANNA_INK, MARK = '#557387','#216b67','#b26332','#945462','#b63a23'


class Page:
    def __init__(self,w,h,number,heading,sub):
        self.w,self.h=w,h
        self.rows=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                   '<g font-family="DejaVu Sans,sans-serif">']
        self.rect(0,0,w,h,PAPER)
        self.text(50,49,number+'    /    ST. JOHANNES     •     MERGENTHEIM     /     ИЮЛЬ 1513',16,CHOIR,bold=True)
        self.text(48,103,heading,42,INK,bold=True)
        self.text(w-50,100,sub,18,MUTED,'end')
        self.line(48,132,w-48,132,INK,2)

    def rect(self,x,y,w,h,fill,stroke='none',sw=1):
        self.rows.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self,x,y,x1,y1,color=INK,width=1,dash=''):
        self.poly([(x,y),(x1,y1)],color,width,dash)

    def poly(self,pts,col=INK,width=1,dash='',fill='none'):
        seq=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
        style=f' stroke-dasharray="{dash}"' if dash else ''
        tag='polygon' if fill!='none' else 'polyline'
        self.rows.append(f'<{tag} points="{seq}" fill="{fill}" stroke="{col}" stroke-width="{width}" stroke-linejoin="round"{style}/>')

    def text(self,x,y,t,n=16,c=INK,anchor='start',bold=False):
        self.rows.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{n}" font-weight="{700 if bold else 400}" fill="{c}">{escape(t)}</text>')

    def end(self,out,footer):
        self.line(48,self.h-73,self.w-48,self.h-73,FAINT)
        self.text(48,self.h-33,footer,15,MUTED)
        self.rows.append('</g></svg>')
        Path(out).write_text('\n'.join(self.rows)+'\n')


def blueprint(out):
    from survey import outline, read_plan
    p=Page(1800,1430,'01','План по фазам и две поперечные оси','Рабочая реконструкция    /    размеры в метрах')
    k=23
    def xy(x,y): return 112+k*x,450-k*y
    def seg(a,b,c=INK,width=2,dash=''): p.line(*xy(*a),*xy(*b),c,width,dash)
    def rect(x,y,r,t,c): p.rect(*xy(x,t),k*(r-x),k*(t-y),c)
    def label(x,y,t,col=INK,n=15): p.text(*xy(x,y),t,n,col,'middle',True)
    def dim(a,b,h,t):
        seg((a,h),(b,h),MUTED,1)
        for x in [a,b]: seg((x-.17,h-.19),(x+.17,h+.19),MUTED,1.5)
        label((a+b)*.5,h+.3,t,MUTED)
    for a,b,t in [(0,END,'31,80   /   корпус'),(END,49.65,'17,85   /   хор')]:
        dim(a,b,11.9,t)
    rect(*ANNA,ANNA_INK)
    rect(23.37,-13.28,30.38,-9,'#f3e5e5')
    rect(0,-HALF,.95,HALF,STONE)
    for s,openings in [(-1,SOUTH),(1,NORTH)]:
        lo,hi=sorted([s*HALF,s*9.46])
        rect(0,lo,END,hi,STONE)
        for u,w in openings:
            rect(u-w/2,lo,u+w/2,hi,PAPER)
            if w<1.90 or u==20.42: seg((u-w/2,s*9.88),(u+w/2,s*9.88),STONE)
            else:
                seg((u,s*12.7),(u,s*9.0),INK,2.5)
                for q in (-.22,.22):seg((u+q,s*9.5),(u,s*9),INK)
        rect(-1.22,s*PIER-.5,0,s*PIER+.5,STONE)
        for u in AXES: rect(u-.55,s*PIER-.55,u+.55,s*PIER+.55,STONE)
        seg((0,s*PIER),(END,s*PIER),STONE,1.6,'6 4')
        a,b=sorted((4.1*s,HALF*s))
        rect(30.7,a,END,b,STONE)
    rect(23.5,-10.3,30.2,-9.44,'#f3e5e5')
    for u in [4.1,8.2]:
        rect(u+20,-14,u+20.72,-13.28,PAPER)
    for u in [25.1,30.6]: rect(u-.45,10.3,u+.45,11.1,STONE)
    p.poly([xy(x,y-(.42 if y>0 else -.42)) for x,y in APSE],CHOIR,19)
    for (x,y),(a,b) in buttresses():
        seg((x,y),(x+a*1.26,y+b*1.26),CHOIR,20)
    for x in (31.8,37.2):
        for s in (-1,1):
            seg((x,4.65*s),(x+(5.4 if x<37 else 5.7),-4.65*s),CHOIR,1.5,'7 5')
    for a in APSE[1:-1]: seg(a,(45,0),CHOIR,1.5,'7 5')
    rect(*TOWER,CHOIR)
    rect(32.2,-9.85,36.9,-5.15,PAPER)
    rect(36.9,-8.91,38,-7.59,PAPER)
    label(34.55,-7.2,'Башня',CHOIR)
    label(34.55,-8.2,'4 + 2',CHOIR)
    label(26.77,-11.98,'Св. Анна',ANNA_INK,16)
    label(11.9,7.05,'Боковой неф',STONE,17)
    label(8.3,.1,'Средний неф',INK,20)
    label(33.25,.25,'Хор',CHOIR,17)
    label(24.1,12.99,'Кладбище к северу  ·  H01',CHOIR,15)
    label(ENTRY,-13.66,'Главный вход',INK,15)
    label(19,-12.25,'Малый',INK)
    label(43,-8.98,'К башне',CHOIR)
    seg((41,-8.24),(37.5,-8.24),CHOIR)
    for r in (-.24,.24):seg((38,-8.24+r),(37.5,-8.24),CHOIR)
    for i,x in enumerate(FRAMES):
        rect(x-.065,-3.22,x+.065,-1.92,ANNA_INK if i==0 else WOOD if i>=20 else STONE)
    label(10.6,-1.53,'19',STONE)
    label(26.1,-1.53,'8',WOOD)
    label(1.46,-1.53,'1',ANNA_INK)
    # Измеренный контур и альтернативная ось только на плане.
    pts=outline(read_plan())
    p.poly([xy(*a) for a in pts+[pts[0]]],MUTED,1.6,'5 4')
    seg((0,-1.82),(49.92,-1.64),MARK,1.5,'14 7 3 7')
    for x,name in [(CUT_A,'А'),(CUT_B,'Б')]:
        seg((x,-11.2),(x,11.15),MARK,1.8,'14 5')
        for v in (-13.4,11.38):
            rect(x-.56,v-.46,x+.56,v+.46,MARK)
            label(x,v-.25,name,PAPER,17)
    dim(0,49.65,-16.3,'49,65   /   по стенам без контрфорсов')
    for i in range(5): rect(40+2*i,-14,42+2*i,-13.72,INK if i%2==0 else FAINT)
    label(40,-13.4,'0')
    label(50,-13.4,'10 м')
    seg((51,6.1),(51.47,11),INK,2)
    p.poly([xy(51.47,11),xy(51.05,9.95),xy(51.67,9.89)],INK,1,fill=INK)
    label(51.46,11.45,'С',INK,18)
    p.line(1350,162,1350,834,FAINT)
    for j,(c,title,msg) in enumerate([(CHOIR,'1250–70  ·  A','Хор, низ башни. Свод хора B.'),
              (STONE,'Конец XIII в.  ·  A / C','Пять пролётов по 6,13 м — C.'),
              (WOOD,'1292/93  ·  A','Восемь смешанных пар с востока¹.'),
              (INK,'1445  ·  A','Два яруса над четырьмя.'),
              (ANNA_INK,'1498  ·  A / C','Капелла с юга. Границы C.')]):
        y=195+j*83
        p.rect(1383,y-17,16,16,c)
        p.text(1415,y,title,19,c,bold=True)
        p.text(1383,y+28,msg,16,MUTED)
    for j,t in enumerate(['¹ H50 допускает семь или восемь.','Дальше к западу 19 хвойных пар','и одна особая у щипца.','', 'Штрихом показан ALKIS сегодня.','Красным вдоль здания — ось','серого макета, сдвиг к югу.','', 'А   U 16,40      Б   U 40,05']):
        p.text(1383,627+24*j,t,16,MUTED)
    p.line(48,862,1752,862,INK,2)
    # Условные осевые сечения для разбивки. Срезы геометрии выдаёт cuts.py.
    for j in range(2):
        x0=350+880*j
        def pos(y,h):return x0+15*y,1310-15*h
        def path(nodes,color,d=4,dash=''):p.poly([pos(*a) for a in nodes],color,d,dash)
        p.text(x0-302,910,'А     Неф · плоский потолок' if not j else 'Б     Хор · свод под затяжкой',24,INK,bold=True)
        path([(-13,0),(13,0)],MUTED,1.25)
        for s in (-1,1):
            if not j:
                path([(s*9.88,-1.9),(s*9.88,9.12)],STONE,13)
                path([(s*4.65,-1.9),(s*4.65,15.66)],STONE,16,'5 4')
                path([(s*4.65,8.9),(s*4.65,15.66)],STONE,16)
                path([(s*10.8,8.9),(s*5.2,13.07)],WOOD,5)
                path([(s*5.06,16.05),(0,24.35)],WOOD,5)
                path([(s*1.65,16.12),(s*3.2,19.1)],WOOD,3)
                path([(s*4.3,17.3),(-s*1.6,21.73)],WOOD,3)
            else:
                path([(s*4.93,-1.9),(s*4.93,13.35)],CHOIR,13)
                path([(s*5.55,13.52),(0,20.22)],WOOD,5)
                path([(s*4.46,7.85),(s*4.07,9.58),(s*3,11.07),(s*1.6,12.12),(0,12.66)],CHOIR,6)
        for z,y in ([(16.08,5.12),(22.02,1.48)] if not j else [(13.52,5.55),(17.2,2.48)]):
            path([(-y,z),(y,z)],WOOD,5)
        for z,y,t in ([(24.6,0,'24,60  конёк'),(15.90,5.1,'15,90  низ затяжки'),(9.0,10.4,'9,00  боковая стена'),(0,11,'±0,00  порог')] if not j else
                      [(20.3,0,'20,30  конёк'),(13.35,5.4,'13,35  опора крыши'),(7.85,5.4,'7,85  пята'),(0,6,'±0,00  порог')]):
            path([(y,z),(14.6,z)],MUTED,1,'4 4')
            p.text(*pos(15,z-.35),t,16,INK)
        if j: p.text(*pos(0,10),'12,66',15,CHOIR,'middle')
    p.end(out,'Эскиз осей  ·  пунктир под аркой — проекция столба    /    Высоты C по макету и DOM1    /    LGL-BW (2026) Datenlizenz Deutschland – Namensnennung – Version 2.0, www.lgl-bw.de')


def site(out):
    from layout import FENCE, WATER, PLOTS, ROUTES
    from survey import town, read_plan
    p=Page(1700,1350,'02','Погост и подходы','Север вверху     /     городские оси X, Z')
    def site_xy(x,z): return 780+16*x, 735+16*(z+75)
    def xys(seq): return [site_xy(x,z) for x,z in seq]
    def loc(x,y,text,c=INK,n=16): p.text(*site_xy(x,y),text,n,c,'middle',True)
    p.rows.append('<defs><clipPath id="crop"><rect x="48" y="168" width="1180" height="1070"/></clipPath></defs><g clip-path="url(#crop)">')
    plan=read_plan()
    for x in range(-40,31,10):
        p.line(*site_xy(x,-111),*site_xy(x,-44),FAINT,.75)
        loc(x,-44.5,str(x),MUTED,13)
    for z in range(-100,-44,10):
        p.line(*site_xy(-46,z),*site_xy(28,z),FAINT,.75)
        loc(-44,z-.5,str(z),MUTED,13)
    for layer in ('L40','L50','L70'):
        for e in plan[layer]:
            pts=e['subs'][0][0]
            if not any(-52<x<39 and -120<y<-42 for x,y in pts):continue
            if layer=='L40' and e['id'] not in ['kirchhof','block-3','block-18']: continue
            fill=('#e2e8d8' if e['id']=='kirchhof' else '#d3d5d1')
            if e['id']=='st-johannes':
                p.poly(xys(pts+[pts[0]]),MUTED,2,'5 4')
            else:
                p.poly(xys(pts),FAINT,1,fill=fill)
    def project(pts):return xys([town(*pt) for pt in pts])
    def mass(x,y,a,b,c):p.poly(project([(x,y),(a,y),(a,b),(x,b)]),INK,1,fill=c)
    mass(0,-HALF,END,HALF,STONE)
    p.poly(project(APSE),INK,1,fill=CHOIR)
    mass(*ANNA,ANNA_INK)
    mass(*TOWER,CHOIR)
    for (x,y),(a,b) in buttresses():
        p.poly(project([(x,y),(x+1.25*a,y+1.25*b)]),CHOIR,15)
    for v in (-PIER,PIER): mass(-1.22,v-.5,0,v+.5,STONE)
    for line in FENCE:p.poly(xys(line),INK,7)
    for line in WATER:p.poly(xys(line),'#2981b4',5,'12 4')
    for x,z in PLOTS:
        p.rect(*site_xy(x-1,z-.38),32,12.16,'#c7d2be',MUTED)
        p.line(*site_xy(x-.76,z-.36),*site_xy(x-.76,z+.36),MUTED,3)
    for start,pts in ROUTES:
        p.poly(xys([town(*start)]+pts),WOOD,6)
    for u,v in [(ENTRY,-HALF),(15.95,-HALF),(ENTRY,HALF),(38,-8.25)]:
        x,y=site_xy(*town(u,v))
        p.rect(x-6,y-6,12,12,WOOD,PAPER)
    loc(-10,-70,'St. Johannes',PAPER,22)
    loc(14,-89.9,'St. Martin ?',INK,15)
    loc(-10,-104,'Госпиталь',INK,18)
    loc(-12,-47.9,'К рынку ↓')
    loc(9.6,-62,'К башне',WOOD,14)
    loc(-11,-83.9,'Северная часть  B')
    loc(-11,-54.4,'Южная часть  C')
    loc(-34,-63,'I','#186499',20)
    loc(23,-64,'II','#186499',20)
    p.rows.append('</g>')
    p.line(1250,169,1250,1240,FAINT)
    for j,(title,lines) in enumerate([
        ('Граница', ['Тёмная линия — ограда C.', 'С запада её заменяет стена', 'храма. С севера участок', 'ограничивают соседние здания.', 'Штрихом — контур H25 сегодня.']),
        ('Снаружи', ['I   западный рукав C', 'II  восточный рукав C', 'Синим — оси из strassen.', 'Вода не входит на погост.', 'Схема H19, с. 199–200.']),
        ('Внутри', ['Прямоугольники — условные', 'места могил. Количество C.', 'Север подтверждает H01, юг', 'предложен по рис. 10 в H19.', 'Проходы выделены охрой.']),
        ('Границы датировки',['У St. Martin оставлено пятно', 'соседнего здания. Позднюю', 'капеллу 1740/41, St. Kilian', 'и усыпальницу VII не строим.', 'См. H19, с. 189–190.'])]):
        y=213+255*j
        p.text(1282,y,title,24,CHOIR,bold=True)
        for i,t in enumerate(lines): p.text(1282,y+42+31*i,t,18,MUTED)
    for i in range(5):p.rect(1285+64*i,1203,64,7,INK if i%2==0 else FAINT)
    p.text(1285,1237,'0')
    p.text(1605,1237,'20 м',16,INK,'end')
    p.end(out,'Пятна домов и двора по слоям L40, L50, L70 плана  ·  LGL-BW (2026) Datenlizenz Deutschland – Namensnennung – Version 2.0, www.lgl-bw.de')


if __name__ == '__main__':
    folder=Path(sys.argv[1])
    blueprint(folder/'plan.svg')
    site(folder/'site.svg')
