"""Чертежи для проверки геометрии. Запуск из корня: python3 -B art/gruen/plates.py."""
import math
import sys
from html import escape
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
from survey import (BED, BED_HEIGHT, BED_LENGTH, BED_WIDTH, DITCH, GROUND, HERE, ITEM,
                    LAYERS, SLOPE, SPACING, STATIONS, STREAM, SUBMERGED, VINE, YARD, ring)

INK, DIM, SOIL, WATER = "#243837", "#586e66", "#b56338", "#247680"
MOSS, LEAF, RULE, PAPER = "#426941", "#83a25b", "#bac6b9", "#faf8f0"
WIDTH = 1800


def num(x, n=2):
    return f"{x:.{n}f}".replace(".", ",").replace("-", "−")


def height(z):
    return ("+" if z > 0 else "") + num(z, 3)


class Sheet:
    def __init__(self, no, title, caption, h=1290):
        self.h = h
        self.lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{h}" viewBox="0 0 {WIDTH} {h}">',
                      f"<title>{title}</title><desc>{caption}</desc>",
                      '<defs><pattern id="soil" width="13" height="13" patternUnits="userSpaceOnUse">'
                      '<path d="M-1 1L1 -1M0 13L13 0M12 14L14 12" stroke="#dacbb5" stroke-width="1"/></pattern></defs>']
        self.rect(0, 0, WIDTH, h, PAPER)
        self.text(58, 52, "MERGENTHEIM   /   19 VII 1513     •     САДЫ И БЕРЕГА", 19, MOSS, bold=True)
        self.text(1744, 52, f"САДЫ И БЕРЕГА      /      {no:02d}", 19, MOSS, "end", True)
        self.text(55, 121, title, 53, serif=True)
        self.text(59, 163, caption, 22, DIM)
        self.line(58, 190, 1742, 190, INK, 2)
        self.line(58, h - 78, 1742, h - 78, INK, 2)
        self.text(58, h - 44, "H15 · H16 · H25    /    Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0. Данные обобщены и изменены.", 17, DIM)
        self.text(1742, h - 44, "МЕТРЫ     /     0 = РЫНОК", 17, DIM, "end", True)

    def rect(self, x, y, w, h, fill, stroke="none"):
        self.lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}"/>')

    def path(self, pts, color=INK, stroke=1, fill="none", closed=False, dash=""):
        d = "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + ("Z" if closed else "")
        self.lines.append(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{stroke}" '
                          f'stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash or "none"}"/>')

    def line(self, x, y, u, v, color=INK, stroke=1, dash=""):
        self.path([(x, y), (u, v)], color, stroke, dash=dash)

    def text(self, x, y, msg, size=20, color=INK, anchor="start", bold=False, serif=False):
        font = "DejaVu Serif, serif" if serif else "DejaVu Sans, sans-serif"
        weight = 700 if bold else 400
        self.lines.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}" '
                          f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(msg))}</text>')

    def dot(self, x, y, r, color, outline="none", w=1):
        self.lines.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{outline}" stroke-width="{w}"/>')

    def dim(self, x1, x2, y, title, col=DIM, size=17):
        self.line(x1, y, x2, y, col, 1.4)
        for x in x1, x2:
            self.line(x - 5, y + 6, x + 5, y - 6, col, 1.7)
        self.text((x1 + x2) / 2, y - 10, title, size, col, "middle", True)

    def save(self, name):
        out = HERE / "views" / (name + ".svg")
        out.parent.mkdir(exist_ok=True)
        out.write_text("\n".join(self.lines + ["</svg>"]) + "\n", encoding="utf-8")


