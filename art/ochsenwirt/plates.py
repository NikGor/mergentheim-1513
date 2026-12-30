"""Листы в одном масштабе. Сечения строятся по пересечениям с теми же призмами, что в Blender."""
from math import atan2, cos, sin, pi
from pathlib import Path
from functools import lru_cache
import sys
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from frame import (frame, box, panel, D, X, Y, LADDER, HATCH, STAIR, FOOT, INNER, RIDGE, PITCH,
                   LIME, STONE, BOARD, AXES)

INK = '#203b3c'
TEAL = '#08796e'
RED = '#ae482b'
PALE = '#f9f5e9'
STONE_C = '#acafa4'
LIGHT = '#c9c4b5'
HONEY = '#e2af6c'
OCHRE = '#ad6742'
BLUE = '#39789a'
S = 2


@lru_cache(None)
def font(size,bold=False,serif=False):
    return ImageFont.truetype('DejaVu'+('Serif' if serif else 'Sans')+('-Bold' if bold else '')+'.ttf',int(size*S))


class Paper:
    def __init__(self, no, title, sub, w=1580,h=1320):
        self.w,self.h = w,h
        self.im = Image.new("RGB",(w*S,h*S),PALE)
        self.d = ImageDraw.Draw(self.im)
        self.text((55,46),f'МЕРГЕНТХАЙМ     /     OCHSENGASSE     —     19 VII 1513',20,TEAL,bold=True)
        self.text((w-55,46),f'ВОЛ     /     {no}     +     СХЕМА',20,RED,'rm',True)
        self.line([(55,72),(w-55,72)],LIGHT)
        self.text((55,124),title,47,INK,'lm',True,True)
        self.text((56,178),sub,24,INK)
        self.line([(55,h-80),(w-55,h-80)],LIGHT)
        self.text((55,h-43),'OCHSENWIRT     /     Реконструкция C   ·   действия хозяина F',19,TEAL,bold=True)
        self.text((w-55,h-43),'МЕТРЫ    /    ±0,00   ПОЛ ЗАЛА',19,INK,'rm')

    def save(self,path):
        self.im.resize((self.w,self.h),Image.Resampling.LANCZOS).save(path,quality=86 if self.h>2000 else 92,subsampling=2 if self.h>2000 else 0)
        print(path, path.stat().st_size)

    def text(self,p,t,size=21,fill=INK,anchor='lm',bold=False,serif=False):
        self.d.text(tuple(x*S for x in p),t,fill,font(size,bold,serif),anchor=anchor)
    def line(self,pts,col=INK,width=1.5):
        self.d.line([(x*S,y*S) for x,y in pts],col,max(1,round(width*S)),joint='curve')
    def poly(self,pts,fill,col=INK,width=1):
        self.d.polygon([(x*S,y*S) for x,y in pts],fill)
        if col:
            self.line(pts+[pts[0]],col,width)
    def arrow(self,a,b,col=RED,width=3):
        self.line([a,b],col,width)
        t = atan2(a[1]-b[1],a[0]-b[0])
        self.poly([b]+[(b[0]+13*cos(t+c),b[1]+13*sin(t+c)) for c in (-.41,.41)],col,col)
    def note(self,x,y,n,title,lines):
        self.text((x,y),n,21,RED,'lm',True)
        self.text((x+50,y),title,24,TEAL,'lm',True)
        for k,line in enumerate(lines):
            self.text((x+50,y+41+31*k),line,21)


def cut(p,axis,c):
    a,b = [i for i in range(3) if i!=axis]
    pts = set()
    for f in p.faces:
        for i,j in zip(f,f[1:]+f[:1]):
            u,v = p.points[i],p.points[j]
            if abs(u[axis]-c)<1e-6:
                pts.add((u[a],u[b]))
            if (u[axis]-c)*(v[axis]-c)<0:
                t = (c-u[axis])/(v[axis]-u[axis])
                pts.add(tuple(round(u[q]+t*(v[q]-u[q]),7) for q in (a,b)))
    if len(pts)<3:
        return []
    x,y = np.mean(list(pts),axis=0)
    return sorted(pts,key=lambda p: atan2(p[1]-y,p[0]-x))


