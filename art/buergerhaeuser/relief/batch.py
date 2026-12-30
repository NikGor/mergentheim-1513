"""Четыре замены в изолированной копии улицы. Не пишем ни в город, ни в прежние GLB."""

from pathlib import Path
import sys, json, os
from sun import sun
from film import cameras, fences, NORTH, EAST
from approach import roads, road_card, LANE_ROADS
import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tools"))
from stadtaufbau import assemble

src, dest, work = map(Path, sys.argv[1:4])
items = json.loads((src / "manifest.json").read_text())["items"]


def stage(path, target):
    if target.is_symlink():
        target.unlink()
    target.symlink_to(path.resolve(strict=True))


def district(base, plots):
    # Берём исходные треугольники серых домов и подстилающей земли, без импорта всей карты.
    centres = np.array([p["origin"][:2] for p in plots.values()])
    if "Wick" in plots:
        centres = np.vstack((centres, [69.0, -10.0], [95.0, -10.0]))
    covered = set()
    for row in items:
        for ref in row.get("replaces", []):
            if isinstance(ref, str):
                covered.add(ref)
            elif isinstance(ref, list):
                covered.add(base.lookup(np.array(ref)))
    boxes = {}
    for name in [assemble.GROUND, *base.boxes[0]]:
        if name in covered:
            continue
        pos, axes = base.pose(name)
        if name != assemble.GROUND and np.min(np.linalg.norm(centres - pos[:2], axis=1)) > (
            55 if NORTH.keys() & plots.keys() or {"Whorl", "Twig", "Groom", "Currycomb", "Thread", "Breeching", "Hayloft", "Shoelast", "Larder", "CornCrib"} & plots.keys() else 34
        ):
            continue
        faces = []
        for v, normal, f in base.triangles(name):
            if name == assemble.GROUND and cut is not None:
                v, _, f = assemble.trim_ground(v, normal, f, cut, {})
            tri = v[f].copy()
            tri[..., [0, 2]] = tri[..., [0, 2]] @ axes.T + pos[:2]
            tri[..., 1] += pos[2]
            if name == assemble.GROUND:
                xy = tri[..., [0, 2]]
                reach = 79 if NORTH.keys() & plots.keys() or {"LederSechs", "Currycomb", "Thread", "Breeching", "Hayloft", "Shoelast", "Larder", "CornCrib"} & plots.keys() else 38
                tri = tri[((xy.min(1) < centres.max(0) + reach) & (xy.max(1) > centres.min(0) - reach)).all(1)]
                tri[..., 1] -= 0.004
            faces.extend(tri[:, ::-1].reshape(-1, 3).round(5).tolist())
        boxes[name[3:]] = faces
    return boxes


