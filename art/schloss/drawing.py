"""Лист 01 по схеме расположения, общая графика чертежей. Системный Python с pycairo."""
import math
import sys
from pathlib import Path
import cairo
import numpy as np

sys.dont_write_bytecode = True
import scheme as s

INK, PALE, SUB = "19363e","f8f6f0","51676a"
RUST, HONEY, BLUE, LINE = "a2361c","d99a57","9bcad1","c4ccc6"
DARK, SAGE, LIGHT, GREEN = "196775","ccd6c3","ebe6db","286a56"
W, H = 2400, 1700


def rgba(c):
    return [int(c[i:i+2],16)/255 for i in range(0,len(c),2)]


class Paper:
    def __init__(self, no, title, caption, w=W,h=H,edition='ВТОРАЯ'):
        self.w,self.h=w,h
        self.img=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
        self.c=cairo.Context(self.img)
        self.color(PALE)
        self.c.paint()
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.text(72,59, "МЕРГЕНТХАЙМ    /    ИЮЛЬ 1513      +      ВОДНЫЙ ЗАМОК ОРДЕНА",22,DARK,True)
        self.text(72,132,title,61,INK,True,face="DejaVu Serif")
        self.text(w-72,62,edition+" ПРОБА     /     "+no,23,RUST,True,"r")
        self.text(w-72,128,caption,24,SUB,False,"r")
        self.line([(72,165),(w-72,165)],INK,2)
    def color(self,col):
        self.c.set_source_rgba(*rgba(col))
    def path(self,points,fill=None,stroke=INK,width=2,dash=(),closed=True):
        c=self.c
        c.new_path()
        for x,y in points:
            c.line_to(x,y)
        if closed:
            c.close_path()
        if fill:
            self.color(fill)
            c.fill_preserve()
        if stroke:
            self.color(stroke)
            c.set_dash(dash)
            c.set_line_width(width)
            c.stroke()
            c.set_dash([])
        c.new_path()
    def line(self,pts,col=INK,width=2,dash=()):
        self.path(pts,None,col,width,dash,False)
    def box(self,x,y,X,Y,fill,stroke=None,width=1):
        self.path(s.rect(x,y,X,Y),fill,stroke,width)
    def disc(self,x,y,r,fill,col=None,width=1):
        self.c.new_path()
        self.c.arc(x,y,r,0,2*math.pi)
        self.color(fill)
        self.c.fill_preserve()
        if col:
            self.color(col)
            self.c.set_line_width(width)
            self.c.stroke()
        self.c.new_path()
    def text(self,x,y,msg,size=24,col=INK,bold=False,align="l",face="DejaVu Sans",bg=None):
        c=self.c
        c.select_font_face(face,0,int(bold))
        c.set_font_size(size)
        extent=c.text_extents(msg)
        x-=extent.x_advance*{'l':0,'r':1,'c':.5}[align]
        if bg:
            self.box(x-5,y-size,x+extent.x_advance+5,y+5,bg)
        self.color(col)
        c.move_to(x,y)
        c.show_text(msg)
        c.new_path()
    def code(self,x,y,n,col=INK,r=21):
        self.disc(x,y,r,col,PALE,2)
        self.text(x,y+7,str(n),20,PALE,True,"c")
    def scale(self,x,y,k,m=5):
        for j in range(2):
            self.box(x+j*m*k,y,x+(j+1)*m*k,y+10,INK if j==0 else PALE,INK,1.5)
        for j,label in enumerate(["0",str(m),str(m*2)+" м"]):
            self.text(x+j*m*k,y-9,label,19,INK,True,"c")
    def arrow(self,start,end,col=INK,width=2):
        a,b=np.array(start),np.array(end)
        v=(b-a)/np.linalg.norm(b-a)
        n=np.array([-v[1],v[0]])
        self.line([a,b],col,width)
        self.path([b-15*v-5*n,b,b-15*v+5*n],col,col,1)
    def north(self,x,y,vec=(0,-1)):
        tip=np.array([x,y])+55*np.array(vec)
        self.arrow((x,y),tip,INK,4)
        self.text(*(tip+np.array(vec)*22+[0,7]),'С',22,INK,True,'c')
    def key(self,x,y,n,msg):
        self.code(x,y-8,n,INK,18)
        self.text(x+30,y,msg,22)
    def footer(self,a,b):
        self.line([(72,self.h-85),(self.w-72,self.h-85)],LINE,2)
        self.text(72,self.h-40,a,21,SUB)
        self.text(self.w-72,self.h-40,b,21,DARK,True,"r")
    def write(self,path):
        self.img.write_to_png(str(path))


