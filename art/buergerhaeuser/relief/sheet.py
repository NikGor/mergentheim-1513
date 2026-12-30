"""Лист четвёрки по одинаковым камерам. Цвет, тени и экспозиция прямо из прогулочного света."""

import sys, json
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

folder = Path(sys.argv[1])
names = sys.argv[2:]
extra = []
if "--row" in names:
    pos = names.index("--row")
    names, extra = names[:pos], names[pos + 1 :]
shots = folder / "shots"
font = ImageFont.truetype("DejaVuSans.ttf", 25)
if "Saline" in names and "Scullery" in names:
    page = Image.new("RGB", (2050, 2260), "#211e1a")
    draw = ImageDraw.Draw(page)
    draw.text(
        (22, 20),
        "38     /     ТРИ СТЫКА     ·     1,65 м над улицей     /     июль 1513",
        font=font,
        fill="#eee6d4",
    )
    for j, (k, t) in enumerate(
        [
            ("saltrow11", "029    ·    030    ·    031      /      11 ч"),
            ("vinerow18", "067    ·    068      /      18 ч"),
            ("twigjoin11", "031  /  030     ·     110 мм"),
            ("inkjoin11", "030  /  029     ·     99 мм"),
            ("vinejoin18", "068  /  067     ·     100 мм"),
        ]
    ):
        x = 22 + (j * 1010 if j < 2 else (j - 2) * 674)
        y = 82 if j < 2 else 710
        draw.text((x, y), t, font=font, fill="#efbc7e")
        size = (995, 576) if j < 2 else (658, 926)
        page.paste(Image.open(shots / (k + ".jpg")).resize(size, Image.Resampling.LANCZOS), (x, y + 39))
    for j, k in enumerate(names):
        x = 22 + j * 505
        spec = json.loads((folder / (k + ".json")).read_text())
        draw.text(
            (x, 1697),
            f"{spec['previous']}   /   {k}    ·    {spec['years']['frame']}",
            font=font,
            fill="#eee6d4",
        )
        page.paste(
            Image.open(shots / (k + "11new.jpg")).resize((489, 496), Image.Resampling.LANCZOS), (x, 1737)
        )
    for q in range(94, 57, -3):
        page.save(folder / "sheet.jpg", quality=q, optimize=True)
        if (folder / "sheet.jpg").stat().st_size < 595000:
            break
    sys.exit(0)
if names == ["Spun"]:
    page = Image.new("RGB", (2080, 2740), "#211e1a")
    draw = ImageDraw.Draw(page)
    f = ImageFont.truetype("DejaVuSans.ttf", 25)
    draw.text(
        (24, 16),
        "35а    /    HAUS 129     ·     ПРОХОД ПОД ДОМОМ ПРЯДИЛЬЩИКА      /      1,46 м     ·     ИЮЛЬ 1513",
        font=f,
        fill="#eee6d4",
    )
    for i, (k, t) in enumerate(
        [
            ("street18", "С дороги  ·  18 ч"),
            ("yard11", "Со двора  ·  11 ч"),
            ("entry18", "Каменный порог и смещённая дверь"),
            ("street11", "Каркас 1295 г.  ·  врезка окон 1495 г."),
            ("walkIn18", "Во двор"),
            ("walkOut11", "К дороге"),
        ]
    ):
        x = 16 + i % 2 * 1032
        y = 65 + i // 2 * 888
        draw.text((x, y), t, font=f, fill="#f3bd75")
        page.paste(
            Image.open(shots / (k + ".jpg")).resize((1016, 845), Image.Resampling.LANCZOS), (x, y + 34)
        )
    for q in range(92, 53, -3):
        page.save(folder / "sheet.jpg", quality=q, optimize=True)
        if (folder / "sheet.jpg").stat().st_size < 595000:
            break
    sys.exit(0)