def plan_plate():
    p = Sheet(1, "От грядки до склона", "Точки на подоснове города  •  X на восток, Z на юг  •  контуры участков задают паспорта домов")
    p.rect(58, 222, 842, 956, "#f1efe3")
    p.lines.append('<clipPath id="crop"><rect x="58" y="222" width="842" height="956"/></clipPath><g clip-path="url(#crop)">')
    def at(a):
        return np.array([465, 913]) + np.asarray(a) * .86

    for e in LAYERS["L10"]:
        name = e["id"]
        color = "#c4d29d" if name == "weinberge-nord" else "#e2e8cc" if "gaerten" in name else "#ebe9d8"
        p.path(at(e["subs"][0][0]), "none", 0, color, True)
    for x in range(-400, 501, 100):
        p.line(*at([x, -830]), *at([x, 330]), "#d7d9ca", .9)
    for z in range(-800, 301, 100):
        p.line(*at([-500, z]), *at([570, z]), "#d7d9ca", .9)
    for e in LAYERS["L30"]:
        p.path(at(e["subs"][0][0]), "#d6c6ab", e["sw"] * .86)
    for e in LAYERS["L20"]:
        p.path(at(e["subs"][0][0]), "#c9b698" if "graben" in e["id"] else "#9cc9ce", e["sw"] * .86)
    for name in ITEM:
        if name.startswith("block-"):
            for q, _ in ITEM[name]["subs"]:
                p.path(at(q), "none", 0, "#d4dfbc", True)
    for e in LAYERS["L50"] + LAYERS["L70"]:
        if e["id"] == "burggraben":
            p.path(at(e["subs"][0][0]), "#9cc9ce", e["sw"] * .86, closed=True)
        elif e["id"] != "innerer-schlosshof":
            for q, closed in e["subs"]:
                if closed:
                    p.path(at(q), "#9f998a", .5, "#bdb9ac", True)
    p.path(at(ring("stadtmauer")), DIM, 2.7)
    # Две условные рыночные кромки берут ось только из задачи дорог.
    route_file = HERE.parent / "strassen" / "water.py"
    if route_file.exists():
        import runpy
        for route in runpy.run_path(str(route_file))["ROUTES"]:
            p.path(at(route), WATER, 2.0)
        p.line(66, 1134, 101, 1134, WATER, 2.0)
        p.text(113,1140,"Stadtbach · две ветви, C",16,WATER)
    for r, col in ((DITCH, SOIL), (STREAM, WATER)):
        p.path([at(r.point(t)) for t in STATIONS], col, 10)
        p.line(*at(r.point(0, -22)), *at(r.point(0, 22)), INK, 2)
    for pt, txt, x, y, col in [
        (VINE[:2], "03   Склон", 532, 264, MOSS), (DITCH.center, "А   Городской ров", 135, 618, SOIL),
        (STREAM.center, "Б   Вахбах", 81, 1103, WATER), (YARD, "01   02   Двор", 91, 819, MOSS),
        ([99, 127], "Монастырь", 705, 1097, DIM), ([0, 0], "Рынок", 730, 925, DIM)]:
        dx, dy = at(pt)
        p.path([(dx, dy), (x + 8, y + 10)], col, 2)
        p.dot(dx, dy, 6, col, PAPER, 2)
        p.rect(x - 6, y - 24, 14 * len(txt) + 10, 34, PAPER)
        p.text(x, y, txt, 20, col, bold=True)
    p.text(439, 414, "Таубер", 21, WATER, serif=True)
    p.text(110, 284, "С", 23, INK, "middle", True)
    p.path([(110, 299), (96, 352), (110, 340), (124, 352)], INK, 2, INK, True)
    p.dim(616, 788, 1150, "200 м")
    p.lines.append("</g>")
    p.text(954, 251, "01   /   02      Яблоня и грядка", 29, MOSS, bold=True)
    p.text(954, 289, "block-13   •   yard_house_-1020_72_1   •   частный двор", 20, DIM)
    a, b, y = 1160, 1480, 510
    for i, rad in enumerate([2.35, 2.15, 2.3, 2.22, 2.1, 2.0]):
        theta = i * 1.047 + .35
        p.dot(a + 77 * math.cos(theta), y + 77 * math.sin(theta), rad * 39, "#d9e3c2")
    for deg in (13, 69, 142, 193, 237, 313):
        dx, dy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        p.path([(a, y), (a + dx*69, y + dy*69), (a + dx*133 - dy*13, y + dy*133 + dx*13)], MOSS, 4)
    p.dot(a, y, 13, SOIL)
    p.rect(b - 48, y - 96, 96, 192, "#eadbc0", SOIL)
    for x in (-.26, .26):
        for s in (-.9, -.3, .3, .9):
            p.dot(b + 80*x, y + 80*s, 20, "#b3c58c", MOSS)
    p.dim(b - 48, b + 48, y - 114, num(BED_WIDTH))
    p.path([(b + 55, y - 96), (b + 74, y - 96), (b + 74, y + 96), (b + 55, y + 96)], DIM)
    p.text(b + 86, y + 6, num(BED_LENGTH), 17, DIM, bold=True)
    p.dim(a, b, 696, "4,00 между осями")
    p.text(954, 738, "X −126,00  /  Z +8,00", 18, DIM)
    p.text(1408, 738, "X −122,00  /  Z +8,00", 18, DIM)
    p.text(954, 771, "Ширина кроны ≈ 4 м, C", 18)
    p.text(1408, 771, f"Гребень +{num(BED_HEIGHT)} м, C", 18)
    p.line(953, 804, 1742, 804, RULE)
    p.text(954, 850, "03      Лоза на отдельном колу", 28, MOSS, bold=True)
    p.text(954, 889, f"weinberge-nord    •    X {num(VINE[0])}   /   Z {num(VINE[1])}   /   H {height(VINE[2])}", 19, DIM)
    for i in range(3):
        for j in range(2):
            x, y = 983+110*i, 948+110*j
            p.dot(x, y, 29, "#dce6c6", MOSS)
            p.dot(x, y, 5, SOIL)
            p.rect(x+7, y-3, 6, 6, INK)
    p.dim(983, 1093, 1128, num(SPACING))
    p.text(1274, 970, "Шаг 1,10 м — проба C", 21, MOSS, bold=True)
    p.text(1274, 1009, "Кол 2,10 м, в земле 0,45 м.", 19)
    p.text(1274, 1045, "Куст в 0,10 м западнее кола.", 19)
    p.text(1274, 1081, f"Скат к юго-западу ≈ {num(np.linalg.norm(SLOPE)*100,1)} %.", 19)
    p.text(954, 1172, "Схема шага   •   в остове один куст, соседние даны для проверки прохода.", 17, DIM)
    p.save("plan")


