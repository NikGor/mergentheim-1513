"""Оригинальные чертежи. Все координаты листа заданы в пикселях."""
import cairo
from math import cos, sin, pi
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'views'
PAPER = 'F8F5ED'
INK, MUTED, HAIR = '192E36', '485F66', 'BEC7BE'
RED, TEAL, PALE = 'AE492C', '126C69', 'D5E7E1'
GOLD, OCHRE = 'B47B38', 'E8C994'
TINT = 'EEEADD'


class Sheet:
    def __init__(self, number, title, caption, w=2560, h=1640):
        self.w, self.h = w, h
        self.sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        self.c = cairo.Context(self.sheet)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.rect(0, 0, w, h, PAPER)
        self.rect(60, 42, 42, 14, RED)
        self.text(120, 57, 'МЕРГЕНТХАЙМ    /    19 ИЮЛЯ 1513', 22, TEAL, bold=True)
        self.text(w-60, 57, f'МАСТЕРСКАЯ КОЛЁСНИКА     /     {number}', 22, TEAL, 'right', bold=True)
        self.text(56, 141, title, 69, INK, serif=True, bold=True)
        self.text(w-60, 134, caption, 25, MUTED, 'right')
        self.line([(60, 178), (w-60, 178)], INK, 2.6)

    def save(self, name, footer):
        y = self.h - 84
        self.line([(60, y), (self.w-60, y)], HAIR, 2)
        self.text(60, y+48, footer, 23, MUTED)
        self.text(self.w-60, y+48, 'ВТОРАЯ ПРИЁМКА    /    1513', 21, TEAL, 'right', True)
        OUT.mkdir(exist_ok=True)
        self.sheet.write_to_png(str(OUT / (name + '.png')))

    def color(self, rgb):
        self.c.set_source_rgb(*(int(rgb[i:i+2],16)/255 for i in (0,2,4)))

    def text(self, x, y, s, size=26, col=INK, align='left', bold=False, serif=False, angle=0):
        c = self.c
        c.save()
        self.color(col)
        c.select_font_face('DejaVu Serif' if serif else 'DejaVu Sans', 0, int(bold))
        c.set_font_size(size)
        w = c.text_extents(s).x_advance
        c.translate(x, y)
        c.rotate(angle)
        c.move_to(-w * {'left':0,'mid':.5,'right':1}[align], 0)
        c.show_text(s)
        c.new_path()
        c.restore()

    def shape(self, fill, col, width):
        if fill:
            self.color(fill)
            self.c.fill_preserve()
        if col:
            self.color(col)
            self.c.set_line_width(width)
            self.c.stroke()
        else:
            self.c.new_path()

    def line(self, pts, col=INK, width=2, fill=None, dash=()):
        c = self.c
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        if fill:
            c.close_path()
        c.set_dash(dash)
        self.shape(fill, col, width)
        c.set_dash(())

    def rect(self, x, y, w, h, fill=None, col=None, width=2):
        self.c.rectangle(x,y,w,h)
        self.shape(fill, col, width)

    def circle(self, x, y, r, fill=None, col=None, width=2):
        self.c.new_path()
        self.c.arc(x, y, r, 0, 2*pi)
        self.shape(fill, col, width)

    def dim(self,x1,x2,y,label,ext=12,vertical=False):
        c=self.c
        c.save()
        if vertical:
            c.translate(y,0)
            c.rotate(-pi/2)
            x1,x2,y=-x2,-x1,0
        self.line([(x1,y),(x2,y)],MUTED,1.7)
        for x in (x1,x2):
            self.line([(x,y-12),(x,y+ext)],MUTED,1.6)
            self.line([(x-6,y+7),(x+6,y-7)],MUTED,3)
        self.text((x1+x2)/2,y-9,label,23,MUTED,'mid',True)
        c.restore()

    def tag(self,x,y,n):
        self.circle(x,y,21,INK,PAPER,2)
        self.text(x,y+8,n,21,PAPER,'mid',True)

    def image(self,path,x,y,width,height):
        pic=cairo.ImageSurface.create_from_png(str(path))
        scale=min(width/pic.get_width(),height/pic.get_height())
        tx,ty=x+(width-scale*pic.get_width())/2,y+(height-scale*pic.get_height())/2
        self.c.save()
        self.c.translate(tx,ty)
        self.c.scale(scale,scale)
        self.c.set_source_surface(pic,0,0)
        self.c.paint()
        self.c.restore()
        return tx,ty,scale

    def rule(self,x,y,w,s):
        self.text(x,y,s,27,TEAL,bold=True)
        self.line([(x,y+17),(x+w,y+17)],HAIR,1.8)


