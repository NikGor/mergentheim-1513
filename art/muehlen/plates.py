"""Чертежи. Обычный Python, numpy для существующего рельефа города."""
import sys
import math
from html import escape
from pathlib import Path

import numpy as np

from layout import (WX, WY, WZ, UP, DOWN, BED, GATE, OPEN, XROWS, YROWS, RADIUS,
                    WIDTH, FLOATS, CROWN, PZ, PINION, PITCH, PX, local, site)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stadtmodell"))
from plan import read_plan
from land import Land

INK, MUTED, RULE = "#20333a", "#51656a", "#c5ccc5"
PAPER, WHITE, FILL = "#f9f8f2", "#ffffff", "#eeeee5"
RUST, BRICK, WOOD = "#b04e2d", "#e7a982", "#c19557"
SEA, LIGHT, STONE, TEAL = "#227989", "#c7e4e6", "#9aa7ad", "#286756"
NONE = "none"
OUT = HERE / "views"


def fmt(num):
    return f"{num:.2f}".replace(".", ",").replace("-", "−")


def channel():
    p = read_plan()
    ground = Land(HERE.parent / "stadtmodell/gelaende.npz", p)
    name = "herrenmuehlkanal"
    river = next(r for r in ground.wasser if r[0] == name)
    line = np.array([local(*q) for q in river[1]])
    road = next(e for e in p["L30"] if e["id"] == "weg-nord")
    return line, river[3], np.array([local(*q) for q in road["subs"][0][0]])


class Sheet:
    def __init__(self, no, title, caption):
        self.items = ['<svg xmlns="http://www.w3.org/2000/svg" width="1720" height="1220" '
                      'viewBox="0 0 1720 1220" stroke-linejoin="round" stroke-linecap="round">',
                      f"<title>{escape(title)}</title>",
                      '<defs><clipPath id="frame"><rect x="55" y="188" width="1110" height="950"/>'
                      '</clipPath></defs>']
        self.rect(0, 0, 1720, 1220, PAPER)
        self.text(58, 50, "МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     •     КОНСТРУКТИВНАЯ ПРОБА", 18, RUST, True)
        self.text(1660, 50, f"ВОДА   /   {no:02}", 19, MUTED, True, "end")
        self.text(54, 117, title, 51, INK, True, family="DejaVu Serif")
        self.text(57, 159, caption, 22, MUTED)
        self.line([(56, 180), (1660, 180)])
        self.line([(1190, 202), (1190, 1130)], RULE)
        self.line([(56, 1155), (1660, 1155)], RULE)
        self.text(56, 1194, "A   датировка      B   обоснованная версия      C   аналогия      F   вымысел", 18, MUTED)
        self.text(1660, 1194, "Размеры в метрах     /     линии реза красные", 18, MUTED, align="end")

    def save(self, name):
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT / f"{name}.svg").write_text("\n".join(self.items + ["</svg>"]) + "\n", encoding="utf-8")

    def line(self, pts, color=INK, width=2, fill=NONE, dash="", close=False):
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<{tag} points="{p}" fill="{fill}" stroke="{color}" stroke-width="{width}"{d}/>')

    def rect(self, x, y, w, h, color, stroke=NONE, width=1.5):
        self.items.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                          f'fill="{color}" stroke="{stroke}" stroke-width="{width}"/>')

    def circle(self, x, y, r, color, stroke=INK, width=1.5):
        self.items.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{color}" '
                          f'stroke="{stroke}" stroke-width="{width}"/>')

    def text(self, x, y, msg, size=20, color=INK, bold=False, align="start", family="DejaVu Sans"):
        weight = 700 if bold else 400
        self.items.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{family}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{align}" fill="{color}">{escape(msg)}</text>')

    def note(self, y, title, *rows, ink=INK):
        self.text(1220, y, title, 23, ink, True)
        for i, t in enumerate(rows):
            self.text(1220, y + 34 + i*28, t, 19, MUTED)

    def label(self, p, q, title, color=INK):
        x, y = q
        align = "start" if x >= p[0] else "end"
        self.line([p, (x, y)], color, 1.5)
        self.circle(*p, 4, color, PAPER)
        self.text(x + (5 if align == "start" else -5), y+6, title, 19, color, True, align)

    def arrow(self, p, q, col=SEA, w=4):
        self.line([p, q], col, w)
        dx, dy = q[0]-p[0], q[1]-p[1]
        l = math.hypot(dx, dy)
        self.line([(q[0]-(dx*16+a*dy*8)/l, q[1]-(dy*16-a*dx*8)/l) for a in (1, -1)]+[q],
                  col, 1, col, close=True)

    def scale(self, x, y, unit, count, step=1):
        for i in range(count):
            self.rect(x+i*unit, y, unit, 8, INK if i%2 == 0 else PAPER, INK, 1)
        self.text(x, y-11, "0", 17)
        self.text(x+unit*count, y-11, f"{count*step} м", 17, align="end")

    def view(self, cx, cy, s):
        self.cx, self.cy, self.s = cx, cy, s

    def v(self, x, z):
        return self.cx + x*self.s, self.cy - z*self.s

    def path(self, points, c=INK, w=2, fill=NONE, dash="", close=False):
        self.line([self.v(*p) for p in points], c, w, fill, dash, close)

    def block(self, x0, y0, x1, y1, c, edge=INK, width=1.5):
        self.rect(*self.v(min(x0,x1), max(y0,y1)), abs(x1-x0)*self.s, abs(y1-y0)*self.s, c, edge, width)

    def ring(self, x, z, r, c, edge=INK, width=1.7):
        self.circle(*self.v(x,z), r*self.s, c, edge, width)

    def measure(self, a, b, y, title):
        p, q = self.v(a,y), self.v(b,y)
        self.line([p,q], MUTED, 1.4)
        for x,t in (p,q):
            self.line([(x-5,t+6),(x+5,t-6)])
        self.text((p[0]+q[0])/2,p[1]-10,title,18,INK,True,"middle")


