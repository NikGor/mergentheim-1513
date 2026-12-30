"""Карта для игры из плана города: docs/history/maps/stadtplan-1513.svg -> game/ui/map/map.json.

    ~/.cache/hohenlohe1380/venv/bin/python tools/vorschau/map.py [--output каталог]

Без ручной обводки: берутся контуры слоёв плана в метрах (x на восток, z на юг), подписи рисует
интерфейс. Имена июля 1513 года и нынешние - из docs/history/maps/namen-1513.json (scope "city").
Имя привязано к зданию плана по id или к подписи слоя L80 по тексту, чтобы переезжать вместе с планом;
точка из namen-1513.json - только запасной вариант, о нём пишется предупреждение.
Из мест берётся только нейтральное имя по списку NAMES: жильцов и заданий игрок на карте не видит.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import places  # noqa: E402  (сам подключает art/stadtmodell/plan.py)
from plan import GATE_DECKS, PLAN, SVGNS, read_plan  # noqa: E402

NAMES_1513 = ROOT / "docs/history/maps/namen-1513.json"
# Наши служебные названия домов, которых нет в namen-1513.json: id места -> (название, важность 1..3).
# Жилые дома отдельных людей не показываются.
NAMES = {
    "place.hero_home": ("Ochsengasse 13", 2),
    "place.smithy": ("Кузница", 3),
    "place.wainwright": ("Колёсная мастерская", 3),
    "place.swordsmith": ("Мечник и точильня", 3),
    "place.tailor": ("Портной", 3),
    "place.cloth_merchant": ("Торговля сукном", 3),
    "place.spicer": ("Лавка пряностей", 3),
    "place.lower_bath": ("Untere Badstube", 2),
    "place.baker": ("Пекарня", 3),
    "place.butcher": ("Мясная скамья", 3),
    "place.brewer": ("Пивоварня", 3),
    "place.winegrower": ("Двор винодела", 3),
    "place.inn_crown": ("Постоялый двор «Корона»", 2),
    "place.tavern_ox": ("Трактир «Вол»", 2),
    "place.tanner": ("Кожевня", 3),
    "place.saddler": ("Шорник и сапожник", 3),
    "place.weaver": ("Ткачи и красильня", 3),
    "place.potter": ("Гончарня", 3),
    "place.carpenter": ("Плотничий двор", 3),
    "place.mason": ("Двор каменотёса", 3),
    "place.engineer": ("Водовод и литьё", 3),
    "place.carter_yard": ("Двор возчиков", 3),
    "place.post": ("Почтовая конюшня", 3),
    "place.commandery_john": ("Двор иоаннитов", 2),
    "place.sexton": ("Кладбищенская капелла", 2),
    "place.berlichingen_court": ("Двор Berlichingen", 3),
}
# id имени -> id объекта плана.
ON_BUILDING = {
    "gate.hadertor": "hadertor", "gate.muehlwehrtor": "muehlwehrtor", "gate.oberes_tor": "oberes-tor",
    "gate.burggassentor": "burggassentor", "gate.schlosstor": "schlosstor", "bridge.tauber": "tauberbruecke",
    "water.wette": "stadt-wette", "mill.pfaffenmuehle": "pfaffenmuehle", "mill.herrenmuehle": "herrenmuehle",
    "mill.ziegelmuehle": "obere-muehle",  # «Obere Mühle o. a. Ziegelmühle», LAD 97027117
    "house.schloss": "schloss", "church.pfarrkirche": "st-johannes", "church.prediger": "dominikanerkirche",
    "house.spital": "spital", "house.rathaus": "altes-rathaus", "church.wolfgang": "st-wolfgang",
    "house.obere_badstube": "obere-badstube", "house.schoentaler_hof": "schoental",
    "house.ziegelhaus": "ziegelhuette", "square.kirchhof": "kirchhof", "square.anger": "anger",
}
# id имени -> как его подпись может называться в слое L80 (имя 1513 года и нынешнее пробуются тоже).
ON_LABEL = {
    "square.markt": ["MARKT"], "street.burggasse": ["Burggasse"], "street.obere_gasse": ["Wettgasse"],
    "street.mittlere_gasse": ["Ochsengasse"], "street.hadergasse": ["Hadergasse"],
    "street.holzapfelgasse": ["Holzapfelgasse"], "street.muehlgasse": ["Mühlwehrgasse"],
    "street.duertelgasse": ["Törkelgasse"], "street.nonnengasse": ["Nonnengasse"], "street.krumme_gasse": [],
    "street.funkengaesslein": ["Funkengasse"], "square.schuett": ["Deutsch-", "Deutschordenplatz"],
    "water.tauber": [], "water.wachbach": [], "house.oede_burg": ["Ödenburg"],
}
PLACE_KINDS = {"gate", "bridge", "mill", "house", "church"}
# Начало координат плана - фонтан на рынке: там и стоит Markt, а не у своей подписи L80.
AT_POINT = {"square.markt": (0.0, 0.0)}
# Что из привязанного к подписи или земле всё же место со значком, и наоборот.
AS_PLACE = {"square.markt", "water.wette"}
AS_LABEL = {"square.kirchhof", "house.oede_burg"}


def flat(points):
    return [round(v, 1) for p in points for v in p]


def centre(points):
    from shapely.geometry import Polygon
    p = Polygon(points).representative_point()
    return [round(p.x, 1), round(p.y, 1)]


def plain(text):
    """Подпись плана без рабочих скобок, кавычек и знака вопроса."""
    return re.sub(r"[\[\]«»?]", "", text).strip().casefold()


def warn(text):
    print("Карта, имена:", text, file=sys.stderr)


def plan_labels():
    """Подписи слоя L80: собственный текст элемента без вложенных пояснений <title>."""
    root = ET.parse(PLAN).getroot()
    layer = next(g for g in root if g.get("id") == "L80")
    result = []
    for e in layer.iter(SVGNS + "text"):
        text = " ".join((e.text or "").split())
        if not text or text.startswith("(") or e.get("x") is None:
            continue
        style = e.get("style", "")
        x, z = float(e.get("x")), float(e.get("y"))
        angle = 0.0
        turn = re.search(r"rotate\(\s*([-\d.]+)", e.get("transform", ""))
        if turn:
            angle = float(turn.group(1))
        size = float(re.search(r"font-size:\s*([\d.]+)", style).group(1))
        kind = "street"
        if "#2f5b70" in style:
            kind = "water"
        elif "#5b6b3a" in style or "#7a6a3a" in style or text.startswith("Внешний"):
            kind = "area"
        elif any(a in text for a in "←→↓↑"):
            kind = "road"
        elif "text-anchor:start" in style or "text-anchor:end" in style:
            kind = "tower" if text.endswith("thurm") else "gate"
        result.append(dict(text=text, x=x, z=z, angle=angle, size=size, kind=kind))
    return result


def present(entry):
    """Нынешнее имя для мелкой строки. «(нет)», «(засыпан)» - пометки, а не имя."""
    now = entry.get("now", "")
    return "" if "(" in now or now == entry["name"] else now


def on_plan(key, by_id):
    """Точка внутри объекта плана; у кладбища - мимо церкви и построек на нём."""
    from shapely.geometry import Polygon
    from shapely.ops import polylabel
    ring = by_id[key]["subs"][0][0]
    if key != "kirchhof":
        return centre(ring)
    free = Polygon(ring).buffer(0)
    for other in ("st-johannes", "spital", "friedhofskapelle", "lateinschule", "spitalkapelle"):
        if other in by_id:
            free = free.difference(Polygon(by_id[other]["subs"][0][0]).buffer(2))
    parts = getattr(free, "geoms", [free])
    widest = polylabel(max(parts, key=lambda g: g.area), 1.0)   # самое свободное место кладбища
    return [round(widest.x, 1), round(widest.y, 1)]


def names(by_id):
    """(город, места, подписи, занятые тексты L80) по namen-1513.json."""
    listed = json.loads(NAMES_1513.read_text(encoding="utf-8"))["places"]
    drawn = plan_labels()
    city, spots, labels, taken = None, [], [], set()
    for entry in listed:
        if entry["scope"] != "city":
            continue
        key, name, now = entry["id"], entry["name"], present(entry)
        if entry["kind"] == "city":
            city = dict(name=name)
            continue
        if key not in ON_BUILDING and key not in ON_LABEL:
            warn(f"{key} ({name}) без привязки, стоит точкой из namen-1513.json")
        aliases = {plain(t) for t in [*ON_LABEL.get(key, []), name, entry.get("now", "")] if t}
        taken |= aliases
        found = []
        if key in ON_BUILDING:
            if ON_BUILDING[key] in by_id:
                where = on_plan(ON_BUILDING[key], by_id)
                found = [dict(x=where[0], z=where[1], angle=0.0, size=5.0)]
            else:
                warn(f"{key} ({name}): на плане нет {ON_BUILDING[key]}, стоит точкой")
        elif ON_LABEL.get(key) is not None:
            wanted = "area" if entry["kind"] in ("square", "field") else entry["kind"]
            found = [t for t in drawn if plain(t["text"]) in aliases
                     and (t["kind"] == "water") == (wanted == "water")]
            if not found:
                warn(f"{key} ({name}): на плане нет подписи, стоит точкой")
        if not found:
            found = [dict(x=entry["x"], z=entry["z"], angle=0.0, size=5.0)]
        if key in AT_POINT:
            found = [dict(x=AT_POINT[key][0], z=AT_POINT[key][1], angle=0.0, size=5.0)]
        if key in AS_PLACE or (entry["kind"] in PLACE_KINDS and key not in AS_LABEL):
            spots.append(dict(id=key, name=name, now=now, rank=entry["rank"],
                              x=found[0]["x"], z=found[0]["z"]))
            continue
        kind = entry["kind"] if entry["kind"] in ("street", "water") else "square"
        for t in found:
            labels.append(dict(id=key, text=name, now=now, rank=entry["rank"], kind=kind,
                               x=t["x"], z=t["z"], angle=t["angle"], size=t["size"]))
    # Остальное с плана: стороны дорог, угодья, башни. Улицы без имени 1513 года на карту не идут.
    for t in drawn:
        text = t["text"]
        if plain(text) in taken or text.startswith(("[", "«")) or text.endswith(("]", "?")):
            continue
        if t["kind"] == "gate":
            continue  # ворота уже есть среди мест
        if t["kind"] == "street":
            if text != "ordenplatz]":
                warn(f"подпись плана «{text}» без имени 1513 года, не показана")
            continue
        if text == "Внешний двор":
            t["text"] = "Внешний двор замка"
        labels.append(dict(t, id="", now="", rank=2))
    return city, spots, labels


def build():
    from shapely.geometry import Polygon
    from shapely.ops import triangulate
    plan = read_plan()
    by_id = {e["id"]: e for layer in plan.values() for e in layer if e["id"]}
    areas, lines, buildings, walls, towers, wet = [], [], [], [], [], []
    for e in plan["L10"]:
        points = e["subs"][0][0]
        if e["id"] == "grund" or len(points) < 3:
            continue
        kind = ("vineyard" if "wein" in e["id"] else "field" if "aecker" in e["id"]
                else "garden" if "gaerten" in e["id"] or "zwischen" in e["id"] else "meadow")
        if e["id"] == "brunnengaerten":
            # На карте игры сады рисуются поверх лугов, оставить место выгону.
            garden = Polygon(points).difference(Polygon(by_id["anger"]["subs"][0][0]))
            for piece in triangulate(garden):
                if garden.covers(piece):
                    areas.append(dict(kind=kind, points=flat(list(piece.exterior.coords)[:-1])))
        else:
            areas.append(dict(kind=kind, points=flat(points)))
    for e in plan["L40"]:
        points = e["subs"][0][0]
        if e["id"] and len(points) > 2:
            kind = ("town" if e["id"] == "stadtflaeche" else "churchyard" if e["id"] == "kirchhof"
                    else "court" if "schlosshof" in e["id"] else "block")
            areas.append(dict(kind=kind, points=flat(points)))
    trees = [[*flat(e["subs"][0][0]), 2.4] for e in plan["L40"] if len(e["subs"][0][0]) == 1]
    for e in plan["L30"]:
        if not e["id"].endswith("-rand"):
            lines.append(dict(kind="road", width=e["sw"], points=flat(e["subs"][0][0])))
    for layer in ("L20", "L72"):
        for e in plan[layer]:
            points, closed = e["subs"][0]
            if closed:
                areas.append(dict(kind="pond", points=flat(points)))
                wet.append(dict(points=flat(points), width=0))
            elif len(points) > 1:
                kind = "moat" if e["id"] in {"stadtgraben", "graben-schloss"} else "water"
                lines.append(dict(kind=kind, width=max(e["sw"], 2.2), points=flat(points)))
                # В посадочных масках остаются и крутые откосы сухого рва.
                wet.append(dict(points=flat(points), width=e["sw"]))
    for e in plan["L50"]:
        buildings.append(dict(id="", kind="house", points=flat(e["subs"][0][0])))
    for e in plan["L70"]:
        points = e["subs"][0][0]
        key = e["id"]
        if key == "burggraben":
            areas.append(dict(kind="pond", points=flat(points)))
            wet.append(dict(points=flat(points), width=0))
        elif key == "schloss":
            # Формат карты допускает один контур. Проём соединяет двор снаружи.
            body = Polygon(points, [r for r, closed in e["subs"][1:] if closed])
            opened = body.difference(Polygon(by_id["inneres-tor"]["subs"][0][0]))
            assert opened.geom_type == "Polygon" and not opened.interiors
            buildings.append(dict(id=key, kind="special", points=flat(list(opened.exterior.coords)[:-1])))
        elif key == "innerer-schlosshof":
            areas.append(dict(kind="court", points=flat(points)))
        elif key in ("burgbruecke", "tauberbruecke"):
            buildings.append(dict(id=key, kind="bridge", points=flat(points)))
        elif key != "marktkreuz" and len(points) > 2:
            buildings.append(dict(id=key, kind="special", points=flat(points)))
    for e in plan["L65"]:
        key, points = e["id"], e["subs"][0][0]
        if key == "oberes-tor-bucht":
            areas.append(dict(kind="court", points=flat(points)))
        elif key in ("oberes-tor-hof-ost", "oberes-tor-hof-west", "oberes-tor-vortor", "oberes-tor-wache"):
            buildings.append(dict(id=key, kind="special", points=flat(points)))
        elif key == "oberes-tor-steg":
            # На карте показываем проезжую полосу. Старое пятно относится к опорам.
            buildings.append(dict(id=key, kind="bridge", points=flat(by_id["oberes-tor-fahrbahn"]["subs"][0][0])))
        elif key == "schloss-footbridge" or key in GATE_DECKS.values():
            buildings.append(dict(id=key, kind="bridge", points=flat(points)))
        elif key in ("bergfried", "blaeserturm"):
            towers.append(dict(id=key, points=flat(points)))
    for e in plan["L60"]:
        points, closed = e["subs"][0]
        if e["id"] == "schied-bank":
            lines.append(dict(kind="water", width=e["sw"], points=flat(points)))
        elif closed and len(points) > 2:
            towers.append(dict(id=e["id"], points=flat(points)))
        else:
            walls.append(dict(id=e["id"], width=max(e["sw"], 2.0), points=flat(points),
                              ruin="rest" in e["id"]))
    wells = [flat(e["subs"][0][0]) for e in plan.get("L73", [])]

    city, spots, labels = names(by_id)
    _, ids, _ = places.load()
    listed = json.loads((ROOT / "docs/design/places.json").read_text(encoding="utf-8"))["places"]
    for p in listed:
        if p["id"] not in NAMES:
            continue
        name, rank = NAMES[p["id"]]
        if p.get("plan"):
            if p["plan"] not in ids:
                warn(f"{p['id']}: на плане нет {p['plan']}")
                continue
            where = centre(list(ids[p["plan"]].exterior.coords))
        else:
            where = [p["x"], p["z"]]
        spots.append(dict(id=p["id"], name=name, now="", rank=rank, x=where[0], z=where[1]))

    view = [float(v) for v in ET.parse(PLAN).getroot().get("viewBox").split()]
    bounds = [view[0], view[1], view[0] + view[2], view[1] + view[3]]
    return dict(bounds=bounds, areas=areas, lines=lines, buildings=buildings, towers=towers,
                walls=walls, trees=trees, wells=wells, water=wet, city=city, labels=labels, places=spots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "game/ui/map")
    args = parser.parse_args()
    data = build()
    args.output.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (args.output / "map.json").write_text(text + "\n", encoding="utf-8")
    print(f"Карта: построек {len(data['buildings'])}, мест {len(data['places'])}, "
          f"подписей {len(data['labels'])}, {len(text) / 1024:.0f} КиБ")


if __name__ == "__main__":
    main()
