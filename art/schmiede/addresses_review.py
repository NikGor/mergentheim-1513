"""Листы 90, 91 и 91a. Локальные кадры стенда и сохранённые цели."""

from pathlib import Path
import sys
from PIL import Image, ImageDraw
from after import Sheet, ARCHIVE, OCHRE, TEXT


def target(sheet, index):
    source = Image.open(ARCHIVE / f"{sheet}-vorbild.jpg")
    n = 3 if sheet == 90 else 2
    i, j = index % n, index // n
    w, h = source.size
    return source.crop((round(w * i / n), round(h * j / 2), round(w * (i + 1) / n), round(h * (j + 1) / 2)))


def shot(work, n, key):
    return work / str(n) / "shots" / (key + ".jpg")


def first(work, dest):
    out = Sheet(2080, 3230, "90", "От постоя к нижней бане")
    for x, label in [
        (38, "ОРИЕНТИР    /    IMAGEGEN"),
        (558, "УЛИЦА    /    GODOT"),
        (1381, "ВБЛИЗИ    /    GODOT"),
    ]:
        out.note(x, 157, label, 25, OCHRE)
    for i, (tag, title, note) in enumerate(
        (
            (
                "Escort",
                "29     Постой Geleitsmann     /     Haus_080",
                "Слева конюшня, справа жилой вход. У ворот два хомута и полузакрытые створки.",
            ),
            (
                "Steam",
                "10     Нижняя баня     /     Untere Badstube",
                "Таз висит над главным входом. Топят через вторую дверь, рядом сложены дрова.",
            ),
        )
    ):
        y = 211 + i * 753
        out.rule(y)
        out.note(38, y + 12, title, 37, serif=True)
        out.view(target(90, i), 38, y + 117, 477, 476)
        out.view(shot(work, 90, tag + "11"), 544, y + 72, 807, 591)
        out.view(shot(work, 90, tag + "Work11"), 1375, y + 72, 667, 591)
        out.note(38, y + 672, note, 32)
    y = 1721
    out.rule(y)
    for i, (key, label) in enumerate(
        (
            ("EscortSide11", "Переулок к Hadertor"),
            ("SteamWell11", "Колодец внутри бани"),
            ("SteamDrain11", "Сток в боковом цоколе"),
        )
    ):
        x = 38 + 681 * i
        out.view(shot(work, 90, key), x, y + 20, 642, 433)
        out.note(x, y + 461, label, 29)
    y = 2262
    out.rule(y)
    out.note(38, y + 18, "Четыре детали     /     цель и игровой кадр", 39, serif=True)
    for i, (n, idx, tag, description) in enumerate(
        (
            (90, 5, "CarpenterLaid11", "24   Щит на подкладках"),
            (89, 3, "KinSack18", "40   Дорожный узел"),
            (89, 1, "MidwifeDry11", "11   Сушёные травы"),
            (87, 3, "WeaverCloth11", "22   Вайда и марена"),
        )
    ):
        x = 38 + 506 * i
        out.view(target(n, idx), x, y + 87, 483, 342)
        out.view(shot(work, 88 if n == 87 else 89, tag), x, y + 448, 483, 337)
        out.note(x, y + 809, description, 30)
    out.note(
        38,
        y + 889,
        "Щит 3 × 2,4 м. При проезде воза шириной 2,8 м до ближайшей кромки щита остаётся 1,36 м.",
        29,
        OCHRE,
    )
    out.publish(dest / "90.jpg")


def evidence(photo, model):
    # Отдельные привязки в пикселях двух уменьшенных кадров. На снимке
    # сходятся горизонтали, нижние углы закрыты летней террасой.
    for source, width, lines in [
        (photo, 323, [(49, 254, 295, 270), (44, 179, 296, 216), (105, 111, 268, 153), (159, 60, 238, 85)]),
        (model, 424, [(23, 341, 399, 341), (30, 257, 393, 257), (95, 176, 327, 176), (152, 108, 272, 108)]),
    ]:
        image = Image.open(source).convert("RGB")
        draw = ImageDraw.Draw(image, "RGBA")
        scale = image.width / width
        for line in lines:
            draw.line([round(q * scale) for q in line], fill=(248, 191, 74, 213), width=round(scale * 1.65))
        yield image