def site_plan():
    a = Sheet(1, "Pfaffenmühle   /   Разбивка",
              "План опор и привода под полом.  Открытый пролёт обращён к дороге.  Корпус 24 × 11, ось потока +Y.")
    a.view(593, 720, 36)
    water, half, road = channel()
    a.items.append('<g clip-path="url(#frame)">')
    a.path(water, LIGHT, half*2*a.s)
    a.path(water, SEA, 1.8, dash="10 9")
    a.path(road, "#e5ddcc", 8*a.s)
    a.path(road, MUTED, 1.4, dash="20 8")
    a.block(-12,0,-8.7,11,FILL,NONE)
    a.block(8.7,0,12,11,FILL,NONE)
    for y in YROWS:
        a.block(-12,y-.14,12,y+.14,WHITE,MUTED)
        for x in XROWS:
            if y==YROWS[0] and x in (-3,0):
                x=-4.65 if x==-3 else .85
            a.block(x-.30, y-.34,x+.30,y+.34,STONE)
    for x in XROWS:
        a.path([(x,.14),(x,10.86)], MUTED, 1.4, dash="7 6")
    a.block(WX-.88,-9.,WX+.88,10.,WHITE)
    for x in (WX-.88,WX+.8):
        a.block(x,-9.,x+.08,10.,WOOD)
    a.block(WX-1, GATE-.07, WX+1,GATE+.07, RUST)
    a.block(WX-.78,WY-RADIUS,WX+.78,WY+RADIUS,BRICK)
    for y in np.linspace(WY-RADIUS,WY+RADIUS,13):
        a.path([(WX-.77,y),(WX+.77,y)],RUST,1.3)
    a.block(-3.52,WY-.19,3.54,WY+.19,WOOD)
    a.block(CROWN-.115,WY-PITCH,CROWN+.115,WY+PITCH,BRICK)
    a.ring(PX,WY,.68,WHITE)
    a.ring(PX,WY,.145,SEA)
    a.path([(-12,0),(12,0),(12,11),(-12,11)],INK,2.4,close=True)
    a.path([(6.12,0),(8.88,0)],PAPER,9)
    a.arrow(a.v(7.5,-1.7),a.v(7.5,.38),TEAL)
    a.arrow(a.v(-1.6,-4),a.v(-1.6,-.23))
    a.arrow(a.v(-1.6,6.1),a.v(-1.6,8.35))
    a.arrow(a.v(3,10),a.v(4.5,13))
    a.arrow(a.v(-5.4,-3.3),a.v(-4.75,.92))
    a.path([(WX,-9.6),(WX,12.4)], RUST, 2.2, dash="17 5 3 5")
    a.path([(-12.9,WY),(12.9,WY)],RUST,2.2,dash="17 5 3 5")
    for x,y,t in [(WX,-10.25,"А"),(WX,12.7,"А"),(-13.1,WY-.23,"Б"),(13.1,WY-.23,"Б")]:
        a.text(*a.v(x,y),t,23,RUST,True,"middle")
    a.items.append("</g>")
    a.measure(-12,12,13.55,"24,00")
    a.label(a.v(WX-.85,GATE),a.v(-5.3,-1.0),"Щит",RUST)
    a.label(a.v(WX-.7,4.22),a.v(-4.8,6.9),"Лопасти",RUST)
    a.label(a.v(PX,3.5),a.v(4.9,6.5),"Пара камней · F")
    a.label(a.v(3.21,3.1),a.v(4.8,1.45),"Цапфа")
    a.label(a.v(7.5,0),a.v(9,-1.35),"Вход",TEAL)
    a.text(*a.v(-11.1,9.38),"Левый устой",18,INK,True)
    a.text(*a.v(1.0,12.1),"К Тауберу",19,SEA,True)
    a.text(*a.v(-11.5,-5.0),"От Herrenmühle",19,SEA,True)
    a.text(*a.v(2.2,-9.25),"Дорога к мосту",21,INK,True)
    a.arrow((945,1055),(1072,1091),INK,3)
    a.text(1084,1101,"С",22,INK,True)
    a.scale(84,1107,36,5)
    a.note(232,"01    Две разные опоры","Само мельничное место — A.","1386, Орден, LAD 1191236.","Боковой канал — B. Русло на","листе взято с плана L20, C.")
    a.note(420,"02    Корпус над водой","Габарит серой коробки, C.","Девять поперечных осей.","Три ряда опор по Y на 0,14,","5,50 и 10,86. Ноль у фасада.")
    a.note(608,"03    Отвод и сброс","Синий пунктир — ось канала,","ширина 11,00. Прямой жёлоб","выбран внутри русла. Оставить","сброс и место для расчистки.",ink=SEA)
    a.note(796,"04    Где резать","А   X = −1,60   по колесу","Б   Y = +3,10   по валу","Порог входа смещён к суше","на X = +7,50.",ink=RUST)
    x,z = site(0,0)
    a.note(986,"05    Положение в плане",f"Начало  {fmt(x)}  /  {fmt(z)}","Местный X идёт к мосту.","Север показан стрелкой.")
    a.save("plan")

