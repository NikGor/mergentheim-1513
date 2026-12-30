"""Лист 17. Выправляем только плоскость фасада по четырём измеренным точкам.
Привязку модели сообщает её камера Godot, а не фотоснимок.
"""

import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

folder = Path(sys.argv[1])
shots = folder / "shots"
root = Path(__file__).resolve().parents[3]
photos = root / "archiv/quellen/burgstrasse/foto"
# Обмеры Tilman2007, 04.01.2023 из art/burgstrasse/form.md и таблицы
# FRONTS/PHOTO в form_review.py. У № 6 верх кадра — свес башенки.
survey = {
    "BurgAcht": (
        8,
        6.906,
        [(112, 1392), (108, 642), (990, 1408), (968, 648)],
        [
            (-3.1, 4.80, 6.45),
            (-1.025, 4.80, 6.45),
            (0.955, 4.80, 6.45),
            (2.85, 4.80, 6.45),
            (-0.85, 7.90, 9.05),
            (1.0, 7.90, 9.05),
            (0.28, 10.52, 11.22),
        ],
    ),
    "BurgSechs": (
        6,
        9.261,
        [(336, 1356), (336, 320), (730, 1356), (730, 320)],
        [(x, z, t) for z, t in [(4.08, 5.72), (6.95, 8.58)] for x in [-1.325, -0.345, 0.84]],
    ),
}


def font(size, bold=False):
    return ImageFont.truetype("DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size)


bg = "#201d19"
fg = "#f8edd6"
ochre = "#ffcb70"
blue = "#98f1ff"


def save(canvas, name):
    from io import BytesIO

    for quality in range(94, 40, -2):
        data = BytesIO()
        canvas.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 594000:
            (folder / name).write_bytes(data.getvalue())
            return
    raise ValueError(name)


def match(img, src, w, h, width, roof, scale):
    # Парные углы в метрах и в пикселях. Обе картинки независимо
    # переводим в общую плоскость. Дверь, проушины и конёк не участвуют.
    dst = [
        (w / 2 + x * scale, h - (z + 0.46) * scale) for x in (-width / 2, width / 2) for z in (0.0, roof)
    ]
    rows = []
    for (x, y), (u, v) in zip(dst, src):
        rows.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
    coeffs = np.linalg.solve(rows, np.array(src).flatten())
    return img.transform(
        (w, h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC, fillcolor=bg
    )


def fronts(canvas, marks):
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 16), "BURGSTRASSE   /   8  +  6", font=font(39, True), fill=fg)
    draw.text(
        (703, 25),
        "ОСИ И ВЫСОТЫ     /     1 м = 72 пикселя"
        if marks
        else "УЛИЧНЫЕ ФАСАДЫ     /     ИЮЛЬ 1513     /     11 ЧАСОВ",
        font=font(28),
        fill=ochre,
    )
    x0 = 24
    for key, (n, h0, src, axes) in survey.items():
        s = json.loads((folder / (key + ".json")).read_text())
        model = [*sum(s["lights"], []), *s["loft"]]
        assert len(axes) == len(model)
        w, h = (674 if n == 8 else 411), 907
        scale = 72.0
        for i in [0, 1]:
            label = f"№ {n}     /     " + ("1513   ·   РЕКОНСТРУКЦИЯ" if i else "2023   ·   ФОТО")
            draw.text((x0, 83), label, font=font(20 if n == 6 else 24, True), fill=ochre if i else fg)
            if i:
                points = json.loads((shots / (key + "-axis.json")).read_text())
                im = Image.open(shots / (key + "meter11.jpg"))
                top = s["eave"]
            else:
                points = src
                im = Image.open(photos / ("haus" + str(n) + "-2023.jpg"))
                top = h0
            canvas.paste(match(im, points, w, h, s["width"], top, scale), (x0, 124))
            if marks:

                def pt(x, z):
                    return (x0 + w / 2 + x * scale, 124 + h - (z + 0.46) * scale)

                def line(a, b, color, sz=2):
                    draw.line([pt(*a), pt(*b)], fill="#171710", width=sz + 2)
                    draw.line([pt(*a), pt(*b)], fill=color, width=sz)

                for j, ((u, z, t), (_, v, b, lo, hi, _)) in enumerate(zip(axes, model)):
                    assert max(abs(u - v), abs(z - lo)) <= 0.201
                    for y in np.arange(z - 0.13, t + 0.13, 0.158):
                        line((u, y), (u, y + 0.083), blue, 2)
                    for y in [z, t]:
                        line((u - 0.302, y), (u + 0.302, y), blue, 2)
                    for y in [lo, hi]:
                        line((v - b / 2, y), (v + b / 2, y), ochre, 2)
                    if i:
                        print(
                            n,
                            j + 1,
                            "Δ X / низ / верх, мм",
                            *(round(1000 * value) for value in (v - u, lo - z, hi - t)),
                        )
                limit = s["width"] * 0.5
                for y, c in [(h0, blue), (s["eave"], ochre), (s["ridge"], ochre)]:
                    line((-limit, y), (limit, y), c)
            x0 += w + 18
        x0 += 10


