"""Лист с двумя ориентирами, обходом и проверкой разворота в плане."""

import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from cart_turn import ROOT, parked, neighbours, verify, swept

folder, city, output = map(Path, sys.argv[1:])
shots = folder / "shots"
goal = Image.open(ROOT / "archiv/werkstatt/konstruktor/86-vorbild.jpg").convert("RGB")
paper = Image.new("RGB", (2550, 3210), "#1d1c19")
ink = ImageDraw.Draw(paper)
ochre = "#e8b472"


def text(x, y, words, size=28, color="#eee9dc", serif=False):
    font = ImageFont.truetype("DejaVuSerif.ttf" if serif else "DejaVuSans.ttf", size)
    assert ink.textlength(words, font=font) + x < 2550, words
    ink.text((x, y), words, font=font, fill=color)


def shot(src, x, y, w, h, focus=(0.5, 0.5)):
    im = src if isinstance(src, Image.Image) else Image.open(shots / (src + ".jpg"))
    paper.paste(ImageOps.fit(im, (w, h), method=Image.Resampling.LANCZOS, centering=focus), (x, y))


def diagram(x, y, width, height):
    import shapely as sh

    route = verify(city)
    data = json.loads((ROOT / "art/haeuser/stadt.json").read_text())
    yard = next(v for v in data["yards"] if v["id"] == "yard_house_173_-2128_1")
    area = sh.Polygon(yard["polygon"][0])
    layer = Image.new("RGB", (width, height), "#34342e")
    pen = ImageDraw.Draw(layer)

    def pts(coords):
        return [((a - 8.8) * 27.3 + 93, (-b - 194.4) * 27.3) for a, b, *_ in coords]

    def outline(p, color, fill=None):
        pen.polygon(pts(p.exterior.coords), fill=fill, outline=color, width=3)

    outline(area, "#dec490", "#575446")
    for p in neighbours(city, area):
        outline(p, "#e89779", "#8a5947")
    for p in parked():
        outline(p, "#f1bc72")
    # Показаны три положения, полная огибающая рассчитана по 20 277.
    pen.line(pts(route[:, :2]), "#85b8bc", 2)
    for angle in (0, 90, 180):
        i = int(np.where(abs(route[:, 2] - route[0, 2] - angle) < 0.01)[0][0]) if angle != 180 else -1
        for _, q in swept(route[i : i + 1] if i >= 0 else route[-1:]):
            outline(q[0], "#f8f4e5")
    paper.paste(layer, (x, y))


text(33, 22, "86    От Hadertor к пекарне", 56, serif=True)
text(1734, 49, "MERGENTHEIM    /    ИЮЛЬ 1513     •     GODOT 4.8", 29, ochre)
for i, (k, name) in enumerate(
    [
        ("Wagoner", "28    Двор возчиков    /    Haus_141"),
        ("Bakehouse", "13    Дом пекаря    /    Haus_295"),
    ]
):
    x = 33 + 1250 * i
    text(x, 118, name, 39, ochre, True)
    goal_part = goal.crop((i * goal.width // 2, 0, (i + 1) * goal.width // 2, goal.height))
    shot(goal_part, x, 188, 606, 610)
    shot(k + "11", x + 619, 188, 606, 610)
    text(x, 809, "Цель ImageGen")
    text(x + 620, 809, "Улица в 11:00")
    shot(k + "Work11", x, 868, 1225, 715)
    text(x, 1596, "Четыре хомута, корыто и ясли" if not i else "Печь, лопата, вода и прилавок на подкосах")
    shot(k + "18", x, 1667, 606, 620)
    shot(
        "WagonerYard11" if not i else "BakehouseWood",
        x + 619,
        1667,
        606,
        620,
        (0.41, 0.5) if not i else (0.35, 0.5),
    )
    text(x, 2298, "Улица в 18:00")
    text(x + 619, 2298, "Боковой въезд" if not i else "Поленница в проулке")
shot("WagonerPlan", 33, 2363, 606, 492, (0.52, 0.62))
diagram(652, 2363, 606, 492)
shot("BakehouseOven", 1283, 2363, 606, 492, (0.41, 0.51))
shot("BakehouseChimney", 1902, 2363, 606, 492)
text(33, 2866, "Две стоянки в границах двора", 26)
text(652, 2866, "Дышло и путь задней оси", 26)
text(1283, 2866, "Свод и под", 26)
text(1902, 2866, "Дымоход над печью", 26)
ink.line((33, 2938, 2506, 2938), "#7e725e", 2)
text(33, 2964, "Въезд 2,8 м   /   свободно 9 м с двумя возами, 10,20 м без них", 36, ochre, True)
text(33, 3031, "Белым показаны три положения воза, охрой — места стоянки. В повороте обе стоянки пусты.")
text(
    33,
    3077,
    "Проверка 20 277 положений с дышлом дала 80 смен направления. Для обычной работы воз подают задом.",
)
text(
    33,
    3136,
    "Облик и датировки условны. У возчиков каркас 1492 года. У пекаря верх 1458 года, черепица 1512 года.",
    26,
    "#c6bda8",
)
with output.open("xb") as f:
    paper.thumbnail((2090, 2700), Image.Resampling.LANCZOS)
    paper.save(f, format="JPEG", quality=82, optimize=True)
