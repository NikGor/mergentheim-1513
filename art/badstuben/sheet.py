"""Лист 25. Не менять цвета снимков рендера."""

from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageFont, ImageDraw

out = Path(sys.argv[1])
frames = out / "shots"
font = ImageFont.truetype("DejaVuSans.ttf", 23)
labels = ImageFont.truetype("DejaVuSans.ttf", 19)
paper = Image.new("RGB", (2136, 2628), "#1c1916")
ink = ImageDraw.Draw(paper)
ivory = "#efe6d7"
gold = "#edbd81"
ink.text(
    (17, 12),
    "25    /    ВЕРХНЯЯ БАНЯ У WETTE      ·      OBERES TOR И КОРЗИНА      /      11:00",
    font=font,
    fill=gold,
)
ink.text((2088, 15), "19 ИЮЛЯ     ·     1,65 М", font=labels, fill=ivory, anchor="ra")


def shot(key, x, y, w, h):
    with Image.open(frames / (key + ".jpg")) as source:
        paper.paste(source.resize((w, h), Image.Resampling.LANCZOS), (x, y))


shot("bend11", 14, 53, 2108, 1220)
for i, (l, r, title, second) in enumerate(
    [
        ("door11", "fire11", "ВХОД В РАЗДЕВАЛЬНЮ    /    11:00", "ДВЕРЬ ИСТОПНИКА    /    11:00"),
        ("court18", "door18", "СО СТОРОНЫ ПЛОЩАДИ    /    18:00", "ПОРОГ И ВЫВЕСКА    /    18:00"),
    ]
):
    for j, key in enumerate((l, r)):
        x = 14 + j * 1061
        y = 1282 + i * 660
        ink.text((x + 1, y + 1), (title, second)[j], fill=gold if not j else ivory, font=font)
        shot(key, x, y + 39, 1047, 606)
for quality in range(94, 57, -2):
    buf = BytesIO()
    paper.save(buf, "JPEG", quality=quality, optimize=True)
    if buf.tell() <= 599000:
        break
assert buf.tell() <= 599000
(out / "sheet.jpg").write_bytes(buf.getvalue())
print(quality, buf.tell())
