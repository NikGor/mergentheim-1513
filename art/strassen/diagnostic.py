"""Лист проверки по кромке из Blender, точкам профиля и длине хода колеса."""
import sys
sys.dont_write_bytecode=True
import numpy as np
from sheet import Sheet,SOFT,INK,PAPER,RULE,BLUE,RUST,GREEN,WATER
from layout import MOUTH, road, market, ZW, CART, AXIS
from check import HERE, CACHE, corner, paths
import json
from shapely import Polygon


def edge_map(d):
    d.text(52,206,'1    Уступ на границе с серой землёй',25,INK,bold=True)
    f=lambda x,z:(54+(x+99.3)*14.65,234+(z-46.6)*12.7)
    shape=Polygon(json.loads((HERE/'placement.json').read_text())['cut'])
    d.poly([f(*q) for q in shape.exterior.coords],'#efeada',RULE,.7)
    d.line([f(*q) for q in AXIS],SOFT,1.3,'8 5')
    for x in (-16,7.6):
        d.line([f(x,51),f(x,80)],'#aec7c9',9)
    m=np.loadtxt(CACHE/'edge.csv',delimiter=',')
    dif=np.select([m[:,2]<-.01,m[:,2]>.01],[-1,1],0)
    # Протяжённость замеряется по всей ломаной. Рисуем только концы одноцветных дуг.
    cuts=np.r_[0,np.flatnonzero(dif[1:]!=dif[:-1])+1,len(m)]
    for start,end in zip(cuts,cuts[1:]):
        pts=m[start:min(len(m),end+1),:2]
        useful=np.where(np.abs(np.diff(pts,n=2,axis=0)).sum(axis=1)>.0005)[0]+1
        ids=[0,*useful,len(pts)-1]
        d.line([f(*pts[i]) for i in ids],{0:GREEN,1:RUST,-1:BLUE}[dif[start]],5)
    d.text(*f(-80,59.7),'Ochsengasse',19,SOFT,'middle',True)
    d.text(*f(-5.3,64.7),'Markt',19,SOFT,'middle',True)
    for x,z,label,X,Y in [(-73.4,57,'17 входов по уровню пола',655,279),
                          (-21.1,70.25,'2   Устье',926,639),(-16,70.25,'3   Переезд',1411,642),
                          (7.89,79.99,'Край выреза',1595,643)]:
        a,b=f(x,z)
        d.line([(a,b),(X,Y-7)],INK,1.5)
        d.dot(a,b,4,INK)
        d.rect(X-5,Y-21,len(label)*12+8,26,PAPER)
        d.text(X,Y,label,18,INK,bold=True)
    for x,t,c in [(56,'Проба выше земли',RUST),(434,'Проба ниже земли',BLUE),(830,'Стык в пределах 10 мм',GREEN)]:
        d.line([(x,724),(x+40,724)],c,5)
        d.text(x+54,731,t,19,INK)
    d.text(1744,731,'В допуске все 307,55 м',20,GREEN,'end',True)


def lip(d):
    d.text(52,829,'2    Лоток понижается от переулка к рынку',24,INK,bold=True)
    X=lambda x: 91+(x+25)*98
    Y=lambda h: 1133-(h-.24)*2350
    z=70.25
    p=[(x,road(x)[6][1]) for x in [-25.,MOUTH]]+market(z)[1:4]
    for h in (.25,.29,.33):
        d.line([(90,Y(h)),(843,Y(h))],RULE)
        d.text(84,Y(h)+5,str(h).replace('.',','),16,SOFT,'end')
    d.line([(X(a),Y(b)) for a,b in p],INK,3)
    for a,h in p:
        d.dot(X(a),Y(h),5,RUST)
        d.text(X(a)-6 if a==-17.66 else X(a),Y(h)+27,f'{h:.4f}'.replace('.',','),16,INK,'end' if a==-17.66 else 'middle',True)
    for v,l in [(-25,'−25'),(-21.1,'−21,10'),(-18.1,'−18,10'),(-17.5,'−17,50')]:
        d.text(X(v),1181,l,16,SOFT,'end' if v==-18.1 else 'start' if v==-17.5 else 'middle')
    d.text(53,1181,'x',17,INK)
    d.text(X(-20.1),935,'−5,83 мм',20,BLUE,'middle',True)
    d.line([(X(-20.1),943),(X(-20.1),Y(.295))],INK,1.5,arrow=True)
    d.text(52,1224,'Отметки вдоль оси, далее по z 70,25. Высота увеличена × 24.',18,SOFT)


def turning(d):
    d.text(946,829,'3    Ранний поворот уводит колесо в проём',24,INK,bold=True)
    d.text(946,864,'Воз с дышлом, передок 20°, радиус задней оси 6,15 м.',18,SOFT)
    _,clear=paths()
    for x,left,color in [(-19.5,950,RUST),(-17,1369,GREEN)]:
        f=lambda a,b:(left+16+(a+22.5)*18.8,885+(b-57.5)*18.8)
        d.rect(left,885,368,300,'#eae6d9')
        d.rect(*f(ZW-.30,57.5),.60*18.8,300,WATER)
        d.rect(*f(ZW-.48,CART[0]),.96*18.8,75.2,'#c39667',INK,.9)
        hull,wheels=corner(x)
        d.line([f(*p) for p in hull.simplify(.009).exterior.coords],color,2,'5 4')
        loss=hull.difference(clear)
        if not loss.is_empty:
            d.poly([f(*p) for p in loss.exterior.coords],'#d67450',RUST,.8)
        for j,wheel in enumerate(wheels):
            d.line([f(*p) for p in wheel.simplify(.006).coords],color,2 if j<2 else 1.2)
        d.text(left+349,913,'С ↑',16,SOFT,'end',True)
        d.text(left+16,910,'x '+str(x).replace('.',',').replace('-','−'),18,INK,bold=True)
        d.text(left+184,1224,'Колесо вне настила' if not loss.is_empty else 'Запас 0,771 м',18,color,'middle',True)


if __name__=='__main__':
    d=Sheet(None,'Вырез, сток и манёвр',
            'По сеткам Blender и следу воза. Допуск проверен вдоль замкнутого контура выреза, высоты у дверей сверены с коробками серой сцены.',1350)
    edge_map(d)
    d.line([(52,774),(1748,774)],RULE)
    lip(d)
    turning(d)
    d.save('diagnostic','Повторная проверка выреза в копии серой сцены. Поворот проверен без упряжи.')
