"""Листы К1. Размеры из того же обмера, что и у Blender."""

import sys
from pathlib import Path
from html import escape
import numpy as np
from shapely import Polygon
from barn import (
    HERE,
    xy,
    openings,
    origin,
    axes,
    normals,
    post_x,
    support,
    arc,
    length,
    eave,
    joint,
    peak,
    crown,
    pair,
)

paper = "#f7f4eb"
ink = "#263337"
brick = "#9f482d"
lake = "#236263"
sand = "#d6c6ab"
pale = "#eae1cf"
doc = ['<svg xmlns="http://www.w3.org/2000/svg" width="2300" height="2010">']


def poly(points, col=ink, stroke=ink, sw=2):
    line = " ".join("%.2f,%.2f" % tuple(p) for p in points)
    doc.append(f'<polygon points="{line}" fill="{col}" stroke="{stroke}" stroke-width="{sw}"/>')


def line(a, b, col=ink, w=2):
    doc.append(f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke="{col}" stroke-width="{w}"/>')


def rect(x, y, w, h, col, stroke="none", sw=2):
    poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], col, stroke, sw)


def text(x, y, msg, sz=22, col=ink, bold=0, anchor="start"):
    doc.append(
        f'<text font-family="DejaVu Sans" x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{700 if bold else 400}" font-size="{sz}" fill="{col}">{escape(str(msg))}</text>'
    )


def center(x, y, msg, sz=21, col=ink, bold=0):
    text(x, y, msg, sz, col, bold, "middle")


folder = Path(sys.argv[1]).resolve()
refs = HERE.parents[1] / "archiv/quellen/steinhaus/foto"


def photo(src, x, y, w, h):
    doc.append(
        f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" xlink:href="{src.as_uri()}"/>'
    )


def start(title, tag, height):
    doc.clear()
    doc.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2300" height="{height}">'
    )
    rect(0, 0, 2300, height, paper)
    rect(0, 0, 2300, 115, ink)
    text(54, 73, title, 45, paper, 1)
    text(2240, 69, tag, 23, paper, 1, "end")


def finish(name):
    doc.append("</svg>")
    (folder / (name + ".svg")).write_text("\n".join(doc))


start("K1    /    Амбар госпиталя на Öde Burg", "19 VII 1513     •     УСТРОЙСТВО     08", 1880)
for j in range(2):
    cx = 331 + 638 * j

    def plan(x, y):
        return cx + x * 38, 769 - y * 38

    text(cx - 263, 178, ("01    Ток   ±0,00", "02    Сеновал   +5,70")[j], 29, lake, 1)
    poly([plan(*v) for v in xy], sand)
    poly(
        [plan(*v) for v in Polygon(xy).buffer(-(0.88 if j else 0.96), join_style=2).exterior.coords],
        paper,
    )
    if not j:
        rect(*plan(-1.59, 12.5), 3.18 * 38, 11.56 * 38, pale)
        for t in [-1.59, 1.59]:
            line(plan(t, 0.96), plan(t, 12.54), sand)
        line(plan(0, -1), plan(0, 7.37), lake, 4)
        poly([plan(-0.22, 7), plan(0, 7.61), plan(0.22, 7)], lake, lake)
        center(*plan(0, 9.98), "ток", 25, ink, 1)
        center(*plan(0, 8.99), "3,18 м", 21)
        center(*plan(-3.17, 10.46), "сено", 24, lake, 1)
        center(*plan(3.12, 10.46), "зерно", 24, lake, 1)
        for u in (-3.16, 3.12):
            center(*plan(u, 9.62), "+0,18", 19)
        center(*plan(0, -1.7), "воз  ↑  2,40 × 2,35 м", 21, lake, 1)
    else:
        center(*plan(0.12, 10.83), "сено под скатами", 23, lake, 1)
        line(plan(-7, 5.72), plan(-3.84, 5.72), brick, 6)
        center(*plan(1.34, 5.61), "← балка подъёма", 21, brick, 1)
        center(*plan(-0.02, -1.7), "13 стропильных пар", 21, lake, 1)
    for i, ops in enumerate(openings):
        for k, kind, u, w, l, h, *_ in ops:
            if j != int(l >= 5.4):
                continue
            mid = (origin[i] + axes[i] * u)[:2]
            col = brick if kind in ("arch", "slit") else lake
            poly(
                [
                    plan(*(mid + x * axes[i, :2] + d * normals[i, :2]))
                    for x, d in [(-w / 2, 0), (w / 2, 0), (w / 2, 0.94), (-w / 2, 0.94)]
                ],
                col,
                col,
            )
            center(
                *plan(
                    *(
                        mid
                        - normals[i, :2] * 0.49
                        + [0.43 if k == "B" else 0, 0.19 if k == "K" else -0.17]
                    )
                ),
                k,
                20,
                col,
                1,
            )
    for y in support:
        line(plan(-5.4, y), plan(5.15, y), sand, 6)
        for x in post_x:
            rect(*plan(x - 0.14, y + 0.14), 11, 11, ink)
    rect(*plan(-3.04, 7.53), 39, 40, pale, ink)
    for y in np.linspace(6.6, 7.4, 5):
        line(plan(-3.04, y), plan(-2.01, y))
    center(*plan(2.07, 6.91), "← лестница", 20)
    center(*plan(0, 14.17), "С ↑", 21, lake, 1)
