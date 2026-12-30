"""Сравнения из готовых снимков Godot. Два ряда с одинаковым кадрированием, без цветокоррекции."""

from io import BytesIO
from pathlib import Path
import shutil
import sys
from PIL import Image

out = Path(sys.argv[1])
shots = out / "shots"
folder = out / "views"
folder.mkdir(exist_ok=True)


def sheet(path, width, *keys):
    pairs = []
    for key in keys:
        views = []
        for tag in ("old", "new"):
            with Image.open(shots / (key + tag + ".jpg")) as image:
                views.append(
                    image.resize(
                        (width, round(image.height * width / image.width)), Image.Resampling.LANCZOS
                    )
                )
        assert views[0].size == views[1].size
        pairs.append(views)
    height = sum(pair[0].height for pair in pairs) + 4 * (len(pairs) - 1)
    canvas = Image.new("RGB", (width * 2 + 4, height), (231, 224, 210))
    y = 0
    for old, new in pairs:
        canvas.paste(old, (0, y))
        canvas.paste(new, (width + 4, y))
        y += old.height + 4
    for quality in range(94, 59, -2):
        data = BytesIO()
        canvas.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 574000:
            (folder / path).write_bytes(data.getvalue())
            return
    raise ValueError(f"{path} слишком велик")


sheet("facade.jpg", 914, "Cooperfrontday", "Cooperfrontshade")
sheet("entry.jpg", 1160, "Cooperstepday", "shopshade")
sheet("door.jpg", 1150, "gateday", "lightsday")
sheet("5-nachbarn.jpg", 930, "Broomfronttown", "Laundryfronttown")
sheet("joinery.jpg", 1008, "Broomdoortown", "Laundrydoortown")
sheet("shade.jpg", 1048, "Broomstepshade", "Laundrystepshade")
sheet("linen.jpg", 1180, "linenGlasstown", "linenStonetown")
sheet("loft.jpg", 1060, "linenGabletown", "Laundrysteptown")
shutil.copyfile(shots / "reversetownnew.jpg", folder / "6-ochsengasse.jpg")
shutil.copyfile(shots / "streettownnew.jpg", folder / "street.jpg")
