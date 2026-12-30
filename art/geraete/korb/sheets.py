"""Лист обмеров из сетки LOD0 и монтаж пробных кадров."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from model import WETTE, POST, CENTER
from shapely.geometry import LineString, box

out = Path(sys.argv[1])
shots = out / "shots"
views = out / "views"
views.mkdir(exist_ok=True)
archive = Path(__file__).resolve().parents[3] / "archiv/werkstatt/korb"
for key in ("bank", "lane", "bath"):
    (views / (key + ".jpg")).write_bytes((shots / (key + ".jpg")).read_bytes())


def strip(path, names, w, h):
    sheet = Image.new("RGB", ((w + 4) * len(names) - 4, h), "#faf7f0")
    for i, name in enumerate(names):
        p = Image.open(shots / (name + ".jpg") if isinstance(name, str) else name)
        sheet.paste(ImageOps.pad(p, (w, h), color="#faf7f0"), ((w + 4) * i, 0))
    sheet.save(path, quality=87)


strip(out / "compare.jpg", [archive / "target.jpg", "bank"], 1060, 710)
strip(out / "lane-target.jpg", [archive / "target.jpg", "lane"], 1010, 675)
strip(views / "walk.jpg", ["walk" + str(i) for i in range(0, 81, 20)], 536, 358)
strip(views / "details.jpg", ["weave", "axle", "foot"], 935, 623)
strip(views / "levels.jpg", ["level0", "level1", "level2"], 740, 555)
sheet = Image.new("RGB", (1740, 860), "#f7f4ec")
draw = ImageDraw.Draw(sheet)
ink = "#372f26"
aqua = "#286566"


def label(x, y, t, size=24):
    draw.text((x, y), t, font=ImageFont.truetype("DejaVuSans.ttf", size), fill=ink)


label(
    46,
    27,
    "Wette    /    Schandkorb                                     Мергентхайм     •     июль 1513     /     реконструкция",
    32,
)
draw.line((46, 92, 1694, 92), ink, 2)
label(46, 121, "01    Место на пруду")
label(708, 121, "02    Опора по оси столба")
label(1230, 121, "03    Через ось блока")


def xy(x, z):
    return (110 + (x + 25) * 50, 200 + (z - 142.8) * 50)


draw.polygon([xy(*p) for p in WETTE], "#c1d9d4", outline=aqua, width=3)
p = xy(*POST)
c = xy(POST[0] - CENTER[0], POST[1] + CENTER[1])
draw.line((p, c), ink, 11)
draw.ellipse((c[0] - 31, c[1] - 31, c[0] + 31, c[1] + 31), "#ecdec8", ink, 3)
draw.line((p[0], p[1] - 57, p[0], p[1] + 57), ink, 9)
label(139, 360, "H +0,875 м")
label(205, 565, "≥ 2,15 м до берега")
label(49, 772, "Север вверху   /   водопой слева", 21)
mesh = np.load(out / "mesh0.npz")


def cut(x, left, level, scale):
    for tri in mesh["xyz"]:
        pts = []
        for a, b in zip(tri, np.roll(tri, 1, axis=0)):
            if (a[0] < x) != (b[0] < x):
                _, y, z = a + (b - a) * ((x - a[0]) / (b[0] - a[0]))
                pts.append((left + y * scale, level - z * scale))
        if pts:
            line = LineString(pts).intersection(
                box(660 if x < 1 else 1205, 185, 1155 if x < 1 else 1690, 735)
            )
            if line.length > 0:
                draw.line(list(line.coords), ink, 3)


draw.line((695, 488, 1150, 488), aqua, 3)
cut(0.001, 906, 488, 191)
cut(3.43, 1620, 4010, 990)
label(710, 772, "Заглубление 0,92 м", 21)
label(1228, 772, "Шкив 122 мм   /   просвет 127 мм", 21)
sheet.save(views / "sections.jpg", quality=91)
