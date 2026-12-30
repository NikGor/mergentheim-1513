"""Листы 88a и 89. Сохраняем весь кадр Godot, подбирая размер под полосу."""

from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

ARCHIVE = Path(__file__).resolve().parents[2] / "archiv/werkstatt/konstruktor"
PAPER, TEXT, OCHRE = "#20201e", "#f7f0dd", "#d9b677"
CHANGES = (
    (87, "BrewerAfter", "Пивовар   /   Правая угловая стойка над топкой"),
    (87, "BrewerWreath11", "Пивовар   /   Венок, пучок и кладка за ними"),
    (87, "VintnerVine11", "Винодел   /   Ствол и молодые побеги винограда"),
    (88, "WeaverCloth11", "Ткач   /   Вайда и марена на сушильной жерди"),
    (88, "TannerWork11", "Кожевник   /   Камень над дверной притолокой"),
    (86, "BakehouseWork11", "Пекарь   /   Кладка над прилавком"),
)
PLACES = (
    (
        "Carpenter",
        "24    Плотничий двор",
        "Haus_254",
        "11",
        "Люк для подъёма досок. Брусья на козлах у проезда.",
    ),
    ("Midwife", "11    Повитуха", "Haus_103", "18", "Льняное полотно и три связки трав под свесом."),
    ("Greta", "27    Грета", "Haus_070", "18", "Складной стол на петлях и две корзины под окном."),
    ("Kin", "40    Родня вдовы", "Haus_265", "18", "Коса на деревянном упоре и дорожный узел."),
)


class Sheet:
    def __init__(self, width, height, number, title):
        self.paper = Image.new("RGB", (width, height), PAPER)
        self.draw = ImageDraw.Draw(self.paper)
        self.note(38, 25, "МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     /     ДОМА ГОРОЖАН", 28, OCHRE)
        self.note(width - 144, 21, number, 48, OCHRE)
        self.note(36, 72, title, 54, TEXT, True)

    def note(self, x, y, caption, size=27, color=TEXT, serif=False):
        font = ImageFont.truetype("DejaVuSerif.ttf" if serif else "DejaVuSans.ttf", size)
        assert self.draw.textlength(caption, font=font) + x < self.paper.width - 22
        self.draw.text((x, y), caption, fill=color, font=font)

    def rule(self, y):
        self.draw.line((38, y, self.paper.width - 38, y), fill="#776651", width=2)

    def view(self, src, x, y, w, h):
        source = src if isinstance(src, Image.Image) else Image.open(src)
        im = ImageOps.contain(source, (w, h), method=Image.Resampling.LANCZOS)
        self.paper.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))

    def publish(self, path, limit=999000):
        for quality in range(93, 49, -2):
            data = BytesIO()
            self.paper.save(data, "JPEG", quality=quality, optimize=True)
            if data.tell() < limit:
                with path.open("xb") as f:
                    f.write(data.getvalue())
                print(path.name, data.tell(), quality)
                return
        raise ValueError("Лист больше 1 МБ")


def changes(work,dest):
    out = Sheet(1818, 4190, "88a", "Углы, кладка и материалы")
    out.note(38, 165, "ДО ПРАВОК", 26, OCHRE)
    out.note(917, 165, "ПОСЛЕ ПРАВОК     /     ТА ЖЕ ТОЧКА В GODOT", 26, OCHRE)
    y = 218
    for leaf, tag, title in CHANGES:
        out.rule(y)
        out.note(38, y + 12, title, 29)
        h = 486 if tag == "BrewerAfter" else 606
        for j, directory in enumerate(("old", "shots")):
            out.view(work / str(leaf) / directory / (tag + ".jpg"), 38 + j * 879, y + 60, 863, h)
        y += h + 74
    out.publish(dest / "88a.jpg")


def homes(work,dest):
    goal = Image.open(ARCHIVE / "89-vorbild.jpg")
    shots = work / "89/shots"
    out = Sheet(2340, 3160, "89", "Двор плотника и три жилых дома")
    for x, caption in [
        (38, "ОРИЕНТИР IMAGEGEN"),
        (754, "УЛИЦА В GODOT     /     ГЛАЗА 1,65 М"),
        (1552, "У ПОРОГА"),
    ]:
        out.note(x, 162, caption, 26, OCHRE)
    for i, (key, name, old, hour, caption) in enumerate(PLACES):
        y = 218 + i * 608
        out.rule(y)
        out.note(38, y + 10, name, 36, TEXT, True)
        out.note(757, y + 19, old + "     /     " + hour + " ч", 26, OCHRE)
        out.note(1399, y + 19, caption, 26)
        a, b = i % 2 * (goal.width // 2), i // 2 * (goal.height // 2)
        out.view(goal.crop((a, b, a + goal.width // 2, b + goal.height // 2)), 38, y + 64, 700, 524)
        out.view(shots / (key + hour + ".jpg"), 754, y + 64, 782, 524)
        out.view(shots / (key + "Work" + hour + ".jpg"), 1552, y + 64, 750, 524)
    out.rule(2650)
    out.note(38, 2664, "Плотник   /   Проезд шириной 2,8 м", 29, OCHRE)
    out.note(802, 2664, "Рама на земле за воротами", 29, OCHRE)
    out.note(1565, 2664, "Повитуха   /   Вдоль переулка", 29, OCHRE)
    for i, tag in enumerate(["CarpenterGate11", "CarpenterYard11", "MidwifeSide18"]):
        out.view(shots / (tag + ".jpg"), 38 + 764 * i, 2718, 736, 407)
    out.publish(dest / "89.jpg")


if __name__ == "__main__":
    folder, dest = map(Path, sys.argv[1:3])
    changes(folder,dest)
    homes(folder,dest)
