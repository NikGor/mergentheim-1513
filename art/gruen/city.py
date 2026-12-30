"""Список для приёмки. Не ставит модели в игру и не повышает статус."""
import json
from pathlib import Path
import sys

import numpy as np
import shapely as geo

sys.dont_write_bytecode = True
from plant import ROOT, MODEL, CITY, Surface, angle, xyz
from survey import ring, ITEM
from wette import ANCHOR, STREAM_DEPTH
sys.path.insert(0,str(ROOT/"tools"))
from stadtaufbau.geometry import Model, trim_ground
from stadtaufbau.assemble import accepted,add_ground,scatter
from export_to_game import check_glb,run

HERE = Path(__file__).resolve().parent
SOURCE = "art/gruen/Gruen.blend"


def plot(h):
    """Замок, подход к мельнице, сады за воротами. Проход 2,40 м."""
    plots = {"vegetable":(255.,-163.,297.,-128.),"fruit":(268.,-48.,303.,-18.),
             "north":(114.,-526.,132.,-514.),"south":(106.,-512.,122.,-500.),
             "hadertor":(36.,-278.,52.,-264.),"burggassentor":(265.,101.,281.,115.)}
    points = {}
    def place(tag,xy,yaw,size):
        points.setdefault(tag,[]).append([*xyz(h,xy),round(float(yaw),3),round(float(size),5)])
    for tag,(x,z,u,v) in plots.items():
        if tag in ("north","south"):
            box = geo.box(x,z,u,v)
            assert geo.Polygon(ring("gaerten-nord")).contains(box)
            assert geo.LineString(ring("weg-nord")).distance(box)>6.
            assert geo.Polygon(ring("pfaffenmuehle")).distance(box)>10.
            assert geo.LineString(ring("herrenmuehlkanal")).distance(box)>20.
        gate = tag in ("hadertor","burggassentor")
        if gate:
            def distance(name):
                return geo.box(x,z,u,v).distance(geo.LineString(ring(name)))-ITEM[name]["sw"]*.5
            road = min(map(distance,["weg-nord-rand","weg-so-rand","weg-so2-rand"]))
            ditch = min(map(distance,["stadtgraben","graben-schloss"]))
            print(tag,"free to road / ditch",round(road,3),round(ditch,3))
            assert road>3.9 and ditch>9.
        mid = (z+v)/2
        for a,b in [((x,z),(u,z)),((x,v),(u,v)),((x,z),(x,mid-1.2)),
                    ((x,v),(x,mid+1.2)),((u,z),(u,mid-1.2)),((u,v),(u,mid+1.2))]:
            delta = np.subtract(b,a)
            count = round(np.linalg.norm(delta)/1.8)
            for i in range(count):
                place("Hurdle",a+(i+.5)*delta/count,angle(delta),np.linalg.norm(delta)/count/1.8)
        if gate:
            for j in (-1,1):
                for i in range(3):
                    place(("Bed","Onion","Bean")[i],(x+2.35+1.93*i,mid+3.62*j),180*(i%2),1.)
                place("Apple"+("B" if j<0 else "A" if tag=="hadertor" else "C"),
                      (x+10.9+.68*j,mid+3.55*j),116*j+(56 if tag=="hadertor" else 0),.94+j*.07)
        elif tag=="fruit":
            for j in range(4):
                for i in range(5):
                    place("Apple"+"ABC"[(2*i+j)%3],(x+4.+6.7*i,z+4.+7.3*j),
                          (137*i+74*j)%360,.87+((i+3*j)%7)*.03)
        elif tag in ("north","south"):
            for j in (-1,1):
                for i in range(6):
                    crop = ("Bed","Onion","Bean")[(i//2+j+int(tag=="north"))%3]
                    place(crop,(x+2.7+1.93*i,mid+3.1*j),180*(i%2),1.)
        else:
            for j in range(8):
                for i in range(12):
                    # Свободная восточная часть для трав, воды и работы. Без заполнения огорода сеткой.
                    crop = ("Bed","Onion","Bean")[i//4]
                    place(crop,(x+2.7+1.95*i+(i//4)*.69,z+3.1+3.9*j+(j//4)*1.25),180*((i+j)%2),1.)
    return points


def market_grass():
    """Редкие пучки в наружном шве двух каменных желобов. Высоту даёт сборка улицы."""
    from layout import CROSSINGS, ZW, ZE, BANK
    from surface import Mesh, stream, bank_height, DEPTH, HALF
    wells = np.array([w["at"][:2] for w in json.loads(CITY.read_text())["wells"]])
    rows = []
    clear = []
    sets = {ZW:[(-1,55.55,2),(1,58.8,3),(-1,65.1,2),(1,76.05,2)],
            ZE:[(1,56.84,3),(1,59.42,2),(-1,65.72,2),(-1,74.64,3)]}
    for axis,groups in sets.items():
        mesh = Mesh()
        stream(mesh,axis)
        for tri,_ in mesh.data["Water"]:
            for _,z,h in tri[:,:3]:
                assert abs(h-(bank_height(z)-DEPTH+STREAM_DEPTH))<1e-6
        shore = Surface(np.array([tri[:,[0,2,1]] for tri,_ in mesh.data["COL"]]))
        for side,base,n in groups:
            for i in range(n):
                k = len(rows)
                z = round(base+i*.115+.012*(k%3),3)
                offset = BANK-.004-.003*(k%5)
                at = [round(axis+side*offset,3),z]
                scale = round(.18+.022*((k*7)%6),3)
                radius = .36*scale  # Включает прозрачные углы Tuft во всех поворотах.
                assert offset-radius>HALF
                assert abs(shore.height(at)-bank_height(z))<1e-5
                assert np.linalg.norm(wells-at,axis=1).min()>2.+radius
                clear.extend(max(a-z,z-b)-radius for a,b in CROSSINGS[axis])
                rows.append(dict(at=at,angle=(k*137)%360,scale=scale))
    assert min(clear)>1.5
    print("Stadtbach tufts, free to crossings (m)",len(rows),round(min(clear),3))
    return rows


def catalog(plan,h):
    data = {}
    for points in [plan[k]["points"] for k in ("yard","river","slope")]+[plot(h)]:
        for key,rows in points.items():
            data.setdefault(key,[]).extend(rows)
    data["Tuft"].extend(market_grass())
    for group in plan["slope"]["groups"]:
        data.setdefault("Vine",[]).extend(group["plants"])
        for row in group["rows"]:
            key = "VineRow"+(str(int(row[5])) if row[5] else "")
            data.setdefault(key,[]).append(row[:5])
    items = []
    def add(key,kind,**kwargs):
        items.append(dict(id="gruen_"+key.lower(),source=SOURCE,scene="03_Game",
                          asset=key,kind=kind,status="trial",**kwargs))
    for key,rows in sorted(data.items()):
        tree = key.startswith(("Apple","Willow"))
        row = key.startswith("VineRow")
        distance = 180 if tree else 160 if row else {"Bed":49,"Onion":49,"Bean":49,"Hurdle":85,"Vine":24,"Tuft":22}[key]
        add(key,"tree" if tree else "prop",distance=distance,near=24 if row else 0,
            collision=not row and key!="Tuft",points=rows)
    for key in ("WettePool","WetteEdge"):
        point = ANCHOR.copy()
        if key=="WettePool":
            point[2] -= .035
        add(key,"prop",distance=125,collision=False,points=[point])
    for key,zone in [("Stream","river"),("Runoff","outlet")]:
        add(key,"terrain",outline=plan[zone]["cut"],
            probes=[p[:2] for p in plan[zone]["walk"] if geo.Polygon(plan[zone]["cut"]).contains(geo.Point(p[:2]))])
    return {"items":items}


def check(items,path,blend):
    """Общий экспортёр и сборщик работают на копиях в кеше. Строки в файле остаются trial."""
    run(["blender","-b","--factory-startup","--disable-autoexec",blend,"-t","3","--python-exit-code","1",
         "-P",HERE/"batch.py","--",path/"list.json"],"PASS green batch")
    ground_mesh = Model(MODEL)
    surface = ground_mesh.floor("SM_Boden_Stadt")
    plots = []
    for row in sorted(accepted([{**it,"status":"accepted"} for it in items]),key=lambda r:r["kind"]!="terrain"):
        asset = row["asset"]
        item = dict(asset=asset,kind=row["kind"])
        print("Checking",asset,flush=True)
        out = path/(asset+".glb")
        check_glb(out,terrain=row["kind"]=="terrain",visual_only=not row.get("collision",True))
        model = Model(out)
        if item["kind"]=="terrain":
            add_ground(row,model,surface,item,plots)
            boundary = geo.Polygon(row["outline"])
            seam = {}
            for v,n,f in ground_mesh.triangles("SM_Boden_Stadt"):
                trim_ground(v,n,f,boundary,seam)
            skin = model.floor("SM_"+asset+"_LOD0",walkable_only=True)
            col = model.floor("COL_"+asset)
            peak = max(abs(layer.height(q,.001)-y) for q,y in seam.items() for layer in (skin,col))
            print("edge points, seam intersections (mm)",item["edge_error"]*1000,peak*1000,flush=True)
            assert peak<.01
        else:
            scatter(row,surface,plots,item)
            if not asset.startswith(("VineRow","Wette")):
                assert all(abs(surface.height(v[:2])-v[2])<.01 for v in item["points"])
        out.unlink()
    print("PASS list",len(items),"rows")


if __name__=="__main__":
    path = Path(sys.argv[1])
    plan = json.loads((path/"stage/planting.json").read_text())
    book = catalog(plan,Model(MODEL).floor("SM_Boden_Stadt"))
    dest = path/"list.json"
    dest.write_text(json.dumps(book,ensure_ascii=False,separators=(",",":"))+"\n")
    check(book["items"],path,Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/SOURCE)
