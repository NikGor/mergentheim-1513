"""Лист 34. Ракурсы от дороги и три вида сверху на устье дымохода."""

from pathlib import Path
from io import BytesIO
import sys
from PIL import Image, ImageDraw, ImageFont

ROWS = [
    ["Grain", "Wick", "Steelyard"],
    ["Reiff", "Butcher", "Axle", "Serge"],
    ["Carter", "Lathe", "Joiner", "Needle"],
    ["Salter", "Booth", "Tallow", "Broth"],
    ["Shuttle", "Posthof", "Skillet", "Must"],
]


def make(src, dest):
    sheet = Image.new("RGB", (2080, 2990), "#211e1a")
    pen = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 37)
    text = ImageFont.truetype("DejaVuSans.ttf", 25)
    pen.text((16, 12), "34     /     Дымовые трубы", font=title, fill="#f3e8d3")
    pen.text(
        (2064, 21),
        "С уровня улицы    ·    1,65 м    /    Соседи скрыты",
        anchor="ra",
        font=text,
        fill="#d7ccbc",
    )

    def tile(key, caption, x, y, width, h):
        with Image.open(src / (key + ".jpg")) as frame:
            sheet.paste(frame.resize((width, h), Image.Resampling.LANCZOS), (x, y))
        pen.text((x, y + h + 4), caption, font=text, fill="#f3bd75")

    pen.multiline_text((31, 146), "Три формы\nустья", font=title, fill="#eee6d4", spacing=8)
    pen.multiline_text(
        (31, 289),
        "Две плиты домиком\nПлита на четырёх опорах\nОткрытая горловина",
        font=text,
        fill="#d7ccbc",
        spacing=17,
    )
    for i, group in enumerate(ROWS):
        for j, key in enumerate(group, 4 - len(group)):
            tile(key + "Stack", key, 16 + j * 516, 78 + i * 478, 500, 429)
    for j, (key, cap) in enumerate(
        [("Grain", "две плиты"), ("Reiff", "кладка со следами копоти"), ("Carter", "открытое устье")]
    ):
        tile(key + "Mouth", key + "    /    " + cap, 16 + j * 688, 2468, 672, 480)
    for quality in range(95, 40, -2):
        data = BytesIO()
        sheet.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 596000:
            with dest.open("xb") as file:
                file.write(data.getvalue())
            return
    raise ValueError("Лист больше 600 КБ")


if __name__ == "__main__":
    make(*map(Path, sys.argv[1:]))
