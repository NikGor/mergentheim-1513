"""Листы приёмки. Каждое сечение взято с граней детали, включая следы ошибок."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

from layout import read
from timber import assemble, staging, LIFT, STONE, BOARD
from plates import Paper, cut, draw_solids, LIGHT, PALE, RED, TEAL, INK, STONE_C, HONEY, BLUE, S

TRADE = {'Corn':'Зерноторговец', 'Rush':'Вязальщик мётел', 'Store':'Возчик',
         'Flax':'Пряха', 'Rope':'Канатчик', 'Chest':'Столяр', 'Linen':'Прачка', 'Turn':'Токарь'}
SOFT = '#e4dac3'
GHOST = '#eee8d8'


def f(v,n=2):
    return f'{v:.{n}f}'.replace('.',',')


class Sheet(Paper):
    def __init__(self,w,h,no,title,sub,foot):
        self.w,self.h = w,h
        self.im = Image.new("RGB",(w*S,h*S),PALE)
        self.d = ImageDraw.Draw(self.im)
        self.text((55,39),'МЕРГЕНТХАЙМ     /     OCHSENGASSE     +     19 VII 1513',20,TEAL,bold=True)
        self.text((w-55,39),f'ОСТОВ    /    ПЕРВАЯ ПРИЁМКА    +    {no}',20,RED,'rm',True)
        self.line([(55,68),(w-55,68)],LIGHT)
        self.text((55,117),title,42,INK,'lm',True,True)
        self.text((55,169),sub,22)
        self.line([(55,h-69),(w-55,h-69)],LIGHT)
        self.text((55,h-36),foot,18,TEAL,bold=True)
        self.text((w-55,h-36),'МЕТРЫ     /     ±0,00   ПОЛ ВХОДА',17,INK,'rm')

    def save(self,path):
        im = self.im.resize((self.w,self.h),Image.Resampling.LANCZOS)
        for q in (94,91,88,84,78,73):
            im.save(path,quality=q,subsampling=2,optimize=True)
            if path.stat().st_size<=590000:
                return
        raise ValueError('Слишком велик лист '+str(path))

    def slice(self,parts,at,axis,value,ghost=False):
        for part in parts:
            shape = cut(part,axis,value(part) if callable(value) else value)
            if not shape:
                continue
            body = STONE_C if part.mat==STONE else '#e4c59d' if part.mat==BOARD else HONEY
            if part.group=='Hips' or part.name.startswith('Cap'):
                body = '#d17b5c'
            self.poly([at(*q) for q in shape],GHOST if ghost else body,LIGHT if ghost else INK,.78 if ghost else 1.12)


def facades(plans):
    scale = 48
    width = int(sum(p.w for p in plans)*scale+49*len(plans)+132)
    s = Sheet(width,1025,'01','Восемь торцов Ochsengasse',
              'Рабочая реконструкция C    /    Распределение занятий и возраст F. Слева четыре дома стороны «Вола», справа четыре дома напротив.',
              'Срез по передней раме   ·   Синий — подоконник   ·   Красный — путь со двора и узлы полувальмы для проверки   ·   Интервалы условны')
    u = 64
    for i,p in enumerate(plans):
        if i==4:
            s.line([(u+10,191),(u+10,910)],LIGHT,2)
            u += 39
        c = u+p.h*scale
        def at(x,z):
            return c+x*scale,805-z*scale
        parts = list(assemble(p))
        s.line([at(-p.h-.17,0),at(p.h+.17,0)],TEAL,2)
        for (k,side),row in p.openings.items():
            if side!='F':
                continue
            for o in row.values():
                if o.kind in ('Gate','Door'):
                    s.arrow(at(o.x,.25),at(o.x,o.top-.41),RED,2)
        if p.wicket:
            s.line([at(p.door.left,.05),at(p.door.left,p.door.top),at(p.door.right,p.door.top),
                    at(p.door.right,.05)],RED,1.3)
        if p.hip:
            s.line([at(-p.h,p.foot),at(0,p.foot+p.run*p.roof_slope(2)),at(p.h,p.foot)],LIGHT,1)
            for x in (-1,0,1):
                s.line([at((p.run-(p.rim-p.foot)/p.pitch)*x,p.rim),
                        at(.13*x,p.foot+(p.run-.222)*p.roof_slope(2))],RED,3.8)
        s.slice([q for q in parts if q.group!='Footings'],at,1,
                lambda q:.09 if q.group=='Lower' else p.ys[0])
        for q in parts:
            if q.group=='Footings' and q.name.startswith('F'):
                poly = cut(q,1,.09)
                s.poly([at(x,max(-.035,z)) for x,z in poly],STONE_C,INK)
        for (k,side),row in p.openings.items():
            if side=='F':
                for o in row.values():
                    if o.kind not in ('Gate','Door'):
                        s.line([at(o.left+.014,o.bottom+.026),at(o.right-.014,o.bottom+.026)],BLUE,3)
        s.text((c,840),p.name+'   /   '+TRADE[p.name],21,INK,'mm',True)
        s.text((c,875),f'{1513-p.row["age"]}   ·   {f(p.w)} × {f(p.d)}   ·   {f(p.foot+p.run*p.roof_slope(2) if p.hip else p.ridge)} ↑',19,TEAL,'mm')
        kind = 'дранка' if p.row['roof']=='shingle' else 'черепица'
        s.text((c,910),('камень' if p.stone else 'дерево')+'   /   '+kind,18,INK,'mm')
        u += p.w*scale+49
    return s


def plan_sheet(p,index):
    parts = list(assemble(p))
    base = 'каменный низ' if p.stone else 'деревянный низ на ленте'
    top = 'полувальма' if p.hip else 'полный щипец'
    title = f'{p.name}    /    {TRADE[p.name]}'
    sub = f'Около {1513-p.row["age"]} г. (F)    ·    {f(p.w)} × {f(p.d)}    ·    {base}    ·    {top}    ·    вынос {round(p.jet*1000)} мм'
    sheet = Sheet(1940,1610,f'{index:02d}',title,sub,
                  'Дерево и камень — C   ·   Номера участков и занятия — F   ·   Полоса к воротам 2,80 м, пешая 0,94 м')
    scale = 52
    a = p.ys[p.support[0]]
    b = .5*(p.stair[0]+p.stair[1])
    for k,c in enumerate((335,919)):
        def at(x,y):
            return c+x*scale,1125-y*scale
        def rect(x0,x1,y0,y1,fill,line=LIGHT):
            sheet.poly([at(x0,y0),at(x1,y0),at(x1,y1),at(x0,y1)],fill,line)
        z = (p.upper if k else 0)+1.455
        sheet.text((c,249),('ВЕРХНИЙ ПЛАН' if k else 'НИЖНИЙ ПЛАН')+'    /    +'+f(z),21,TEAL,'mm',True)
        front = -p.jet*k
        rect(-p.h,p.h,front,p.d,GHOST)
        if not k:
            rect(p.door.left,p.door.right,-.12,p.d+.12,'#cee5d7',TEAL)
            if p.drive:
                w = p.drive['width']/2
                x,y = p.line
                sheet.poly([at(x-w,0),at(x+w,0),at(y+w,p.d),at(y-w,p.d)],'#edccb3',RED)
                sheet.arrow(at(x,.45),at(y,p.d-.36),RED,3)
            sheet.arrow(at(0,.27),at(0,p.d-.29),TEAL,2.4)
        for lo,hi in ((front,front+.18),(p.d-.18,p.d)):
            y = int(lo>0)
            for o in p.openings[k,('F','B')[y]].values():
                if o.kind not in ('Gate','Door'):
                    sheet.line([at(o.left,(lo+hi)/2),at(o.right,(lo+hi)/2)],BLUE,5)
        for s in (-1,1):
            sheet.line([at(s*(p.h-.09),front),at(s*(p.h-.09),p.d)],LIGHT,2)
        for j in p.support:
            sheet.line([at(-p.h,p.ys[j]),at(p.h,p.ys[j])],LIGHT,2)
        l,r,u,v = p.stair
        rect(l,r,u,v,PALE,INK)
        count = sum(q.name.startswith('Tread') for q in parts)
        for j in range(1,count):
            t = u+(v-u)*j/count
            sheet.line([at(l,t),at(r,t)],LIGHT,1.4)
        if k:
            x,y,d,e = p.hatch
            rect(x,y,d,e,PALE,INK)
            sheet.arrow(at(x+.135,d+.31),at(y-.074,d+.31),RED,2.2)
            sheet.text(at((x+y)/2,d-.35),'Лаз',16,INK,'mm')
        sheet.slice([q for q in parts if q.group!='Access'],at,2,z)
        sheet.line([at(-p.h-.48,a),at(p.h+.48,a)],RED,1)
        sheet.line([at(b,front-.36),at(b,p.d+.39)],RED,1)
        sheet.text(at(-p.h-.58,a),'А',18,RED,'mm',True)
        sheet.text(at(b,p.d+.62),'Б',18,RED,'mm',True)
        sheet.arrow(at(b,u+.17),at(b,v-.14),RED,2.6)
        sheet.text(at(0,p.d+.46),'Двор',18,TEAL,'mm',True)
        for x in p.frames[k,'F']:
            sheet.text(at(x,front-.702),f(x),15,INK,'mm')
        sheet.text((c,1223),'Улица     /     оси стоек X' if k or not p.stone else 'Улица     /     расчётные оси X',18,TEAL,'mm',True)

    sheet.line([(1205,214),(1205,1508)],LIGHT)
    sheet.text((1255,226),'А — А    /    y = '+f(a),22,TEAL,bold=True)
    sheet.text((1255,884),'Б — Б    /    x = '+f(b),22,TEAL,bold=True)
    for transverse in (True,False):
        unit = 41
        c = 1580 if transverse else 1289
        ground = 759 if transverse else 1450
        def project(x,z):
            return c+unit*x,ground-unit*z
        ticks = [0,p.upper,p.foot,p.ridge if not p.hip else p.foot+p.run*p.roof_slope(2)]
        for t in ticks:
            sheet.text((1260,ground-unit*t),f(t),17,TEAL,'rm',True)
            sheet.line([(1275,ground-unit*t),(1885,ground-unit*t)],LIGHT,.8)
        if transverse:
            sheet.slice(parts,project,1,a)
        else:
            # Продольные опоры под ригелями смещены от оси нижнего прогона.
            sheet.slice([o for o in parts if o.group!='Roof'],project,0,p.spine,True)
            sheet.slice([o for o in parts if o.group=='Roof'],project,0,.21,True)
            sheet.slice([o for o in parts if o.name=='StringL'],project,0,l+.025,True)
            sheet.slice(parts,project,0,b)
            points = [project(y,p.foot+p.run*p.roof_slope(j)) for j,y in enumerate(p.ys)
                      if not p.hip or 2<=j<=p.n-2]
            if p.hip:
                points = [project(p.ys[0],p.rim)]+points+[project(p.ys[-1],p.rim)]
            sheet.line(points,RED if p.hip else TEAL,1.7)
            sheet.arrow(project(u+.18,.48),project(v-.14,p.upper+.33),RED,2.2)
    sheet.line([(58,1272),(1149,1272)],LIGHT,1)
    sheet.text((63,1321),'ПОДЪЁМ',19,RED,bold=True)
    sheet.text((63,1361),f'{count+1} подъёмов по {round(1000*(p.upper+.035)/(count+1))} мм, ширина марша {round(1000*(r-l-.11))} мм.',20)
    sheet.text((63,1400),f'Поперечные рамы Y    {f(a)}    /    {f(p.ys[p.support[1]])}. Средний прогон X    {f(p.spine)}.',20)
    sheet.text((63,1440),'Риски полувальмы выделены красным. Прогон за сечением дан светлее.' if p.hip else
               'На разрезе Б позади марша показана продольная рама, сверху — проекция конька.',20)
    sheet.line([(63,1492),(63+5*scale,1492)],INK,3)
    for i in range(6):
        sheet.line([(63+scale*i,1486),(63+scale*i,1498)],INK,2)
    sheet.text((346,1492),'5 м в плане    /    в разрезе 1 м = 41 пиксель',17,TEAL,bold=True)
    return sheet


def lift(p):
    paper = Sheet(1750,2060,'10','Сборка дома возчика','Store    /    Передняя рама внизу слева. По фасаду стоят временные подмости.',
                  'Подмости и порядок сборки — C    ·    Пролёт под телегу — F    ·    Размеры сечений в мм')
    view = np.array([.59,-.84,.243])
    view /= np.linalg.norm(view)
    right = np.cross([0,0,1],view)
    right /= np.linalg.norm(right)
    up = np.cross(view,right)
    def project(pts):
        v = (np.array(pts)-[0,p.d/2,0]) @ np.stack((right,-up,view),axis=1)
        v[:,:2] = S*(v[:,:2]*62+[590,1734])
        return v
    for x in (-p.h+.09,p.h-.09):
        for y in (.09,p.d-.09):
            u,v = project([[x,y,0]])[0,:2]/S
            for b in range(0,1280,14):
                paper.line([(u,v-b),(u,v-b-8)],LIGHT,1)
    draw_solids(paper,list(assemble(p))+list(staging(p)),LIFT,project)
    for y,num,title,lines in [
        (307,'06','Стропильные пары',[f'{p.n+1} пар на затяжках. Ригели','сначала подпереть по оси,','затем замкнуть обе ноги.']),
        (690,'05','Затяжки',['Каждая высотой 220. Раздвинуть','один шаг до 950 и поставить','обмены у лаза на чердак.']),
        (917,'04','Верхняя рама',['Стойки 180 × 180 несут обвязку.','Первой поставить торцевую раму','на концы вставных балок.']),
        (1141,'03','Перекрытие',['Балки 180 × 255. У проёма','завести короткие балки в обмены.','Марш поднимут после рамы.']),
        (1391,'02','Ворота и дверь',['Собрать раму на земле, поднять','на ленту. Общую стойку зажать','между двумя перемычками.']),
        (1670,'01','Основание',['Лента шириной 315 и два камня','под внутренними стойками.','Зелёным показаны подмости.'])]:
        paper.note(1180,y,num,title,lines)
    return paper


if __name__=='__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    plans = read()
    facades(plans).save(folder/'fronts.jpg')
    for i,p in enumerate(plans,2):
        plan_sheet(p,i).save(folder/(p.name.lower()+'.jpg'))
    lift(plans[3]).save(folder/'assembly.jpg')
