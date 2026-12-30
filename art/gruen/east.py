"""Дозорная тропа и подход к замковому мосту. Слой поверх дворов и плана доминиканцев."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import shapely as geo
from shapely import affinity

from plant import CITY, MODEL, ROOT, Model, xyz

HERE = Path(__file__).parent
sys.path.insert(0,str(ROOT/"art/strassen/burg"))
from road import AXIS

# Поворот у башни 15, обход бастеи с юга, восточная сторона Münzgasse.
ROUTES = {
    "South": [3.3,[(123,147),(130,143),(139,136),(150,128),(159,119),(170,109),(178,101),
                  (181,97),(186,94),(196,85),(208,75),(215,70),(220,66)]],
    "East": [2.3,[(220,49),(215,43),(210,40),(204,36),(201,29),(196,23)]],
    "Mint": [-.15,[(143,-146),(144,-155),(145,-166),(147,-181),(145,-186)]],
    "Burg": [.97,[(129,-10),(133,-15),(133,-38),(135,-45),(140.5,-47.6),(144.7,-53),
                   (148.9,-57),(149.6,-62),(153.4,-70.9),(159.476046,-74.360132)]],
}
WALL = {
    "South": [(128,148.5),(152,130.5),(178,106.5),(198,88.5),(218,72.5)],
    "East": [(221,44.12),(200,18.5)],
    "Mint": [(146.5,-146),(148.5,-165),(151,-183)],
}


def paint(atlas,ground):
    rng = np.random.default_rng(151321)
    points = defaultdict(list)
    red,green,blue = atlas.split()
    lawn = Image.new("L",atlas.size)
    grass,wear,moss = map(ImageDraw.Draw,(lawn,green,blue))
    houses = geo.union_all([geo.Polygon(b["outline"]) for b in json.loads(CITY.read_text())["buildings"]])
    patrol = {k:geo.LineString(v[1]) for k,v in ROUTES.items()}
    # Лестница BurgSued, двери башен и площадка бастеи остаются пустыми.
    free = geo.union_all([q.buffer(1.05) for q in patrol.values()]+[houses.buffer(.38),
        geo.Point(183,99.5).buffer(4.5),geo.Point(220,70).buffer(8.7),
        geo.Point(209,33.6).buffer(6.6),geo.Point(146.7,-190).buffer(7.5)])
    doors = []
    relief = ROOT/"art/buergerhaeuser/relief"
    for r in json.loads((relief/"plots.json").read_text()):
        if r.get("origin") and 110<r["origin"][0]<228:
            entry = json.loads((relief/(r["asset"]+".json")).read_text()).get("door")
            if entry:
                line = geo.LineString(entry["path"])
                doors.append(line.buffer(entry["width"]*.5+.29))
    free = free.union(geo.union_all(doors))
    geo.prepare(free)
    objects = []

    def pixel(p):
        return tuple(round((a+b)*10) for a,b in zip(p,(240,256)))

    def fill(draw,shape,value):
        for poly in geo.get_parts(shape):
            if poly.geom_type=="Polygon" and not poly.is_empty:
                draw.polygon([pixel(p) for p in poly.exterior.coords],int(value))

    def put(key,p,yaw,size):
        points[key].append([*xyz(ground,p),round(float(yaw),3),round(float(size),3)])

    def weeds(position,n,spread,types):
        for _ in range(n):
            p = position+rng.normal(0,spread,2)
            if free.intersects(geo.Point(p)) or any(q.distance(geo.Point(p))<.08 for q in objects):
                continue
            key = rng.choice(types)
            yaw,size = rng.uniform(0,360),rng.uniform(.62,1.17)
            # У дороги низкие розетки, жёсткие сухие стебли остаются вдоль стены.
            if -84<p[1]<0:
                continue
            put(key,p,yaw,size)

    def footprint(key,x,z,angle):
        w,d = {"Bed":(.60,1.20),"Trough":(.92,.33),"Midden":(.94,.72)}[key]
        shape = affinity.translate(affinity.rotate(geo.box(-w,-d,w,d),-angle),x,z)
        assert shape.disjoint(free) and all(shape.disjoint(b) for b in objects), (key,x,z)
        objects.append(shape)
        put(key,(x,z),angle,1)

    footprint("Bed",137.2,134.4,127)
    footprint("Trough",159.25,115.5,42)
    footprint("Bed",192.7,84.8,132)
    footprint("Midden",202.7,72.7,40)
    footprint("Trough",198.9,30.1,130)
    footprint("Bed",142.6,-165.1,175)
    footprint("Midden",142.7,-180.5,82)
    for k,raw in WALL.items():
        path = patrol[k]
        wall = geo.LineString(raw)
        for d in np.arange(0,path.length,.47):
            p = np.array(path.interpolate(d).coords[0])
            r = 3.75+.76*np.sin(.39*d)+.43*np.cos(.74*d)
            fill(grass,geo.Point(p).buffer(r+rng.uniform(-.28,.32)),rng.integers(162,234))
        for d in np.arange(0,wall.length,.57):
            p = np.array(wall.interpolate(d).coords[0])
            fill(grass,geo.Point(p).buffer(rng.uniform(1.7,2.4)),240)
            fill(moss,geo.Point(p).buffer(1.51),212)
        edge = wall.offset_curve(-1.38)
        for d in np.arange(0,edge.length,1.18):
            if rng.random()<.30:
                continue
            p = np.array(edge.interpolate(d).coords[0])
            weeds(p,6,.24,["Hay","Nettle","Orache","Nettle","Hay"])
        for d in np.arange(0,path.length,2.3):
            p = np.array(path.interpolate(d).coords[0])
            if rng.random()<.7:
                weeds(p,6,1.36,["Hay","Hay","Plantain"])
        # Тропа сужается между поворотами, расширяется перед дверями.
        for delta,value in [(1.09,154),(.83,73),(.54,7)]:
            fill(grass,path.buffer(delta),value)
        fill(wear,path.buffer(.67),181)
        fill(wear,path.buffer(.39),213)
        for d in np.arange(.1,path.length,.38):
            p = np.array(path.interpolate(d).coords[0])+rng.normal(0,.39,2)
            fill(grass,geo.Point(p).buffer(rng.uniform(.19,.62)),rng.integers(0,48))
            fill(wear,geo.Point(p).buffer(rng.uniform(.16,.47)),rng.integers(146,239))
        for door in doors:
            if door.distance(path)<4.:
                branch = geo.LineString([door.centroid,path.interpolate(path.project(door.centroid))])
                fill(grass,branch.buffer(.67),53)
                fill(grass,branch.buffer(.4),6)
                fill(wear,branch.buffer(.44),187)
    for obj in objects:
        fill(grass,obj.buffer(.12),18)
        fill(wear,obj.buffer(.19),61)
        if obj.area>2.65:
            fill(grass,obj.buffer(.48),36)
            for p in obj.exterior.segmentize(.32).coords:
                weeds(np.array(p),1,.25,["Hay","Plantain","Hay"])
        if obj.area<1.6:
            for d in np.arange(.05,obj.length,.26):
                p = np.array(obj.exterior.interpolate(d).coords[0])
                weeds(p,2,.29,["Orache","Hay","Plantain"])
    # Ось колёс совпадает с дорожной сеткой. Сохраняем перед мостом старое мощение.
    from shapely.ops import substring
    road = substring(AXIS,AXIS.project(geo.Point(107,-8)),AXIS.project(geo.Point(159.47,-74.36)))
    for edge in [road.offset_curve(-3.97),road.offset_curve(4.28)]:
        for d in np.arange(0,edge.length,.31):
            p = np.array(edge.interpolate(d).coords[0])
            if p[0]>156 or p[1]<-72 or (p[0]>140 and p[1]>-44):
                continue
            radius = .98+.44*np.sin(d*.5)+rng.uniform(-.18,.43)
            fill(grass,geo.Point(p).buffer(radius),rng.integers(152,238))
            if rng.random()<.18:
                weeds(p,3,.32,["Plantain","Plantain","Hay"])
    for edge in [((128,-18),(126.8,-37)),((137,-49.3),(146.9,-56.5)),
                 ((147.55,-58),(147.1,-65.7)),((137,-4.5),(111,-3.3))]:
        for p in geo.LineString(edge).segmentize(.45).coords:
            fill(grass,geo.Point(p).buffer(rng.uniform(.7,1.55)),229)
            if rng.random()<.29:
                weeds(np.array(p),3,.25,["Hay","Plantain"])
    # Карманы между лотком и берегом. Высокую траву не заносим на мост.
    for p in geo.LineString([(152.8,-53),(153.5,-59),(154.4,-66),(155.9,-68.5)]).segmentize(.39).coords:
        fill(grass,geo.Point(p).buffer(rng.uniform(.84,1.76)),rng.integers(163,228))
        if rng.random()<.54:
            weeds(np.array(p),3,.26,["Hay","Plantain"])
    # Отдельный посев сохраняет прежний рисунок колеи. У стока и торцов
    # мощения несколько поколений листьев растут из одной щели.
    seed = np.random.default_rng(151322)
    clumps = [(113,-6.2),(121,-11.7),(128,-7.2),(131,-17.4),(137,-21),
              (130.5,-29),(136,-35),(130,-39.8),(137,-48.9),(140.8,-44.7),
              (144.4,-55.3),(147.2,-58.1),(152.3,-56.7),(152.7,-61.3),
              (147.4,-64.7),(155.1,-67.3),(150.3,-70.3)]
    groups = []
    for center in clumps:
        patch = []
        count = seed.integers(3,8)
        for _ in range(90):
            p = center+seed.normal(0,[.145,.17])
            q = geo.Point(p)
            if (np.linalg.norm(p-center)>.36 or free.intersects(q) or road.distance(q)<1.49
                    or any(q.distance(a)<.112 for a in patch)):
                continue
            patch.append(q)
            if len(patch)==count:
                break
        if len(patch)<3:
            continue
        group = geo.MultiPoint(patch)
        assert all(group.distance(a)>2. for a in groups)
        groups.append(group)
        for j,q in enumerate(patch):
            put("Plantain",q.coords[0],seed.uniform(0,360),seed.uniform(.35,.55) if j%3==0 else seed.uniform(.51,.89))
    print("Burgstraße",len(groups),"clumps",sum(len(g.geoms) for g in groups),"rosettes")
    for door in doors:
        if door.distance(road)<6:
            fill(grass,door.buffer(.37),10)
    fill(grass,road.buffer(2.17),0)
    fill(wear,road.buffer(1.83),174)
    fill(wear,road.buffer(1.16),206)
    for a in [-.79,.79]:
        rail = road.offset_curve(a)
        fill(wear,rail.buffer(.21),217)
        fill(wear,rail.buffer(.105),91)
        for d in np.arange(.0,rail.length,.43):
            q = rail.interpolate(d)
            fill(wear,q.buffer(.113),rng.integers(67,107))

    for d in np.arange(.17,road.length,.81):
        q = road.interpolate(d)
        if q.x>146:
            fill(moss,q.buffer(1.48),73)
        if rng.random()<.72:
            p = np.array(q.coords[0])+rng.normal(0,.21,2)
            fill(wear,geo.Point(p).buffer(.092),rng.integers(0,18))
    # Размытие не трогает принятый рынок и запад города.
    for rect in [(106,-77,163,-3),(116,16,226,151),(137,-188,153,-141)]:
        box = (*pixel(rect[:2]),*pixel(rect[2:]))
        for band,radius in [(green,.63),(blue,2.7)]:
            band.paste(band.crop(box).filter(ImageFilter.GaussianBlur(radius)),box)
    red = ImageChops.lighter(red,lawn.filter(ImageFilter.GaussianBlur(2.3)))
    return Image.merge("RGB",(red,green,blue)),points


def finish(atlas,ground,work):
    atlas,points = paint(atlas,ground)
    previous = HERE/"east.json"
    status = {r["id"]:r["status"] for r in json.loads(previous.read_text())} if previous.exists() else {}
    rows = []
    for key,pts in sorted(points.items()):
        source = {"Bed":"Gruen","Orache":"Orchards","Midden":"Orchards"}.get(key,"West")
        trough = key=="Trough"
        name = "east_"+key.lower()
        rows.append(dict(id=name,asset=key,kind="prop",scene="00_Props" if trough else "03_Game",
                         source="art/geraete/Geraete.blend" if trough else f"art/gruen/{source}.blend",
                         points=pts,status=status.get(name,"trial"),collision=trough or key=="Bed",
                         distance=38 if key in {"Midden","Trough","Bed"} else 17))
    (work/"east.json").write_text("[\n"+",\n".join(json.dumps(row,separators=(",",":")) for row in rows)+"\n]\n")
    (work/"routes.json").write_text(json.dumps(ROUTES))
    print([(r["id"],len(r["points"])) for r in rows])
    return atlas


if __name__=="__main__":
    folder = Path(sys.argv[1])
    finish(Image.open(sys.argv[2]),Model(MODEL).floor("SM_Boden_Stadt"),folder).save(folder/"gardens.png")
