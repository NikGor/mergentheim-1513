"""Плоские сечения по исходным треугольникам после повторного открытия Blender."""
from pathlib import Path
import sys
import json
import numpy as np
sys.dont_write_bytecode=True
from drawing import Paper, PALE, INK, RUST, DARK, LINE, BLUE, SUB
from frame import COLORS
import scheme as s


def load(file):
    d=json.loads(Path(file).read_text())
    for name,p in d.items():
        p["v"]=np.asarray(p["v"],float)
        p["t"]=np.asarray(p["t"],int)
        p["id"]=int(p["group"][:2])
    return d


def section(item,axis,pos):
    """Пересечение сечением, не совпадающим с гранью. Обход по рёбрам, не выпуклая оболочка."""
    v=item["v"]
    if not len(v) or not v[:,axis].min()<pos<v[:,axis].max():
        return []
    triangles=v[item["t"]]
    h=triangles[:,:,axis]-pos
    cross=(h.min(axis=1)<=0)&(h.max(axis=1)>0)
    links={}
    points={}
    for tri in triangles[cross]:
        pts=[]
        for a,b in zip(tri,tri[[1,2,0]]):
            if (a[axis]<=pos)==(b[axis]<=pos):
                continue
            p=a+(b-a)*((pos-a[axis])/(b[axis]-a[axis]))
            q=np.delete(p,axis)
            key=tuple(np.round(q,6))
            points[key]=q
            pts.append(key)
        if pts[0]!=pts[1]:
            for a,b in (pts,pts[::-1]):
                links.setdefault(a,[]).append(b)
    result=[]
    while links:
        start=next(iter(links))
        current=start
        poly=[]
        while True:
            poly.append(points[current])
            other=links[current].pop()
            links[other].remove(current)
            for k in (current,other):
                if not links[k]:
                    links.pop(k)
            current=other
            if current==start:
                break
        if len(poly)>2:
            result.append(np.asarray(poly))
    return result


class Cut:
    def __init__(self,p,db,o,k):
        self.p,self.db=p,db
        self.o=np.array(o)
        self.k=k
    def xy(self,*q):
        return self.o+np.array(q)*[self.k,-self.k]
    def layer(self,u,axis=0,groups=None,ghost=False):
        items=sorted(self.db.items(),key=lambda d:(0 if d[1]["id"]==34 else d[1]["id"],d[0]!="soil",d[0]!="moat"))
        for name,obj in items:
            if obj["id"]>20 and obj["id"]!=34:
                continue
            if groups and obj["id"] not in groups:
                continue
            for poly in section(obj,axis,u):
                q=self.o+poly*[self.k,-self.k]
                if ghost:
                    self.p.path(q,"f1e8de",SUB,1,(4,4))
                else:
                    fill=COLORS[obj["role"]]
                    if name=="soil":
                        fill="d6cdb9"
                    if name=="moat":
                        fill=BLUE
                    if name=="island":
                        fill="ece3d2"
                    self.p.path(q,fill,INK,1.35 if self.k>20 else 1)
    def line(self,a,b,c=SUB,w=1.5,dash=()):
        self.p.line([self.xy(*a),self.xy(*b)],c,w,dash)
    def label(self,at,to,msg,align="r",col=INK):
        b=self.xy(*to)
        c=b+[-65 if align=="r" else 65,0]
        self.p.disc(*self.xy(*at),4,col)
        self.p.line([self.xy(*at),b,c],col,1.7)
        self.p.text(*(c+[-8 if align=="r" else 8,7]),msg,21,col,True,align,bg=PALE)
    def end(self,x,y,text,c=SUB):
        self.p.text(*self.xy(x,y),text,19,c,True,"c",bg=PALE)
    def clip(self,rect):
        c=self.p.c
        c.save()
        l,t,r,b=rect
        c.rectangle(l,t,r-l,b-t)
        c.clip()
    def close(self):
        self.p.c.restore()
    def dim(self,x,X,y,msg):
        self.line((x,y),(X,y))
        for a in (x,X):
            self.line((a-.16,y-.2),(a+.16,y+.2),INK,1.8)
        self.end((x+X)/2,y+.24,msg,INK)