def side():
    a = Sheet(2,"А — А   /   Путь воды",
              "X = −1,60.  Вид вдоль −X.  Слева верхний бьеф, справа выход под домом.  Отметки от пола мельницы.")
    a.view(587, 689, 51)
    a.block(-9.,BED-.12,10.,BED,WOOD)
    a.path([(-9.,BED),(-9.,UP),(GATE-.05,UP),(GATE-.05,BED+OPEN),
            (1.8,-4.01),(4.5,DOWN),(10.,DOWN),(10.,BED)],SEA,2,LIGHT,close=True)
    for y in (-8.80,-6.50,-4.1,-1.7,.50,2.85,5.25,7.50,9.80):
        a.block(y-.09,BED-.27,y+.09,BED-.12,STONE)
    a.block(GATE-.05,BED+OPEN,GATE+.05,-2.43,WOOD)
    a.block(GATE-.134,-3.69,GATE-.05,-.94,WOOD)
    a.path([(GATE-.4,-1.59),(GATE+.4,-1.59)],RUST,4)
    a.arrow(a.v(-8.52,-3.82),a.v(-6.48,-3.82))
    a.arrow(a.v(5.36,-4.15),a.v(6.84,-4.15))
    for y in (.14,5.5):
        a.block(y-.14,-.56,y+.14,-.28,WOOD)
        a.block(y-.14,0,y+.14,.21,WOOD)
    a.block(.14,0,5.5,-.05,FILL)
    for r in (1.49,1.69):
        a.ring(WY,WZ,r,NONE,MUTED,1.8)
    for i in range(8):
        t=i*math.pi/4
        a.path([(WY,WZ),(WY+1.5*math.sin(t),WZ+1.5*math.cos(t))],WOOD,13)
    for i in range(FLOATS):
        t=math.pi*2*i/FLOATS
        a.path([(WY+r*math.sin(t),WZ+r*math.cos(t)) for r in (1.56,RADIUS)],RUST,6)
    a.ring(WY,WZ,RADIUS,NONE,RUST,1.3)
    a.ring(WY,WZ,.32,WOOD)
    a.block(WY-.19,WZ-.19,WY+.19,WZ+.19,INK)
    t = np.linspace(.92,2.1,24)
    arc=[a.v(WY+1.2*math.cos(i),WZ+1.2*math.sin(i)) for i in t]
    a.line(arc,RUST,4)
    a.arrow(arc[-3],arc[-1],RUST)
    a.path([(WY,-4.6),(WY,.48)],INK,1,dash="12 6")
    a.path([(-9.,WZ),(10.,WZ)],INK,1,dash="12 6")
    a.path([(-9.,0),(10.,0)],MUTED,1,dash="7 5")
    a.text(*a.v(6.12,.1),"± 0,00",19,INK,True)
    a.text(*a.v(-8.89,UP+.17),"−2,90",19,SEA,True)
    a.text(*a.v(6.23,DOWN+.08),"−4,05",19,SEA,True)
    a.text(*a.v(6.23,WZ+.1),"−2,30",19,INK,True)
    a.label(a.v(GATE,-2.5),a.v(-4.1,-1.55),"Щит",RUST)
    a.label(a.v(WY+1.32,-1),a.v(5.55,-.84),"Ø 3,88",RUST)
    a.label(a.v(4.18,-4.31),a.v(5.16,-3.79),"Дно −4,31")
    a.label(a.v(WY,WZ),a.v(5.7,-1.78),"Вал")
    a.measure(GATE,WY,.74,"9,00")
    # Полная поперечная рама, тот же горизонтальный базис в мелком масштабе.
    a.text(78,215,"Профиль дома",21,INK,True)
    a.view(162,487,18)
    a.path([(0,0),(0,5.5),(5.5,12.65),(11,5.5),(11,0),(0,0)],INK,3,FILL)
    a.path([(0,2.75),(11,2.75)],MUTED)
    a.path([(0,5.50),(11,5.50)],MUTED)
    a.path([(0,-.4),(0,-4.5),(11,-4.5),(11,-.4)], RUST,1.8,dash="9 6")
    a.ring(WY,WZ,RADIUS,NONE,RUST)
    for h in (12.65,5.5,2.75,0):
        a.path([(5.5 if h>10 else 11,h),(14,h)],MUTED,1.4,dash="5 6")
        a.text(*a.v(14.5,h-.2),"+"+fmt(h) if h else "±0,00",18)
    a.scale(70,314,18,3)
    a.text(640,245,"Два уровня воды",23,SEA,True)
    a.text(640,281,"Синяя заливка — ступень у щита.",20,MUTED)
    a.text(640,312,"Пунктир — профиль Stadtmodell",20,MUTED)
    a.text(640,342,"в той же плоскости. Врезка русла",20,MUTED)
    a.text(640,372,"снимает подпор у колеса.",20,MUTED)
    a.scale(640,470,51,3)
    from layout import LEVEL
    p = read_plan()
    ground = Land(HERE.parent/"stadtmodell/gelaende.npz",p)
    yy = np.linspace(-9.,10.,191)
    zz = ground.hoehe([site(WX,y) for y in yy])-LEVEL
    a.view(587,689,51)
    a.path(list(zip(yy,zz)),SEA,2.7,dash="10 7")
    a.note(239,"01    Подпор  ·  C","Макет даёт у мельницы около","1,15 перепада. Поток отведён","в отдельную нитку канала.","Щит задаёт щель высотой 0,32.",ink=SEA)
    a.note(435,"02    Работа лопасти","Удар снизу, свободный выход.","24 плоские доски шириной 1,56.","Низ на −4,24. Проектный зазор","до дна 0,07. Обмер 69,85 мм.")
    a.note(631,"03    Отметка оси","По центру на Y = +3,10.","Верхняя точка на −0,36.","Над ней нужен свободный путь","для смены лопасти.",ink=RUST)
    a.note(827,"04    Нагрузка","Вес через вал уходит на две","цапфы. Рабочие опоры видны","в разрезе Б. Малый профиль","сверху дан в своём масштабе.")
    a.note(1023,"05    Чтение разреза","Обод и спицы даны за срезом.","Масштаб крупного узла выше.")
    a.save("section-a")