plots = {
    key: json.loads((work / (key + ".json")).read_text()) for key in sys.argv[4:] if key != "--revision"
}
if "--revision" in sys.argv:
    rows = []
    previous = []
    if any(not p.get("new_plot") for p in plots.values()):
        stage(src / "ochsengasse.glb", work / "game/Ochsengasse.glb")
    for key, p in plots.items():
        old = next(r for r in items if r["id"] == p["id"])
        assert old["asset"] == key
        previous.append(old)
        if os.getenv("HOUSE_FLUES"):
            model = assemble.Model(work / "game" / (key + ".glb"))
            points = np.concatenate(
                [
                    model.array(part["attributes"]["POSITION"])
                    for part in model.batches(f"SM_{key}_LOD0")
                    if model.data["materials"][part["material"]]["name"] == "MAT_Rubble"
                ]
            )
            top = points[:, 1].max()
            assert top > p["eave"] + 0.5, key
            ring = points[points[:, 1] > top - 0.045]
            p["stack_head"] = ((ring.min(0) + ring.max(0)) * 0.5).tolist()
            rows.append(old)
            stage(work / "game" / (key + ".glb"), dest / (key + ".glb"))
            continue
        stage(src / (old["id"] + ".glb"), dest / ("Earlier" + key + ".glb"))
        stage(work / "game" / (key + ".glb"), dest / (key + ".glb"))
        rows.extend([dict(old, asset="Earlier" + key), old])
        if "square_side" in p:
            sign = p["square_side"][0]
            a, b = np.asarray(p["corners"])[[1, 2] if sign > 0 else [3, 0]]
            axis = (b - a) / np.linalg.norm(b - a)
            norm = axis[::-1] * [1, -1]
            centre = (a + b) * 0.5
            width = np.linalg.norm(b - a)
            h = p["height"] if p["front"] == "eaves" else max(p["eave"] + 1, width * 0.8)
            dist = max(width * 0.84, h * 1.07)
            eye = centre + norm * dist - axis * sign * dist * 0.48
            rise = np.arctan2(h - 1.65, dist)
            fall = np.arctan2(1.95, dist)
            p["compare"] = [
                [eye[0], 1.65, -eye[1]],
                [centre[0], 1.65 + dist * np.tan((rise - fall) * 0.5), -centre[1]],
                np.degrees(rise + fall) + 7.0,
            ]
        else:
            p["compare"] = [[3.4, 1.65, 11], [0, 4.7, 0], 64]
    boxes = {}
    if "Sliver" in plots:
        old = next(r for r in items if r["asset"] == "Lodger")
        rows.append(old)
        stage(src / (old["id"] + ".glb"), dest / "Lodger.glb")
    if any(p.get("passage_id") == "cart_drive" for p in plots.values()):
        base = assemble.Model(root / "game/assets/stadt.glb")
        cut = None
        for district_file, street_id in (("anschluss/city", "ochsen_west"), ("ochsen", "ochsengasse")):
            road = next(q for q in items if q["id"] == street_id)
            source = root / "art/strassen" / (district_file + ".json")
            bounds = next(q["cut"] for q in json.loads(source.read_text()) if q["id"] == street_id)
            shape = assemble.geo.Polygon(bounds)
            cut = shape if cut is None else cut.union(shape)
            rows.append(road)
            stage(src / (street_id + ".glb"), dest / (road["asset"] + ".glb"))
        boxes["Boden_Stadt"] = district(base, plots)["Boden_Stadt"]
    (work / "game/row.json").write_text(json.dumps(previous))
    (dest / "series.json").write_text(
        json.dumps(
            dict(
                rows=rows,
                plots=plots,
                boxes=boxes,
                revision=True,
                sun={h: sun(h)["direction"] for h in (11, 18)},
            )
        )
    )
    sys.exit(0)
rows = []
boxes = {}
new = any(p.get("new_plot") for p in plots.values())
if new:
    # В ранее снятой сборке ряд мог остаться со старым именем того же участка.
    approved = {
        q["id"]: q
        for q in json.loads((Path(__file__).parent / "plots.json").read_text())
        if q["status"] == "accepted"
    }
    # Сравниваем со старой моделью на прежней оси. Для проверки установки
    # берём новую ось из ведомости, как и для остальных участков.
    if "Herbs" in plots and plots["Herbs"].get("abut"):
        prior = next((q for q in items if q["id"] == plots["Herbs"]["id"]), None)
        if prior and prior["asset"] == "Herbs":
            items.remove(prior)
            old_name = plots["Herbs"]["previous"]
            rows.append(dict(prior, asset=old_name))
            stage(src / (prior["id"] + ".glb"), dest / (old_name + ".glb"))
    items = [q for q in items if q["id"] not in approved]