def plan(out):
    p=Paper("01","Два двора и один путь из города","План  •  высоты в метрах от порога  •  геометрия C")
    p.text(74,222,"Ансамбль",33,INK,True)
    p.text(968,222,"Западный узел",33,INK,True)
    p.text(2328,222,"Вверх по листу  +Y  /  во двор",22,SUB,False,"r")
    p.line([(919,192),(919,1590)],LINE)
    k=3.17
    def M(pts):
        return (s.city(pts)-[121,-249])*k+[86,255]
    def P(pts):
        return np.array(pts)*[9.54,-9.54]+[1655,1015]
    for f,km in [(M,k),(P,9.54)]:
        c=p.c
        c.save()
        if f==P:
            c.rectangle(960,247,1370,1117)
            c.clip()
        else:
            c.rectangle(72,250,810,1080)
            c.clip()
        def poly(q,col,st=INK,l=2):
            p.path(f(q),col,st,l)
        def line(q,col,w,dash=()):
            p.line(f(q),col,w,dash)
        def tag(x,y,n):
            p.code(*f([x,y]),n)
        if f==M:
            p.path(f(s.FORECOURT),"eee6d4",None)
            line(s.path("graben-schloss"),"dcd6c7",km*12)
            line(s.path("graben-schloss"),SUB,1,(4,9))
        poly(s.bank(11.8),BLUE,DARK,1.6)
        poly(s.ISLAND,"eee7d9")
        for q in s.OUTER:
            line(q,SUB,1.3*km)
        line(s.SHIELD,DARK,2.1*km)
        for q in [*s.BARNS,*s.EXTRA]:
            poly(q,SAGE)
        if f==M:
            for q in (s.rect(255,-163,297,-128),s.rect(268,-48,303,-18)):
                p.path(f(s.local(q)),"dbe3c7",GREEN,1.8,(5,4))
            line([s.EAST_AT+s.EAST_OUT*3,s.EAST_AT+s.EAST_OUT*22],HONEY,4*km)
        poly(s.GATE,"8da59b")
        poly(s.strip(s.EAST_AT-s.EAST_DIR*3.4,s.EAST_AT+s.EAST_DIR*3.4,6),"8da59b")
        for q in (s.NORTH,s.WEST,s.SOUTH):
            poly(q,"b9aaa0")
        for q in s.WALLS:
            line(q,SUB,1.7*km)
        for q in s.CHURCH:
            poly(q,"d3ba83")
        for q in (s.HALL,s.TOWER):
            poly(q,"c16a4a")
        p.disc(*f(s.BERG),km*s.RADIUS,"889490",INK,2)
        poly(s.rect(-2.54,-31,2.54,-17.6),"d7c6a9")
        poly(s.rect(-2.54,-17.6,2.54,-4.7),HONEY)
        poly(s.rect(-2.08,-4.7,2.08,0),"aa572f")
        if f==P:
            p.path(f(s.rect(-2.55,1.55,2.55,9.54)),LIGHT)
            p.path(f(s.rect(-1.6,-.05,1.6,11.65)),PALE,None)
            poly(s.rect(5.5,1.55,27.7,10.6),LIGHT)
            for x in s.SLITS:
                poly([(x-.11,0),(x+.11,0),(x+.51,1.55),(x-.51,1.55)],PALE,INK,1)
            for x in s.GARDEROBES:
                p.path(f(s.rect(x-.9,-1.5,x+.9,0)),HONEY,INK,1.7,(5,3))
            for x in (8.6,12.6,16.6,20.6,24.6):
                p.disc(*f([x,5.8]),3,INK)
            for y in s.PIERS:
                line([(-2.65,y),(2.65,y)],INK,3)
            p.path(f(s.path("burgbruecke")),None,RUST,3,(9,7))
            for x,l in zip(s.SECTIONS,("А","Б")):
                line([(x,-32),(x,21)],RUST,2,(14,6,3,6))
                for y in (-32,21):
                    p.code(*f([x,y]),l,RUST,17)
            line([(4.6,11.6),(4.6,16.7),(28.6,16.7),(28.6,11.6)],SUB,1.5)
            p.text(*f([16.6,15.95]),"24,00",19,INK,True,"c",bg=PALE)
            for x,y,n in [(-14,6,5),(21,6,6),(-10,28,4),(-4.5,51,3),(-23,27,7),(-50,-16,1),(-7,-9,2)]:
                tag(x,y,n)
            p.text(*f([19,32]),"Внутренний",24,INK,True,"c")
            p.text(*f([19,28.5]),"двор   −0,10",21,INK,False,"c")
            p.text(*f([33,-7]),"Ров   −3,97",22,DARK,True,"c")
            p.text(*f([-39,51]),"Внешний двор",23,SUB,True,"c")
            p.text(*f([40,65]),"Хор на востоке",21,INK,True,"c")
            p.arrow(f([29,66]),f([.8,68]),DARK,2)
            p.text(*f([37,-23]),"Настил 17,60 м",21,RUST,True,"c")
            p.text(*f([37,-26.4]),"пята у порога",21,RUST,False,"c")
            p.line(f([(21,-22),(17,-22),(7,-2),(.08,-.22)]),RUST,2)
        line(s.APPROACH_ROUTE,RUST,3.8,(6,6))
        if f==P: tag(-50,-16,1)
        if f==P:
            p.arrow(f([-20,-30.2]),f([-17,-34.5]),RUST,3)
            p.arrow(f([0,8]),f([0,13]),RUST,3)
        else:
            for x,y,n in [(-50,-16,1),(-2,-6,2),(-5,57,3),(-10,26,4),(*s.EAST_AT,9)]:
                tag(x,y,n)
            for q in [*s.BARNS,*s.EXTRA]:
                p.code(*f(np.mean(q,axis=0)),8)
            p.text(*f([-80,80]),"Хоздвор",23,SUB,True,'c')
            p.text(*f([52,109]),"Сухой ров  C",20,SUB,True,'c')
            p.text(85,1090,"Burggasse",21,RUST,True)
            p.arrow((125,1058),f([-26,-33]),RUST,2)
        c.restore()
    p.north(129,367)
    p.north(2257,422,(-4/math.sqrt(17),-1/math.sqrt(17)))
    p.scale(128,1300,k,25)
    p.scale(2120,1331,9.54,8)
    for i,desc in enumerate(("Schloßthor  ·  внешний вход","Мост к Bläserturm","Церковь комменды","Круглый Bergfried","Западный корпус","Зал и жильё","Северное крыло","Хозяйственные корпуса","Восточные ворота")):
        x=104+399*(i//5)
        p.key(x,1387+45*(i%5),i+1,desc)
    p.text(968,1410,"Через Schloßthor и направо",28,INK,True)
    p.text(968,1454,"Поворот под защитой боевого хода. Последний пролёт опущен.",24)
    p.text(968,1495,"Отдельный мост из города на остров не предполагается. Ход и траектория условны.",24)
    p.line([(968,1552),(1020,1552)],RUST,4,(6,6))
    p.text(1034,1560,"маршрут",22)
    for x,col,label in [(1210,"c16a4a","остов"),(1390,"b9aaa0","объём"),(1580,"d3ba83","церковь"),(1780,BLUE,"вода"),(1950,DARK,"боевой ход")]:
        p.box(x,1536,x+34,1558,col)
        p.text(x+47,1557,label,22)
    p.footer("H02  /  H03  /  H06  /  H18  /  H48  •  EBIDAT 7585  •  подоснова LGL-BW и Stadtmodell","А — проезд      Б — зал      /      сечения на листе 02")
    p.write(out/"plan.png")


if __name__=="__main__":
    plan(Path(sys.argv[1]))
