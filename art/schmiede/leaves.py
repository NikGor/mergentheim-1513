"""Листы 87 и 88 из снимков Godot, без правки самих кадров."""

from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "archiv/werkstatt/konstruktor"
PAIRS = [
    [
        (
            "Vintner",
            "16   Винодел",
            "Haus_237",
            "11",
            "Сквозной проезд 2,8 м. Пресс во дворе, Scheune_043 свободна.",
            [("Cellar11", "Погреб под окном"), ("Press11", "Пресс за проездом")],
        ),
        (
            "Brewer",
            "15   Пивовар",
            "Haus_166",
            "18",
            "Широкая полувальма над выступом. Топка отделена каменной щекой.",
            [("Wreath18", "Венок и пучок над дверью"), ("Copper18", "Котёл, кадка и поленница")],
        ),
    ],
    [
        (
            "Tanner",
            "20   Кожевник",
            "Haus_349",
            "18",
            "От двери через Mühlwehrtor на дальний берег Вахбаха 74,1 м.",
            [("Frame18", "Шкуры на растяжках"), ("Loft18", "Сушильный чердак")],
        ),
        (
            "Weaver",
            "22   Ткач и красильщик",
            "Haus_275",
            "18",
            "Пять окон у станка. Со стороны улицы видны обе краски для Q05.",
            [("Cloth18", "Вайда и марена"), ("Light11", "Свет у станка")],
        ),
    ],
]


def sheet(work, index, dest):
    paper = Image.new("RGB", (2460, 3160), "#1c1c19")
    draw = ImageDraw.Draw(paper)
    goal = Image.open(A / "87-vorbild.jpg")
    gold = "#ecc080"
    light = "#f3eee1"
    muted = "#c8c0ab"

    def note(x, y, line, size=29, color=light, limit=2380, serif=False):
        font = ImageFont.truetype("DejaVuSerif.ttf" if serif else "DejaVuSans.ttf", size)
        assert draw.textlength(line, font=font) <= min(limit, 2460 - x), line
        draw.text((x, y), line, fill=color, font=font)

    def put(image, x, y, w, h, focus=(0.5, 0.5)):
        src = image if isinstance(image, Image.Image) else Image.open(image)
        paper.paste(ImageOps.fit(src, (w, h), method=Image.Resampling.LANCZOS, centering=focus), (x, y))

    def frame(key, tag):
        return work / str(87 + index) / "shots" / (key + tag + ".jpg")

    note(47, 32, "МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     /     МАСТЕРСКИЕ", 31, gold)
    note(2330, 23, str(index + 87), 54, gold)
    title = ["Винодел и пивовар", "Кожевник, ткач и красильщик"][index]
    note(43, 83, title, 64, serif=True)
    note(1441, 112, "Godot 4.8     /     с улицы     /     высота глаз 1,65 м", 31, muted)
    for j, (key, title, lot, hour, caption, details) in enumerate(PAIRS[index]):
        y = 189 + j * 1166
        draw.line((47, y, 2413, y), fill="#72664f", width=2)
        note(47, y + 17, title, 43, serif=True)
        note(1029, y + 29, lot, 31, gold)
        note(1403, y + 28, caption, 26, muted, 1008)
        note(47, y + 80, "Ориентир ImageGen", 27, gold)
        note(691, y + 80, "В городе, " + hour + " ч", 27, gold)
        note(1403, y + 80, "Улица до замены", 27, gold)
        x0 = goal.width * j // 2
        y0 = goal.height * index // 2
        aim = goal.crop((x0 + 2, y0 + 2, x0 + goal.width // 2 - 2, y0 + goal.height // 2 - 2))
        put(aim, 47, y + 121, 630, 619)
        put(frame(key, hour), 691, y + 121, 670, 619)
        put(frame(key, "Before"), 1403, y + 121, 1010, 472)
        note(1403, y + 616, "Улица после замены", 27, gold)
        put(frame(key, "After"), 1403, y + 660, 1010, 472)
        for k, (tag, text) in enumerate(details):
            x = 47 + k * 664
            note(x, y + 758, text, 28, gold, 648)
            put(frame(key, tag), x, y + 806, 650, 326, (0.5, 0.58))
    draw.line((47, 2526, 2413, 2526), fill="#72664f", width=2)
    note(47, 2551, "Силуэты с 30 м   /   LOD1", 34, gold)
    for j, row in enumerate(PAIRS[index]):
        put(frame(row[0], "Thirty"), 47 + 442 * j, 2616, 429, 462)
    if index == 0:
        note(972, 2551, "Горн   /   задняя кладка", 33, gold)
        note(1699, 2551, "Пекарня   /   над сводом", 33, gold)
        put(work / "SmithyMouth.jpg", 972, 2616, 712, 462, (0.34, 0.5))
        put(work / "BakehouseWork11.jpg", 1699, 2616, 714, 462, (0.26, 0.46))
    else:
        note(972, 2551, "С улицы утром   /   11 ч", 33, gold)
        put(frame("Tanner", "Work11"), 972, 2616, 712, 462)
        put(frame("Weaver", "Work11"), 1699, 2616, 714, 462)
    note(47, 3096, "Студийный обмер без соседей", 26, muted)
    note(
        972,
        3096,
        "Игровые варианты по городскому плану. Цвет и возраст материалов из паспортов.",
        25,
        muted,
    )
    for quality in range(92, 64, -2):
        file = BytesIO()
        paper.save(file, "JPEG", quality=quality, optimize=True)
        if file.tell() < 999000:
            with dest.open("xb") as out:
                out.write(file.getvalue())
            print(dest.name, file.tell(), quality)
            return
    raise ValueError("Превышен размер листа")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for n in range(2):
        sheet(folder, n, Path(sys.argv[2]) / (str(n + 87) + ".jpg"))
