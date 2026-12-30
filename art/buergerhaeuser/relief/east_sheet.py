"""Листы 92–98 из целых кадров стенда. Вход — общая папка shots и номер листа."""

from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
INK, GOLD, PAPER, HINT = "#201e1b", "#f0ba7a", "#f3ead8", "#c5b7a4"
ROWS = {
    92: [
        [("Parcel", "Носильщик"), ("Coomb", "Виноградарь"), ("Spade", "Садовник"),
         ("Flaxen", "Льняная лавка"), ("Stave", "Виноградарь")],
        [("Tread", "Виноградарь"), ("Hank", "Прядение"), ("Cartman", "Возчик"),
         ("Rawskin", "Кожа"), ("Dowel", "Столяр")],
        [("Curdpan", "Сырная лавка"), ("Harrow", "Инструмент"), ("Clevis", "Инструмент"),
         ("Pitchfork", "Инструмент"), ("Coulter", "Инструмент")],
        [("Sawpit", "Склад леса"), ("Woodpile", "Доски"), ("Wicket", "Кладовая"),
         ("Chock", "Кладовая"), ("Hayrick", "Сенник")],
    ],
    93: [
        [("Yarnball", "Прядение"), ("Cleatpin", "Канатчик"), ("Bantam", "Птичник"),
         ("Rung", "Носильщик")],
        [("Beeswax", "Свечник"), ("Hencoop", "Птичник"), ("Shank", "Сапожник"),
         ("Turnpin", "Токарь")],
        [("Trestle", "Подёнщик"), ("Baldric", "Ременная лавка"), ("Wickend", "Свечник")],
    ],
    94: [
        [("Skepper", "Корзинщик"), ("Fennel", "Садовник"), ("Rushwick", "Свечник"),
         ("Medlar", "Плодовод"), ("Dustpan", "Плодовод")],
        [("Winnow", "Зерно"), ("Bonnet", "Слуга"), ("Cinch", "Ременник"),
         ("Blanketer", "Постоялец"), ("Vint", "Виноградарь")],
        [("Vinecord", "Канатчик"), ("Napery", "Лён"), ("Celery", "Садовник"),
         ("Lees", "Виноградарь"), ("Darnneedle", "Шитьё")],
        [("Sledge", "Возчик"), ("Cane", "Виноградарь"), ("Broccoli", "Садовник"),
         ("Straightedge", "Столяр"), ("Windfall", "Плодовод")],
        [("Pulp", "Давильня")],
    ],
    95: [
        [("Trivet", "Лавка"), ("Hireling", "Подёнщик"), ("Bannock", "Хлебная лавка"),
         ("Osier", "Корзинщик"), ("TenantRoom", "Постоялец")],
        [("Pottage", "Повар"), ("Hodman", "Подёнщик"), ("Muslin", "Лён"),
         ("Twill", "Прядение"), ("Satin", "Лён")],
        [("Stitchery", "Слуга"), ("Propvine", "Виноградарь"), ("Mortise", "Столяр"),
         ("Mousehole", "Кладовая"), ("Splitwood", "Лесной склад")],
        [("Flitch", "Инструмент"), ("Rick", "Сенник"), ("Doorleaf", "Кладовая")],
    ],
    96: [
        [("Newroom", "Постоялец"), ("Lathebed", "Токарь"), ("Traces", "Ременник"),
         ("Oats", "Зерно"), ("Spindleturn", "Токарь")],
        [("Pageboy", "Слуга"), ("Damson", "Плодовод"), ("Roofboard", "Постоялец"),
         ("Pelt", "Кожа"), ("Sole", "Сапожник")],
        [("Herbpot", "Садовник"), ("Needler", "Шитьё"), ("Dibber", "Садовник"),
         ("Broadloom", "Ткач"), ("Hemline", "Шитьё")],
        [("Toolbin", "Кладовая"), ("Oakpile", "Лесной склад"), ("Hayfork", "Сенник"),
         ("Mow", "Сенник"), ("Loftbeam", "Лесной склад")],
    ],
    97: [
        [("Finecloth", "Сукно"), ("Shoulder", "Кожа"), ("Broomstick", "Метёлки"),
         ("Dado", "Столяр")],
        [("Reedvine", "Виноградарь"), ("Manservant", "Слуга"), ("Crabapple", "Плодовод"),
         ("Drawknife", "Столяр")],
        [("Shingler", "Дранка"), ("Taproom", "Вино"), ("Atticroom", "Постоялец"),
         ("Cinderpot", "Слуга")],
        [("Longroom", "Подёнщик"), ("Spokeshave", "Инструмент"), ("Haycart", "Сенник"),
         ("Saltpan", "Кладовая")],
    ],
    98: [
        [("Whey", "Сырная лавка"), ("Doorpost", "Носильщик"), ("Plankstack", "Лесной склад"),
         ("Hoops", "Клёпка"), ("Sawhorse", "Лесной двор")],
        [("Oatbag", "Зерно"), ("Backroom", "Постоялец"), ("Slipper", "Сапожник"),
         ("Apricot", "Слуга"), ("Parlour", "Постоялец")],
        [("Beanpole", "Садовник"), ("Packrope", "Носильщик"), ("Quinceyard", "Садовник"),
         ("Ringturn", "Токарь"), ("Loaf", "Хлебная лавка")],
        [("Embroidery", "Шитьё"), ("Vinetie", "Виноградарь"), ("Cloverhouse", "Сенник"),
         ("Feedbin", "Кладовая"), ("Cupbearer", "Слуга")],
    ],
}
VIEWS = {92: [("Münzgasse", 921), ("Nonnengasse", 924)],
         93: [("Krumme Gasse", 938), ("Türkengasse", 937)],
         94: [("Тупик у Hadertor", 944), ("Törkelgasse   ·   северный ряд", 946)],
         95: [("Holzapfelgasse   ·   у хлебной лавки", 951), ("Holzapfelgasse   ·   у садов", 954)],
         96: [("Западная стена   ·   с точки Мериана", 969), ("За давильней", 968)],
         97: [("Holzapfelgasse   ·   к нижней бане", 976), ("Обратный взгляд", 977)],
         98: [("Wettgasse   ·   лесной двор", 989), ("У южных садов", 990)]}