for j in range(2):
    x = 1554
    y = 490 + j * 355
    s = 22.3

    def sec(a, z):
        return x + a * s, y - z * s

    text(1321, y - 304, ("Поперёк конька    /    Ю → С", "Вдоль конька    /    З → В")[j], 27, lake, 1)
    w = 5.56 if j else 6.96
    if not j:
        poly([sec(-w, 0), sec(-w, eave), sec(0, peak), sec(w, eave), sec(w, 0)], pale)
        line(sec(-3.1, 9.03), sec(3.1, 9.03), lake, 5)
    else:
        poly([sec(-w, 0), sec(-w, peak), sec(w, peak), sec(w, 0)], pale)
        line(sec(-w, 9.03), sec(w, 9.03), lake, 5)
    for a in post_x if j else [v - w for v in support]:
        line(sec(a, 0.18), sec(a, 9.03), ink, 5)
        for side in (-1, 1):
            line(sec(a, 4.14), sec(a + side * 0.9, 5.12), ink, 3)
    for h in [3.7, 5.7]:
        line(sec(-w, h), sec(w, h), brick if h == 3.7 else ink, 3)
    for h, caption in [
        (0, "ток  ±0,00"),
        (3.7, "шов  +3,70"),
        (5.7, "настил  +5,70"),
        (9.03, "ригель  +9,03"),
        (12.54, "конёк  +12,54"),
    ]:
        line(sec(w, h), (1779, y - h * s), sand)
        text(1796, y - h * s + 7, caption, 22, ink)
line((52, 901), (2248, 901), ink, 2)
for i in range(4):
    x = 314 + i * 554
    y = 1450
    s = 33
    w = length[i] / 2

    def face(a, h):
        return x + s * a, y - s * h

    center(x, 966, ("Юг   /   двор", "Восток", "Север   /   сад", "Запад   /   подъём")[i], 27, lake, 1)
    if i % 2:
        poly([face(-w, eave), face(crown(i), peak), face(w, eave)], pale)
    else:
        poly([face(-w, eave), face(-w + 0.16, peak), face(w - 0.16, peak), face(w, eave)], "#bf856c")
    rect(*face(-w, eave), length[i] * s, eave * s, pale, ink)
    line(face(-w, joint), face(w, joint), brick, 3)
    line(face(-w - 0.45, 0), face(w + 0.45, 0), ink, 3)
    for j, (key, kind, u, width, l, h, date, label) in enumerate(openings[i]):
        col = brick if kind in ("arch", "slit") else lake
        if kind == "arch":
            poly([face(*v) for v in arc(u, width, l, h, 0)], "#d29370", brick, 3)
            h += width * 0.866
        else:
            rect(*face(u - width / 2, h), width * s, s * (h - l), col)
            if kind == "gate":
                line(face(u, l), face(u, h), paper)
        center(x + s * u, y - s * h - (26 if key == "D" else 9), key, 20, col, 1)
        yy = 1510 + j * 40
        text(x - 242, yy, key, 21, col, 1)
        text(x - 208, yy, date, 19, col, 1)
        text(x - 53, yy, label, 19)
