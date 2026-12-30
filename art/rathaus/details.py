"""Лист 05 формируется из вершин, повторно считанных verify.py, без изменения сцены."""
from math import sin,cos,pi
from pathlib import Path
import sys
import json
from sheets import Sheet, cut, BODY, COLORS, JADE, INK, SOFT, LINE, RUST, PAPER, BLUE

data = json.loads(Path(sys.argv[1]).read_text())["frame"]
by = {p.key:p for p in BODY}
for name,p in by.items():
    p.vertices = data[name]


def trace(keys,axis,at,mapping):
    for name in keys:
        p = by[name]
        for poly in cut(p,axis,at):
            s.poly([mapping(x,y) for x,y in poly],COLORS[p.role],INK,1.4)


s = Sheet("05","Повторный обмер узлов",
          "Сечение по вершинам сохранённого остова. Проверка проходит от подушки до затяжки на шести внутренних осях.")
s.text(60,224,"01    /    НАЧАЛО ПРОЁМА",23,JADE,b=True)
s.text(978,224,"02    /    ПОПЕРЕЧИНА И СТОЙКА",23,JADE,b=True)
s.line(937,207,937,1208)
s.line(975,684,1865,684)
s.text(978,734,"03    /    ОПОРА СТОЙКИ В ЗАЛЕ",23,JADE,b=True)
xy = lambda y,z:(104+(y-1.6)*178,984-z*178)
keys = [f"Step_{n:02}" for n in range(1,15)]+[f"Joist_{n:02}_0" for n in range(3,6)]
trace(keys,0,-4.78,xy)
y0 = min(p[1] for p in data["Step_05"])
z0 = max(p[2] for p in data["Step_05"])
cap=[]
for i in range(361):
    t=i*pi/180
    cap.append(xy(y0+.31*cos(t),z0+(.31 if i>180 else 1.47)+.31*sin(t)))
s.poly(cap,"#cfebe3",JADE,2.1)
s.rect(*xy(y0-.31,z0+2.10),.62*178,2.10*178,"none",RUST,2)
edge=max(p[1] for p in data["Joist_05_0"])
s.line(*xy(edge,3.62),*xy(edge,1.0),SOFT,1.4,"5 4")
s.dim(*xy(edge+.43,z0+2.1),*xy(edge+.43,3.62),"0,52",20,RUST)
s.dim(*xy(2.4,z0),*xy(2.4,3.62),"2,62",20)
s.arrow(*xy(4.62,3.95),*xy(edge,3.65),RUST,2.5)
s.text(*xy(4.61,4.02),"Край Y 2,950",22,RUST,b=True)
for n in range(1,15):
    q=data[f"Step_{n:02}"]
    s.text(*xy(min(p[1] for p in q)+.14,max(p[2] for p in q)-.18),str(n),16,SOFT,"middle")
s.text(89,1055,"С ношей 0,62 × 2,10 остаётся 520 мм",23,INK,b=True)
s.block(89,1097,["Проверена вся проступь. Рамка — габарит с грузом.",
                  "До первой ступени 1,947 м. Проём длиной 4,317 м.",
                  "Верхняя опора каждой боковины 180 мм."],22,39)
s.text(89,1220,"Зелёным показана игровая капсула 0,62 × 1,78.",19,JADE)
s.s.append('<defs><clipPath id="end"><rect x="990" y="278" width="423" height="321"/></clipPath></defs>')
s.s.append('<g clip-path="url(#end)">')
xy = lambda x,z:(1025+(x+7.3)*670,286+(7.48-z)*670)
trace(["Post_0_0","Plate_0_0","CrossPlate_0_0"],1,.34,xy)
s.s.append("</g>")
x1 = max(q[0] for q in data["Post_0_0"])
x2 = min(q[0] for q in data["CrossPlate_0_0"])
s.arrow(1120,636,*xy((x1+x2)/2,7.16),JADE)
s.text(1007,648,f"{abs(x2-x1)*1000:.0f} мм",24,JADE,b=True)
s.text(1454,317,"Все 30 торцов",24,INK,b=True)
s.block(1454,369,["Поперечина доходит","до грани стойки.","На трёх средних осях","добавлено по шесть","подкосов."],22,34)
s.block(1454,562,["До исправления","12 щелей по 20 мм."],20,32,JADE)
s.s.append('<defs><clipPath id="foot"><rect x="990" y="779" width="423" height="337"/></clipPath></defs>')
s.s.append('<g clip-path="url(#foot)">')
xy = lambda y,z:(1200+(y-9.375)*785,815+(4.2-z)*785)
trace(["Foot_1_2","Post_1_2","Joist_18_0","Summer_1_1","Summer_1_0"],0,-2.4,xy)
s.s.append("</g>")
s.dim(*xy(9.185,3.77),*xy(9.565,3.77),"380 мм",18,JADE)
s.text(1000,1203,"Опирание по всей длине",22,JADE,b=True)
s.text(1454,817,"Шесть подкладок",24,INK,b=True)
s.block(1454,869,["Балка расширена","по оси стойки.","Раньше по краям","выступало по 90 мм","дерева."],22,34)
s.block(1454,1073,["Врубка условная.","Форма не доказывает","прочность."],20,32,JADE)
import sheets
sheets.OUT=Path(sys.argv[2])
s.save("checks")
