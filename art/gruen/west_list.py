"""Подставить дворы внутри стен вместо учебного двора в памяти сборщика."""
import json
import sys
from pathlib import Path


def points(row):
    # Одна из опушек уже лежит на внешнем рельефе за срезом SM_Boden_Stadt.
    count = 3 if row["id"] in {"wach_grove","tauber_grove","tauber_wall"} else 2
    return [dict(at=p[:count],angle=p[3],scale=p[4]) for p in row["points"]]


def listing(folder_points=None):
    folder = Path(__file__).parent
    original = json.loads((folder/"city.json").read_text())["items"]
    west = json.loads(((folder_points or folder)/"west.json").read_text())["items"]
    if not folder_points:
        for name in ("east.json","northwest.json","wach.json","tauber.json"):
            west.extend(row for row in json.loads((folder/name).read_text()) if row["status"]=="accepted")
    for row in original:
        if row["asset"] in {"AppleA","AppleB","AppleC","Bean","Bed","Hurdle","Onion","Tuft"}:
            row["points"] = [p for p in row["points"] if not (
                isinstance(p,list) and -145 < p[0] < -90 and -5 < p[1] < 24)]
            assert row["points"]
    # Высота в west.json нужна для автономной пробы. На выпуске её задаёт
    # at_ground по фактической коллизии установленного дорожного среза.
    for row in west:
        row["points"] = points(row)
    return original+west


def northwest_houses(work,root,wach=False):
    """Два снимка plots.json до и после приёмки партий, только для сравнения."""
    import math

    known = {r["id"] for r in json.loads((work/"before.json").read_text())}
    rows = []
    for row in json.loads((work/"after.json").read_text()):
        if row["id"] in known:
            continue
        model = root/row["source"]
        spec = json.loads(model.with_suffix(".json").read_text())
        delta = [a-b for a,b in zip(row["street"],row["origin"])]
        row.update(front=[x/math.hypot(*delta) for x in delta],old="SM_"+spec["previous"],
                   file=str(model.with_suffix(".glb")))
        rows.append(row)
    assert len(rows)==(95 if wach else 39)
    (work/"houses.json").write_text(json.dumps(rows))


def seat(work,east=False,northwest=False,wach=False,tauber=False):
    """Проверить экспорт и повторить штатный scatter на копии выпуска до съёмки."""
    from plant import Model, MODEL, ROOT
    import shapely as geo
    sys.path.insert(0,str(ROOT/"tools"))
    from stadtaufbau.assemble import accepted, scatter
    from export_to_game import check_glb

    city = work/"game/assets/city"
    if east:
        filename = "tauber.json" if tauber else "wach.json" if wach else "east.json"
        data = {"items":json.loads((work/filename).read_text())}
        if wach:
            northwest_houses(work,ROOT,True)
            data["items"].extend(json.loads((work/"northwest.json").read_text()))
        if northwest:
            northwest_houses(work,ROOT)
            old = json.loads((work/"prior-east.json").read_text())
            prev = next(r for r in old if r["id"]=="east_plantain")
            current = next(r for r in data["items"] if r["id"]=="east_plantain")
            data["items"] = [dict(prev,id="prev_plantain"),current,*json.loads((work/"northwest.json").read_text())]
        trial = [dict(r,points=points(r)) for r in data["items"]]
    else:
        data = json.loads((work/"west.json").read_text())
        trial = listing(work)
    rows = {r["id"]:r for r in accepted([dict(r,status="accepted") for r in trial])}
    plots = []
    for item in json.loads((city/"manifest.json").read_text())["items"]:
        if item["kind"]!="terrain":
            continue
        model = Model(city/(item["id"]+".glb"))
        surface = model.floor("COL_"+item["asset"])
        area = geo.union_all(surface.polygons)
        geo.prepare(area)
        plots.append((area,surface,None,None))
    floor = Model(MODEL).floor("SM_Boden_Stadt")
    delta = []
    for row in data["items"]:
        key = row["asset"]
        if east:
            reuse = {"Bed":"west_bed","Plantain":"west_plantain","Hay":"west_hay",
                     "Nettle":"west_nettle","Trough":"gear_trough","Tuft":"gruen_tuft",
                     "Linden":"west_linden","Walnut":"west_walnut","Vine":"gruen_vine",
                     "Elder":"west_elder","GardenWall":"west_gardenwall",
                     "WillowA":"gruen_willowa","WillowB":"gruen_willowb"}.get(key)
            row["reuse"] = reuse
            path = city/(reuse+".glb") if reuse else work/(key+".glb")
        else:
            path = work/(key+".glb") if "West.blend" in row["source"] else city/("gruen_"+key.lower()+".glb")
        check_glb(path,visual_only=not row["collision"])
        item = {}
        scatter(rows[row["id"]],floor,plots,item)
        delta.extend(abs(p[2]-q[2]) for p,q in zip(row["points"],item["points"]))
        row["points"] = item["points"]
    print("PASS",len(rows),"rows,",len(delta),"points, max delta",max(delta))
    (work/"seated.json").write_text(json.dumps(data["items"] if east else data))


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1] in ("--seat","--east","--northwest","--wach","--tauber"):
        seat(Path(sys.argv[2]),sys.argv[1]!="--seat",sys.argv[1]=="--northwest",sys.argv[1]=="--wach",sys.argv[1]=="--tauber")
    else:
        print(json.dumps({"items":listing()},separators=(",",":")))