text(67, 1678, "Четыре следа бурга", 26, brick, 1)
text(
    67,
    1723,
    "A    Порог прежнего входа на 65 см выше тока.      D    Арку заложили перед подсыпкой сада.",
    22,
)
text(
    67,
    1764,
    "E · F    Вместо двух щелей оставили три продуха.     По периметру стена отступает на 4 см.",
    22,
)
line((52, 1802), (2248, 1802), ink)
text(55, 1850, "Контур C    •    Фазы и назначение F    •    Отметки от порога ворот, м", 23, lake, 1)
text(2240, 1850, "11,32 × 13,14–14,70 м     /     толщина стен 0,96 и 0,84 м", 22, ink, 0, "end")
finish("plan")

start("K1    /    Амбар госпиталя на Öde Burg", "19 VII 1513     •     ЛИСТ ФОРМЫ     09", 1570)
text(52, 176, "Образцы    /    C", 29, lake, 1)
text(645, 176, "Со двора госпиталя    /    F", 29, lake, 1)
text(2246, 175, "Godot 4.8     •     глаза 1,65 м     •     угол по вертикали 58°", 23, ink, 0, "end")
for j, (path, label, credit) in enumerate(
    [
        ("s2-hirtengasse19-1", "S2    Rothenburg   /   ворота", "CC BY 3.0"),
        ("s1-pfruende-1", "S1    Rothenburg   /   закладка", "CC BY-SA 3.0"),
        ("x3-besigheim-1", "Besigheim   /   каменный щипец", "CC BY-SA 4.0"),
    ]
):
    z = 212 + 445 * j
    photo(refs / (path + ".jpg"), 52, z, 537, 357)
    text(52, z + 387, label, 24, ink, 1)
    text(52, z + 414, "Tilman2007    ·    " + credit, 19, lake)
photo(folder / "south.jpg", 645, 212, 1597, 1065)
for j, (date, line1, line2) in enumerate(
    [
        ("ок. 1290", "Высокий вход в бург.", "Порог ещё на старой отметке."),
        ("1429", "Грунт срезали для въезда.", "Старую дверь заложили бутом."),
        ("1498", "У ворот сменили порог", "и восточную створку."),
    ]
):
    x = 645 + j * 539
    line((x, 1321), (x + 513, 1321), brick, 3)
    text(x, 1380, date, 35, brick, 1)
    text(x, 1436, line1, 24)
    text(x, 1476, line2, 24)
finish("form")

start("K1    /    От тока до конька", "БИБЛИОТЕКА ПРОЕКТА     •     GODOT 4.8     10", 1770)
text(55, 174, "Слева амбар, справа Ochsengasse 13    /    стенд", 28, lake, 1)
text(1488, 174, "Разборка по высоте", 28, lake, 1)
photo(folder / "pair.jpg", 52, 208, 1372, 772)
photo(folder / "explode.jpg", 1452, 202, 795, 1193)
for j, (name, cap, sub) in enumerate(
    [
        ("west", "Западный щипец", "Две щели, три продуха и люк 1489 года."),
        ("north", "Северная стена", "Закладка арки перед подсыпкой сада."),
    ]
):
    x = 53 + j * 700
    photo(folder / (name + ".jpg"), x, 1021, 671, 447)
    text(x, 1527, cap, 27, brick, 1)
    text(x, 1572, sub, 23)
text(1486, 1456, "Две линии опор", 27, brick, 1)
text(1486, 1502, "Стойки по сторонам тока несут прогоны.", 23)
text(1486, 1542, "На затяжках лежит настил. Выше стоят", 23)
text(1486, 1582, "рамы под ригелями стропильных пар.", 23)
line((52, 1630), (2246, 1630), ink)
text(
    55,
    1702,
    "Проба формы   /   12 498 треугольников   /   кадры из одной сцены с дневным светом",
    28,
    lake,
    1,
)
finish("detail")
