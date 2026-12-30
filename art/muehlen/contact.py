"""Вид контакта по положениям из Blender, сохранённым check.py."""
import json
from pathlib import Path
import sys

import numpy as np

from plates import Sheet, NONE, INK, MUTED, RULE, WOOD, PAPER, RUST, TEAL, SEA, LIGHT, fmt


def draw(data):
    gaps = 1000 * np.array(data["clearance"])
    t = data["phase"]
    stamp = f"{t:.3f}".replace(".", ",")
    polygon = np.asarray(data["polygon"])
    center, radius = np.array(data["center"]), data["radius"]
    v = np.roll(polygon,-1,axis=0)-polygon
    length = (v*v).sum(axis=1)
    t = np.clip(((center-polygon)*v).sum(axis=1)/length,0,1)
    feet = polygon+t[:,None]*v
    nearest = feet[np.linalg.norm(center-feet,axis=1).argmin()]
    edge = center + radius * (nearest - center) / np.linalg.norm(nearest - center)
    assert abs(np.linalg.norm(edge - nearest) * 1000 - min(gaps)) < .001

    a = Sheet(10, "Венец и цевка   /   Проверка хода",
              f"02_Drive     •     Вид сверху, оси X и Y.     Худшее положение за один шаг, кадр {stamp}.     Все зазоры на листе в мм.")
    scale=2820
    a.view(120 - polygon[:,0].min()*scale, 278 + polygon[:,1].max()*scale, scale)
    a.text(75, 235, "01    Огибающая зуба и описанная окружность цевки", 24, INK, True)
    a.path(list(map(tuple,polygon)),WOOD,3,"#ebd9b8",close=True)
    a.ring(*center, radius, LIGHT, SEA, 3)
    a.path([nearest, center], INK, 1.6, dash="5 5")
    a.path([edge, nearest], INK, 3)
    for pt in (nearest,edge,center):
        a.circle(*a.v(*pt), 3, INK, PAPER)
    a.text(155, 378, "Cog 71", 27, INK, True)
    a.text(155, 412, "Хвостовик 110 мм", 19, MUTED)
    a.label(a.v(*((edge+nearest)/2)), (625, 568), f"Зазор {min(gaps):.3f}".replace(".",","), RUST)
    a.text(958, 587, "Цевка 3", 19, SEA)
    a.text(958, 616, f"Ø {radius*2000:.0f} мм", 19, SEA)
    for i in range(2):
        a.rect(120 + i*.025*scale, 584, .025*scale, 9, INK if i == 0 else PAPER, INK, 1)
    a.text(120, 575, "0", 17)
    a.text(120+.05*scale, 575, "50 мм", 17, align="end")
    a.line([(56, 677), (1163, 677)], RULE)
    a.text(75, 727, "02    Наименьший зазор до соседних цевок в каждой фазе", 24, INK, True)

    x0, x1, zero, unit = 136,1128,1074,500
    a.rect(x0,zero-.60*unit,x1-x0,.60*unit,"#deede8")
    for mm in np.arange(0,.61,.10):
        y=zero-mm*unit
        a.line([(x0,y),(x1,y)],RULE if mm else INK,1.2 if mm else 2)
        a.text(x0-17,y+6,fmt(mm),18,MUTED,align="end")
    for i in range(5):
        x = x0 + i*(x1-x0)/4
        a.line([(x, zero-300), (x, zero)], RULE, 1.3, dash="4 5")
        a.text(x, 1106, f"{1+i:g}", 18, INK, align="middle")
    a.text(630, 1135, "Кадр     •     48 кадров в секунду", 18, MUTED, align="middle")
    xs = np.linspace(x0, x1, len(gaps))
    curve = list(zip(xs, zero-unit*gaps))
    for i in range(len(curve)-1):
        a.line(curve[i:i+2], RUST if gaps[i] < 0 else TEAL, 4)
    a.label(curve[np.argmin(gaps)], (800, 996), f"{stamp}   /   {fmt(min(gaps))}", RUST)

    a.note(239, "Расчётное качение", "72 зуба и 8 цевок. Оси вращаются", "со скоростями 10 и 90 об/мин.",
           "На делительных окружностях", "обе скорости равны 1,508 м/с.", ink=TEAL)
    a.note(438, "Проверка граней", f"Пересечений {data['hits']} за {len(gaps)} положений.",
           "За шаг цевка проходит рабочую", "грань без заклинивания.", ink=TEAL)
    a.note(631, "Как измерено", "Зуб умещается по высоте между", "дисками. Из расстояния до оси",
           "вычитаем радиус. Отдельно", "проверяем пересечения граней.")
    a.note(822, "После подгонки", f"От {fmt(min(gaps))} до {fmt(max(gaps))} мм за шаг.",
           "Исправлена форма головки.", "Числа зубьев и цевок прежние.")
    a.note(990, "Граница вывода", "Ход без нагрузки. Выбор люфта,", "давление и износ не вычислялись.",
           "Передача только в остове.", ink=RUST)
    a.save("contact")


if __name__ == "__main__":
    draw(json.loads(Path(sys.argv[1]).read_text()))
