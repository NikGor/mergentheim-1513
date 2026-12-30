"""Листы K6. Размеры из того же обмера, что и у Blender."""

import sys
from pathlib import Path
from html import escape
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


from house import (
    HERE,
    profile,
    axes,
    origin,
    xy,
    openings,
    pairs,
    thick,
    length,
    deck,
    eave,
    peak,
    seam,
    stair_cut,
    stair_end,
)

refs = HERE.parents[1] / "archiv/quellen/steinhaus/foto"
start("K6    /    Малая Kemenate у замка", "19  VII  1513     •     ФОРМА     18", 1730)
text(54, 181, "Две аналогии", 30, brick, 1)
text(729, 181, "С юго-востока    /    Godot 4.8    /    (154,5; −41,5), глаз 1,65 м", 30, lake, 1)
for k, (pic, cap) in enumerate(
    [
        ("s4-hoherbau-2", "S4   Röttingen   /   узкий объём"),
        ("s5-ochsenfurt-1", "S5   Ochsenfurt   /   каменный крест"),
    ]
):
    ref = refs / (pic + ".jpg")
    if k == 0:
        photo(ref, 54, 213, 612, 407)
    else:
        photo(ref, 54, 719, 269.52, 407)
        doc.append(
            '<clipPath id="detail"><rect x="342" y="719" width="324" height="407"/></clipPath><g clip-path="url(#detail)">'
        )
        photo(ref, 504 - 177 * 5.5, 923 - 226 * 5.5, 1280 * 1.375, 1933 * 1.375)
        doc.append("</g>")
    text(54, 664 + k * 506, cap, 25, ink, 1)
photo(folder / "form6.jpg", 729, 213, 1518, 1012)
rect(54, 1266, 2192, 4, brick)
text(54, 1335, "Жильё орденского арендатора над лавкой", 32, ink, 1)
for j, (when, what) in enumerate(
    [
        (
            "1341",
            "Восточная часть выше нынешнего дома. Вход на уровне верхнего этажа, на юг выходит узкая щель.",
        ),
        (
            "1364",
            "С улицы открыли лавку, жильё перенесли на новый настил. Старый вход заложили, порог оставили.",
        ),
        (
            "1476",
            "Башню понизили под общую крышу. Слева от нового окна уцелел угол, справа видна прежняя щель.",
        ),
        (
            "1513",
            "Внизу работают у поднятой ставни. Стёкла в свинце только в верхних ячейках окна горницы.",
        ),
    ]
):
    text(54, 1407 + j * 60, when, 26, brick, 1)
    text(234, 1407 + j * 60, what, 25)
text(
    54,
    1684,
    "Фазы K6 — F. Фото и фрагмент, Wikimedia Commons, R.Raab CC BY-SA 4.0 и Tilman2007 CC BY-SA 3.0. Ссылки в archiv/quellen/steinhaus/QUELLEN.md.",
    20,
)
finish("18-form")

start("K6    /    От башни к лавке", "ПЛАНЫ    •    РАЗРЕЗЫ    •    ФАСАДЫ     19", 2110)
for pos, caption in [
    (54, "01   Лавка"),
    (668, "02   Жильё"),
    (1262, "03   Поперёк"),
    (1745, "04   Вдоль конька"),
]:
    text(pos, 183, caption, 28, brick, 1)
for floor in (0, 1):

    def plan(x, y):
        return 594 + floor * 606 - y * 56, 467 - x * 56

    poly([plan(*v) for v in xy], sand)
    poly([plan(*v) for v in Polygon(xy).buffer(-thick, join_style=2).exterior.coords], paper)
    for i, ops in enumerate(openings):
        for k, kind, x, w, l, h, *_ in ops:
            if l >= eave or int(l >= deck) != floor:
                continue
            a, b = [plan(*(origin[i] + axes[i] * (x + s * w / 2))[:2]) for s in (-1, 1)]
            line(a, b, brick if kind == "fill" else lake, 12)
    for z, label in [(2.27, "горница" if floor else "лавка"), (7.23, "камора" if floor else "запасы")]:
        center(*plan(-0.18 if z < 5 else 0.58, z), label, 22, ink, 1)
    for j in range(16):
        x = -1.328 + j * 0.21
        line(plan(x, pairs[4] + 0.112), plan(x, pairs[5] - 0.112), brick, 3)
    if floor:
        poly(
            [
                plan(x, y)
                for x, y in [
                    (-1.86, pairs[7] + 0.115),
                    (-0.78, pairs[7] + 0.115),
                    (-0.78, pairs[8] - 0.115),
                    (-1.86, pairs[8] - 0.115),
                ]
            ],
            lake,
        )
        center(*plan(-1.65, 5.932), "лаз", 18, lake, 1)
    else:
        line(plan(-2.51, -0.47), plan(-1.01, -0.47), brick, 8)
    center(*plan(3.92, 4.7), "С", 20, lake, 1)