def drive():
    a = Sheet(3,"Б — Б   /   От вала до камня",
              "Y = +3,10.  Вид с дороги по +Y.  Показана одна учебная передача.  Камни и цевки не входят в уличный вид.")
    a.view(600,415,130)
    for x in (-3.22,3.25):
        a.block(x-.32,-4.98,x+.32,-2.64,STONE)
        a.block(x-.24,-2.64,x+.24,-2.38,WOOD)
        a.block(x-.17,-2.38,x+.17,-2.22,INK)
    for x in (-2.45,-.75):
        a.block(x-.05,-4.31,x+.05,-2.69,WOOD)
    a.block(-2.51,-4.43,-.69,-4.31,WOOD)
    a.block(-2.40,-4.31,-.80,-4.05,LIGHT,SEA)
    a.block(-2.98,WZ-.19,3.01,WZ+.19,WOOD)
    for x in (-2.19,-1.01):
        a.block(x-.065,WZ-1.6,x+.065,WZ+1.6,WOOD)
        a.block(x-.13,WZ-.32,x+.13,WZ+.32,BRICK)
        for k in (-1,1):
            a.block(x-.075,WZ+k*1.49,x+.075,WZ+k*1.69,BRICK)
    for d in (-1,1):
        a.block(WX-WIDTH/2,WZ+d*1.55,WX+WIDTH/2,WZ+d*RADIUS,BRICK)
    a.block(CROWN-.057,WZ-1.31,CROWN+.057,WZ+1.31,WOOD)
    a.block(CROWN-.123,WZ-.32,CROWN+.123,WZ+.32,WOOD)
    for k in (-1,1):
        a.block(CROWN-.085,WZ+k*1.27,CROWN+.085,WZ+k*1.53,BRICK)
        a.block(CROWN+.085,WZ+k*1.40,1.946,WZ+k*1.48,RUST)
    a.block(1.93,-1.70,2.15,-1.48,WOOD)
    a.block(PX-.08,-1.48,PX+.08,-1.40,STONE)
    a.block(PX-.035,-1.40,PX+.035,.55,INK)
    for z in (PZ-.19,PZ+.19):
        a.block(PX-.218,z-.032,PX+.218,z+.032,WOOD)
    for s in (-1,1):
        x=PX+s*PINION
        a.block(x-.023,PZ-.158,x+.023,PZ+.158,RUST)
    for s in (-1,1):
        a.block(PX+s*.09,.15,PX+s*.68,.38,STONE)
        a.block(PX+s*.13,.39,PX+s*.68,.63,BRICK)
    a.block(PX-.13,.465,PX+.13,.525,INK)
    for x in (-3,0,1.5,3):
        a.block(x-.105,-.28,x+.105,-.04,WOOD)
    a.path([(-3.9,0),(4,0)],MUTED,1.4,dash="6 6")
    a.path([(-4,WZ),(4,WZ)],MUTED,1.4,dash="9 4")
    a.path([(PX,-1.95),(PX,1.05)],RUST,1.4,dash="7 6")
    a.measure(-3.22,3.25,-5.27,"6,47   между осями опор")
    a.label(a.v(-3.22,WZ),a.v(-3.25,-1.65),"Цапфа")
    a.label(a.v(WX,-.48),a.v(-2.18,.54),"1,56",RUST)
    a.label(a.v(CROWN,-3.73),a.v(.7,-4.25),"Венец",RUST)
    a.label(a.v(PX-.16,PZ),a.v(.65,-.61),"Цевки",RUST)
    a.label(a.v(PX,-1.46),a.v(2.62,-1.77),"Пята")
    a.label(a.v(PX+.43,.53),a.v(3,1),"Бегун",RUST)
    a.label(a.v(PX+.49,.28),a.v(3.0,.38),"Лежак")
    a.text(78,238,"Нижний вал   /   10 об/мин",23,INK,True)
    a.scale(78,302,130,2)
    a.text(258,1042,"Низ опор −4,98",18,MUTED)
    a.note(237,"01    Общий вал","Отметка −2,30. Вал 0,38 × 0,38.","На нём сидят колесо и торцовый","венец. Рама дома опирается","на свои столбы.")
    a.note(429,"02    Угол 90°","Радиусы делительных окружностей","1,44 и 0,16. Одинаковый шаг","125,66 мм. В передаче 72 зуба","и 8 цевок, ускорение в 9 раз.",ink=RUST)
    a.note(621,"03    Веретено","Ось X = +2,04. Зацепление","на высоте −0,86. Разгрузить","венец от веса бегуна должна","отдельная пята на брусе.")
    a.note(813,"04    Камни  ·  F","Ø 1,36. Низ лежака +0,15.","Водило захватывает верхний","камень. Зерно идёт в глазок,","мука выходит у кромки.",ink=RUST)
    a.note(1005,"05    Граница чертежа","Срез упрощён. Опорные брусья","вне плоскости здесь скрыты.","Зазор камней дан с увеличением.")
    a.save("section-b")