def second(work, dest):
    out = Sheet(2120, 3590, "91", "Две двери, дорожный сундук и дом на площади")
    for x, label in [
        (38, "ОРИЕНТИР   /   IMAGEGEN"),
        (581, "ФАСАД   /   GODOT"),
        (1321, "ПОДРОБНОСТИ   /   GODOT"),
    ]:
        out.note(x, 159, label, 25, OCHRE)
    for i, (tag, title, caption) in enumerate(
        (
            (
                "Receiver",
                "42     Скупщик     /     Haus_009",
                "Два замка со стороны улицы. Задняя дверь и калитка стоят наискось друг от друга.",
            ),
            (
                "Factor",
                "41     Постой приказчика Гогенлоэ     /     Haus_003",
                "У окна дорожный сундук. Щит без герба служит игровым знаком постоя. Амбар Scheune_003 стоит отдельно.",
            ),
            (
                "Suetzel",
                "38     Городской дом Sützel     /     Deutschordenplatz 5",
                "Каменный низ, кольца для привязи и четыре яруса балочных концов. Связь дома с родом предположительна.",
            ),
        )
    ):
        y = 211 + 825 * i
        out.rule(y)
        out.note(38, y + 10, title, 37, serif=True)
        out.view(target(90, i + 2), 38, y + 85, 493, 458)
        out.view(shot(work, 91, tag + "11"), 563, y + 65, 717, 663)
        if i == 0:
            out.view(shot(work, 91, "ReceiverWork11"), 1309, y + 74, 767, 381)
            out.view(shot(work, 91, "ReceiverRear11"), 1309, y + 469, 377, 263)
            out.view(shot(work, 91, "ReceiverGate11"), 1703, y + 469, 377, 263)
            out.note(38, y + 581, "Задний выход и калитка", 28, OCHRE)
            out.note(38, y + 622, "показаны справа внизу.", 28, OCHRE)
        else:
            out.view(shot(work, 91, tag + "Work11"), 1308, y + 74, 774, 645)
        out.note(38, y + 749, caption, 29)
    y = 2688
    out.rule(y)
    out.note(38, y + 12, "Deutschordenplatz 5     /     обвязки на фото и в модели", 38, serif=True)
    src = ARCHIVE.parents[1] / "quellen/bestand/foto/deutschordenplatz-5.jpg"
    photo, model = evidence(src, shot(work, 91, "SuetzelFront11"))
    out.view(photo, 38, y + 77, 427, 628)
    out.view(model, 493, y + 77, 575, 628)
    out.view(shot(work, 91, "SuetzelBridge11"), 1094, y + 79, 985, 552)
    out.note(1096, y + 650, "Дом, мост и сосед на площади.", 29, OCHRE)
    out.note(
        38,
        y + 734,
        "Фасад перестраивали в 1580 и 1678 годах. Оси окон и выносы 1513 года восстановлены предположительно.",
        29,
    )
    out.note(
        38,
        y + 801,
        "Фото слева — MSeses, 30.08.2016, Wikimedia Commons, CC BY-SA 4.0. Уменьшено, нанесены линии.",
        26,
        OCHRE,
    )
    out.note(
        38,
        y + 845,
        "commons.wikimedia.org/wiki/File:Main-Tauber-Kreis_Bad_Mergentheim_Deutschordenplatz_5.jpg    •    creativecommons.org/licenses/by-sa/4.0",
        23,
        OCHRE,
    )
    out.publish(dest / "91.jpg")


def portal(work, dest):
    """Те же камеры и одно солнце для исходного и исправленного портала."""
    out = Sheet(1696, 3192, "91a", "Дом Sützel    /    Deutschordenplatz 5")
    for x, label in [(38, "ДО"), (862, "ПОСЛЕ")]:
        out.note(x, 151, label + "     /     GODOT    •    11 ЧАСОВ", 25, OCHRE)
    y = 201
    for name, height, caption in (
        ("Portal", 752, "01     Дверь. Над притолокой кладка до обвязки."),
        ("Window", 528, "02     Окно. Короткие и длинные камни перевязаны со стеной."),
        ("Step", 489, "03     Порог. Под косяком каменная опора на всю ширину."),
        ("Front", 844, "04     Фасад со стороны площади. Сохранены оси окон и выносы ярусов."),
    ):
        out.rule(y)
        out.note(38, y + 9, caption, 29, TEXT, True)
        for x, folder in [(38, "old"), (862, "new")]:
            out.view(shot(work, folder, "Suetzel" + name + "11"), x, y + 60, 796, height)
        y += height + 81
    out.publish(dest / "91a.jpg", limit=700000)


if __name__ == "__main__":
    work, dest = map(Path, sys.argv[1:3])
    if "--portal" in sys.argv:
        portal(work, dest)
    else:
        first(work, dest)
        second(work, dest)