text(54, 748, "Север вверху. Вход справа. Синей чертой показаны проёмы, красной — заделки.", 23)
for side, xc in [(0, 1438), (1, 1736)]:

    def loc(x, z):
        return xc + 44 * x, 714 - z * 44

    a, b = (0, 9.467) if side else (-3.453, 3.453)
    for x in (a, b - thick):
        poly([loc(x, 0), loc(x + thick, 0), loc(x + thick, eave), loc(x, eave)], sand)
    if side:
        poly([loc(a, eave), loc(a, peak), loc(b, peak), loc(b, eave)], pale)
        for t in pairs:
            line(loc(t, eave), loc(t, peak), sand, 6)
        line(loc(a, peak), loc(b, peak), brick, 6)
        line(loc(6.15, 0), loc(6.15, eave), brick, 6)
        center(*loc(6.81, 1.71), "шов", 18, brick, 1)
    else:
        line(loc(a, eave), loc(0, peak), brick, 9)
        line(loc(0, peak), loc(b, eave), brick, 9)
        line(loc(-1.33, 0), loc(stair_end, deck), brick, 6)
        line(loc(-1.33, deck), loc(-1.33, eave), brick, 5)
    for z, col in [(0, ink), (deck, lake), (eave, ink), (8.98, ink)]:
        inset = 1.76 if z == 8.98 and not side else 0
        if z == deck and not side:
            line(loc(a, z), loc(stair_cut, z), col, 6)
            line(loc(stair_end, z), loc(b, z), col, 6)
        else:
            line(loc(a + inset, z), loc(b - inset, z), col, 6)
    if not side:
        for h in [0, deck, eave, 8.98, peak]:
            text(1610, loc(0, h)[1] + 6, ("+%.2f" % h).replace(".", ","), 20, lake, 1)
text(
    54,
    809,
    "Кладка 0,81 м    •    Порог ±0,00    •    Настил +3,26    •    Затяжка +6,32…6,50    •    Ригель +8,98…9,16    •    Конёк +11,80",
    25,
    ink,
    1,
)
line((54, 852), (2246, 852), sand, 3)
for i, (x0, title) in enumerate([(252, "Восток"), (803, "Север"), (1355, "Запад"), (1914, "Юг")]):
    center(x0, 916, title, 28, brick, 1)

    def f(u, z):
        return x0 + u * 45, 1507 - z * 45

    half = length[i] / 2
    top = profile(i)
    poly([f(-half, 0), f(half, 0), *[f(u, z) for u, z in top[::-1]]], pale)
    if i % 2:
        rect(*f(-half, peak), 2 * half * 45, (peak - eave) * 45, "#b47458", ink)
    else:
        for a, b in zip(top, top[1:]):
            line(f(*a), f(*b), brick, 7)
    if i == 3:
        for j in range(13):
            w = 0.68 if j % 2 else 0.41
            rect(*f(seam - w, (j + 1) * 0.5), w * 45, 21, sand, brick, 1)
    for k, kind, x, w, l, h, *_ in openings[i]:
        rect(*f(x - w / 2, h), w * 45, (h - l) * 45, sand if kind == "fill" else lake, ink, 2)
        center(*f(x, h + 0.22), k, 23, brick, 1)
        if kind == "cross":
            line(f(x, h), f(x, l), sand, 6)
            line(f(x - w / 2, l + 1.062), f(x + w / 2, l + 1.062), sand, 6)
for i, ops in enumerate(openings):
    x = 56 + (i % 2) * 1114
    z = 1587 + (i // 2) * 218
    for j, (k, kind, c, w, l, h, year, reason) in enumerate(ops):
        y = z + 44 * j
        text(x, y, k, 24, brick, 1)
        text(x + 55, y, year, 23, ink, 1)
        text(x + 322, y, reason, 23)
        text(x + 710, y, ("низ +%.2f    верх +%.2f" % (l, h)).replace(".", ","), 21, lake)
text(
    54,
    2012,
    "Реконструкция F. Планы показывают назначение зон. На разрезе поперёк совмещены лестница и лаз в чердак.",
    24,
)
text(
    54,
    2061,
    "Отметки проёмов в метрах до установки деревянного притвора. Этаж 1364 года опирается на балки между длинными стенами.",
    23,
    lake,
)
finish("19-plan")
start("K6    /    Лавка, горница и старая башня", "РАЗБОРКА    •    GODOT 4.8     20", 2110)
text(54, 181, "Сравнение с Ochsengasse 13", 28, brick, 1)
text(1300, 181, "Устройство    /    стены отведены вправо", 27, lake, 1)
photo(folder / "pair6.jpg", 54, 208, 1198, 675)
photo(folder / "explode6.jpg", 1300, 208, 946, 1135)
for j, (num, desc) in enumerate(
    [
        ("01", "Косые торцы принимают скаты на одной отметке конька."),
        ("02", "Десять пар стоят на затяжках над двумя продольными лежнями."),
        ("03", "Под чердачным настилом лестница в каморе."),
        ("04", "Ход на жилой этаж поперёк лавки, между балками."),
        ("05", "Для разборки вынуты обрамления, ставни и заделки."),
    ]
):
    text(55, 968 + j * 66, num, 25, brick, 1)
    text(126, 968 + j * 66, desc, 25)
for i, (img, cap) in enumerate(
    [
        ("shop6", "Восток    /    входы и прилавок"),
        ("cross6", "Юг    /    угол, окно и щель"),
        ("frame6", "Этаж 1364 года под крышей 1476 года"),
    ]
):
    x = 54 + 740 * i
    text(x, 1426, cap, 26, lake, 1)
    photo(folder / (img + ".jpg"), x, 1460, 710, 472)
text(
    54,
    2018,
    "У лавки приподнята ставня на двух распорках. Верхнее окно со свинцовым переплётом получает свет при закрытых нижних створках.",
    24,
)
text(
    54,
    2067,
    "Сосед на стенде показывает масштаб. Оба дома сняты при одном освещении с материалами общей библиотеки.",
    23,
    lake,
)
finish("20-detail")