for row in items:
    if row["asset"] == "Ochsengasse":
        stage(src / (row["id"] + ".glb"), work / "game/Ochsengasse.glb")
    elif (("Escort" in plots and row["asset"] in ("Hadertor","HadertorSteg"))
          or ("Suetzel" in plots and (row["asset"] in ("Schlosstor","Burgbruecke") or row["id"]=="house_1438_-612"))
          or ("Pannier" in plots and row["asset"] == "Hadertor")
          or ("LederSechs" in plots and row["asset"] in ("Rathaus", "Chor", "Johannes", "Spital", "Friedhofskapelle"))
          or ("Tanner" in plots and row["asset"] in ("Muehlwehrtor","Muehlwehrsteg","WestNord","WestSued"))
          or ("Groom" in plots and row["asset"] in ("Tower09", "WestNord", "WestSued", "Muehlwehrtor"))):
        rows.append(row)
        stage(src / (row["id"] + ".glb"), dest / (row["asset"] + ".glb"))
        continue
    elif not row["id"].startswith("house_") and row["asset"] not in (
        "Kelter",
        "Durchfahrt",
        "Bernhard",
        "Johanniter",
        "Cooper",
        "Ochsengasse45",
        "Ochsenwirt",
        "Tuchhaus",
        "Gewuerz",
    ):
        continue
    if row["asset"] == "Tuchlager" and not new:
        continue
    old = next((v for v in plots.values() if v["id"] == row["id"]), None)
    if old:
        assert old["previous"] == row["asset"], "Укажи VORSCHAU_CITY до данной замены"
        rows.append(
            dict(
                row, asset=old["asset"], oak_finish=old.get("oak_finish", row.get("oak_finish", "natural"))
            )
        )
        stage(work / "game" / (old["asset"] + ".glb"), dest / (old["asset"] + ".glb"))
    if (
        new
        and row["asset"] != "Ochsengasse"
        and all(
            np.linalg.norm(np.subtract(row["origin"][:2], p["origin"][:2]))
            > (
                20
                if "Saline" in plots
                else 14
                if any(q.get("lane") for q in plots.values())
                else 101
                if "Wick" in plots
                else 38
            )
            for p in plots.values()
        )
    ):
        continue
    rows.append(row)
    stage(src / (row["id"] + ".glb"), dest / (row["asset"] + ".glb"))
