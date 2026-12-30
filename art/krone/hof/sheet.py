"""Лист с видами Godot и план со следами задней оси и двумя разрезами."""

from route import *
from PIL import Image, ImageDraw, ImageFont, ImageOps

out = Path(sys.argv[1])
dark = "#253738"
paper = "#faf7ef"
ink = "#784b2a"


def label(x, y, msg, n=24, c=ink):
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)
    d.text((x, y), msg, font=font, fill=c)


def save(filename):
    for q in range(94, 71, -3):
        path = out / filename
        board.save(path, quality=q, optimize=True)
        if path.stat().st_size < 566000:
            break


if "tone" in sys.argv:
    board = Image.new("RGB", (1488, 1510), paper)
    d = ImageDraw.Draw(board)
    d.rectangle((0, 0, board.width, 92), dark)
    label(32, 20, "10a    /    «Корона»     ·     Дуб галереи", 39, paper)
    label(1050, 32, "19 VII 1513     /     18:00     ·     F", 23, paper)
    for j, (key, title) in enumerate((
        ("before-court", "До     /     Галерея 1501 года со стороны двора"),
        ("court", "После     /     Серые грани на свету, бурые под свесом, одна доска 1512 года"),
    )):
        y = 110 + 679 * j
        label(32, y, title, 26)
        frame = Image.open(out / (key + ".jpg"))
        assert frame.size == (1920, 1080)
        board.paste(frame.crop((214, 372, 1638, 996)), (32, y + 40))
    label(32, 1463, "Godot 4.8     /     Два снимка из одной точки при одном свете     ·     Над галереей каркас 1394 года", 21, dark)
    save("10a-hof.jpg")
    sys.exit(0)


