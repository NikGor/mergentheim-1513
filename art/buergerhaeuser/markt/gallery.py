"""Кадры движка, образцы и диагностическое зеркальное наложение."""

from pathlib import Path
import sys
from PIL import Image, ImageOps, ImageStat

out = Path(sys.argv[1])
shots = out / "shots"
views = out / "views"
views.mkdir(exist_ok=True)
masks = sorted(shots.glob("*Mask*.png"))
assert len(masks) == 72
for path in masks:
    with Image.open(path) as mask:
        assert mask.convert("L").getextrema()[1] <= 16, path.name
print("PASS 72 masks")


def sheet(name, images, cols, w, h):
    n = len(images)
    target = Image.new("RGB", (cols * w, ((n + cols - 1) // cols) * h), "#232629")
    for i, key in enumerate(images):
        with Image.open(shots / (key + ".jpg")) as frame:
            img = ImageOps.contain(frame, (w, h))
            target.paste(
                img, (w * (i % cols) + (w - img.width) // 2, h * (i // cols) + (h - img.height) // 2)
            )
    for quality in (92, 89, 84, 79, 74):
        path = views / (name + ".jpg")
        target.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 590000:
            return
    raise ValueError(name)


for key in ["row", "court", "context", "repeat"]:
    if (shots / (key + ".jpg")).exists():
        sheet(key, [key], 1, 1776, 1000)
faces = ["Spinner", "Salt", "Vintner"]
if (shots / "cooper.jpg").exists():
    faces.append("cooper")
sheet("facades", faces, len(faces), 551, 604)
# Friedrich Herlin, 1466. Снимок CC0. Для проверки оставляем верх и низ рядом.
herlin = Path(__file__).resolve().parents[3] / "archiv/quellen/stadtbild/herlin-1466-rothenburg-markt.jpg"
with Image.open(herlin) as painting:
    painting.crop((1980, 1200, 2980, 1980)).save(shots / "herlin.jpg", quality=95)
for key in faces[:3]:
    with Image.open(shots / (key + ".jpg")) as frame:
        crop = frame.crop((0, 275, 860, 810))
        crop.save(shots / (key + "rooms.jpg"), quality=96)
        Image.blend(crop, ImageOps.mirror(crop), 0.5).save(shots / (key + "mirror.jpg"), quality=95)
sheet("windows", ["herlin"] + [k + "rooms" for k in faces[:3]], 2, 860, 670)
sheet("mirror", [k + version for k in faces[:3] for version in ("rooms", "mirror")], 2, 730, 455)
sheet("entries", [k + "near" for k in faces[:3]], 3, 682, 500)
sheet("joinery", ["lap", "repair"], 2, 880, 760)
sheet("street", ["walk", "reverse"], 1, 1420, 800)
sheet("roofs", ["oldroof", "roof", "ridge"], 1, 1184, 667)

# Tilman2007, CC BY-SA 4.0, ссылка и описание кадрирования в README.
photo = Path(__file__).resolve().parents[3] / "archiv/quellen/steinhaus/foto/09-giebel.jpg"
with Image.open(photo) as original:
    w, h = original.size
    crop = original.crop((round(0.518 * w), round(0.592 * h), round(0.807 * w), round(0.882 * h)))
    crop.thumbnail((1250, 830))
    crop.save(shots / "schafscheune.jpg", quality=95)
sheet("gate", ["schafscheune", "gate"], 2, 1000, 665)
# Одна и та же полоса нижнего этажа без земли и края тени свеса.
values = []
for lod in [1, 2]:
    with Image.open(shots / f"stone{lod}.jpg") as frame:
        assert frame.size == (1280, 720)
        band = frame.crop((120, 280, 1160, 485)).convert("L")
        values.append(ImageStat.Stat(band).mean[0])
print("Spinner 60m LOD1/2", values)
assert abs(values[0] - values[1]) < 5, "Скачок яркости каменного низа"
sheet("masonry", ["stone1", "stone2"], 1, 1112, 626)
sheet("switches", ["lod0_25", "lod1_25", "lod1_60", "lod2_60"], 2, 950, 535)
sheet("motion", [f"motion{i:03d}" for i in range(0, 181, 15)], 4, 480, 270)
probes = sorted(shots.glob("probe*.jpg"))
if probes:
    sheet("probes", [p.stem for p in probes], 5, 322, 262)