small = ImageFont.truetype("DejaVuSans.ttf", 20)
w, h = 540, 549
margin = 14
row = h + 45
road = bool(
    {"Draper", "Bowl", "Brine", "Tow", "Jug", "Reiff", "Butcher", "Axle", "Spigot", "Serge"} & set(names)
) or names in (
    ["Wick"],
    ["Posthof"],
    ["Hayrack"],
)
routes = {
    "Portage": "58    У ВОСТОЧНОГО ВЫЕЗДА    /    004    0,228    ·    018    0,144    ·    099    0,166    ·    005    0,101",
    "Sprig": "57    WEIKERSHEIMER TOR    /    002    0,803    ·    006    0,546    ·    019    0,397    ·    023    0,345",
    "Spill": "56    СЕВЕРНЫЙ ПУТЬ И ЗАПАД    /    143    0,307    ·    313    0,203    ·    331    0,170    ·    163    0,129",
    "Binding": "55    НА ПОДХОДАХ К ВОРОТАМ    /    332    0,389    ·    291    0,373    ·    246    0,327    ·    144    0,318",
    "Curd": "54    К HADERTOR    /    311    0,507    ·    293    0,443    ·    247    0,434    ·    147    0,420",
    "Batten": "53    ОТ OCHSENGASSE К ЗАПАДНОМУ ВЫЕЗДУ    /    177    2,126    ·    158    1,302    ·    333    1,040    ·    352    0,713",
    "Bough": "52    MÜHLWEHRSTRASSE   /    173    1,378     ·     172    1,375     ·     340    1,304     ·     339    1,304",
    "Poise": "51    MÜHLWEHRTOR    /    174   ВЕСЫ    ·    175   ВЪЕЗД    ·    176   МАСТЕР ВОДЫ     /     LEDERMARKT    ·    032   ШОРНИК",
    "Herbs": "50    D40     /     118 + 119    ДОСКА     ·     028 + 007    ОБМАЗКА     ·     083 + 084    КАМЕНЬ",
    "Pack": "49    D40     /     056 + 055    ОБМАЗКА     ·     087 + 088    КАМЕННЫЙ УГОЛ И ДОСКА",
    "Potash": "48    HADERGASSE     /     296   0,853     ·     130   0,658     ·     131   0,603     ·     294   0,450",
    "Berry": "47    WEIKERSHEIMER TOR     /     020   0,988     ·     022   0,848     ·     021   0,843     ·     001   0,838",
    "Radish": "46    MÜHLWEHRSTRASSE     /     159   2,039     ·     341   1,594     ·     338   1,428     ·     157   1,333",
    "Churn": "45    MÜHLWEHRTOR     /     350   1,910     ·     351   1,762     ·     170   1,697     ·     171   1,611",
    "Selvedge": "44    SCHÖNTAL     /     168   1,544     ·     335   1,454     ·     337   1,357     ·     169   1,047",
    "Tannin": "43    RAMMELGÄSSLE     /     109   0,316     ·     065   0,197     ·     108   0,154     ·     110   0,138",
}
route = routes.get(names[0])
joined = set(names) in ({"Pack", "Platter", "Chisel", "Peel"}, {"Herbs", "Wisp", "Cradle", "Sliver"})
road = road or joined or "Poise" in names
lanes = not joined and any((shots / (key + "lane.jpg")).exists() for key in names)
canvas = Image.new(
    "RGB",
    (
        4 * w + 6 * margin,
        len(names) * row
        + 80
        + (393 if extra else 0)
        + (
            2364
            if joined and "Herbs" in names
            else 1854
            if joined
            else 1854
            if "Poise" in names
            else 1236
            if road
            else 0
        )
        + (390 if lanes else 0),
    ),
    "#211e1a",
)
draw = ImageDraw.Draw(canvas)
for i, key in enumerate(names):
    spec = json.loads((folder / (key + ".json")).read_text())
    y = i * row + 50
    caption = f"{spec['previous']}  →  {key}   /   {spec['years']['frame']}   ·   {round(spec['jetty'] * 1000)} мм"
    draw.text((margin, y + 3), caption, font=font, fill="#eee6d4")
    for j, hour in enumerate(["11", "18"]):
        for k, version in enumerate(["old", "new"]):
            x = margin + (2 * j + k) * (w + margin) + j * margin
            if not i:
                draw.text(
                    (x, 13),
                    hour + ":00   /   " + ("БЫЛО", "СТАЛО   ·   Б")[k],
                    font=font,
                    fill=("#d5ccbd", "#f3bd75")[k],
                )
            with Image.open(shots / (key + hour + version + ".jpg")) as view:
                canvas.paste(view.resize((w, h), Image.Resampling.LANCZOS), (x, y + 37))