if new:
    base = assemble.Model(root / "game/assets/stadt.glb")
    book = {b["id"]: b for b in json.loads((root / "art/haeuser/stadt.json").read_text())["buildings"]}
    for key, p in plots.items():
        if p["layout"] == "burg" or key in ("Primer", "LederSechs", "Steam", "Suetzel"):
            assert base.lookup(p["replaces"][0]) == "SM_" + p["previous"]
            front = assemble.unit(np.subtract(p["street"], p["origin"][:2]))
            age = {k: p[k] for k in ("trade", "seed", "means", "years")}
            rows.append(
                dict(
                    id=p["id"],
                    asset=key,
                    origin=p["origin"],
                    front=front.tolist(),
                    replaces=p["replaces"],
                    anchors=p["anchors"],
                    house_age=age,
                    oak_finish=p["oak_finish"],
                    house_tone=p["house_tone"],
                )
            )
            stage(work / "game" / (key + ".glb"), dest / (key + ".glb"))
            continue
        b = book[p["id"]]
        assert b["label"] == p["previous"] == base.lookup(np.array(p["replaces"][0]))[3:]
        if key == "Reiff":
            assert (b["model"], b["places"]) in (("kit", []), ("own", ["place.wine_cellar"]))
        elif key in ("Bore", "Collar", "Smithy", "Wright", "Vintner", "Brewer", "Tanner", "Weaver", "Carpenter", "Midwife", "Greta", "Kin", "Escort", "Steam", "Receiver", "Factor", "Suetzel", "Wagoner", "Bakehouse"):
            assert b["places"] == ["place." + b["trade"]] and b["model"] == "own"
        elif key == "Chisel":
            assert b["places"] == ["place.mason"] and b["model"] == "own"
        elif key == "Quill":
            assert b["places"] == ["place.letter_writer"] and b["model"] == "own"
        elif key == "Butcher":
            assert b["places"] == ["place.butcher"] and b["model"] == "own"
        elif key == "Posthof":
            assert b["places"] == ["place.post"] and b["model"] == "own"
        else:
            assert not b["places"] and b["model"] == ("barn" if p["trade"] == "barn" else "kit")
        outline = np.roll(b["outline"], -b["door"]["edge"], axis=0)
        axis = outline[1] - outline[0]
        front = assemble.unit(np.array([-axis[1], axis[0]]))
        if (outline[2] - outline[0]) @ front > 0:
            front *= -1
        origin = outline[:2].mean(0)
        age = {k: b[k] for k in ("trade", "seed", "means", "years")}
        age.update(trade=p["trade"], years=p["years"], mixed_joinery=b.get("mixed_joinery", False))
        if key == "Bast":
            age["rear_daub"] = 0.26  # Стена за колодой двора «Короны».
        row = dict(
            id=b["id"],
            asset=b["label"],
            origin=[*origin, p["origin"][2]],
            front=front.tolist(),
            replaces=p["replaces"],
            anchors=p["anchors"],
            house_age=age,
            oak_finish=p["oak_finish"],
            house_tone=p.get("house_tone", 0.31),
        )
        rows.append(dict(row, asset=key))
        stage(work / "game" / (key + ".glb"), dest / (key + ".glb"))
    wall_walk = bool(NORTH.keys() & plots.keys() or {"Currycomb", "Thread", "Breeching", "Hayloft", "Shoelast", "Larder", "CornCrib"} & plots.keys())
    east = bool(EAST.keys() & plots.keys())
    companions = set()
    if any(p.get("outskirts") for p in plots.values()):
        from quarter import LANES

        companions = {k for k, v in LANES.items() if v.get("outskirts")}
    previous_sheets = {"Currycomb", "Clout", "Treadle", "BeamScale", "Thread", "Griddle", "Foal", "Bushel",
                       "Breeching", "SheafHouse", "Daywork", "Roomer",
                       "Shoelast", "Rennet", "Quince", "Cask", "Larder", "Winepress", "Stover", "Hopper"}
    for other in json.loads((Path(__file__).parent / "plots.json").read_text()):
        if (
            other["status"] != "accepted"
            and other["asset"] not in companions
            and not (east and other["asset"] in ("Coomb", "Spade", "Hencoop", "Beeswax", "Rung"))
            and not (wall_walk and other["asset"] in previous_sheets)
            and not ("LederSechs" in plots and other["asset"] == "Primer")
            and not ("Wick" in plots and other["asset"] in ("Broth", "Page", "Patch", "Balance"))
        ) or any(row["id"] == other["id"] for row in items + rows):
            continue
        if all(
            np.linalg.norm(np.subtract(other["origin"][:2], p["origin"][:2]))
            > (93 if "Wick" in plots else 51 if wall_walk else 34 if companions else 38 if "Tread" in plots else 61 if {"Tow", "Jug", "Groom", "LederSechs"} & plots.keys() else 26)
            for p in plots.values()
        ):
            continue
        front = assemble.unit(np.subtract(other["street"], other["origin"][:2]))
        rows.append(dict(other, front=front.tolist()))
        items.append(rows[-1])
        stage(Path(__file__).parent / (other["asset"] + ".glb"), dest / (other["asset"] + ".glb"))
    # Рядом со стеной нужны именно грядки и изгороди из той же сборки.
    # Отдельный префикс не даёт подменить одноимённые дома Bed и Herbs.
    garden = {"Bed", "GardenEnd", "GardenWall", "Onion", "Hurdle", "Pippin", "Pear", "Plum",
              "Walnut", "Russet", "Pulse", "Herbs"}
    for other in items:
        if not (((east or "Groom" in plots or "Wagoner" in plots) and other["id"].startswith("west_") and other["asset"] in garden)
                or ("LederSechs" in plots and other["asset"] == "Kirchhof")):
            continue
        points = other["points"]
        if east:
            points = [pt for pt in points if any(
                (pt[0]-s["origin"][0])**2 + (pt[1]-s["origin"][1])**2 < 24**2
                for s in plots.values()
            )]
            if not points:
                continue
        label = "Garden_" + other["asset"]
        stage(src / (other["id"] + ".glb"), dest / (label + ".glb"))
        rows.append(dict(asset=label, id=other["id"], scatter=points))
    cut = None
    for card, district_key in [
        (6, "burg"),
        (1, "markt"),
        (2, "torweg"),
        (12, "anschluss"),
        *LANE_ROADS.items(),
    ]:
        if not any(
            (card==8 and "Tanner" in plots)
            or (road_card(s, s["street_card"]) == card and (card != 25 or s.get("lane")))
            or (card == 1 and "LederSechs" in plots)
            or (card == 6 and "Whorl" in plots)
            or (card == 16 and s["asset"] in ("Rushlight", "Rawhide"))
            or (card == 1 and s["street_card"] == 25 and not s.get("lane"))
            for s in plots.values()
        ):
            continue
        row = next(
            q
            for q in json.loads((root / "art/strassen" / district_key / "city.json").read_text())
            if "cut" in q and (card != 12 or q["id"] == "ochsen_west")
        )
        district_cut = assemble.geo.Polygon(row["cut"])
        cut = district_cut if cut is None else cut.union(district_cut)
        if card == 12:
            first = json.loads((root / "art/strassen/ochsen.json").read_text())[0]
            cut = cut.union(assemble.geo.Polygon(first["cut"]))
        for path in roads(work.parent, card):
            tag = "Film" + path.stem if "Whorl" in plots or card in LANE_ROADS else path.stem
            if any(row["asset"] == tag for row in rows):
                continue
            stage(path, dest / (tag + ".glb"))
            rows.append(dict(asset=tag, kind="terrain", id=path.stem))
    boxes = district(base, plots)
    for r in rows:
        boxes.pop(r["asset"], None)
    if "BurgAcht" in plots:
        for key in plots:
            if plots[key]["previous"] not in boxes:
                raise ValueError("Нет контура " + plots[key]["previous"])
    items.extend(dict(r, asset=plots[r["asset"]]["previous"]) for r in rows if r["asset"] in plots)
    places = {
        "place." + v["trade"]: v
        for v in plots.values()
        if v["asset"] in ("Vintner", "Brewer", "Tanner", "Weaver", "Carpenter", "Midwife", "Greta", "Kin", "Escort", "Steam", "Receiver", "Factor", "Suetzel", "Wagoner", "Bakehouse", "Smithy", "Wright")
    }
    if places:
        # На стенде те же опоры, что в сборке, включая пять перенесённых точек.
        from approach import at, surfaces

        ground = base.floor(assemble.GROUND)
        furniture = json.loads((root / "art/geraete/placement.json").read_text())
        if "Wagoner" in plots:
            # Телега с бочкой и хлебная лопата уже стоят в общем срезе.
            for obj in items:
                if obj["id"] not in ("gear_barrelcart", "gear_peel", "gear_ovencart"):
                    continue
                tag = "Gear_" + obj["asset"]
                stage(src / (obj["id"] + ".glb"), dest / (tag + ".glb"))
                pt = obj["points"][0]
                rows.append(dict(asset=tag, origin=pt[:3], gear=dict(angle=pt[3], scale=pt[4])))
        # Точки меняются только при установке соответствующего дома.
        facades = {(rule["place"],asset):iter(points)
            for rule in json.loads((root / "art/geraete/facades.json").read_text())
            if rule["house"] in {p["id"] for p in plots.values()}
            for asset,points in rule["items"].items()}
        for entry in furniture["items"]:
            for index, pt in enumerate(entry["points"]):
                if pt["place"] not in places:
                    continue
                moved = facades.get((pt["place"], entry["asset"]))
                if moved is not None:
                    new = next(moved,None)
                    if new is None:
                        continue
                    pt = dict(new,place=pt["place"])
                if pt["place"] == "place.brewer" and entry["asset"] == "Wood":
                    continue
                spec = places[pt["place"]]
                xyz = pt["at"].copy()
                if len(xyz) == 2:
                    xyz.append(at(surfaces(work.parent, spec, ground), xyz))
                key = "Gear_" + entry["asset"] + str(index)
                stage(src / (entry["id"] + ".glb"), dest / (key + ".glb"))
                prior = next(obj for obj in items if obj["id"] == entry["id"])
                rows.append(
                    dict(
                        asset=key,
                        origin=xyz,
                        gear=pt,
                        earlier=prior["points"][index][:3] if index < len(prior["points"]) else xyz,
                    )
                )
(work / "game/row.json").write_text(json.dumps(items))
(dest / "series.json").write_text(
    json.dumps(
        dict(
            rows=rows,
            plots=plots,
            boxes=boxes,
            cameras=cameras(plots, base, work) if new else [],
            north=bool(NORTH.keys() & plots.keys()),
            fences=fences(base, plots) if new else {},
            sun={h: sun(h)["direction"] for h in (11, 18)},
        )
    )
)