def section(parts,horizontal=False):
    if horizontal:
        paper = Paper('03','Подъём из зала','Б — Б   /   x = 2,51     ·     Справа двор. Рама по продольной оси дана светлее.')
        off,axis,c = 230,0,2.51
        project = lambda u,v:(off+80*u,1110-80*v)
        for p in parts:
            if p.group not in ('02_Hall','04_Rooms','07_Roof'):
                continue
            poly = cut(p,0,.42)
            if poly:
                paper.poly([project(*pt) for pt in poly],'#e8dbc4',LIGHT)
        paper.text((230,226),'Б     ВДОЛЬ МАРША',20,TEAL,bold=True)
        paper.text((1235,400),'Лаз на чердак',22,TEAL,bold=True)
        paper.text((1235,435),'В стороне от',21)
        paper.text((1235,465),'этого сечения.',21)
        paper.text((1235,720),'15 ступеней',22,TEAL,bold=True)
        paper.text((1235,758),'16 подъёмов',21)
        paper.text((1235,790),'по 0,1875 м.',21)
        paper.text((1235,822),'Шаг 0,21 м.',21)
        paper.line([project(-.24,RIDGE),project(D,RIDGE)],OCHRE,2)
        paper.text(project(1,RIDGE+.3),'Проекция конька',20,OCHRE)
        paper.text(project(1,6.4),'Стропила в плоскости разреза',20,OCHRE)
        bottom = -1.55
    else:
        paper = Paper('02','От пятки стропила до подвала','А — А   /   y = 3,36     ·     Сечение через среднюю стойку и балку перед люком.')
        off,axis,c = 593,1,3.36
        project = lambda u,v:(off+80*u,1048-80*v)
        paper.note(987,285,'01','Стропильная пара',['Пятки лежат на затяжке.','Продольный брус подхватывает','ригели на двух стойках.'])
        paper.note(987,515,'02','Перекрытия',['Прогон смещён к проходу.','На оси x = 0,42 нагрузка идёт','через стойку на свой камень.'])
        paper.note(987,752,'03','Подпол под залом',['Слева пол над бочками.','Справа от опоры грунт.','Глубина ленты условна.'])
        paper.note(987,989,'04','Капель',['Узкий правый свес сохраняет','зазор со следующим домом.','Вода уходит к задней меже.'])
        bottom = -2.36
    for z,label in [(RIDGE,'+10,32'),(8.04,'+8,04'),(5.82,'+5,82'),(3,'+3,00'),(0,'±0,00'),(bottom,str(bottom).replace('.',','))]:
        y = project(0,z)[1]
        paper.line([(151,y),(1165 if horizontal else 930,y)],LIGHT,.8)
        paper.text((135,y),label,20,TEAL,'rm',True)
    for p in parts:
        poly = cut(p,axis,c)
        if poly:
            col = STONE_C if p.mat==STONE else '#e1c798' if p.mat==BOARD else '#f1ead7' if p.mat==LIME else HONEY
            paper.poly([project(*pt) for pt in poly],col,INK,1.3)
    if horizontal:
        paper.arrow(project(3.21,.66),project(6.10,3.25))
        paper.arrow(project(3.45,.42),project(3.45,2.68),TEAL)
        paper.text(project(3.31,1.83),'2,345',20,TEAL,'rm',True)
        paper.text(project(1,-.51),'УЛИЦА',20,INK,'lm',True)
        paper.text(project(10,-.51),'ДВОР',20,INK,'lm',True)
        paper.text(project(5.80,3.63),'Выход',19,RED)
        paper.text(project(7.7,1.27),'Кухня',22)
    else:
        for z,h in [(7.77,6),(5.22,3.22),(2.36,.23)]:
            paper.arrow(project(.42,z),project(.42,h),RED,3)
        for s in (-1,1):
            paper.arrow(project(s*.97,9.52),project(s*3.79,5.91),BLUE,3)
        paper.line([project(-3.42,-.01),project(3.42,-.01)],INK,2)
        paper.text(project(-1.9,-1.36),'Погреб',20,TEAL,'mm',True)
        paper.text(project(-1.68,1.25),'Общий зал',22,INK,'mm')
        paper.text(project(-1.68,4.14),'Комната',22,INK,'mm')
        paper.text(project(-.63,6.67),'Чердак',19,INK,'mm')
    return paper


