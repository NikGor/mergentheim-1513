"""Два листа правок с деталями у дороги и видами кладки с высоты крыши."""

from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont


def plate(folder, title, names, details):
    gap = 16
    small = 480
    wide = small * 2 + gap
    h = round(wide * 990 / 1584)
    paper = Image.new("RGB", (4 * small + 5 * gap, 624 + (h + 53) * (len(details) // 2)), "#201d1a")
    pen = ImageDraw.Draw(paper)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 31)
    label = ImageFont.truetype("DejaVuSans.ttf", 24)
    pen.text((gap, 13), title, font=bold, fill="#f3e8d3")
    pen.text(
        (paper.width - gap, 18),
        "11:00    ·    19 июля    /    Окна и лавка с высоты 1,65 м",
        anchor="ra",
        font=label,
        fill="#e1d7c6",
    )

    def place(key, caption, x, y, width, height):
        with Image.open(folder / "shots" / (key + ".jpg")) as view:
            paper.paste(view.resize((width, height), Image.Resampling.LANCZOS), (x, y))
        pen.text((x, y + height + 6), caption, font=label, fill="#f3bd75")

    for i, key in enumerate(names):
        place(key + "11new", key, gap + i * (small + gap), 66, small, 488)
    for i, (key, caption) in enumerate(details):
        place(key, caption, gap + (i % 2) * (wide + gap), 607 + (i // 2) * (h + 53), wide, h)
    for quality in range(94, 41, -2):
        data = BytesIO()
        paper.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 596000:
            (folder / "details.jpg").write_bytes(data.getvalue())
            return
    raise ValueError(title)


if __name__ == "__main__":
    plate(
        Path(sys.argv[1]),
        "32a    /    Rammelgäßle и Funkengasse",
        ["Sack", "Parsley", "Cleat", "Bast"],
        [
            ("glazing", "Sack    /    Три света в свинце и закрытая створка"),
            ("Cleatlane", "Cleat    /    Торец со стороны переулка"),
            ("SackFlue", "Sack    /    Кладка устья и колпак"),
            ("CleatFlue", "Cleat    /    Труба на левом конце ската"),
            ("shore", "Bast    /    Подпорка у выгнутого поля"),
            ("patch", "Bast    /    Три плахи справа от двери"),
        ],
    )
    plate(
        Path(sys.argv[2]),
        "33a    /    Funkengasse и Hadergasse",
        ["Clog", "Thorn", "Cress", "Curry"],
        [
            ("bench", "Clog    /    Лавка сапожника"),
            ("shoes", "Clog    /    Башмаки на откидном прилавке"),
            ("plinth", "Cress    /    Цоколь у дворового угла"),
            ("CurryFlue", "Curry    /    Коренная труба с колпаком"),
        ],
    )
