"""Листы K5. Размеры из того же обмера, что и у Blender."""

import sys
from pathlib import Path
from html import escape
import numpy as np
from shapely import Polygon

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
from house import (
    HERE,
    openings,
    profile,
    xy,
    origin,
    axes,
    length,
    thick,
    eave,
    peak,
    deck,
    pairs,
    pockets,
    arc,
)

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


start("K5    /    Steinhaus за погостом", "19  VII  1513     •     ФОРМА     13", 1730)
text(54, 181, "Образцы кладки", 30, brick, 1)
text(729, 181, "С погоста к восточному щипцу    /    Godot 4.8", 30, lake, 1)
for k, (pic, cap) in enumerate(
    [
        ("s1-pfruende-1", "S1   Alte Pfründe   /   закладка"),
        ("x3-besigheim-1", "X3   Besigheim   /   каменный щипец"),
    ]
):
    photo(refs / (pic + ".jpg"), 54, 213 + 506 * k, 612, 407)
    text(54, 664 + k * 506, cap, 25, ink, 1)
photo(folder / "form5.jpg", 729, 213, 1518, 1012)
rect(54, 1266, 2192, 4, brick)
text(54, 1334, "Один жилой этаж и чердак", 32, ink, 1)
for j, (when, what) in enumerate(
    [
        ("1347", "Прежнюю дверь на высоте 2,68 м закрыли бутом. В сени теперь входят с земли."),
        ("1389", "Пол подняли до 3,18 м. Пять старых гнёзд под балками забили камнем и боем черепицы."),
        ("1469", "В северной арке оставили малое окно подклета. Новый конёк идёт в одном уровне."),
        ("1491", "У входа заменили порог. Створка в 112 мм за лицом стены."),
    ]
):
    text(55, 1399 + j * 51, when, 26, brick, 1)
    text(185, 1399 + j * 51, what, 26)
text(
    54,
    1634,
    "H06, с. 396   •   Упоминание дома в 1322 году — A. Участок — C, проёмы и годы переделок — F. Точка (−27,5; −103,5), глаз 1,65 м.",
    23,
    lake,
    1,
)
text(
    54,
    1684,
    "Фото Tilman2007, Wikimedia Commons, S1 CC BY-SA 3.0 и X3 CC BY-SA 4.0. Ссылки в archiv/quellen/steinhaus/QUELLEN.md.",
    20,
)
finish("13-form")

start("K5    /    Дом с бывшим верхним входом", "ОБМЕР    •    МЕТРЫ     14", 1990)
for x, msg in [(58, "01   Жильё   /   север вверху"), (965, "02   Поперёк"), (1455, "03   Вдоль конька")]:
    text(x, 191, msg, 28, brick, 1)


def plan(x, y):
    return 867 - y * 56, 470 - x * 56


poly([plan(*v) for v in xy], sand)
poly([plan(*v) for v in Polygon(xy).buffer(-thick, join_style=2).exterior.coords], paper)
for i, ops in enumerate(openings):
    for k, kind, x, w, l, h, *_ in ops:
        if l > 2 or k == "J":
            continue
        a, b = [plan(*(origin[i] + axes[i] * (x + s * w / 2))[:2]) for s in (-1, 1)]
        line(a, b, lake, 13)
for y, cap in [(2.28, "сени"), (6.7, "общая комната"), (10.98, "камора")]:
    center(*plan(0.44, y), cap, 22, ink, 1)
for y in [4.1, 9.17]:
    line(plan(-2.41, y), plan(2.07, y), sand, 2)
poly([plan(x, y) for x, y in [(-1.92, 1.55), (-0.77, 1.55), (-0.77, 2.18), (-1.92, 2.18)]], brick)
text(567, 585, "лаз", 22, brick, 1)
line((625, 578), plan(-1.21, 2.19), brick, 2)
text(60, 743, "Стены 0,84 м    •    Торцы 6,72 и 6,12 м    •    Длинные стены 13,70 и 13,32 м", 22, ink)
for side, x0, y0, scale in [(0, 1135, 690, 49), (1, 1471, 690, 49)]:

    def loc(x, z):
        return x0 + x * scale, y0 - z * scale

    a, b = (-3.23, 3.23) if not side else (0, 13.52)
    for x in (a, b - thick):
        poly([loc(x, 0), loc(x + thick, 0), loc(x + thick, eave), loc(x, eave)], sand)
    if side:
        line(loc(a, peak), loc(b, peak), brick, 6)
        for t in pairs:
            line(loc(t, 4.14), loc(t, 8.65), sand, 5)
    else:
        line(loc(a, eave), loc(0, peak), brick, 9)
        line(loc(0, peak), loc(b, eave), brick, 9)
    for z, col in [(0, ink), (deck, lake), (eave, ink), (6.24, ink)]:
        inset = 1.65 if z == 6.24 and not side else 0
        line(loc(a + inset, z), loc(b - inset, z), col, 7)
    if not side:
        for h in [0, deck, eave, 6.24, peak]:
            text(1320, loc(0, h)[1] + 7, ("+%.2f" % h).replace(".", ","), 21, lake, 1)
    else:
        line(loc(0.84, 2.68), loc(12.68, 2.68), brick, 2)
        text(1642, 639, "старый настил  +2,68", 23, brick)
        text(1594, 525, "настил 1389 года  +3,18", 23, lake, 1)
