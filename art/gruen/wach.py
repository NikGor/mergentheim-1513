"""Два рукава Wachbach, дорога на Boxberg и дворы последних партий."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import shapely as geo
from shapely import affinity
from shapely.ops import substring

from plant import CITY, MODEL, ROOT, Model, xyz
from survey import ITEM
from northwest import ROUTES

HERE = Path(__file__).parent
ROAD = geo.LineString(ITEM["weg-west"]["subs"][0][0])
MILL = geo.LineString([(-297.3,48.2),(-297.5,41.6),(-298.1,36.9),(-299.05,33.2),
                       (-300.4,30.9),(-302.3,29.3),(-304.4,28.8),(-307.4,28.8)])
FORD = geo.LineString([(-291,42.7),(-288,37),(-284,33.8),(-282,30),(-281.5,26.8)])
# Устья и подъезды из паспорта мостков. Не ведём посадки через площадки и кирпичный двор.
PLANKS = [(-264.29,23.88),(-277.25,33.98),(-305.41,56.52),(-320.63,64.55)]
MILLS = geo.union_all([geo.box(-331,12,-306.5,37),geo.box(-372,34,-324,79)])


def fill(draw,shape,pixel,value):
    for poly in geo.get_parts(shape):
        if poly.geom_type=="Polygon" and not poly.is_empty:
            draw.polygon([pixel(p) for p in poly.exterior.coords],int(value))


def banks(ground,put):
    rng = np.random.default_rng(151323)
    keep = geo.union_all([ROAD.buffer(4.7),MILL.buffer(3.2),FORD.buffer(2.1),MILLS,
                          geo.box(-321,104,-302,130)])
    stems = []
    for key in ["wachbach","wachbach-ost"]:
        channel = geo.LineString(ITEM[key]["subs"][0][0])
        main = key=="wachbach"
        rim = ITEM[key]["sw"]*.5
        for sign in (-1,1):
            bank = channel.offset_curve(sign*(rim+2.68))
            water = channel.offset_curve(sign*(rim+.86))
            # Срезанные головы чередуются с высокими деревьями на сухом гребне.
            for d in np.arange(0,bank.length,2.1):
                q = bank.interpolate(d)
                if not (-355<q.x<-245 and -23<q.y<(148 if main else 70)):
                    continue
                if rng.random()>.43 or keep.intersects(q) or any(t.distance(q)<4.5 for t in stems):
                    continue
                stems.append(q)
                kind = rng.choice(["WillowA","WillowB","Alder"])
                size = rng.uniform(.72,1.21) if kind!="Alder" else rng.uniform(.56,1.01)
                angle = rng.uniform(0,360)
                # Окно с боевого хода на дверь мельницы. Потребление случайных чисел
                # сохраняем, чтобы осока и остальные деревья остались на местах.
                if q.distance(geo.LineString([(-234,18.55),(-315,28.8)]))<3.25:
                    continue
                if kind=="Alder" and -307<q.x<-306 and 64<q.y<65:
                    q = geo.Point(q.x+2.55,q.y+2.97)
                    assert keep.disjoint(q)
                put(kind,q.coords[0],angle,size)
            for d in np.arange(0,water.length,.81):
                q = water.interpolate(d)
                if not (-355<q.x<-246 and -14<q.y<(135 if main else 69)) or rng.random()>.52:
                    continue
                for _ in range(rng.integers(3,10)):
                    p = np.array(q.coords[0])+rng.normal(0,.27,2)
                    pt = geo.Point(p)
                    if keep.intersects(pt) or channel.distance(pt)<rim+.57:
                        continue
                    put("Sedge",p,rng.uniform(0,360),rng.uniform(1.13,2.21))
    # Вблизи заменяем именно те стволы, которые стоят в forest.dat. У дальних
    # остаются исходные трансформации, силуэт им даст последний уровень кроны.
    trees = np.load(ROOT/"art/stadtmodell/umland.npz")["trees"]
    for x,z,h,variant in trees:
        if -710<x<-229 and -150<z<345 and ROAD.distance(geo.Point(x,z))<150:
            size = [.99,1.21,.88,1.11][int(variant)%4]
            put("Grove",(x,z),variant*47.56,size,h)


def causeway(put):
    # Прямоугольник под основной картой. Сдвиг вдоль оси дороги сохраняет
    # все 308 м пути и подъезд к мельнице в полосе высотой 51,2 м.
    def pixel(q):
        x,z=q
        return round((x+562)*16),round((z+.53*x+141)*10)
    rng = np.random.default_rng(15132304)
    atlas = Image.new("RGB",(5120,512),(0,128,0))
    sod,wear,strength = atlas.split()
    grass,dirt,reach = map(ImageDraw.Draw,(sod,wear,strength))
    for line,width in [(substring(ROAD,24,ROAD.length),4.45),(MILL,2.35),(FORD,1.62)]:
        cattle = line is FORD
        fill(reach,line.buffer(width+.28),pixel,255)
        fill(grass,line.buffer(width+.64),pixel,224)
        fill(grass,line.buffer(2.12 if width>4 else width*.77),pixel,93)
        fill(grass,line.buffer(1.62 if width>4 else width*.6),pixel,5)
        for d in np.arange(.1,line.length,.26):
            q = np.array(line.interpolate(d).coords[0])
            p = geo.Point(q+rng.normal(0,.23,2))
            if not cattle:
                growth = .54+.4*np.sin(.39*d)+.18*np.cos(.79*d)
                fill(grass,p.buffer(rng.uniform(.18,.48)),pixel,180*growth)
            fill(dirt,p.buffer(rng.uniform(.09,.31)),pixel,rng.integers(101,188) if not cattle else rng.integers(38,99))
        if cattle:
            continue
        for sign in [-1,1]:
            rail = line.offset_curve(sign*.77)
            fill(dirt,rail.buffer(.31),pixel,193)
            fill(dirt,rail.buffer(.15),pixel,66)
            fill(grass,rail.buffer(.3),pixel,0)
            for d in np.arange(.12,rail.length,.33):
                q = rail.interpolate(d)
                fill(dirt,q.buffer(rng.uniform(.11,.18)),pixel,rng.integers(53,114))
            verge = line.offset_curve(sign*(width-.98 if width>4 else 2.24))
            for d in np.arange(0,verge.length,.41):
                q = np.array(verge.interpolate(d).coords[0])
                radius = rng.uniform(.64,1.48) * (1 if width>4 else .61)
                fill(grass,geo.Point(q).buffer(radius),pixel,rng.integers(144,230))
                if q[0]<-496 or q[0]>-255 or rng.random()>.17+.13*np.sin(.61*d):
                    continue
                for _ in range(3):
                    p = q+rng.normal(0,.74,2)
                    pt = geo.Point(p)
                    if ROAD.distance(pt)>2.24 and MILL.distance(pt)>1.87 and FORD.distance(pt)>1.82 and MILLS.disjoint(pt):
                        put("Verge",p,rng.uniform(0,360),rng.uniform(.45,.94))
    # Бровка из примятой осоки вдоль спуска. Сам водопой оставляем открытым.
    for sign in (-1,1):
        bank = FORD.offset_curve(sign*1.14)
        for d in np.arange(0,bank.length,.31):
            q = bank.interpolate(d)
            fill(grass,q.buffer(rng.uniform(.17,.61)),pixel,rng.integers(63,196))
    for a,b in zip(PLANKS[::2],PLANKS[1::2]):
        direction = np.subtract(b,a)
        delta = 2.85*direction/np.linalg.norm(direction)
        for toe in [a-delta,b+delta]:
            for i in range(58):
                q = geo.Point(toe+rng.normal(0,1.46,2))
                if ROAD.distance(q)<2.46:
                    fill(dirt,q.buffer(rng.uniform(.23,.77)),pixel,rng.integers(26,104))
                    fill(grass,q.buffer(.49),pixel,14)
    return Image.merge("RGB",[band.filter(ImageFilter.GaussianBlur(radius))
                              for band,radius in [(sod,2.2),(wear,.77),(strength,4.6)]])


def yards(atlas,put,work):
    rng = np.random.default_rng(15132356)
    relief = ROOT/"art/buergerhaeuser/relief"
    plan = json.loads(CITY.read_text())
    plots = json.loads((relief/"plots.json").read_text())
    by_id = {r["id"]:r for r in plots}
    names = set("""Newroom Lathebed Traces Oats Spindleturn Pageboy Damson Roofboard Pelt Sole Herbpot
        Needler Dibber Broadloom Hemline Toolbin Oakpile Hayfork Mow Loftbeam Finecloth Shoulder
        Broomstick Dado Reedvine Manservant Crabapple Drawknife Shingler Taproom Atticroom Cinderpot
        Longroom Spokeshave Haycart Saltpan Whey Doorpost Plankstack Hoops Sawhorse Oatbag Backroom
        Slipper Apricot Parlour Beanpole Packrope Quinceyard Ringturn Loaf Embroidery Vinetie
        Cloverhouse Feedbin Cupbearer""".split())
    live = {r["id"]:r["asset"] for r in plots if r["asset"] in names}
    print("Plots",len(live),"missing",sorted(names-set(live.values())))
    homes = {h["id"]:geo.Polygon(h["outline"]) for h in plan["buildings"]}
    doors,paths,drives = [],{},{}
    for r in plots:
        if not r.get("origin") or r["origin"][0]>-30:
            continue
        spec = json.loads((relief/(r["asset"]+".json")).read_text())
        if not spec.get("door"):
            continue
        door = spec["door"]
        line = geo.LineString(door["path"])
        doors.append(line.buffer(door["width"]*.5+.32))
        if r["id"] in live:
            paths[r["id"]] = line
            if spec["trade"]=="barn":
                drives[r["asset"]]=[r["origin"][2],door["path"]]
    routes = work/"routes.json"
    previous = json.loads(routes.read_text()) if routes.exists() else ROUTES
    routes.write_text(json.dumps({**previous,**drives}))
    keep = [geo.LineString(line).buffer(1.05) for y,line in ROUTES.values()]
    for filename in ["west.json","northwest.json","east.json"]:
        data = json.loads((HERE/filename).read_text())
        for row in data["items"] if isinstance(data,dict) else data:
            if row["collision"]:
                radius = 1.49 if row["kind"]!="tree" else .85
                keep.extend(geo.Point(p[:2]).buffer(radius) for p in row["points"] if p[0]<-30)
    avoid = geo.union_all([geo.union_all(list(homes.values())).buffer(.4),*doors,*keep])
    geo.prepare(avoid)
    red,green,blue = atlas.split()
    lawn = Image.new("L",atlas.size)
    cut = Image.new("L",atlas.size,255)
    grass,clear,wear = map(ImageDraw.Draw,(lawn,cut,green))
    def pixel(q):
        return round((q[0]+240)*10),round((q[1]+256)*10)
    placed = []
    garden = {"Herbpot","Dibber","Damson","Lathebed","Broadloom","Crabapple","Shingler",
              "Broomstick","Oatbag","Backroom","Quinceyard","Slipper","Parlour","Loaf"}
    for yard in plan["yards"]:
        key=yard["owner"]
        if key not in live or yard["kind"]!="court":
            continue
        area=geo.Polygon(yard["polygon"][0],yard["polygon"][1:])
        usable=area.buffer(-.44)
        if usable.is_empty:
            continue
        fill(grass,usable,pixel,181)
        for q in geo.get_parts(usable):
            for d in np.arange(0,q.exterior.length,.71):
                p=q.exterior.interpolate(d)
                fill(grass,p.buffer(rng.uniform(.31,1.04)),pixel,rng.integers(122,221))
        if live[key] not in garden:
            continue
        origin=by_id[key]["origin"]
        axis=np.array(by_id[key]["street"])-origin[:2]
        yaw=np.degrees(np.arctan2(axis[0],axis[1]))
        for kind in ["Bed","Trough"]:
            w,h=(.6,1.2) if kind=="Bed" else (.92,.33)
            box=affinity.rotate(geo.box(-w,-h,w,h),-yaw)
            options=[]
            x,z,u,v=area.bounds
            for _ in range(90):
                p=rng.uniform([x,z],[u,v])
                if not usable.contains(geo.Point(p)):
                    continue
                shape=affinity.translate(box,*p)
                if (not area.contains(shape) or avoid.intersects(shape)
                        or any(obj.distance(shape)<.67 for obj in placed)):
                    continue
                gap=shape.distance(homes[key])
                options.append((abs(gap-(1.4 if kind=="Bed" else .67)),shape,p))
            if options:
                _,shape,p=min(options,key=lambda o:o[0])
                placed.append(shape)
                put(kind,p,yaw,1.)
                fill(clear,shape.buffer(.26),pixel,18)
                fill(wear,shape.buffer(.3),pixel,69)
    for key,line in paths.items():
        barn=live[key] in drives
        width=1.09 if barn else .62
        fill(clear,line.buffer(width+.28),pixel,94)
        fill(clear,line.buffer(width),pixel,14)
        fill(wear,line.buffer(width*.83),pixel,188)
        if not barn:
            continue
        for sign in (-1,1):
            wheel=line.offset_curve(sign*.67)
            fill(wear,wheel.buffer(.21),pixel,214)
            fill(wear,wheel.buffer(.096),pixel,71)
            side=line.offset_curve(sign*1.72)
            for d in np.arange(0,min(7,side.length),.71):
                q=np.array(side.interpolate(d).coords[0])
                for _ in range(6):
                    p=q+rng.normal(0,.35,2)
                    pt=geo.Point(p)
                    if avoid.disjoint(pt) and all(pt.distance(s)>.24 for s in placed):
                        put("Straw",p,rng.uniform(0,360),rng.uniform(.56,1.03))
    green_mask=ImageChops.difference(green,atlas.getchannel(1)).point(lambda a:255 if a else 0)
    green.paste(green.filter(ImageFilter.GaussianBlur(.68)),mask=green_mask.filter(ImageFilter.MaxFilter(3)))
    red=ImageChops.darker(ImageChops.lighter(red,lawn.filter(ImageFilter.GaussianBlur(2.6))),
                          cut.filter(ImageFilter.GaussianBlur(2.2)))
    return Image.merge("RGB",(red,green,blue))


def finish(atlas,ground,work):
    rows=[]
    points=defaultdict(list)
    def put(key,p,yaw,size,height=None):
        pos=xyz(ground,p) if height is None else [round(float(x),5) for x in [*p,height]]
        points[key].append([*pos,round(float(yaw),3),round(float(size),3)])
    banks(ground,put)
    lane=causeway(put)
    town=yards(atlas,put,work)
    result=Image.new("RGB",(5120,5120))
    result.paste(town)
    result.paste(lane,(0,4608))
    previous=HERE/"wach.json"
    status={r["id"]:r["status"] for r in json.loads(previous.read_text())} if previous.exists() else {}
    for key,asset,source,distance in [
            ("WillowA","WillowA","Gruen",179),("WillowB","WillowB","Gruen",179),
            ("Alder","Linden","West",194),("Grove","Walnut","West",1450),
            ("Sedge","Tuft","Gruen",44),("Verge","Tuft","Gruen",28),
            ("Bed","Bed","Gruen",38),("Trough","Trough","Geraete",38),("Straw","Hay","West",17)]:
        name="wach_"+key.lower()
        tree=key in ("WillowA","WillowB","Alder","Grove")
        trough=key=="Trough"
        rows.append(dict(id=name,asset=asset,kind="tree" if tree else "prop",scene="00_Props" if trough else "03_Game",
                         source="art/geraete/Geraete.blend" if trough else f"art/gruen/{source}.blend",
                         points=points[key],status=status.get(name,"trial"),collision=tree or key in ("Bed","Trough"),
                         distance=distance))
    assert all(r["points"] for r in rows)
    (work/"wach.json").write_text("[\n"+",\n".join(json.dumps(r,separators=(",",":")) for r in rows)+"\n]\n")
    print([(r["id"],len(r["points"])) for r in rows])
    return result


if __name__=="__main__":
    folder=Path(sys.argv[1])
    finish(Image.open(sys.argv[2]),Model(MODEL).floor("SM_Boden_Stadt"),folder).save(folder/"gardens.png")
