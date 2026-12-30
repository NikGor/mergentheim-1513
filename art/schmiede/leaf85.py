"""Один лист двух приёмок. Снимки Godot без ретуши, вместе с целью и аналогиями."""

from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

shots = Path(sys.argv[1]) / "shots"
to = Path(sys.argv[2])
source = Path("archiv/quellen/schmiede")
goal = Path("archiv/werkstatt/konstruktor/85-vorbild.jpg")
page = Image.new("RGB", (2860, 3860), "#1c1c19")
draw = ImageDraw.Draw(page)


def label(x, y, text, size=27, color="#eae7dd", font="DejaVuSans"):
    draw.text((x, y), text, font=ImageFont.truetype(font + ".ttf", size), fill=color)


def scene(path, x, y, w, h, title, focus=(0.5, 0.5)):
    with Image.open(path if isinstance(path, Path) else shots / (path + ".jpg")) as image:
        page.paste(ImageOps.fit(image, (w, h), method=Image.Resampling.LANCZOS, centering=focus), (x, y))
    label(x, y + h + 9, title)


label(39, 23, "85     Кузница Конрада и колёсник", 57, "#fbf2df", "DejaVuSerif")
label(1983, 51, "MERGENTHEIM   /   ИЮЛЬ 1513     •     МЕСТА 03, 04", 28, "#dfa975")
for i, (key, name) in enumerate([("Smithy", "Кузница"), ("Wright", "Колёсник")]):
    x = 40 + 1398 * i
    for j, time in enumerate(["11", "18"]):
        scene(key + time, x + j * 696, 122, 684, 626, name + "   /   " + time + ":00", (0.5, 0.6))
    scene(
        key + "Work11",
        x,
        831,
        1034,
        728,
        "Горн, колода, обод на крюке" if not i else "Колесо на станке, спицы на козлах",
    )
    ref, tag = [("046_r", "46r"), ("026_v", "26v")][i]
    scene(source / ("Mendel_I_" + ref + ".jpg"), x + 1047, 831, 335, 462, "Mendel I   /   " + tag)
    scene(key + ("Mouth" if not i else "Hub"), x + 1047, 1353, 335, 206, "Устье" if not i else "Ступица")
    scene(key + "Arch", x, 1645, 684, 478, "С улицы   /   2,80 м")
    scene(key + "Lane", x + 696, 1645, 684, 478, "Обратно к улице")
    scene(
        key + "Court",
        x,
        2207,
        1380,
        767,
        "Двор кузницы   /   два выхода" if not i else "Двор колёсника   /   поворот после ворот",
        (0.5, 0.71),
    )
for i, (path, name) in enumerate(
    [
        ("CrossBefore", "Перекрёсток у кузницы   /   было"),
        ("CrossAfter", "Стало"),
        ("CrossEastBefore", "У колёсника   /   было"),
        ("CrossEastAfter", "Стало"),
    ]
):
    scene(path, 40 + 696 * i, 3050, 684, 390, name)
scene(goal, 40, 3528, 560, 280, "Цель ImageGen")
scene("CornerAfter", 625, 3528, 530, 280, "Оба участка с юга")
label(1220, 3552, "Территория ремесла", 39, "#dfa975", "DejaVuSerif")
label(1220, 3626, "Кузница   /   каркас 1400, черепица 1458.  Колёсник   /   каркас и кровля 1351.", 30)
label(1220, 3684, "Даты по игровой ведомости. Форма горна и станка по аналогии с Нюрнбергом.", 30)
label(1220, 3742, "Godot 4.8   ·   Солнце 11:00 и 18:00   ·   Проба замены Haus_105 и Haus_107.", 30)
label(
    1220,
    3800,
    "Нюрнберг, Stadtbibliothek, Amb. 317.2°, около 1425. Оба листа в общественном достоянии.",
    24,
    "#bdb7aa",
)
with to.open("xb") as f:
    page.save(f, format="JPEG", quality=90, subsampling=0)
