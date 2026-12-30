"""Лист устройства. Масштаб в пикселях на метр, размеры модели в plan.py."""

import sys
import numpy as np
from plan import (
    HERE,
    xy,
    thick,
    openings,
    origins,
    axes,
    normals,
    supports,
    posts,
    stairs,
    length,
    eaves,
    profile,
    floors,
)
from html import escape
from pathlib import Path
from shapely import Polygon
from build import pointed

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


rect(0, 0, 2300, 2010, paper)
rect(0, 0, 2300, 115, ink)
text(54, 73, "K4    /    Склад сукна на Burgstraße", 48, paper, 1)
text(2240, 69, "МЕРГЕНТХАЙМ     19 VII 1513     •     УСТРОЙСТВО    /    ИГРА", 24, paper, 1, "end")

for j, name in enumerate(("01   Приёмка   ±0,00", "02   Хранение   +3,53", "03   Чердак   +6,94")):
    x = 359 + 722 * j
    y = 715
    s = 33

    def world(a, b):
        return x + s * a, y - s * b

    text(x - 286, 173, name, 30, lake, 1)
    poly([world(*v) for v in xy], sand)
    poly([world(*v) for v in Polygon(xy).buffer(-thick, join_style=2).exterior.coords], paper)
    for i, ops in enumerate(openings):
        for k, kind, u, w, l, h, date, label in ops:
            if l < 0 or (0 if l < 3.28 else 1 if l < 7 else 2) != j or kind in ("arch", "fill"):
                continue
            mid = (origins[i] + u * axes[i])[:2]
            poly(
                [
                    world(*(mid + v * axes[i, :2] + t * normals[i, :2]))
                    for v, t in [(-w / 2, 0), (w / 2, 0), (w / 2, thick), (-w / 2, thick)]
                ],
                lake,
                lake,
            )
    for b in supports:
        line(world(-6, b), world(7, b), sand, 4)
        for a in posts:
            rect(*world(a - 0.12, b + 0.12), 9, 9, ink)
    a, b, c, d = stairs
    for u in np.linspace(a, b, 19):
        line(world(u, c), world(u, d), ink, 1.3)
    for t in (c, d):
        line(world(a, t), world(b, t), ink)
    center(*world(3.55, 5.48), "лестница →", 18)
    if j < 2:
        line(world(-2.01, 0.92), world(-2.01, 4.72), lake, 4)
        line(world(-6.28, 4.72), world(-2, 4.72), lake, 4)
        center(*world(-4.33, 2.7), ("счётная", "приказчик")[j], 19)
        center(*world(3.54, 2.67), ("разбор тюков", "люк и блок")[j], 20)
        center(*world(-2.35, 7.23), ("путь во двор", "проход")[j], 19)
        center(*world(-2.75, 11.44), ("пустая тара", "сукно")[j], 21)
        center(*world(3.14, 11.44), ("упаковка", "полки")[j], 21)
        line(world(-0.1 if j == 0 else 0.99, -1.23), world(-0.1 if j == 0 else 0.99, 1.62), brick, 4)
        center(*world(0.35, -1.95), ("с улицы  ↑   0,94 м", "подъём  ↑   1,44 м")[j], 20, brick, 1)
    else:
        center(*world(-2.11, 7), "просушка", 22)
        center(*world(0.3, 11.36), "пустые рамы", 21)
        center(*world(0.25, 2.49), "место под снасти", 21)
        center(*world(0.32, -1.95), "два ряда стоек", 20, brick, 1)
