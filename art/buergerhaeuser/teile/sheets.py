"""Контактные листы из кадров Godot без коррекции света."""

from pathlib import Path
import sys
import json
from PIL import Image, ImageDraw, ImageFont

out = Path(sys.argv[1])
views = out / "views"
views.mkdir(exist_ok=True)
catalog = json.loads((out / "teile.json").read_text())
font = ImageFont.truetype("DejaVuSans.ttf", 20)


def save(im, name):
    for quality in range(92, 53, -3):
        path = views / (name + ".jpg")
        im.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 595000:
            return
    raise ValueError(name)


def shot(name):
    return Image.open(out / "shots" / (name + ".jpg"))


def sheet(names, columns, w, h, name):
    image = Image.new("RGB", (columns * w, ((len(names) + columns - 1) // columns) * h), "#242629")
    for j, key in enumerate(names):
        im = shot(key)
        im.thumbnail((w - 3, h - 3), Image.Resampling.LANCZOS)
        image.paste(
            im, ((j % columns) * w + (w - im.width) // 2, (j // columns) * h + (h - im.height) // 2)
        )
    save(image, name)


order = "TableLeg RoofOne TableStay RoofThree Arch Straight Dutch AlarmHook Closed Ajar Open Hitch CageNarrow CageWide Rings Shields Stool Trestle SillStone SillWood Dormer GableHatch Spout Jugs Rain1 Rain2 Rain3 Rain4".split()
assert set(order) == set(catalog)
image = Image.new("RGB", (4 * 405, 7 * 403), "#222427")
draw = ImageDraw.Draw(image)
for j, key in enumerate(order):
    x, y = j % 4 * 405, j // 4 * 403
    im = shot(f"SM_Teile_{key}_LOD0")
    im.thumbnail((401, 360), Image.Resampling.LANCZOS)
    image.paste(im, (x + 4, y))
    draw.text((x + 12, y + 367), key, font=font, fill="#fff5dd")
    draw.text(
        (x + 389, y + 367),
        " / ".join(map(str, catalog[key]["triangles"])),
        font=font,
        anchor="ra",
        fill="#dbbd88",
    )
save(image, "catalog")
names = ["Turn", "Ochsengasse45", "Rope"]
for label in ["Turn", "Rope"]:
    save(shot(label), label)
sheet([x + "Street" for x in names], 3, 811, 1074, "street")
sheet([x + y for y in ["", "Shade"] for x in names], 3, 813, 542, "light")
sheet(["water", "hook", "hoist", "box", "rear", "Ochsengasse45"], 2, 847, 564, "joints")
sheet([x + str(i) for x in names for i in range(0, 41, 10)], 5, 424, 299, "walk")
