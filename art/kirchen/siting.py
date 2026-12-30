"""Общий лист разбивки. Сверяемся с многоконтурными пятнами плана, не с коробками."""
from math import cos,sin,radians
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from survey import Land, CITY, read_plan
from draw import Page,INK,MARK,PAPER,WOOD,STONE,CHOIR,MUTED,FAINT


class Site:
    def __init__(self,c):
        self.c=c
        self.plan=read_plan()
        self.land=Land(CITY/'gelaende.npz',self.plan)
        a=radians(c.ANGLE)
        self.sin,self.cos=sin(a),cos(a)
        self.foot=self.land.boden([self.town(*c.DOOR)])[0]+c.THRESHOLD
        self.lines={w['id']:[[self.local(*p) for p in points] for points,_ in w['subs']]
                    for layer in self.plan.values() for w in layer if w['id'] in c.AREAS}

    def town(self,u,v):
        x,z=self.c.WEST
        return float(x+self.cos*u-self.sin*v),float(z-self.sin*u-self.cos*v)

    def local(self,x,z):
        x0,z0=self.c.WEST
        return self.cos*(x-x0)-self.sin*(z-z0),-self.sin*(x-x0)-self.cos*(z-z0)

    def height(self,u,v):
        return float(self.land.boden([self.town(u,v)])[0]-self.foot)


def board(c,n,title,strap,h=1420):
    p=Page(1800,h,n,title,strap)
    p.rows=[r.replace('ST. JOHANNES',c.LABEL) for r in p.rows]
    return p


def layout(c,dest):
    site=Site(c)
    p=board(c,'01','Разбивка на июль 1513 года','Пятно из плана города   /   размеры в м')
    x0,x1,y0,y1=c.ENVELOPE
    k=min(1510/(x1-x0),679/(y1-y0))
    def xy(x,y):return 843+k*(x-(x0+x1)/2),491-k*(y-(y0+y1)/2)
    for i,area in enumerate(c.AREAS):
        for j,ring in enumerate(site.lines[area]):
            color=('#e2e8d2' if area.endswith('bezirk') else '#cbddd8' if area in
                   ('dominikanerkirche','spitalkapelle') else '#dfd1b8')
            p.poly([xy(*v) for v in ring],INK,1.7,'',PAPER if j else color)
    if hasattr(c,'BEDS'):
        for x,y,a,b in c.BEDS:
            p.poly([xy(*v) for v in [(x,y),(a,y),(a,b),(x,b)]],MUTED,1,'','#b8c5a2')
        for x,y in c.TREES:
            p.poly([xy(x+1.4*cos(j*.6283),y+1.4*sin(j*.6283)) for j in range(10)],MUTED,1,'','#95ad8a')
        p.line(*xy(*c.CENTER),*xy(*c.ACCESS[:2]),MARK,2,'5 6')
        p.line(*xy(47,-20),*xy(52,-20),MARK,2,'5 6')
    else:
        p.line(*xy(47,-11.2),*xy(24.66,-9.6),MARK,2,'7 5')
        p.line(*xy(24.66,-9.6),*xy(*c.DOOR),MARK,2)
    for x,y,string in c.NAMES:p.text(*xy(x,y),string,15,INK,'middle',True)
    for key,u,_,a,b,*_ in c.SECTIONS:
        p.line(*xy(u,a-2.2),*xy(u,b+2.0),MARK,2,'8 5')
        for y in (a-2.6,b+2.4):p.text(*xy(u,y),key,19,MARK,'middle',True)
    x,y=xy(*c.DOOR)
    p.poly([(x-8,y+13),(x+8,y+13),(x,y)],MARK,2,'',MARK)
    p.line(1703,302,1703+66*site.sin,302-66*site.cos,INK,3)
    p.text(1703+74*site.sin,299-74*site.cos,'N',20,INK,'middle',True)
    for i,line in enumerate(c.PHASES):
        p.text(1678,426+i*39,line,13,INK,'middle')
    for i in range(2):
        p.rect(1580+i*5*k,684,k*5,8,INK if not i else PAPER,INK)
    p.text(1580,720,'0',15)
    p.text(1580+10*k,720,'10 м',15,anchor='end')
    p.line(42,856,1758,856,FAINT,2)
    for i,(tag,u,label,a,b,z,eave,ridge) in enumerate(c.SECTIONS):
        x=425+840*i
        p.text(x,902,tag+'   /   '+label,24,INK,'middle',True)
        s=min(23,320/ridge)
        w=(b-a)*s/2
        f=1292-z*s
        e=1292-eave*s
        r=1292-ridge*s
        for sign in (-1,1):
            t=x+sign*w
            p.line(t,f,t,e,STONE,12)
            p.line(t+sign*7,e+6,x,r,INK,5)
            p.line(t,e-6,x,r+10,WOOD,3)
        p.line(x-w,f,x+w,f,INK,2)
        p.line(x-w,e-6,x+w,e-6,WOOD,5)
        p.line(x-w*.47,(e+r)/2,x+w*.47,(e+r)/2,WOOD,3)
        if c.ID=='Dominikaner' and i:
            p.poly([(x+w*.91*cos(j*.098175),f-8*s-5*s*sin(j*.098175)) for j in range(33)],CHOIR,4)
        else:
            p.line(x-w,e+4,x+w,e+4,WOOD,2)
        for t,val in [(r,ridge),(e,eave),(f,z)]:
            p.line(x+w+15,t,x+225,t,MUTED,1,'4 4')
            p.text(x+235,t+5,f'{val:+.2f}',17,INK)
        p.text(x,1328,f'U {u:.3f}    /    ширина {b-a:.2f} м',17,MUTED,'middle')
    p.end(dest,'Проектные поперечники до сборки   •   Очертания L40 / L70 по плану Mergentheim 1513   •   Геоданные LGL-BW, dl-de/by-2-0   •   Ноль у порога')
    print(c.ID,'threshold',site.town(*c.DOOR),site.foot,'anchor',site.town(*c.ACCESS[:2]))
    for tag,u,_,a,b,*_ in c.SECTIONS:print(tag,'ground',round(site.height(u,a),3),round(site.height(u,b),3))


if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    sys.path.insert(0,str(folder))
    import setting
    layout(setting,sys.argv[2])
