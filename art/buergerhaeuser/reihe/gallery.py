"""Лист улицы и сводка только из фактически снятых кадров и пройденных проверок."""

import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

here = Path(__file__).resolve().parent
out = Path(sys.argv[1])
shots = out / "shots"
dest = here / "views"
dest.mkdir(exist_ok=True)


def read(p):
    return json.loads(p.read_text())


def save(image, name):
    for quality in range(93, 56, -3):
        path = dest / (name + ".jpg")
        image.convert("RGB").save(path, quality=quality, optimize=True)
        if path.stat().st_size < 590000:
            return
    raise ValueError(name)


def pic(name):
    return Image.open(shots / (name + ".jpg"))


def tile(name, labels, count, w, h):
    canvas = Image.new(
        "RGB", (count * (w + 3) + 3, ((len(labels) + count - 1) // count) * (h + 3) + 3), "#332d29"
    )
    for j, key in enumerate(labels):
        img = ImageOps.fit(pic(key), (w, h), Image.Resampling.LANCZOS)
        canvas.paste(img, ((j % count) * (w + 3) + 3, (j // count) * (h + 3) + 3))
    save(canvas, name)


sizes = read(out / "sizes.json")
names = list(sizes)
# При доработке трёх домов оставляем соседей из принятого листа.
update = "--update" in sys.argv
summary = read(here / "accept.json") if update else {}
front = Image.open(dest / "facades.jpg").copy() if update else Image.new("RGB", (2040, 1576), "#292823")
text = ImageDraw.Draw(front)
font = ImageFont.truetype("DejaVuSans.ttf", 22)
bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 25)
for i, labels in enumerate(
    [list(summary or sizes)[:5], ["Vine", "Chest", "Rod", "Lodge", "Pass"], ["Beam", "Stable", "Corn"]]
):
    w = 2020 // len(labels)
    for j, key in enumerate(labels):
        if key not in sizes:
            continue
        row = read(out / (key + ".json"))
        img = pic(key)
        img.thumbnail((w - 6, 465), Image.Resampling.LANCZOS)
        x = 10 + j * w
        y = 10 + i * 522
        if update:
            text.rectangle((x, y, x + w - 1, y + 511), fill="#292823")
        front.paste(img, (x + (w - img.width) // 2, y + 465 - img.height))
        text.text((x + 15, y + 473), key, font=bold, fill="#f7edda")
        text.text((x + w - 15, y + 476), str(row["years"]["frame"]), font=font, anchor="ra", fill="#ddb991")
save(front, "facades")
for n in ["east", "west", "middle"]:
    save(pic(n), n)
tile("route", [f"pair{i}{j}" for i in range(10) for j in (0, 1)], 4, 490, 276)
save(pic("neighbours"), "neighbours")
tile("passage", ["support0", "support2", "support3", "support4"], 2, 925, 521)
if not update:
    tile("court", ["VineDetail", "CornDetail"], 2, 923, 590)
    tile("roofs", ["ChestPeak", "CornPeak", "spout", "towers"], 2, 860, 528)
    tile("yard", [n + "Yard" for n in names if n != "Pass"], 4, 460, 320)
checks = {}
for path in sorted(out.glob("*-[012].json"), key=lambda p: p.stat().st_mtime):
    for q in read(path):
        checks[(Path(q["file"]).stem, q["lod"])] = q
for name in names:
    summary[name] = []
    for level in range(3):
        q = checks[name, level]
        assert q["code"] == 0, (name, level)
        masks = sorted(shots.glob(f"{name}Mask{level}*.png"))
        assert len(masks) == 8 and all(Image.open(p).convert("L").getbbox() is None for p in masks)
        summary[name].append(
            dict(
                triangles=sizes[name][level][0],
                materials=sizes[name][level][1],
                **{
                    k: q[k]
                    for k in ("lod", "code", "steps", "contacts", "joints", "suspect", "fields", "walls")
                },
                masks=len(masks),
                sky_pixels=0,
            )
        )
(here / "accept.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print("PASS", len(names), "houses,", len(checks), "levels")