def shop():
    a = Sheet(4,"Мастерская у Mühlwehrtor",
              "Два малых остова для двора мастера.  Отдельно внизу — предложение по забору воды из Stadtbach.")
    a.text(75,232,"01     Сверление трубы в козлах",24,INK,True)
    a.view(120,508,145)
    a.path([(0,0),(6.9,0)],MUTED)
    for y in (3.45,6.12):
        a.block(y-.35,0,y+.35,.1,WOOD)
        a.block(y-.1,.1,y+.1,.72,WOOD)
        a.block(y-.16,.72,y+.16,.8,WOOD)
    a.block(3,.8,6.6,1.08,BRICK)
    a.block(3,.908,6.6,.972,WHITE,MUTED)
    a.block(.90,.923,3.54,.957,STONE)
    a.block(.85,.55,.95,1.33,WOOD)
    a.block(3.43,.908,3.54,.972,INK)
    a.path([(.36,.55),(.36,1.33)],RUST,2.4,dash="6 4")
    a.measure(3,6.6,1.44,"3,60")
    a.arrow(a.v(2.64,.65),a.v(1.37,.65),RUST)
    a.label(a.v(3.54,.94),a.v(3.78,.41),"Ложка")
    a.label(a.v(1.95,.94),a.v(2.36,1.4),"Сталь")
    a.scale(79,559,145,2)
    a.text(598,559,"Ось +0,94     •     ствол Ø 0,28     •     канал Ø 0,064",18,MUTED)
    a.line([(72,588),(1150,588)],RULE)
    a.text(75,642,"02     Ворот и блок",24,INK,True)
    a.view(82,1065,140)
    a.block(.3,0,2.85,.13,WOOD)
    a.block(.86,.13,1.04,1.16,WOOD)
    a.block(1.62,.13,1.8,2.62,WOOD)
    a.path([(.40,.16),(1.6,1.88)],WOOD,12)
    a.path([(2.63,.16),(1.81,1.88)],WOOD,12)
    a.block(1.5,2.62,1.96,2.8,WOOD)
    a.block(1.65,2.32,1.79,2.62,STONE)
    a.ring(.95,.98,.145,BRICK)
    a.ring(1.71,2.34,.16,BRICK)
    a.path([(.82,1.05),(1.57,2.42)],RUST,3.5)
    a.path([(1.87,2.34),(1.87,.59),(1.96,.52),(2.02,.58)],RUST,3.5)
    a.ring(.95,.98,.04,INK)
    a.ring(1.71,2.34,.04,INK)
    a.label(a.v(1.87,2.3),a.v(2.22,2.44),"Блок")
    a.label(a.v(.95,.98),a.v(2.26,1.15),"Барабан")
    a.scale(78,1123,140,1)
    a.line([(536,619),(536,1122)],RULE)
    a.text(572,642,"03     Боковой забор   /   узел C",24,INK,True)
    a.view(714,953,232)
    a.block(-.49,0,.98,-.08,STONE)
    a.block(-.49,0,0,.28,LIGHT,SEA)
    a.block(0,.17,.08,.88,WOOD)
    a.block(0,0,.90,.17,LIGHT,SEA)
    a.block(.08,.17,.90,.26,LIGHT,SEA)
    for x in (.90,1.69):
        a.block(x,.0,x+.09,.108,WOOD)
        a.block(x,.172,x+.09,.42 if x<1 else .27,WOOD)
    a.block(.99,.02,1.69,.108,BRICK)
    a.block(.99,.172,1.69,.26,BRICK)
    a.block(.90,.108,1.78,.172,LIGHT,SEA)
    a.block(.28,0,.31,.39,MUTED)
    a.arrow(a.v(-.35,.10),a.v(.17,.10),SEA,2.6)
    a.arrow(a.v(1.04,.14),a.v(1.57,.14),SEA,2.5)
    a.label(a.v(.035,.77),a.v(.27,.96),"Щит")
    a.label(a.v(.29,.34),a.v(.49,.58),"Решётка")
    a.label(a.v(1.35,.02),a.v(1.08,-.32),"Труба")
    a.scale(574,1123,232,1)
    a.note(239,"01    Двор   /   C","Участок 8,40 × 11,34. Ворота со","стороны Mühlwehrgasse.","Сверло длиной 2,64 вынимают","на себя. Ствол разворачивают.")
    a.note(432,"02    Подъём   /   C","Барабан на высоте 0,98.","Радиус 0,145. Ось блока +2,34.","Блок только меняет направление.","Подъёмная сила не проверялась.")
    a.note(625,"03    Отвод   /   B и C","Ручей питал колодцы, H48 §2.","Щит на боковой врезке, решётка","и самотечная труба — версия C.","На листе показано начало трубы.",ink=SEA)
    a.note(818,"04    Местный ноль","Дно ящика 0,00. Вода +0,28,","ось входа в трубу +0,14.","Основное русло остаётся открыто.","Под трубой уклон 10 ‰.",ink=SEA)
    a.note(1011,"05    Границы работ","Улица и колодцы у других задач.","Труба — боковая ветка. Рукава","рынка питаются открытым лотком.")
    a.save("engineer")


