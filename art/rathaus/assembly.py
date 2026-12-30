"""Лист 04. PNG с выносками по координатам камеры Blender. Рендеры для листа лежат вне проекта."""
import base64
import json
import sys
from pathlib import Path
import cairo
import gi

gi.require_version("Rsvg","2.0")
from gi.repository import Rsvg
from sheets import Sheet, JADE, INK, SOFT, RUST, LINE, PAPER

src,dst = map(Path,sys.argv[1:3])
points = json.loads((src/"anchors.json").read_text())
s = Sheet("04","Как держится зал над рынком",
          "Остов C    /    Компоновка раскрывает соединения. Детали не меняют размера. Временный настил вынесен вправо.",
          w=2210,h=2690)


def inset(name,x,y,width,height):
    image = base64.b64encode((src/(name+".png")).read_bytes()).decode()
    s.s.append(f'<image x="{x}" y="{y}" width="{width}" height="{height}" '
               f'xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,{image}"/>')


def label(num,key,x,y,title,sign=1,dy=0):
    a,b = points[key]
    a,b = a+35,b+230
    c = JADE if num not in (5,11) else RUST
    # Марка, короткая подпись, полка и точка в проекции фактической детали.
    end = x+sign*37
    elbow = a-sign*max(30,min(84,abs(a-x)*.25))
    s.poly([(end,y+35),(elbow,y+35),(a,b+dy)],"none",c,2,closed=False)
    s.s.append(f'<circle cx="{a}" cy="{b+dy}" r="6" fill="{c}" stroke="{PAPER}" stroke-width="2"/>')
    s.disc(x,y,28,f"{num:02}",c)
    s.text(x+sign*43,y+8,title,24,INK,"start" if sign>0 else "end",True)


# Тонкие штрихи проходят по осям столбов за геометрией.
for key in ["Pad_1_0","Pad_3_0","Pad_2_0","Pad_3_3"]:
    x,y = points[key]
    s.line(x+35,595,x+35,y+230,"#b7b9aa",1.3,"10 9")
inset("layers",35,230,1300,2290)
s.text(64,222,"В РАЗБОРЕ    /    ВИД С РЫНКА И BURGGASSE",22,JADE,b=True)
label(10,"Rafter_00_-1",95,407,"Стропильные пары")
label(9,"Chair_1_-1_0",1295,727,"Верхний ярус",-1)
label(8,"Chair_0_-1_0",95,880,"Опоры ригелей")
label(7,"Tie_00",95,1118,"Затяжки")
label(6,"Post_0_0",95,1352,"Стойки зала")
label(4,"Trimmer_0",95,1588,"Край проёма")
label(5,"Step_14",95,1740,"Марш")
label(3,"Summer_3_1",1300,1770,"Прогоны",-1)
label(2,"Pier_1_0",95,2077,"Колонны")
label(11,"Raker",1300,2060,"Подмости",-1)
label(1,"Pad_1_0",95,2483,"Подушки")
s.line(1370,200,1370,2580)
s.text(1410,224,"В СБОРЕ    /    СЦЕНА 01",22,JADE,b=True)
inset("whole",1410,253,740,622)
s.text(1410,924,"15 × 18,75 м    /    конёк +17,00    /    717 деталей",24,INK,b=True)
s.line(1410,957,2155,957)
s.text(1410,1015,"От основания к коньку",38,INK,b=True,serif=True)
rows = [
    ("Ленты, подушки и низ марша", "Вывести в уровень основания двух стен и столбов.","Низ на −1,55 даёт запас для уклона."),
    ("Камень и дуб", "С улицы стоят 6 столбов из камня. Внутри","6 дубовых стоек на подпятниках. Верх +2,82."),
    ("Седловые брусья и четыре прогона", "Седло расширяет место опоры. Две половины","каждого прогона встречаются над средней осью."),
    ("Перекрытие с проёмом", "В поперечном ряду 37 осей. На восьми балку","приходится прервать и опереть на обрамление."),
    ("Подъём из левого пролёта", "19 ступеней на двух тетивах. Двадцатая","опора — край площадки на уровне зала +4,00."),
    ("Рамы зала", "На обвязках и подкладках стоят дубовые стойки.","Зелёные подкосы удерживают рамы от перекоса."),
    ("Поперечные связи", "Положить на четыре верхних бруса 37 затяжек.","Они свяжут пятки стропил на отметке +8,00."),
    ("Нижний ярус крыши", "По затяжкам положить лежни. Два ряда стоек","через продольные брусья несут первые ригели."),
    ("Верхний ярус крыши", "Лежни опираются на первые ригели. На них","вывести короткие стойки под второй ряд."),
    ("Стропила и кобылки", "Поперечные пары поднимать по очереди.","Короткие кобылки продлевают скат за стену."),
    ("Временные подмости", "Поставить уже при возведении опор 02.","Снять после закрепления верхних связей."),
]
for i,(title,a,b) in enumerate(rows,1):
    y = 1086+(i-1)*137
    s.disc(1437,y-10,23,f"{i:02}",RUST if i in (5,11) else JADE)
    s.text(1480,y,title,27,INK,b=True)
    s.block(1480,y+38,[a,b],23,33)
    if i<11:
        s.line(1410,y+91,2155,y+91,LINE,1)
s.text(65,2572,"СЦЕНА 02     /     Оси опор показаны штрихами. Номера совпадают с коллекциями.",22,SOFT)
svg = "\n".join(s.s+["</g></svg>"]).encode()
canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32,s.w,s.h)
rect = Rsvg.Rectangle()
rect.width,rect.height = s.w,s.h
Rsvg.Handle.new_from_data(svg).render_document(cairo.Context(canvas),rect)
canvas.write_to_png(str(dst))
