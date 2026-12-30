"""Лист 31. Складывает готовые пары кадров из одной или нескольких партий."""

from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

PANELS = (
    ("Reiff", "Торец винного погреба"),
    ("Hod", "Дом у ворот"),
    ("Pullet", "Птичный ряд"),
    ("Candle", "Свечная лавка"),
    ("Herbs", "Травы у рынка"),
    ("Brine", "Торговля солью"),
    ("Press", "Лавка виноградаря"),
    ("Salter", "Соляная лавка"),
    ("Bobbin", "У погоста"),
    ("Pail", "Узкий продух"),
    ("Mandrel", "Мастерская токаря"),
    ("Jug", "Винная лавка"),
    ("Pressing", "Хозяйственный двор"),
    ("Bed", "Дом слуги"),
    ("Serge", "Сукно на прилавке"),
    ("Vinegar", "Дом виноградаря"),
    ("Patch", "Лавка на Burgstraße"),
    ("Spigot", "Новая работа у входа"),
)


def make(dest, sources):
    def photo(name):
        return next(f for s in sources for f in (s / name, s / "shots" / name) if f.is_file())

    width = 464
    height = round(920 * width / 1280)
    margin = 14
    row = height + 44
    paper = Image.new("RGB", (4 * width + 6 * margin, 79 + row * 9 + margin), "#201d1a")
    pen = ImageDraw.Draw(paper)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
    label = ImageFont.truetype("DejaVuSans.ttf", 21)
    pen.text((margin, 12), "31    /    Стены со стороны площади", font=title, fill="#f3e8d3")
    pen.text(
        (paper.width - margin, 17),
        "Камера 1,65 м    ·    одинаковый свет внутри пары",
        anchor="ra",
        font=label,
        fill="#d7ccbc",
    )
    for j in range(4):
        pen.text(
            (margin * (1 + j + j // 2) + j * width, 53),
            "СТАЛО" if j % 2 else "БЫЛО",
            font=label,
            fill="#dbc28d",
        )
    for i, (key, caption) in enumerate(PANELS):
        x = margin + (i % 2) * (2 * width + 3 * margin)
        y = 79 + (i // 2) * row
        pen.text((x, y + 6), key + "   /   " + caption, font=label, fill="#efe5d6")
        suffix = "Shavings" if key == "Spigot" else "Square"
        for j, prefix in enumerate(("Earlier", "")):
            with Image.open(photo(prefix + key + suffix + ".jpg")) as im:
                assert im.size == (1280, 920)
                paper.paste(
                    im.resize((width, height), Image.Resampling.LANCZOS), (x + j * (width + margin), y + 38)
                )
    for quality in range(92, 43, -2):
        data = BytesIO()
        paper.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 600000:
            with dest.open("xb") as file:
                file.write(data.getvalue())
            print(dest, paper.size, quality, data.tell())
            return
    raise ValueError("Лист не помещается в 600 КБ")


if __name__ == "__main__":
    make(Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]])