if "final" in sys.argv:
    board = Image.new("RGB", (2160, 2024), paper)
    d = ImageDraw.Draw(board)
    d.rectangle((0, 0, 2160, 96), dark)
    label(36, 21, "10    /    «Корона»     ·     Двор и галерея", 40, paper)
    label(1578, 32, "МЕРГЕНТХАЙМ     /     19 VII 1513     ·     F", 23, paper)
    for j, (key, title) in enumerate(
        [
            ("track", "01    Сквозь ворота с рынка     ·     11:00"),
            ("court", "02    К комнатам над проездом     ·     18:00"),
            ("high", "03    С галереи вниз     ·     настил +3,68 м"),
            ("pitch", "04    Пять мест, два воза     ·     дранка, 32°"),
            ("tread", "05    Марш     ·     затёртые ступени и тетивы"),
            ("water", "06    Колода и натоптанная земля"),
        ]
    ):
        x, y = 36 + 1056 * (j % 2), 121 + 624 * (j // 2)
        label(x, y, title, 26)
        board.paste(ImageOps.fit(Image.open(out / (key + ".jpg")), (1032, 565)), (x, y + 41))
    label(
        36,
        1991,
        "Godot 4.8     /     На копии города     ·     Каркас 1394 года     ·     Галерея 1501 года     ·     Кровля хода из досок внахлёст",
        20,
        dark,
    )
    save("10-hof.jpg")
    board = Image.new("RGB", (1584, 1509), paper)
    d = ImageDraw.Draw(board)
    for j, (k, msg) in enumerate(
        [
            ("entry", "Отбойники, скобы и врубки со двора"),
            ("rail", "Верхний ход и примыкание досок к стене"),
            ("manger", "Коновязь, ясли, сухой настил соломы"),
            ("stable", "Места под одним коньком"),
            ("skillet", "Южная стена Skillet у грядок"),
            ("north", "Северная стена Rein со стороны прохода"),
        ]
    ):
        x, y = 18 + j % 2 * 782, 14 + j // 2 * 500
        label(x, y, msg, 22)
        board.paste(ImageOps.fit(Image.open(out / (k + ".jpg")), (763, 430)), (x, y + 37))
    save("details.jpg")
else:
    board = Image.new("RGB", (1936, 2017), paper)
    d = ImageDraw.Draw(board)
    d.rectangle((0, 0, 1936, 91), dark)
    label(35, 21, "09    /    «Корона»     ·     От рынка во двор", 38, paper)
    label(1444, 30, "19  VII  1513     /     ФОРМА     F", 24, paper)
    for j, (key, title) in enumerate(
        [
            ("arch", "01    Из-под арки к возам"),
            ("court", "02    Путь к комнатам над проездом"),
            ("overview", "03    Пять мест у северной ограды"),
            ("stable", "04    Возы во втором и четвёртом пролётах"),
            ("frame", "05    Стойки, прогоны, лаги, верхняя рама"),
            ("explode", "06    Настил, марш с оградой, навес"),
        ]
    ):
        x = 32 + 944 * (j % 2)
        y = 109 + 623 * (j // 2)
        label(x, y, title, 24)
        board.paste(ImageOps.fit(Image.open(out / (key + ".jpg")), (928, 570)), (x, y + 40))
    label(
        32,
        1980,
        "Godot 4.8     /     Проба без отделки     ·     Уровень галереи +3,68 м     ·     Порог двора +0,126 м     ·     Вынос хода 1,56 м",
        20,
        dark,
    )
    save("9-hof.jpg")
board = Image.new("RGB", (1568, 960), paper)
d = ImageDraw.Draw(board)
label(36, 21, "Двор «Короны»     /     План и два разреза    ·    м    ·    F", 31, dark)


def project(x, z):
    return (42 + 27 * (x - 14), 114 + 27 * (z - 26))


def area(poly, colour):
    d.polygon([project(x, z) for x, z in list(poly.exterior.coords)], fill=colour, outline=dark, width=2)


area(PLOT, "#e7dfc8")
for b in i.CITY["buildings"]:
    if b["trade"] in ("inn_crown", "groom", "cook") and 12 < b["plot"][0] < 28 and 28 < b["plot"][1] < 56:
        area(sh.Polygon(b["outline"]), "#cac5b4")
area(rect(-4.52, 4.52, 0, LIP), "#b89463")
area(rect(*STAIR, LIP, LIP + RUN), "#b89463")
for j in range(21):
    v = LIP + j * RUN / 20
    d.line([project(*plan(u, v)) for u in STAIR], fill=ink, width=2)
for b in BAYS:
    area(b, "#b8c5bd" if round(b.centroid.x) in PARKED else "#f8f6ea")
for x, (start, angle) in MOVES.items():
    path = list(poses(x, start, angle))
    d.line([project(a, b) for a, b, *_ in path], fill="#7c4c34", width=3)
    label(*project(x - 0.38, 29.24), str(x), 18, dark)
for x, z, name in [
    (17, 31, "Skillet"),
    (17, 45, "Корона"),
    (17, 52, "Rein"),
    (33, 27.6, "Места по X"),
    (37.1, 46.6, "Вода"),
]:
    label(*project(x, z), name, 19, dark)
label(404, 873, "Линии показывают путь задней оси. Север вверху.", 18)
label(404, 911, "Ширина воза 2,06 м. Между осями 2,24 м. Руль до 20°.", 17, dark)
for j in range(2):
    x = 1018
    y = 443 + 420 * j
    label(982, y - 375, ["А    Лестница вдоль марша", "Б    Навес поперёк стоянки"][j], 23)

    def line(a, b, h, t, w=6, c=ink):
        d.line([(x + 49 * a, y - 49 * h), (x + 49 * b, y - 49 * t)], fill=c, width=w)

    line(-0.3, 9, 0.126, 0.126, 3, dark)
    if not j:
        line(0, 0, 0, 6.81, 13, dark)
        line(0, 1.56, 3.68, 3.68, 10)
        line(0.97, 0.97, 0.126, 3.54, 10)
        line(1.45, 1.45, 3.68, 6.19, 6)
        line(0, 1.9, 6.73, 6.06, 7)
        line(1.56, 6.84, 3.68, 0.126, 6)
        line(1.56, 6.84, 4.63, 1.076, 4)
        label(1156, 150, "+6,06  край навеса", 19, dark)
        label(1134, 221, "+3,68  настил", 19, dark)
        label(1161, 447, "5,28  по земле", 19)
    else:
        line(0, 3.11, 2.85, 4.84, 9)
        line(3.11, 6.22, 4.84, 2.85, 9)
        line(0.555, 0.555, 0.126, 3.17, 10)
        line(5.665, 5.665, 0.126, 3.17, 10)
        line(0.555, 5.665, 2.96, 2.96, 6)
        line(0.555, 1.01, 2.45, 2.93)
        line(5.665, 5.215, 2.45, 2.93)
        label(1019, 561, "Дранка 32°    ·    верх +4,84", 20, dark)
        label(1074, 880, "5,11  между стойками", 19)
save("plan.jpg")
