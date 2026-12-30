"""Два обмерных листа и вид по стадиям. Оси сечений совпадают с телами shell."""
from html import escape
from pathlib import Path
import math
import sys
import json
from shapely import LineString,Polygon,box as rect
from layout import BATHS, HERE, ROOT, WAGON, POND_WALK
from shell import parts, COLORS
from art.stadtmodell.plan import read_plan
from art.strassen.water import WEST,WETTE,WETTE_IN,WETTE_OUT,HALF,CHEEK
sys.path.insert(0,str(ROOT/'art/rathaus'))
from sheets import Sheet, cut, INK, SOFT, LINE, RUST, JADE, BLUE, PAPER, BEIGE

W=2000
BLUE2='#b0d7df'
PANEL='#eee9da'
DARK='#52382b'


class Plate(Sheet):
    def __init__(self,n,title,strap,h):
        self.w,self.h=W,h
        self.s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">',
                '<title>'+escape(title)+'</title><g font-family="DejaVu Sans" stroke-linecap="round" stroke-linejoin="round">']
        self.rect(0,0,W,h,PAPER)
        self.rect(56,45,78,40,JADE)
        self.text(95,74,n,24,PAPER,'middle',True)
        self.text(160,75,'МЕРГЕНТХАЙМ     /     19 ИЮЛЯ 1513     •     БАНИ',22,JADE,b=True)
        self.text(W-58,75,strap,20,SOFT,'end',True)
        self.text(54,151,title,54,INK,b=True,serif=True)
        self.line(56,184,W-56,184,LINE,2)
        self.line(56,h-78,W-56,h-78,LINE,2)
        self.text(56,h-36,'ЧЕРТЁЖ   C    /    ОБСТАНОВКА   F       •       ОТМЕТКИ ОТ ПОЛА ВХОДА, МЕТРЫ',18,SOFT,b=True)
        self.text(W-56,h-36,'LGL-BW (2026)   ·   www.lgl-bw.de   ·   dl-de/by-2-0',18,SOFT,'end')

    def save_to(self,path):
        path.write_text('\n'.join(self.s+['</g></svg>'])+'\n')


def number(v):
    return f'{v:.2f}'.replace('.',',')


def section(s,pieces,axis,q,f):
    for p in pieces:
        rev = len(p.vertices)//2
        if next(v-u for u,v in zip(p.vertices[0],p.vertices[rev]) if abs(v-u)>1.e-7)<0:
            # При повороте нижней бани начало и конец выдавливания поменялись.
            from dataclasses import replace
            p=replace(p,vertices=p.vertices[rev:]+p.vertices[:rev])
        for ring in cut(p,axis,q):
            s.poly([f(x,y) for x,y in ring],COLORS[p.role],INK,.84)


def area_map(s,b,plan,x,y,size):
    cx,cz=b.world(0,b.depth*.5)
    cx+=2.9 if b.upper else 4
    cz-=6 if b.upper else 0
    side=46 if b.upper else 32
    u=size/side
    window=rect(cx-side/2,cz-side/2,cx+side/2,cz+side/2)
    f=lambda p:(x+size*.5+(p[0]-cx)*u,y+size*.5+(p[1]-cz)*u)
    def mark(g,c,l='none'):
        r=g.intersection(window)
        for part in getattr(r,'geoms',[r]):
            if not part.is_empty and part.geom_type=='Polygon':
                s.poly([f(q) for q in part.exterior.coords],c,l,1.3)
    s.rect(x,y,size,size,'#efe6cf')
    for layer in ('L50','L70'):
        for e in plan[layer]:
            pts,closed=e['subs'][0]
            if closed and e['id'] not in ('innerer-schlosshof','dominikaner-bezirk','kirchhof'):
                mark(Polygon(pts).buffer(0),'#ccc1a9','#b7ab93')
    if b.upper:
        mark(Polygon(WETTE),BLUE2,BLUE)
        for path in (WETTE_IN,WETTE_OUT):
            mark(LineString([a[:2] for a in path]).buffer(.18),BLUE)
        mark(LineString(POND_WALK).buffer(.47),'#a2bf96')
        mark(LineString(WAGON).buffer(1.825,cap_style='flat'),'#e2cb92')
        s.text(*f((-21.25,148.8)),'Wette',16,INK,'middle',True)
        mark(rect(-14.55,160.4,-13.45,161.6),DARK)
    mark(LineString(WEST).buffer(HALF+CHEEK),BLUE)
    mark(LineString(WEST).buffer(HALF),BLUE2)
    w=b.width/2
    mark(Polygon([b.world(x,y) for x,y in [(-w,0),(w,0),(w,b.depth),(-w,b.depth)]]),'#e0ad7b',DARK)
    mark(LineString([b.world(p,q) for p,q,_ in b.drain()]).buffer(.16),RUST)
    s.disc(*f(b.world(*b.drain()[-1][:2])),8,'',RUST)
    for i,door in enumerate([b.main,b.service]):
        s.arrow(*f(b.world(door[0],-1.72)),*f(b.world(door[0],.85)),INK,3,tip=10)
    s.line(*f(b.world(b.service[0],-.45)),*f(b.intake),BLUE,3,'5 4')
    s.disc(*f(b.intake),7,'',BLUE)
    s.arrow(x+size-64,y+92,x+size-64,y+39,INK,2.6,tip=14)
    s.text(x+size-64,y+28,'С',19,INK,'middle',True)
    s.scale(x+21,y+size-20,u)