def plan(parts):
    p = Paper('01','Две гостевые над залом','Ширина 7,24    ·    глубина 11,86    ·    +Y во двор    /    Сечение рам на высоте 1,42 над полом.',1700,1480)
    for k,c in enumerate((1.42,4.42)):
        origin = 415+k*779
        at = lambda x,y: (origin+80*x,1264-80*y)
        def rect(a,b,u,v,fill,edge=LIGHT):
            p.poly([at(a,u),at(b,u),at(b,v),at(a,v)],fill,edge)
        p.text((origin,236),['I    /    ЗАЛ И КУХНЯ','II    /    НОЧЛЕГ И ЖИЛЬЁ'][k],24,TEAL,'mm',True)
        rect(-3.62,3.62,-.24*k,D,'#f1e7d4')
        for s in (-1,1):
            rect(-4.8,-4.325,.02,11.52,LIGHT) if s<0 else rect(4.011,4.6,.054,11.25,LIGHT)
        if not k:
            rect(*HATCH,'#c7ab82',INK)
            rect(*STAIR,'#e1bc8e',INK)
            for i in range(1,15):
                p.line([at(x,STAIR[2]+.21*i) for x in STAIR[:2]],OCHRE)
            p.arrow(at(2.51,3.32),at(2.51,6.04))
            rect(-2.20,-1.09,10.48,11.66,OCHRE,INK)
            for a,b in [(-3.1,-.26),(2.08,3.39)]:
                rect(a,b,-.54,-.11,HONEY,INK)
            for a,b in [(-3.42,.52),(1.80,3.42)]:
                rect(a,b,7.50,7.62,STONE_C)
            p.arrow(at(1.16,-.71),at(1.16,11.95))
            p.arrow(at(1.16,4.01),at(-.96,4.01))
            for x,y,t in [(-1.44,6.24,'Общий зал'),(-1.6,9.40,'Кухня'),(-.95,3.75,'Люк'),(-1.65,11.06,'Огонь'),(1.81,8.35,'Вода'),(-1.35,1.06,'Окна к столам')]:
                p.text(at(x,y),t,18 if y<5 or y>10 else 21,INK,'mm',True)
            for x in (-1.88,1.74):
                t = [at(1.80-1.28*cos(i*pi/40),.20+1.28*sin(i*pi/40)) if x<0 else
                     at(1.80-1.28*cos(i*pi/40),D-.20-1.28*sin(i*pi/40)) for i in range(21)]
                p.line(t,RED)
        else:
            rect(*LADDER,'#d0b38c',INK)
            rect(*STAIR[:2],3.45,6.27,PALE,INK)
            for x in (-3.42,.51):
                right = x+2.50 if x<0 else 1.15
                rect(x,right,3.30,3.42,STONE_C)
                rect(right+1.04,.42 if x<0 else 3.42,3.30,3.42,STONE_C)
            rect(.36,.48,-.04,3.30,STONE_C)
            rect(-3.42,.51,7.50,7.62,STONE_C)
            rect(1.55,3.42,7.50,7.62,STONE_C)
            for x,y,t in [(-1.57,1.56,'Постояльцы'),(1.94,1.56,'Малая'),(-1.12,9.62,'Хозяева'),(-1.27,5.12,'На чердак'),(1.36,6.87,'Площадка')]:
                p.text(at(x,y),t,20,INK,'mm',True)
            p.arrow(at(-1.76,5.91),at(-.73,5.91))
        for part in parts:
            if part.group=='Access':
                continue
            poly = cut(part,2,c)
            if poly:
                p.poly([at(*pt) for pt in poly],HONEY if part.mat!=LIME else '#fcfbf4')
        for u,v in zip(X[1:4],X[2:5]):
            for y in (-.24*k+.09,D-.09):
                if not k and (u==.42 or (u==X[1] and y>10)):
                    continue
                p.line([at(u+.1,y),at(v-.1,y)],BLUE,4)
        p.line([at(-4.01,3.36),at(3.92,3.36)],RED,1)
        p.text(at(-4.03,3.49),'А',18,RED,'rm',True)
        p.line([at(2.51,-.71),at(2.51,12.25)],RED,1)
        p.text(at(2.51,12.36),'Б',18,RED,'mm',True)
        for x in X:
            p.text(at(x,-.96),('%g'%x).replace('.',','),17,INK,'mm')
        for y in (0,3.36,7.56,11.86):
            p.text(at(4.62,y),('%g'%y).replace('.',','),16,INK,'mm')
        p.text(at(-3.6,12.27),'Двор',19,TEAL,bold=True)
    p.text((850,1375),'Оси X и Y    /    серым намечены перегородки и соседи    /    красным показаны путь бочки и разрезы',18,TEAL,'mm')
    return p


from samples import staging