def dec(v, digits=2):
    return f'{v:.{digits}f}'.replace('.', ',')


def plan():
    from spec import (BASE, BACK, FRONT, TRACK, HUB, REAR_R, FRONT_R, WIDTH, BED, LEFT,
                      POLE, LENGTH, RIDGE, CROSSES, EYE, DECK, turn_radii)
    s=Sheet('01','Воз в проезде','Плетёный кузов  ·  размеры в метрах  ·  гипотеза C')
    s.rule(64,239,1640,'01    След осей и ход дышла')
    s.rule(1810,239,690,'02    Поперёк ворот')
    a=244
    X=lambda x:590+a*x
    Y=lambda y:660-a*y
    def box(x1,y1,x2,y2,fill=OCHRE,col=INK):
        s.rect(X(x1),Y(y2),a*(x2-x1),a*(y2-y1),fill,col,2)
    s.dim(X(LEFT),X(POLE+EYE),324,dec(LENGTH,3)+'  с проушинами',45)
    s.dim(X(BACK),X(FRONT),381,dec(BASE)+'  база',40)
    for x,r in ((BACK,REAR_R),(FRONT,FRONT_R)):
        box(x-.074,-.64,x+.074,.64,TEAL)
        for sign in (-1,1):
            y=sign*HUB
            box(x-r,y-.044,x+r,y+.044,INK)
            box(x-.134,y-.16,x+.134,y+.16,'D19456')
            box(x-.05,sign*.95,x+.05,sign*1.03,TEAL)
        s.line([(X(x),401),(X(x),970)],MUTED,1.4,dash=(12,8))
    box(-BED/2,-.42,BED/2,.42,TINT)
    for j in range(1,7):
        y=-.42+j*.12
        s.line([(X(-1.64),Y(y)),(X(1.64),Y(y))],GOLD,1.5)
    for sign in (-1,1):
        for x in (BACK,0,FRONT):
            s.line([(X(x),Y(sign*.40)),(X(x),Y(sign*.59))],TEAL,12)
        s.line([(X(-1.669),Y(sign*.59)),(X(1.669),Y(sign*.59))],TEAL,15)
        s.line([(X(sign*1.55),Y(.607)),(X(sign*1.55),Y(-.607))],GOLD,12)
        for j in range(11):
            s.circle(X(sign*1.55*(1-2*j/11)),Y(sign*.607),6,GOLD,INK,1)
        for j in range(1,3):
            s.circle(X(-sign*1.55),Y(sign*.607*(1-2*j/3)),6,GOLD,INK,1)
        s.circle(X(POLE+.041),Y(sign*.37),9,None,INK,4)
    for y in (-.308,.308):
        s.line([(X(-1.62),Y(y)),(X(1.62),Y(y))],MUTED,1.8,dash=(8,6))
    for sign in (-1,1):
        s.line([(X(FRONT+.10),Y(sign*.43)),(X(2.12),Y(sign*.05))],TEAL,12)
    box(FRONT,-.054,POLE-.06,.054)
    box(POLE-.10,-.45,POLE,.45)
    s.circle(X(FRONT),Y(0),16,RED,PAPER,3)
    s.line([(X(LEFT)-24,Y(0)),(X(POLE)+20,Y(0))],RED,2,dash=(22,8,4,8))
    for x in (X(LEFT)-36,X(POLE)+31):
        s.tag(x,Y(0),'А')
    s.line([(X(FRONT),411),(X(FRONT),933)],RED,2,dash=(22,8,4,8))
    for y in (414,940):
        s.tag(X(FRONT),y,'Б')
    s.dim(Y(1.03),Y(-1.03),103,dec(WIDTH)+'  по осям',40,True)
    s.dim(Y(HUB),Y(-HUB),1150,'',19,True)
    s.text(1172,477,dec(TRACK)+'  колея',23,MUTED,bold=True)
    s.dim(X(-1.64),X(1.64),1003,dec(BED)+'  настил',10)
    s.text(1256,807,'Поворот вокруг шкворня',27,TEAL,bold=True)
    s.text(1256,846,'Обе ступицы поворачиваются',24,MUTED)
    s.text(1256,880,'вместе с передней осью.',24,MUTED)
    s.line([(1251,790),(1191,755),(X(FRONT)+10,Y(0)+12)],RED,2)
    # Граница трёхметрового условного проезда и огибающая кузова.
    dx,dz,k=2152,996,141
    def arch(r,z0):
        return [(dx+k*r*cos(pi*j/56),dz-k*(z0+r*sin(pi*j/56))) for j in range(57)]
    s.line([(dx+k*1.55,dz),*arch(1.55,2.85),(dx-k*1.55,dz)],INK,5,TINT)
    s.line([(1870,dz),(2434,dz)],INK,4)
    for t in (-1,1):
        s.rect(dx+k*t*HUB-7,dz-k*1.24,14,k*1.24,INK)
    s.rect(dx-k*WIDTH/2,dz-k*.69,k*WIDTH,k*.14,TEAL)
    s.rect(dx-k*.43,dz-k*DECK,k*.86,k*.104,TEAL)
    for j in range(23):
        t=j/22
        y=dz-(DECK+t)*k
        r=(.37+t*.237)*k
        s.line([(dx-r,y),(dx+r,y)],GOLD if j%2 else INK,4)
    for t in (-1,1):
        s.line([(dx+k*t*.4,dz-.866*k),(dx+k*t*.548,dz-1.411*k)],TEAL,8)
        s.circle(dx+k*t*.59,dz-k*1.341,6,TEAL,INK,1)
    s.dim(dx-k*1.55,dx+k*1.55,310,'3,10  ·  Hadertor',45)
    s.dim(dz-4.4*k,dz,1885,'4,40',30,True)
    s.dim(dz-RIDGE*k,dz,2455,dec(RIDGE,3)+'  корзина',18,True)
    s.line([(dx-230,dz-2.85*k),(dx+230,dz-2.85*k)],RED,2,dash=(8,4))
    s.text(dx,dz-2.85*k-16,'пята +2,85',22,RED,'mid',True)
    s.rule(64,1090,2440,'03    Установившийся поворот на ровном месте')
    c=(464,1461)
    rate=43
    rear,front,tip=turn_radii(20)
    for r,col in ((rear,TEAL),(front,GOLD),(tip,RED)):
        s.line([(c[0]+rate*r*cos(j*pi/120),c[1]-rate*r*sin(j*pi/120)) for j in range(55)],col,5)
    for angle in (.12,.63,1.14):
        s.line([c,(c[0]+rate*tip*cos(angle),c[1]-rate*tip*sin(angle))],MUTED,1.3,dash=(9,6))
    s.circle(*c,7,INK)
    s.text(c[0]-25,c[1]+6,'Центр поворота',24,MUTED,'right')
    s.text(66,1200,'20°',65,INK,bold=True,serif=True)
    s.text(66,1244,'проверенный угол',24,MUTED)
    for j,(color,r,label) in enumerate(((TEAL,rear,'Середина задней оси'),(GOLD,front,'Шкворень'),(RED,tip,'Наружный конец поперечины дышла'))):
        y=1203+101*j
        s.rect(917,y-18,38,7,color)
        s.text(980,y,dec(r)+' м',33,color,bold=True)
        s.text(1148,y,label,25,INK)
    s.text(1810,1186,'Запас на прямой',32,INK,bold=True,serif=True)
    for j,(w,name) in enumerate(((2.8,'въезд во двор'),(3.1,'ворота'),(2.85,'Tauber, проба'))):
        s.text(1810,1255+56*j,f'{dec(w)} м    {name}',25,MUTED)
        s.text(2480,1255+56*j,f'по {dec((w-WIDTH)/2,3)} м',27,TEAL,'right',True)
    s.text(1810,1462,'Только при движении по середине.',23,MUTED)
    s.save('plan','При 20,1° палец касается края дугового паза. С проушинами длина 6,238 м. Радиусы указаны без упряжки.')


if __name__ == '__main__':
    plan()