def footer(canvas):
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (24, canvas.height - 71),
        "Фотографии 04.01.2023   ·   Tilman2007   ·   Wikimedia Commons   ·   CC BY-SA 4.0   ·   уменьшение, обрезка и выправление перспективы",
        font=font(22),
        fill=fg,
    )
    draw.text(
        (24, canvas.height - 39),
        "Подборка CC BY-SA 4.0    /    Источники и лицензии в archiv/quellen/burgstrasse/QUELLEN.md    /    Оси по современному состоянию, заполнение условно",
        font=font(21),
        fill=fg,
    )


card = Image.new("RGB", (2288, 1980), bg)
fronts(card, False)
pen = ImageDraw.Draw(card)
for x, w, name, title in [
    (24, 1426, "pair18", "ОТ РЫНКА   /   18 ЧАСОВ"),
    (1475, 782, "return18", "ПЕРЕУЛОК У № 6   /   18 ЧАСОВ"),
]:
    pen.text((x, 1046), title, font=font(24, True), fill=ochre)
    from PIL import ImageOps

    card.paste(
        ImageOps.fit(
            Image.open(shots / (name + ".jpg")), (w, 801), Image.Resampling.LANCZOS, centering=(0.5, 0.4)
        ),
        (x, 1086),
    )
footer(card)
save(card, "sheet.jpg")
axes = Image.new("RGB", (2288, 1315), bg)
fronts(axes, True)
pen = ImageDraw.Draw(axes)
pen.text(
    (24, 1051),
    "Голубые линии   ·   оси, низы и верхи нынешних окон, плита № 8, свес башенки № 6",
    font=font(26),
    fill=blue,
)
pen.text(
    (24, 1092),
    "Охра   ·   проёмы модели, отметки плиты и конька    /    № 8   6,907 и 11,343 м    /    № 6   8,90 и 10,866 м",
    font=font(26),
    fill=ochre,
)
pen.text(
    (24, 1144),
    "Плоскость стены приведена к одному масштабу. Ступени, свес и башенка выходят из этой плоскости. Верхние окна № 6 уменьшены.",
    font=font(24),
    fill=fg,
)
footer(axes)
save(axes, "axes.jpg")

# Дневной и вечерний виды рельефа при тех же настройках, что и у образца улицы.
compare = Image.new("RGB", (2134, 1503), bg)
pen = ImageDraw.Draw(compare)
pen.text((23, 17), "ОБРАЗЕЦ   /   OCHSENGASSE 13", font=font(27, True), fill=fg)
pen.text((1015, 17), "BURGSTRASSE  8  +  6     /     ВИД ОТ РЫНКА", font=font(27, True), fill=ochre)
compare.paste(
    ImageOps.contain(Image.open(Path(__file__).parent / "views/facade.jpg"), (970, 1092)), (23, 67)
)
for j, hour in enumerate(["11", "18"]):
    thumb = ImageOps.fit(Image.open(shots / ("pair" + hour + ".jpg")), (1092, 533), centering=(0.5, 0.4))
    compare.paste(thumb, (1015, 67 + j * 548))
    pen.text(
        (1032, 83 + j * 548), hour + " ЧАСОВ", font=font(23, True), fill=fg, stroke_width=2, stroke_fill=bg
    )
for j, name in enumerate(survey):
    thumb = ImageOps.fit(Image.open(shots / (name + "wares11.jpg")), (1028, 307), centering=(0.5, 0.565))
    compare.paste(thumb, (23 + j * 1054, 1167))
save(compare, "comparison.jpg")

# Лист после укорочения перемычки. Левый вид целиком с той же
# высоты глаз, справа оба фасада и короткая перемычка крупно.
view = Image.new("RGB", (2264, 1478), bg)
pen = ImageDraw.Draw(view)
pen.text((24, 16), "BURGSTRASSE  8   /   ПОРТНОЙ    ·    11 ЧАСОВ", font=font(29, True), fill=fg)
pen.text((1080, 16), "ВИД ОТ РЫНКА    ·    18 ЧАСОВ", font=font(29, True), fill=ochre)
view.paste(ImageOps.contain(Image.open(shots / "BurgAchtmeter11.jpg"), (1032, 1394)), (24, 62))
view.paste(ImageOps.fit(Image.open(shots / "pair18.jpg"), (1158, 665)), (1080, 62))
pen.text((1080, 759), "ОПОРА ПЕРЕМЫЧКИ В КЛАДКЕ    ·    272 ММ", font=font(27, True), fill=ochre)
view.paste(
    ImageOps.fit(Image.open(shots / "BurgAchtwares11.jpg"), (1158, 640), centering=(0.5, 0.4)), (1080, 816)
)
save(view, "tailor.jpg")