def sections():
    p = Sheet(2, "Два берега, два режима воды", "Сечение на 10-м метре  •  поперечные размеры и высоты в одном масштабе  •  ход каждой пробы 20 м", 1380)
    for r, y, head, sub in [
            (DITCH, 229, "А — А    Городской ров", "Сухой профиль до выемки. Линия выпуска показана на листе 04."),
            (STREAM, 760, "Б — Б    Wachbach", "Вид вниз по течению. На правом берегу проба плетня, C.")]:
        wet = r.wet
        c = WATER if wet else SOIL
        p.text(58, y+13, head, 30, c, bold=True)
        p.text(58, y+52, sub, 20, DIM)
        x0, base, sc = 618, y+380, 69
        X = lambda x: x0 + x*sc
        Y = lambda z: base - (z-r.origin)*sc
        top = [(X(x), Y(z)) for x,z in zip(r.x, r.cut)]
        fill = top + [(X(8), base+65), (X(-8), base+65)]
        p.path(fill, "none", 0, "#efe6d5", True)
        p.path(fill, "none", 0, "url(#soil)", True)
        p.path(top, INK, 2.6)
        for i in (-1, 1):
            xt, xr = X(i*r.toe), X(i*r.rim)
            zr, zt = [np.interp(i*u, r.x, r.cut) for u in (r.rim, r.toe)]
            p.line(xt, Y(zt)-6, xt, y+99, RULE, 1.2, "5 6")
            p.line(xr, Y(zr)-8, xr, y+99, RULE, 1.2, "5 6")
            p.dim(xt, xr, y+106, num(r.rim-r.toe), c)
            p.dot(xr, Y(zr), 4, c)
            p.text(xr+12*i, Y(zr)-12, height(zr), 19, INK, "end" if i < 0 else "start", True)
        p.dim(X(-r.toe), X(r.toe), y+106, num(2*r.toe) + (" по воде" if wet else " по дну"), c)
        if wet:
            p.path([(X(-r.toe), base), (X(-r.floor), base + SUBMERGED*sc), (X(r.floor), base + SUBMERGED*sc),
                    (X(r.toe), base)], WATER, 2, "#acd7d6", True)
            p.text(x0-8, base-12, height(r.origin)+"  урез", 19, WATER, "end", True)
            p.text(x0+10, base+27, height(r.origin-SUBMERGED)+"  дно C", 18)
            p.line(X(3.54), base-24, X(3.54), base+58, SOIL, 5)
            for i in range(6):
                p.dot(X(3.54) + (-1)**i*3, base-3-i*3.2, 2.2, INK)
            p.path([(X(3.52),base-20), (X(2.45),base-76), (X(1.7),base-76)], SOIL, 1.8)
            p.text(X(1.6),base-69,"Прутья и колья",18,SOIL,"end",True)
            p.text(x0, base-149, "Пологая подводная полка", 18, DIM, "middle")
            p.text(x0, base-120, "1,05 + 4,90 + 1,05 м", 20, INK, "middle", True)
            p.text(61, base+96, "Чистый перепад от уреза до дна 0,55 м, C. В серой сетке под водой дна нет.", 18, DIM)
        else:
            p.text(x0, base-13, height(r.origin)+"  ось", 20, INK, "middle", True)
            p.text(x0, base-162, "Срез грунта на 3 м", 22, SOIL, "middle", True)
            p.text(x0, base-124, "Ширина по бровкам 12 м", 19, DIM, "middle")
            p.line(X(3.5),Y(r.cut[4])-4, X(6),Y(r.cut[5])-4, MOSS, 7)
            p.path([(X(4.9),base-121), (X(5.83),base-72),(X(6.39),base-72)], MOSS, 1.6)
            p.text(X(6.45),base-65,"Дёрн",18,MOSS,bold=True)
            p.text(61, base+96, "Откос 2,50 м в плане при глубине 3,00 м. Устойчивость такого грунта не установлена.", 18, DIM)
        p.line(1213, y-3, 1213, y+480, RULE)
        p.text(1256, y+11, "ПО ОСИ   /   0 → 20 м", 19, c, bold=True)
        for j, t in enumerate([-10,0,10]):
            a,b=r.point(t)
            p.text(1256,y+58+32*j, f"{t+10:02d}     X {num(a)}    Z {num(b)}", 18)
        t0, t1, w = 1279, 1710, 431
        y1 = y + 309
        p.line(t0, y1, t1, y1, RULE)
        for n in (0,10,20):
            xx = t0+w*n/20
            p.line(xx, y1-119, xx, y1, RULE, 1, "4 6")
            p.text(xx, y1+27, f"{n}", 17,DIM,"middle")
        h = r.axis
        p.path([(t0+w*(s+10)/20, y1-7-104*(z-min(h))/np.ptp(h)) for s,z in zip(STATIONS,h)], c, 3)
        p.text(1256, y1+68, f"H   {height(h[0])}  →  {height(h[-1])} м",22, c, bold=True)
        p.text(1256,y1+106,"Урез" if wet else "Дно",18,INK,bold=True)
        p.text(1338,y1+106,"высота увеличена для чтения",17,DIM)
        p.text(1256,y1+145, "Уклон продолжен за стык." if wet else "Понижение к началу пробы.", 19)
        p.text(1256,y1+176, "Минимум 0,193 мм на метр." if wet else "Сток к западу, см. лист 04.", 18,DIM)
    p.line(58, 718, 1742, 718, RULE)
    p.save("sections")