def draw(b,out):
    upper=b.upper
    pieces=list(parts(b))
    plan=read_plan()
    ix='01' if upper else '02'
    s=Plate(ix,'Obere Badstube   /   у Wette' if upper else 'Untere Badstube   /   у погоста',
            'КАРНИЗ К РЫНКУ    ·    211,86 м²' if upper else 'ЩИПЕЦ К УЛИЦЕ    ·    96,04 м²',1880)
    s.text(58,235,'I    /    Нижний ярус',28,INK,b=True)
    s.text(1406,235,'II    /    Участок',28,INK,b=True)
    area_map(s,b,plan,1406,274,532)
    k=55 if upper else 57
    w,d=b.width/2,b.depth
    center=684 if upper else 382
    ybase=876
    f=lambda x,y:(center+k*x,ybase-k*y)
    s.dim(*f(-w,d+.60),*f(w,d+.60),number(2*w))
    s.dim(*f(-w-.45,0),*f(-w-.45,d),number(d))
    for axis,u,start,end,lo,hi,name in b.room_lines():
        for a,z in [(start,lo),(hi,end)]:
            p,q=((u,a),(u,z)) if axis=='x' else ((a,u),(z,u))
            s.line(*f(*p),*f(*q),SOFT,.18*k)
    section(s,pieces,2,1.12,f)
    for i,door in enumerate((b.main,b.service)):
        x,width,z,_=door
        s.arrow(*f(x,-.56),*f(x,.48),JADE,3,tip=10)
        s.text(*f(x,-1.03),('Вход ' if not i else 'Дрова ')+number(width),17,JADE,'middle',True)
    q=[f(x,y) for x,y,h in b.drain()]
    for a,c in zip(q,q[1:]):
        s.arrow(*a,*c,RUST,4,tip=12)
    s.disc(*q[-1],8,'',RUST)
    for x,y,t in ([(7.35,5.75,'Раздевальня'),(6.6,8.85,'Подъём'),(-.65,3.8,'Парная'),
                  (-.97,6.42,'Мытьё'),(-7.60,6.38,'Запас воды'),(-7.5,3.56,'Топочная')] if upper else
                  [(-2,1.5,'Раздевальня'),(-1.6,6.53,'Парная'),(2.73,6.2,'Мытьё'),(2.65,1.31,'Огонь')]):
        s.text(*f(x,y),t,18,INK,'middle',True)
    if upper:
        for i in range(20):
            x=b.frames[29]-.09-i*.242
            s.line(*f(x,7.56),*f(x,8.50),SOFT,1.2)
        s.arrow(*f(3.75,8.03),*f(8.35,8.03),JADE,2.7)
    else:
        s.block(790,370,['Один каменный ярус.','Мокрая комната сзади,','топка справа от раздевальни.','Чердак холодный. Подъём','по приставной лестнице.'],22,35,INK)
        s.block(790,620,['На плане нет жилого этажа.','По первой раскладке проверяем,','можно ли нести воду и поленья','мимо топочной и вывести сток','на северную сторону дома.'],21,34,SOFT)
    s.arrow(110,985,211,985,INK,2.6)
    s.text(230,992,'С',18,INK,b=True)
    s.scale(320,984,k)
    s.text(710,990,'Срез +1,12     /     перегородки показаны условно',19,SOFT)
    s.block(1406,843,['Синий — чистая вода и путь с ведром.','Красный — грязная вода к приёмнику.',
                       'Земля у дверей ниже порога на 32 мм.','Нулевая отметка дома в городе   '+('%+.3f'%b.origin[2]).replace('.',',')+' м.'],19,31)
    s.line(56,1030,1944,1030,LINE,2)
    s.text(58,1085,'III    /    Поперёк конька',27,INK,b=True)
    s.text(848,1085,'IV    /    Вдоль конька',27,INK,b=True)
    # Два вертикальных разреза по фактическим осям. Крыша обозначена линией прокладки плитки.
    k=39 if upper else 47
    def tr(t,h):
        return 377+(t-b.span*.5)*k,1670-h*k
    def ln(x,h):
        return 1370+x*k,1670-h*k
    for func,ll in ((tr,b.span),(ln,b.length)):
        x0=func(0 if func==tr else -ll/2,0)[0]
        s.line(x0-42,1670,x0+ll*k+42,1670,SOFT,1.8)
        for height in sorted(set([0.,b.plate,b.attic,b.peak()])):
            y=func(0,height)[1]
            s.line(x0-20,y,x0+ll*k+16,y,LINE,1,'4 7')
            s.text(x0-27,y+6,number(height),16,SOFT,'end')
    if upper:
        section(s,pieces,0,0,tr)
        section(s,pieces,1,b.span/2,ln)
    else:
        section(s,pieces,1,b.depth/2,lambda x,h:tr(b.span/2-x,h))
        section(s,pieces,0,0,lambda y,h:ln(y-b.depth/2,h))
    for m in (-1,1):
        s.line(*tr(b.span/2,b.peak()+.05),*tr(b.span/2+m*(b.span/2+.39),b.peak()+.05-b.slope*(b.span/2+.39)),RUST,2.8)
    s.line(*ln(-b.length/2-.2,b.peak()+.05),*ln(b.length/2+.2,b.peak()+.05),RUST,2.8)
    s.text(58,1778,'Сечение по средней паре   •   верхняя линия задаёт скат',18,SOFT)
    s.text(848,1778,'Плоскость проходит по центральным стойкам и продольному прогону',18,SOFT)
    s.save_to(out/(b.key+'.svg'))


if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'views'
    for b in BATHS:
        draw(b,out)
