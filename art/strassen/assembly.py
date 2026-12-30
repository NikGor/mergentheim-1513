"""Лист 04. Ортографическая проекция тех же ячеек и смещений, что в 02_Assembly."""
import sys
from collections import defaultdict
import numpy as np
sys.dont_write_bytecode=True
from layout import PALETTE, PATCH, ZW, BANK
from parts import street, LIFTS, VIEW, DETAIL
from sheet import Sheet, INK, SOFT, RULE, PAPER, RUST

NOTES={
    'Board': ('Плахи над водой', 'Семь на этом срезе. Длина 960 мм.', 'Опустить в уступы по 180 мм с двух сторон.', 'С боков прижать камнем. Съём вверх.'),
    'Paving': ('Камни мостовой', 'Поставить в постель на широкую подошву.', 'Подбить, осадить, заполнить швы мелочью.', 'Камни держат друг друга и упираются в щёку.'),
    'Rill': ('Грязный лоток', 'Две полосы камня по 160 мм с понижением', 'к середине на 24 мм. Уложить по шнуру.', 'Выпуск оставить в низовой стороне.'),
    'Bedding': ('Постель мощения', 'Насыпать 60 мм песка на утрамбованный', 'гравий. Подбивкой выровнять подошвы.', 'Открывать только участок текущего ряда.'),
    'Gravel': ('Боковая подсыпка', 'После установки щёк заполнить пазухи.', 'Уплотнять поочерёдно с обеих сторон.', 'Под камнем оставить 160 мм гравия.'),
    'Cheek': ('Щёки по 180 мм', 'Ставить на плиту. Подпереть снаружи,', 'пока не прижата подсыпка. В месте настила', 'оставить на обоих берегах уступ 100 мм.'),
    'Bed': ('Дно ручья', 'Каждая плита толщиной 95 мм на постели.', 'Начать с низовой, выше уложить следующую.', 'Оставить 600 мм между стенками.'),
    'BeddingBed': ('Постель дна', 'Разровнять 60 мм песка по дну траншеи.', 'Подбить без пустот. Проверить падение', 'и снять лишнее у концов плит.'),
    'Soil': ('Выемка в грунте', 'Обвести поток, отмерить выпуск. Снять рыхлое', 'до плотного слоя. Открыть под ручей 960 мм.', 'Низ условного выреза под дорогой на 800 мм.'),
}


def darker(color,mult):
    return '#'+''.join(f'{round(int(color[k:k+2],16)*mult):02x}' for k in (1,3,5))


def draw():
    sheet=Sheet('04','Западный переезд в разборе',
                'Читать снизу вверх. Показаны 3,78 × 2,00 м у начала настила. Сняты слои над землёй и внутри выемки. Виден открытый конец ручья.',1840)
    direction=np.array(VIEW,dtype=float)
    direction/=np.linalg.norm(direction)
    right=np.cross([0,0,1],direction)
    right/=np.linalg.norm(right)
    up=np.cross(direction,right)
    parts=defaultdict(list)
    center=np.array([(PATCH[0]+PATCH[1])/2,-(PATCH[2]+PATCH[3])/2,2.77])
    def projection(point):
        v=point-center
        return (490+204*float(right@v),921-204*float(up@v))
    for (group,role,stage,_),cells in street().items.items():
        if group!=DETAIL:
            continue
        for cell in cells:
            pts=np.array(cell)*[1,-1,1]+[0,0,LIFTS[stage]]
            parts[stage].append((float(pts.mean(0)@direction),pts,role))
    for x in (ZW-BANK, ZW+BANK, PATCH[0], PATCH[1]):
        for z in PATCH[2:]:
            sheet.line([projection([x,-z,h]) for h in (-.11,6.18 if abs(x-ZW)<1 else 5.34)],'#a5a89c',1,'5 7')
    for j,stage in enumerate(LIFTS,1):
        for depth,pts,role in sorted(parts[stage],key=lambda q:q[0]):
            c=PALETTE[role]
            for k in range(4):
                face=pts[[k,(k+1)%4,(k+1)%4+4,k+4]]
                normal=face[:2,:2].mean(0)-pts[:4,:2].mean(0)
                if normal@direction[:2]>0:
                    color=darker(c,.72 if normal[0]>.0001 else .84)
                    sheet.poly([projection(v) for v in face],color,INK,.65)
            sheet.poly([projection(v) for v in pts[4:]],c,INK,.78)
        # Выноска заканчивается на видимой правой грани соответствующего слоя.
        point=max((v for _,pts,_ in parts[stage] for v in pts[4:]),key=lambda v:v@right)
        if stage in ('Rill','Cheek'):
            point=max((v for _,pts,_ in parts[stage] for v in pts[4:]),key=lambda v:v[0]-v[1])
        a,b=projection(point)
        y=271+(9-j)*163
        pts=[(a,b),(max(a+18,925),b),(972,y),(995,y)]
        if stage=='Rill':
            pts=[(a,b),(a+24,b+30),(867,b+30),(972,y),(995,y)]
        sheet.line(pts,SOFT,1.35)
        sheet.dot(a,b,4,INK,PAPER,1)
        sheet.dot(1020,y,23,INK)
        sheet.text(1020,y+7,f'{j:02}',19,PAPER,'middle',True)
        label,*steps=NOTES[stage]
        sheet.text(1064,y+6,label,25,INK,bold=True)
        for k,line in enumerate(steps):
            sheet.text(1064,y+43+k*27,line,20,SOFT)
    sheet.line([(54,1697),(1746,1697)],RULE)
    sheet.text(54,1740,'Низовая сторона в глубине. Вода идёт от зрителя. Никаких лесов для наземной работы, нужен временный обход.',21,RUST,bold=True)
    sheet.save('assembly','C  •  Сборка по слоям. Общие грани служат границами рабочих захваток. Зазоры по высоте показаны только для чтения.')


if __name__=='__main__':
    draw()