def waters():
    from survey import drain
    from wette import RIM, WETTE_IN, WETTE_OUT, WETTE_H, WETTE_FLOOR, STREAM_DEPTH, verify
    head,tail = verify()
    p = Sheet(4,"От верхней бани до низины у Hadertor",
              "Две отдельные пробы. Пруд в городе и струя в дне рва  •  координаты C  •  высоты H от рынка",1220)
    p.text(61,242,"01    Wette   /   65,29 м²",30,INK,bold=True)
    def lake(q):
        return 121+42*(q[0]+25),335+42*(q[1]-143)
    p.path([lake(q) for q in RIM],WATER,3,"#dceae6",True)
    p.path([lake(q) for q in WETTE_IN],WATER,8)
    p.path([lake(q) for q in WETTE_OUT],WATER,8)
    p.path([lake(q) for q in RIM[4:6]],SOIL,10)
    p.path([lake((-14.3125,154.5)),lake((-17.25,140.4))],WATER,4)
    p.text(245,547,"H "+height(WETTE_H),23,WATER,"middle",True)
    p.text(161,477,"въезд →",19,SOIL)
    p.text(76,806,"Юг   /   колья и доски",19,SOIL,bold=True)
    p.text(304,291,"выход",18,INK)
    p.text(482,690,"вход",18,INK)
    p.text(735,241,"02    Западная ветвь Stadtbach",30,INK,bold=True)
    for i,(name,axis,lev) in enumerate([("Питание",WETTE_IN,head),("Перелив",WETTE_OUT,tail)]):
        y = 298+i*228
        p.text(736,y,name,22,WATER,bold=True)
        p.text(1735,y,"Урез в ручье   "+height(lev),20,DIM,"end")
        for k,caption in enumerate(("X по плану","Z по плану","H дна")):
            p.text(736+k*305,y+38,caption,18,DIM)
        for j,(x,z,h) in enumerate(axis):
            for k,value in enumerate([num(x,3),num(z,3),height(h)]):
                p.text(736+k*305,y+73+j*30,value,20)
        p.line(735,y+161,1736,y+161,RULE)
    p.text(736,747,"Дно "+height(WETTE_FLOOR)+" м. На западе глиняный спуск, у лотков нет посадок.",20)
    p.text(736,787,f"Глубина ручья {num(STREAM_DEPTH,3)} м по модели рынка. Расход неизвестен.",19,DIM)
    p.line(58,832,1742,832,RULE)
    p.text(61,887,"03    От жёлоба на запад по дну рва",30,INK,bold=True)
    data = list(drain())[1:-1]
    def xy(q):
        return 78+(q[0]+97)*10.8,986+(q[1]+247)*8.
    p.path([xy(q) for _,q,_,_,_ in data],WATER,7)
    for i,rec in enumerate((data[-1],data[0])):
        s,q,_,h,w = rec
        x,y = xy(q)
        p.line(x,y-20,x,y+20,SOIL,4)
        p.text(62+i*1676,1106,f"X {num(q[0],1)}    Z {num(q[1],1)}    H {height(h)}",21,WATER,"end" if i else "start",True)
    p.text(82,947,"Осока, мокрый грунт",19,MOSS,bold=True)
    p.text(1710,937,"Hadertor   /   0,80 м",19,SOIL,"end",True)
    p.text(903,1098,"←   147,42 м     /     падение 0,355 м",21,INK,"middle",True)
    p.save("waters")


if __name__ == "__main__":
    plan_plate()
    sections()
    waters()