text(964, 743, "Затяжки на +4,14 м. Пятки 15 пар на +4,32 м. Два угла ската по щипцам.", 22)
line((54, 805), (2246, 805), sand, 3)
for i, (x0, w, title) in enumerate(
    [(244, 388, "Восток"), (798, 700, "Север"), (1349, 390, "Запад"), (1898, 701, "Юг")]
):
    center(x0, 881, title, 28, brick, 1)

    def f(u, z):
        return (x0 + u * 46, 1347 - z * 46)

    half = length[i] / 2
    top = profile(i)
    poly([f(-half, 0), f(half, 0), *[f(u, z) for u, z in top[::-1]]], pale)
    if i % 2:
        rect(*f(-half, peak), 2 * half * 46, (peak - eave) * 46, "#b47458", ink)
    else:
        for a, b in zip(top, top[1:]):
            line(f(*a), f(*b), brick, 7)
    for op in openings[i]:
        k, kind, x, wid, l, h, *_ = op
        if k == "J":
            poly([f(*q) for q in arc(op)], sand)
        else:
            rect(*f(x - wid / 2, h), wid * 46, (h - l) * 46, sand if k == "A" else lake, ink, 2)
        center(*f(x, h + 0.22 if k != "K" else 0.23), k, 23, brick, 1)
    if i == 0:
        for x in pockets:
            rect(*f(x - 0.125, 2.66), 11, 11, brick)
for i, ops in enumerate(openings):
    x = 56 + (i % 2) * 1114
    z = 1427 + (i // 2) * 231
    for j, (k, kind, c, w, l, h, year, reason) in enumerate(ops):
        y = z + 44 * j
        text(x, y, k, 24, brick, 1)
        text(x + 55, y, year, 23, ink, 1)
        text(x + 322, y, reason, 23)
        text(x + 725, y, ("низ +%.2f    верх +%.2f" % (l, h)).replace(".", ","), 21, lake)
text(
    54,
    1918,
    "План показывает назначение зон. Перегородки и мебель условны. В таблице даны каменные проёмы до установки упоров.",
    24,
    ink,
)
text(
    54,
    1960,
    "Заполнения датированы по гипотезе F. Буква K внутри арки J обозначает окно, оставленное в 1469 году.",
    22,
    lake,
)
finish("14-plan")

start("K5    /    Два щипца и перекрытие", "РАЗБОРКА    •    GODOT 4.8     15", 1990)
text(54, 179, "Сравнение с Ochsengasse 13", 28, brick, 1)
text(1395, 179, "Сняты обе закладки", 28, lake, 1)
photo(folder / "pair5.jpg", 54, 207, 1298, 731)
photo(folder / "explode5.jpg", 1395, 207, 849, 1051)
for i, (cap, body) in enumerate(
    [
        ("01", "Кровля по длине участка меняет уклон."),
        ("02", "Ригели удерживают пары ног на затяжках."),
        ("03", "Под затяжками две продольные обвязки."),
        ("04", "Лестница из сеней проходит между балками."),
        ("05", "Стены несут перекрытие и крышу."),
    ]
):
    text(54, 997 + 53 * i, cap, 25, brick, 1)
    text(124, 997 + 53 * i, body, 25, ink)
for i, (name, cap) in enumerate(
    [
        ("east5", "Восток    /    прежний уровень"),
        ("arc5", "Север    /    малое окно"),
        ("rear5", "Юго-запад    /    двор"),
    ]
):
    x = 54 + 740 * i
    text(x, 1354, cap, 26, lake, 1)
    photo(folder / (name + ".jpg"), x, 1385, 710, 472)
text(
    54,
    1934,
    "Постановка на стенде. Дом 13 показан для масштаба. Вторая половина июля 1513 года, материалы общей библиотеки.",
    23,
)
finish("15-detail")