if lanes:
    for i, key in enumerate(names):
        x = margin + i * (w + margin) + (i // 2) * margin
        y = row * len(names) + 65
        side = (shots / (key + "lane.jpg")).exists()
        label = (
            "СО ДВОРА"
            if json.loads((folder / (key + ".json")).read_text()).get("yard_opening")
            else "БОКОВАЯ СТЕНА"
            if side
            else "УГОЛ ЦОКОЛЯ"
        )
        draw.text((x, y), key.upper() + "   /   " + label, font=small, fill="#f3bd75")
        with Image.open(shots / (key + ("lane" if side else "corner") + ".jpg")) as view:
            canvas.paste(view.resize((w, 338), Image.Resampling.LANCZOS), (x, y + 32))
if road:
    labels = (
        [("yard", "ВОРОТА И СЕНОВАЛ"), ("horn", "КРЮК У ВХОДА")]
        if names == ["Posthof"]
        else [("bridge", "ОТ МОСТА К РЫНКУ"), ("street", "ОТ РЫНКА К ЗАМКУ")]
    )
    if "Axle" in names:
        labels = [("east", "ПО OCHSENGASSE К РЫНКУ"), ("west", "ОТ РЫНКА К MÜHLWEHRTOR")]
    if "Serge" in names:
        labels = [("grave", "ОТ ЛАВКИ СУКОНЩИКА ВДОЛЬ ПОГОСТА"), ("tailor", "ОТ РЕМЕНЩИКА К РЫНКУ")]
    if "Spigot" in names:
        labels = [("church", "ЗАПАДНЕЕ ST. JOHANNES"), ("wine", "МАЛЕНЬКИЙ ДОМ ВИНОГРАДАРЯ")]
    if "Reiff" in names:
        labels = [
            ("hoop", "HAUS_195  /  ОБРУЧ И СТВОРКИ ПОГРЕБА"),
            ("repairCandle", "HAUS_072  /  СТАРАЯ ЧЕРЕПИЦА"),
        ]
    if "Butcher" in names:
        labels = [("stall", "FLEISCHBANK  /  ЛАВКА МЯСНИКА"), ("block", "КОЛОДА И КРЮКИ")]
    if "Draper" in names:
        labels = [("corner", "УГОЛ СО СТОРОНЫ РЫНКА"), ("bolts", "ЛАВКА СУКОНЩИКА")]
    if {"Bowl", "Brine"} & set(names):
        labels = [("pots", "ПОСУДА НА ДОСКЕ"), ("edge", "ЧЕРЕПКИ У СТЕНЫ")]
    if {"Tow", "Jug"} & set(names):
        labels = [("road", "ПО УЛИЦЕ К OBERES TOR"), ("back", "ОБРАТНЫЙ ВИД К РЫНКУ")]
    if names == ["Hayrack"]:
        labels = [("loading", "ПОДАЧА СЕНА СО ДВОРА"), ("weave", "ПЛЕТЕНЬ У ПОРОГА")]
    if joined:
        labels = (
            [
                ("northline", "ОБЕ ПАРЫ ВДОЛЬ УЛИЦЫ"),
                ("packjoint", "055 И 056   /   ПОД ОБМАЗКОЙ"),
                ("workshop", "087 И 088   /   У НАВЕСА КАМЕНОТЁСА"),
            ]
            if "Pack" in names
            else [
                ("marketjoint", "118 И 119   /   ЛАВКА И ШТОПАЛЬЩИК"),
                ("stalljoint", "028 И 007   /   УСТУП ПОД КАРНИЗОМ"),
                ("vinewall", "083 И 084   /   БУТОВЫЙ УГОЛ"),
            ]
        )
    if "Poise" in names:
        labels = [
            ("gateview", "ОТ MÜHLWEHRTOR К ВЕСАМ"),
            ("timber", "СКВОЗНОЙ ВЪЕЗД К МАСТЕРУ ВОДЫ  ·  2,80 м"),
            ("pipes", "ПРОСВЕРЛЕННЫЕ КОЛОДЫ НА КОЗЛАХ"),
        ]
    for i, (tag, label) in enumerate(labels):
        y = len(names) * row + 52 + i * 618 + (390 if lanes else 0)
        for j, hour in enumerate(["11", "18"]):
            x = margin + j * (2 * w + 3 * margin)
            if tag == "pipes" and hour == "18":
                tag, label = "shop", "ХОМУТЫ И БАШМАКИ НА LEDERMARKT"
            if tag == "northline" and hour == "18":
                tag, label = "northback", "ОБРАТНЫЙ ВИД ОТ ТОКАРЯ"
            draw.text((x, y), hour + ":00   /   " + label, font=font, fill="#f3bd75")
            with Image.open(shots / (tag + hour + ".jpg")) as view:
                canvas.paste(view.resize((2 * w + margin, 576), Image.Resampling.LANCZOS), (x, y + 34))
if joined and "Herbs" in names:
    y = len(names) * row + 52 + 1854
    for i, (tag, label) in enumerate(
        (
            ("darnrise", "119   /   С УЛИЦЫ"),
            ("darntop", "119   /   СВЕРХУ"),
            ("lodgerrise", "083   /   С УЛИЦЫ"),
            ("lodgertop", "083   /   СВЕРХУ"),
        )
    ):
        x = margin + i * (w + margin) + (i // 2) * margin
        draw.text((x, y), label, font=font, fill="#f3bd75")
        with Image.open(shots / (tag + "11.jpg")) as view:
            canvas.paste(view.resize((w, 450), Image.Resampling.LANCZOS), (x, y + 34))

if extra:
    y = len(names) * row + 52
    draw.text(
        (margin, y), "11:00   /   СТАЛО   ·   ДВЕРИ И СТАВНИ ПОСЛЕ ЗАМЕНЫ ДОСОК", font=font, fill="#f3bd75"
    )
    size = (canvas.width - margin) // len(extra) - margin
    for i, key in enumerate(extra):
        x = margin + i * (size + margin)
        with Image.open(shots / (key + "11new.jpg")) as view:
            height = round(size * h / w)
            canvas.paste(view.resize((size, height), Image.Resampling.LANCZOS), (x, y + 40))
            draw.text((x, y + 45 + height), key, font=small, fill="#eee6d4")
draw.text(
    (margin, canvas.height - 30),
    (
        route
        if route
        else "37    HOF DER KRONE  /  FUNKENGASSE"
        if "Grange" in names
        else "39    HADERGASSE  /  HADERTOR"
        if "Oven" in names
        else "40    FUNKENGASSE"
        if "Twist" in names
        else "41    NORDKURVE"
        if "Rushlight" in names
        else "42    SCHEUNEN  /  ST. JOHANNES"
        if "Loft" in names
        else "35    HADERGASSE  /  ST. JOHANNES"
        if "Leek" in names
        else "36    SCHÖNTAL  /  ST. JOHANNES"
        if "Nail" in names
        else "32    RAMMELGÄSSLE  /  FUNKENGASSE"
        if "Sack" in names
        else "33    FUNKENGASSE  /  HADERGASSE"
        if "Cress" in names
        else "ST. JOHANNES"
        if "Spigot" in names or "Serge" in names
        else "MARKT / HAFNER MARKT"
        if "Reiff" in names
        else "MARKT / LEDERMARKT"
        if "Butcher" in names
        else "ПЕРЕУЛКИ"
        if {"Whorl", "Twig", "Hayrack"} & set(names)
        else "MARKT / BURGSTRASSE"
        if "Draper" in names
        else "HAFNER MARKT"
        if spec.get("street_card") == 2
        else "BURGSTRASSE"
        if spec.get("street_card") == 6
        else "MARKT"
        if spec.get("street_card") == 1 or spec["asset"] == "Herbs"
        else "OCHSENGASSE"
    )
    + "     /     1,65 м над пороговой отметкой участка     /     Время по солнцу, 19 июля",
    font=small,
    fill="#e1d7c6",
)
if route:
    header = Image.new("RGB", (canvas.width, canvas.height + 48), "#211e1a")
    header.paste(canvas, (0, 48))
    ImageDraw.Draw(header).text(
        (margin, 11),
        route + ("" if joined else "    /    видимая ширина в радианах"),
        font=font,
        fill="#efbc7e",
    )
    canvas = header
for quality in range(94, 27 if joined else 37, -2):
    buf = BytesIO()
    canvas.save(buf, "JPEG", quality=quality, optimize=True)
    if buf.tell() < 596000:
        (folder / "sheet.jpg").write_bytes(buf.getvalue())
        print(quality, buf.tell())
        break
else:
    raise ValueError("Лист больше 600 КБ")


def comparison(filename, pairs, height, labels):
    width = 1008
    stride = height + 43
    page = Image.new("RGB", (width * 2 + 42, len(pairs) * stride + 57), "#211e1a")
    pen = ImageDraw.Draw(page)
    for i, (left, right, caption) in enumerate(pairs):
        y = 49 + i * stride
        pen.text((14, y), caption, font=small, fill="#eee6d4")
        for j, key in enumerate((left, right)):
            x = 14 + j * (width + 14)
            if not i:
                pen.text((x, 9), labels[j], font=font, fill="#f3bd75")
            with Image.open(shots / (key + ".jpg")) as frame:
                page.paste(frame.resize((width, height), Image.Resampling.LANCZOS), (x, y + 32))
    for quality in range(94, 35, -2):
        data = BytesIO()
        page.save(data, "JPEG", quality=quality, optimize=True)
        if data.tell() < 596000:
            (folder / filename).write_bytes(data.getvalue())
            return
    raise ValueError(filename)


if {"Whorl", "Twig"} & set(names):
    views = json.loads((folder.parent / "studio/series.json").read_text())["cameras"]
    pairs = [
        (
            "film" + str(v["number"]) + "old",
            "film" + str(v["number"]) + "new",
            f"ПЛАН {v['number']}     /     КАДР {v['frame']}     /     {v['fov']:.0f}°",
        )
        for v in views
        if v["number"] < 10
    ]
    turns = [
        (
            "film" + str(v["number"]) + "old",
            "film" + str(v["number"]) + "new",
            f"С ПОЗИЦИИ ПЛАНА {v['number'] - 10}     /     КАДР {v['frame']}     /     С ПОВОРОТОМ К ДОМУ",
        )
        for v in views
        if v["number"] >= 10
    ]
    if "Twig" in names:
        turns = [(a, b, title + "    /    БЕЗ БЛИЖНЕЙ СТЕНЫ") for a, b, title in turns]
    comparison("turns.jpg", turns, 567, ("11:00    ·    ДОПОЛНИТЕЛЬНО    /    БЫЛО", "11:00    ·    СТАЛО"))
    comparison(
        "route.jpg", pairs, 567, ("11:00    ·    ФИЛЬМ    /    БЫЛО", "11:00    ·    ФИЛЬМ    /    СТАЛО")
    )
if {"Pear", "Twig"} & set(names):
    pairs = [
        (name + "lane", name + "corner", name.upper())
        for name in names
        if (shots / (name + "lane.jpg")).exists()
    ]
    comparison(
        "return.jpg",
        pairs,
        630,
        ("ПЕРЕУЛОК     /     ОКНА И ЗАПОЛНЕНИЕ", "ЦОКОЛЬ     /     ПЕРЕВЯЗКА УГЛА"),
    )