def sections(db,out):
    p=Paper("02","Разрез от берега к двору","Плоскости А и Б листа 01  •  единицы в метрах",h=1860)
    p.line([(1254,192),(1254,1210)],LINE)
    for x,label,title,desc in ((89,"А","Мост и надвратная башня","X = +0,015  /  на 15 мм правее оси движения"),
                               (1306,"Б","Стена, зал и перекрытия","X = +13,610  /  через бойницу, окно зала и стропильную пару")):
        p.code(x+11,220,label,RUST,23)
        p.text(x+55,231,title,32,INK,True)
        p.text(x,279,desc,22,SUB)
    a=Cut(p,db,(834,922),23)
    b=Cut(p,db,(1834,917),31)
    for cut,l,r,top,bottom in ((a,-32.4,16,26.4,-9.6),(b,-17.2,15.1,17.4,-9.6)):
        cut.clip([*cut.xy(l,top),*cut.xy(r,bottom)])
        for h in range(-8,27,2):
            cut.line((l,h),(r,h),"d7dcd6",1,(2,6))
        if cut is a:
            cut.layer(1.86,groups=[7,8,12],ghost=True)
        else:
            cut.layer(12.611,groups=[14],ghost=True)
        cut.layer(s.SECTIONS[cut is b])
        cut.close()
        if cut is a:
            cut.layer(.402,groups=[1,2],ghost=True)
        cut.line((l,0),(r,0),RUST,1.3,(9,6))
        cut.line((l,s.WATER),(0,s.WATER),DARK,2)
        cut.end(r-1.6,.32,"±0,00",RUST)
        cut.end(l+1.6,s.WATER+.26,"−3,97",DARK)
    a.label((5.8,25.8),(.2,24.45),"+25,80   шатёр")
    a.label((.7,19.2),(-4.3,20.6),"+19,20   стена")
    a.label((1.1,14.61),(-4.3,15.4),"Балочный настил")
    a.label((2.55,6.42),(-5,10.75),"Барабан   +6,42",col=RUST)
    a.label((.7,4.29),(-6,7.17),"Свод портала   +4,29")
    a.label((-4.55,-.33),(-7,3.8),"Подвижный конец",col=RUST)
    a.label((-19.9,-.35),(-21.7,4.6),"Устой и насыпь")
    a.label((-9,-2.62),(-12,-7.55),"Ряд свай")
    a.end(13.45,2,"двор")
    a.dim(-17.6,-4.7,-10.65,"3 × 4,30")
    a.dim(-4.7,0,-10.65,"4,70")
    a.dim(0,11.6,-10.65,"11,60")
    p.scale(116,411,23,5)
    b.label((5.8,15.7),(-1.3,15.35),"+15,70   конёк")
    b.label((3.3,11.89),(-1.3,12.95),"Ригель")
    b.label((.69,8.82),(-1.3,10.38),"Затяжка")
    b.label((.37,6.79),(-1.3,7.44),"Аркада")
    b.label((.42,4.25),(-1.3,4.55),"+4,25   зал")
    b.label((.37,1.82),(-1.3,1.9),"Бойница")
    b.label((.38,-5.7),(-2.2,-7.71),"Подошва")
    b.label((1,-6.47),(4.5,-8.4),"Ростверк",align="l")
    b.end(13.4,1.55,"двор")
    b.dim(0,1.55,-9.28,"1,55")
    b.dim(1.55,10.6,-9.28,"9,05")
    b.dim(10.6,11.6,-9.28,"1")
    p.scale(1365,406,31,3)
    p.line([(72,1238),(2328,1238)],INK,2)
    for x,title,sub in ((72,"01   Последняя опора","X = +1,86   ·   цепь и стык пролётов"),
                       (850,"02   Пята проезда","Y = +0,77   ·   поперёк ворот"),
                       (1628,"03   Вынос над водой","X = +9,27   ·   по оси консоли")):
        p.text(x,1290,title,28,INK,True)
        p.text(x,1328,sub,21,SUB)
    c=Cut(p,db,(1125,1530),152)
    c.clip((72,1360,765,1665))
    c.layer(1.51,groups=[5],ghost=True)
    c.layer(1.86,groups=[4,5,6,8,12])
    c.close()
    d=Cut(p,db,(1196,1682),62)
    d.clip((850,1360,1540,1665))
    d.layer(.77,axis=1,groups=[9,11])
    d.close()
    e=Cut(p,db,(1980,1878),74)
    e.clip((1628,1360,2328,1665))
    e.layer(9.27,groups=[14,15,16,17])
    e.close()
    c.label((-4.69,-.21),(-5.25,.62),"Зазор 30 мм",col=RUST)
    d.dim(-1.6,1.6,.6,"3,20")
    e.label((-.75,3.92),(-1.6,3.69),"Консоль")
    p.text(74,1732,"Срезы тел из Blender. Бледный пунктир — близкие опоры и тяга вне среза. Внешний рельеф за устоем опущен.",23,SUB)
    p.footer("Высота от рынка  +2,466  •  вода от рынка  −1,502  •  планировочные уровни C","А и Б имеют отдельные линейки масштаба")
    p.write(out/"sections.png")


if __name__=="__main__":
    sections(load(sys.argv[1]),Path(sys.argv[2]))