def page(shots, number, target):
    rows = ROWS[number]
    columns = len(rows[0])
    board = Image.new("RGB", (1920, 3600), INK)
    pen = ImageDraw.Draw(board)

    def label(x, y, text, size, color=PAPER, bold=False, align="lt"):
        font = ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
        pen.text((x, y), text, color, font=font, anchor=align)

    def photo(src, x, y, w, h):
        with Image.open(shots / (src+".jpg")) as frame:
            frame.thumbnail((w, h), Image.Resampling.LANCZOS)
            board.paste(frame, (x + (w-frame.width)//2, y + (h-frame.height)//2))

    label(26, 22, str(number), 50, GOLD, True)
    title = {92: "Между замком и погостом", 93: "У восточной стены",
             94: "От Hadertor до Törkelgasse", 95: "Holzapfelgasse и дворы",
             96: "У пресса и западной стены", 97: "У нижней бани",
             98: "От Mühlwehrgasse к южным садам"}[number]
    label(125, 27, title, 39, bold=True)
    angle = "с запада и с улицы" if number == 96 else "1,65 м над улицей"
    label(1892, 39, "MERGENTHEIM     /     ИЮЛЬ 1513     ·     "+angle, 23, HINT, align="rt")
    pen.line((28, 91, 1892, 91), GOLD, 2)
    y = 110
    for street, camera in VIEWS[number]:
        label(28, y, street, 29, bold=True)
        for i, (version, caption) in enumerate([("old", "БЫЛО"), ("new", "СТАЛО")]):
            x = 28+i*940
            label(x+924, y+5, caption, 21, GOLD, True, "rt")
            photo(f"film{camera}{version}", x, y+39, 924, 520)
        y += 578
    label(28, y+6, "Дома" if number == 93 else "Дома и сараи", 28, bold=True)
    label(1892, y+10, "Номер на плане     ·     занятие или назначение                         каркас  /  кровля", 22, HINT, align="rt")
    y += 53
    step = 1880//columns
    height = round((step-16)*1280/1260)
    for row in rows:
        for i, (key, use) in enumerate(row):
            x = 28+i*step
            data = json.loads((HERE/(key+".json")).read_text())
            n = data["previous"].split("_")[-1]
            prefix = "С" if "owner" in data else ""
            years = data["years"]
            photo(key+"11new", x, y, step-16, height)
            label(x, y+height+11, prefix+n+"   "+use, 19, PAPER, True)
            label(x+step-16, y+height+11, f'{years["frame"]} / {years["roof"]}', 18, GOLD, align="rt")
        y += height + 49
    if number == 92:
        label(28, y+3, "083–084    /    Lodger и Sliver", 26, bold=True)
        label(1892, y+6, "Слева в каждой паре седьмой выпуск, справа исправленный стык", 21, HINT, align="rt")
        y += 46
        for i, (tag, what) in enumerate([("Cheek", "Щека стойки   ·   средний уровень"),
                                         ("Drip", "Отлив со двора   ·   под черепицей")]):
            for j, prefix in enumerate(("Earlier", "")):
                photo(prefix+"Sliver"+tag, 28+940*i+464*j, y, 460, 316)
            label(28+940*i, y+327, what, 20, GOLD)
        y += 375
    elif number == 93:
        x = 28+3*step
        photo("BaldricGoods", x, y-height-49, step-16, height)
        label(x, y-38, "012   Ременная лавка вблизи", 19, GOLD)
    elif number == 94:
        for i, (src, caption) in enumerate([
            ("Skepper", "148   Половинки двери"), ("Vint", "234   Каменный низ"),
            ("Vinecord", "235   Починка досками"), ("Pulp", "С043   Поворотные стойки"),
        ], start=1):
            x = 28+i*step
            photo(src+"11step", x, y-height-49, step-16, height)
            label(x, y-38, caption, 19, GOLD)
    elif number == 95:
        x = 28+3*step
        photo("Doorleaf11step", x, y-height-49, step-16, height)
        label(x, y-38, "С051   Край плетня", 19, GOLD)
        photo("BannockGoods", x+step, y-height-49, step-16, height)
        label(x+step, y-38, "279   Хлебная лавка", 19, GOLD)
    page_image = board.crop((0, 0, board.width, y+6))
    for quality in range(94, 55, -2):
        data = BytesIO()
        page_image.save(data, format="JPEG", quality=quality, optimize=True)
        if data.tell() < 1_000_000:
            with target.open("xb") as file:
                file.write(data.getvalue())
            print(target, page_image.size, quality, data.tell())
            return
    raise ValueError("Лист не укладывается в 1 МБ")


if __name__ == "__main__":
    page(Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]))