line((56, 815), (2244, 815), ink, 2)
for i in range(4):
    x = 308 + 562 * i
    y = 1401
    s = 30
    w = length[i] / 2

    def face(u, z):
        return (x + s * u, y - s * z)

    profile_i = profile(i)
    text(
        x - 247,
        867,
        ("Юг  /  Burgstraße", "Восток  /  проход", "Север  /  двор", "Запад  /  щипец")[i],
        27,
        lake,
        1,
    )
    if not i % 2:
        poly(
            [
                face(-w, eaves),
                face(-w + 1.32, 16.0),
                face(w - 1.32, 16.0),
                face(w, eaves),
            ],
            "#bc8267",
        )
    poly([face(-w, -0.4), *map(lambda p: face(*p), profile_i), face(w, -0.4)], pale)
    for h in (3.28, eaves):
        line(face(-w, h), face(w, h), "#a6947b")
    line(face(-w - 0.45, 0), face(w + 0.45, 0), ink, 3)
    for j, (k, kind, u, width, l, h, date, label) in enumerate(openings[i]):
        col = brick if kind in ("fill", "arch") else lake
        if kind == "arch":
            poly([face(*p) for p in pointed(u, width, l, h, 0.216)[0]], "#d29370", brick, 3)
        else:
            rect(*face(u - width / 2, h), width * s, (h - l) * s, "#d29370" if col == brick else ink, col)
            if kind == "pair":
                rect(*face(u - 0.072, h), 0.144 * s, (h - l) * s, pale)
            if kind == "hatch":
                rect(*face(u - 0.13, 6.26), 0.26 * s, 0.28 * s, ink)
                line(face(u, 6), face(u, 4.14), sand, 2)
        dx = {"A": -33, "B": 14, "H": -17, "U": -9, "V": 9}.get(k, 0)
        center(x + s * u + dx, y - s * h - 8 if k != "B" else y - s * l + 17, k, 18, col, 1)
        z = 1459 + 29 * j
        text(x - 245, z, k, 20, col, 1)
        text(x - 208, z, date, 19, col, 1)
        text(x - 50, z, label, 19)
line((56, 1734), (2244, 1734), ink, 2)
for j in range(2):
    x = 259 + j * 716
    y = 1974
    s = 12

    def sec(u, z):
        return x + u * s, y - z * s

    if not j:
        poly([sec(-7, 0), sec(-7, 7.13), sec(0.2, 16), sec(7.4, 7.13), sec(7.4, 0)], paper)
        for t in (-2.28, 2.56):
            line(sec(t, 0), sec(t, 10.66), lake, 4)
        line(sec(-4.1, 10.66), sec(4.5, 10.66), lake, 3)
        line(sec(-8.68, 6.12), sec(-5.66, 6.12), brick, 4)
        line(sec(-8.45, 6.12), sec(-8.45, 3.8), brick, 2)
    else:
        poly([sec(-7.6, 0), sec(-7.6, 16.0), sec(7.6, 16.0), sec(7.6, 0)], paper)
        for t in posts:
            line(sec(t, 0), sec(t, 10.66), lake, 4)
        line(sec(-7.6, 10.66), sec(7.6, 10.66), lake, 4)
    for h in floors:
        line(sec(-7, h), sec(7.4, h), ink, 3)
    text(x + 140, 1806, ("Поперёк  /  Ю → С", "Вдоль  /  З → В")[j], 24, lake, 1)
    text(x + 140, 1852, ("Ригель  +10,66", "Конёк  +16,00")[j], 21)
    text(x + 140, 1890, ("Верх стены  +7,13", "Стена  0,91 м")[j], 21)
    text(x + 140, 1928, ("Блок  +5,75", "Лента  до −1,56")[j], 21)
text(1535, 1806, "Следы переделок", 24, brick, 1)
text(1535, 1853, "A, C   Лавка закрыта, улицу подняли на 0,40 м.", 21)
text(1535, 1892, "J        При смене крыши перенесли блок.", 21)
text(1535, 1931, "Контур C   •   Устройство, проёмы и даты F", 21, lake, 1)
text(1535, 1969, "Метки высот в метрах от нынешнего порога.", 19)
doc.append("</svg>")
(Path(sys.argv[1]) / "plan.svg").write_text("\n".join(doc))

# Два монтажных листа. Исходные снимки и кадры остаются без цветокоррекции.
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


start("K4    /    Склад сукна на Burgstraße", "19 VII 1513     •     ДНЕВНОЙ СВЕТ     07", 1540)
text(52, 179, "Цель для следов    /    image_gen", 30, lake, 1)
text(1168, 179, "Повтор с той же точки    /    Godot 4.8", 30, lake, 1)
for i, name in enumerate(("goal", "street")):
    photo(folder / (name + ".jpg"), 52 + i * 1116, 205, 1080, 702)
for i, caption in enumerate(("LOD0    /    14 868", "LOD1    /    1 238", "LOD2    /    270")):
    x = 52 + i * 742
    photo(folder / f"lod{i}.jpg", x, 969, 704, 468)
    text(x, 1485, caption, 28, brick, 1)
text(52, 947, "Все три уровня с 33 м   •   дом 13 справа   •   сравнение при неподвижной камере", 22)
finish("spiel")