LIFT = {'Cellar':0,'01_Base':0,'02_Hall':3.3,'03_Floor':6.75,'04_Rooms':10.1,
        '05_Ties':13.6,'07_Roof':16.75,'Stage':0}


def draw_solids(p,items,lift,project):
    """Общая отсечка по глубине для рабочих аксонометрий фахверка."""
    z = np.full((p.im.height,p.im.width),-np.inf,dtype=np.float32)
    rgb = np.asarray(p.im).copy()
    for ob in items:
        if ob.group not in lift:
            continue
        coords = project(np.array(ob.points)+[0,0,lift[ob.group]])
        for f in ob.faces:
            poly = coords[f]
            normal = np.cross(poly[1]-poly[0],poly[2]-poly[0])
            if normal[2]>=-1e-5:
                continue
            x0,y0 = np.floor(poly[:,:2].min(0)).astype(int)
            x1,y1 = np.ceil(poly[:,:2].max(0)).astype(int)+1
            if min(x0,y0)<0 or y1>p.im.height or x1>p.im.width:
                raise ValueError((ob.name,x0,y0))
            yy,xx = np.ogrid[y0:y1,x0:x1]
            d = np.inf
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                vx,vy = (b-a)[:2]
                d = np.minimum(d,((xx-a[0])*vy-(yy-a[1])*vx)/np.hypot(vx,vy))
            depth = poly[0,2]-((xx-poly[0,0])*normal[0]+(yy-poly[0,1])*normal[1])/normal[2]
            region = z[y0:y1,x0:x1]
            mask = (d>=0)&(depth>region)
            region[mask] = depth[mask]
            base = ([176,176,160] if ob.mat==STONE else [108,163,148] if ob.group=='Stage' else
                    [217,144,82] if ob.group in ('07_Roof','02_Hall','04_Rooms') else [233,189,124])
            a,b,c = np.array(ob.points)[f[:3]]
            n = np.cross(b-a,c-a)
            tint = .79+.33*np.dot(n/np.linalg.norm(n),[-.62,-.3,.73])
            pixels = rgb[y0:y1,x0:x1]
            pixels[mask] = np.clip(np.array(base)*tint,0,255)
            pixels[mask&(d<1.6)] = [73,62,47]
    p.im = Image.fromarray(rgb)
    p.d = ImageDraw.Draw(p.im)


def exploded(parts):
    p = Paper('04','Как поднимать рамы','Взрыв-схема до отделки. Улица слева внизу, высоты между ярусами раздвинуты.',1680,2130)
    # Аксонометрия с отсечением скрытых линий по глубине каждой плоской грани.
    view = np.array([.56,-.80,.212])
    view /= np.linalg.norm(view)
    right = np.cross([0,0,1],view)
    right /= np.linalg.norm(right)
    up = np.cross(view,right)
    def project(pts):
        v = (np.array(pts)-[0,5.9,0]) @ np.stack((right,-up,view),axis=1)
        v[:,:2] = S*(v[:,:2]*57+[533,1793])
        return v
    for x in (-3.52,3.52):
        for y in (.1,11.76):
            u,v = project([[x,y,0]])[0,:2]/S
            for b in range(0,1280,14):
                p.line([(u,v-b),(u,v-b-8)],LIGHT,1)
    draw_solids(p,list(parts)+list(staging()),LIFT,project)
    for y,num,title,lines in [
        (310,'06','Крыша',['18 пар. Верхние ригели ложатся','на продольный брус. Подкосы','удерживают стойки вдоль дома.']),
        (660,'05','Затяжки',['Каждая пара получает балку.','Для чердачного лаза увеличен','один шаг с 0,70 до 0,90.']),
        (912,'04','Верхняя рама',['Стойки по 0,20 × 0,20.','Торец выдвинут на 0,24,','боковые стены остаются в осях.']),
        (1235,'03','Балки над залом',['Короткие концы спереди.','Справа обрамление лестницы,','поперёк лежат доски пола.']),
        (1475,'02','Зал и кухня',['Сборка на земле по меткам.','Рамы поднять с подпорками,','соединить вдоль, снять связи.']),
        (1770,'01','Каменные работы',['Лента, подпол и две опоры.','Зелёным обозначены временные','подмости у фасада.'])]:
        p.note(1015,y,num,title,lines)
    return p


if __name__=='__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    parts = list(frame(True))
    plan(parts).save(out/'plan.jpg')
    section(parts).save(out/'cross.jpg')
    section(parts,True).save(out/'long.jpg')
    exploded(frame()).save(out/'assembly.jpg')