def main():
    site_plan()
    side()
    drive()
    shop()

def intake():
    from layout import FEED, STREAM_DEPTH, intake_profile
    a = Sheet(5,"Stadtbach   /   Подача до стены",
              "Положение в плане города, север вверху.  Сценарий C.  Высоты здесь и на профиле отсчитаны от нуля макета.")
    dist, pts, level, surface = intake_profile()
    p=read_plan()
    a.text(75,227,"Wachbach",23,SEA,True)
    a.view(1118, -199, 2.55)
    a.items.append('<g clip-path="url(#frame)">')
    for layer, key, color, width in [
        ("L20","wachbach",SEA,7), ("L20","wachbach-ost",SEA,6), ("L20","stadtgraben",STONE,12),
        ("L60","stadtmauer",INK,2.1), ("L30","weg-sued","#ceb687",8)]:
        points=next(e["subs"][0][0] for e in p[layer] if e["id"]==key)
        a.path([(x,-z) for x,z in points], color, width*a.s)
    a.path([(x,-z) for x,z in FEED], MUTED, 3,dash="6 4")
    a.path([(x,-z) for x,z in pts[dist>=dist[-1]-40]], SEA, 5)
    for i, (x,z) in enumerate(FEED):
        q=a.v(x,-z)
        a.circle(*q,6,RUST,PAPER)
        a.text(q[0]-7,q[1]+(30 if i in (0,1,7) else -15),str(i+1),18,INK,True)
    a.arrow(a.v(-283,-282),a.v(-252,-278),SEA)
    a.arrow(a.v(-220,-273),a.v(-185,-260),SEA)
    a.label(a.v(-10.6,-197),(960,226),"Oberes Tor",RUST)
    a.label(a.v(-125,-197),(760,325),"Сухой ров",MUTED)
    a.text(606,355,"+X на восток   /   +Z на юг",17,MUTED)
    a.text(681,551,"Самотёк к городу",20,SEA,True)
    a.items.append("</g>")
    a.rect(55,677,1118,463,PAPER)
    a.scale(687,641,25.5,10,10)
    a.line([(72,692),(1149,692)],RULE)
    a.text(76,735,"Продольный профиль",23,INK,True)
    a.text(1130,735,"Отметка, м    /    высота увеличена",18,MUTED,align="end")
    def coord(d,h):
        return 119+d*2.52,1089-h*72
    for z in range(5):
        a.line([coord(0,z),coord(dist[-1],z)],RULE,1)
        a.text(93,1095-z*72,str(z),17,MUTED,align="end")
    for d in (0,100,200,300,round(dist[-1])):
        x,y=coord(d,0)
        a.text(x,1129,f"{d} м",17,MUTED,align="middle")
    a.line([coord(d,h) for d,h in zip(dist,surface)],MUTED,3)
    a.line([coord(d,h) for d,h in zip(dist,level)],SEA,4)
    a.line([coord(d,h-STREAM_DEPTH) for d,h in zip(dist,level)],SEA,1.6,dash="6 4")
    a.text(126,944,"Проектная вода",18,SEA,True)
    a.label(coord(382,0),(905,1041),"Ров",RUST)
    a.label(coord(162,1.12),(592,1041),"Восточный рукав",RUST)
    a.text(740,808,"Поверхность макета",18,MUTED,True)
    a.note(232,"01    Два рукава  ·  B","H19, с. 199–200, рис. 13. Общий","подвод до стены. Разделить","воду на западный и восточный","рукава уже внутри города.",ink=SEA)
    a.note(421,"02    Точки   /   X, Z","1    −370,13    +314,16    Wachbach","7      −47,00    +224,00","8      −12,00    +218,00","9      −10,60    +197,00    стык")
    a.note(610,"03    Отметки воды",f"Начало +{fmt(level[0])}, стык +{fmt(level[-1])}.",
           f"Длина {fmt(dist[-1])}. Средний уклон",f"{fmt(1000*(level[0]-level[-1])/dist[-1])} ‰. Глубина 0,105.","Пунктир — дно подводящего лотка.",ink=SEA)
    a.note(803,"04    У ограды","Видимые последние 40 м ведут","к лотку на козлах у Oberes Tor.","Далее к Wachbach показан след","канавы. Подача воды условна.",ink=RUST)
    a.note(992,"05    Что остаётся открытым","Привязка к Wachbach, трасса,","глубина и положение щитов — C.","Расход на рынке неизвестен.")
    a.save("intake")


if __name__ == "__main__":
    main()
    intake()
