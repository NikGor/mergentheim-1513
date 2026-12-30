"""Дозорная тропа от Hadertor до Mühlwehrtor и дворы партий 3–4."""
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

HERE = Path(__file__).parent
ROUTES = {
    "Gate":[-1,[(39,-226),(25,-230),(17,-231),(11,-229.9),(5,-231.5),(-12,-235),(-22,-237),
                (-41,-238),(-57,-233.5),(-63,-232),(-69,-231),(-89,-225),(-109,-215)]],
    "Reed":[-.9,[(-109,-215),(-120,-210.5),(-126,-205.6),(-134,-204.8),(-155,-189.2),
                 (-162,-181.4),(-173,-166),(-177,-159),(-182,-154),(-187,-144),(-191,-133),(-195,-120)]],
    "Mill":[.48,[(-195,-120),(-201.8,-106),(-207.8,-92),(-209.9,-86),(-219.2,-55),
                 (-226,-28),(-226,-21),(-229,-11),(-226,-2),(-225,1.5)]],
}
BARNS = ("Pulp","Doorleaf","Splitwood","Flitch","Rick","Mousehole")
TOWERS = [(11.2,-232.4),(-22.2,-240.1),(-63.2,-233.9),(-127.3,-208),(-180.4,-160.2),
          (-198.7,-120),(-210.6,-89.6),(-229.2,-21.9)]


def finish(atlas,ground,work):
    rng = np.random.default_rng(15132208)
    red,green,blue = atlas.split()
    lawn = Image.new("L",atlas.size)
    cut = Image.new("L",atlas.size,255)
    grass,wear,moss,clear = map(ImageDraw.Draw,(lawn,green,blue,cut))
    routes = ROUTES.copy()
    patrol = geo.LineString([p for y,line in ROUTES.values() for p in line])
    loop = geo.LineString(ITEM["stadtmauer"]["subs"][0][0])
    wall = substring(loop,loop.project(geo.Point(38,-232)),loop.project(geo.Point(-235,-3)))
    plan = json.loads(CITY.read_text())
    houses = [geo.Polygon(h["outline"]) for h in plan["buildings"]]
    # Незаконченные стороны переулков у пресса и западной стены. Привязка
    # к плану не зависит от того, когда автор домов примет следующие партии.
    reserve = {h["id"] for h in plan["buildings"] if
               (h["block"]=="block-17" and -174<h["plot"][1]<-141 and h["plot"][0]<-50)
               or (h["block"]=="block-18" and h["plot"][0]<-155)}
    reserved = geo.union_all([geo.Polygon(h["outline"]) for h in plan["buildings"] if h["id"] in reserve]+
                             [geo.Polygon(y["polygon"][0]) for y in plan["yards"] if y["owner"] in reserve])
    relief = ROOT/"art/buergerhaeuser/relief"
    doors = []
    for row in json.loads((relief/"plots.json").read_text()):
        if not row.get("origin") or row["origin"][0]>45 or row["origin"][1]>9:
            continue
        spec = json.loads((relief/(row["asset"]+".json")).read_text())
        if not spec.get("door"):
            continue
        door = spec["door"]
        line = geo.LineString(door["path"])
        doors.append(line.buffer(door["width"]*.5+.35))
        if row["asset"] in BARNS:
            routes[row["asset"]] = [row["origin"][2],door["path"]]
    assert set(BARNS)<=routes.keys()
    free = geo.union_all([patrol.buffer(1.05),wall.buffer(.98),reserved.buffer(.37),geo.union_all(houses).buffer(.36),
                          *doors,*[geo.Point(q).buffer(3.35) for q in TOWERS]])
    geo.prepare(free)
    points = defaultdict(list)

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
            if not free.intersects(geo.Point(p)):
                put(rng.choice(types),p,rng.uniform(0,360),rng.uniform(.61,1.12))

    def trail(path,width):
        for factor,value in [(1.58,174),(1.17,89),(.76,7)]:
            fill(clear,path.buffer(width*factor),value)
        fill(wear,path.buffer(width),167)
        fill(wear,path.buffer(width*.63),210)
        for d in np.arange(.1,path.length,.37):
            p = np.array(path.interpolate(d).coords[0])+rng.normal(0,.42*width,2)
            fill(clear,geo.Point(p).buffer(rng.uniform(.18,.59)*width),rng.integers(0,54))
            fill(wear,geo.Point(p).buffer(rng.uniform(.1,.4)),rng.integers(146,239))

    # Кромка идёт от камня внутрь. У башен оставляем площадки перед входами.
    for d in np.arange(.05,wall.length,.42):
        p = wall.interpolate(d)
        fill(moss,p.buffer(1.55),208)
        fill(grass,p.buffer(rng.uniform(2.1,2.95)),233)
    edge = wall.offset_curve(-1.48)
    for d in np.arange(0,edge.length,1.56):
        if rng.random()<.54:
            weeds(np.array(edge.interpolate(d).coords[0]),rng.integers(4,11),.33,["Nettle","Hay","Nettle"])
    for d in np.arange(.2,patrol.length,.37):
        p = patrol.interpolate(d)
        radius = 3.32+.81*np.sin(.39*d)+.46*np.cos(.74*d)
        fill(grass,p.buffer(radius+rng.uniform(-.28,.32)),rng.integers(174,240))
        if rng.random()<.08:
            weeds(np.array(p.coords[0]),7,1.31,["Hay"])
    trail(patrol,.75)
    for pos in TOWERS:
        q = geo.Point(pos)
        trail(geo.LineString([q,patrol.interpolate(patrol.project(q))]),.64)
    for door in doors:
        if door.distance(patrol)<3.6:
            fill(clear,door,17)

    # Жилые дворы у огородника и у плетельщика. У ворот повозок ничего твёрдого.
    old = json.loads((HERE/"west.json").read_text())["items"]
    existing = geo.union_all([geo.Point(p[:2]).buffer(1.52) for row in old if row["collision"] for p in row["points"]])
    for key,x,z,yaw in [("Bed",-62.6,-213.2,4),("Trough",-54,-209.55,0),
                        ("Bed",-68.6,-225.5,15),("Trough",-69.1,-228.4,15)]:
        w,h = (.6,1.2) if key=="Bed" else (.92,.33)
        box = affinity.translate(affinity.rotate(geo.box(-w,-h,w,h),-yaw),x,z)
        assert free.disjoint(box) and existing.disjoint(box), (key,x,z)
        free = free.union(box.buffer(.13))
        put(key,(x,z),yaw,1)
        fill(grass,box.buffer(1.7),185)
        fill(clear,box.buffer(.28),31)
        fill(wear,box.buffer(.35),68)
        for p in box.exterior.segmentize(.39).coords:
            weeds(np.array(p),2,.35,["Hay","Nettle","Hay"])

    # Общий въезд у Flitch и Rick. Не добавляем на пути к воротам даже солому.
    for name in BARNS:
        drive = geo.LineString(routes[name][1])
        trail(drive,1.04)
        for offset in (-.68,.68):
            rail = drive.offset_curve(offset)
            fill(wear,rail.buffer(.19),222)
            fill(wear,rail.buffer(.095),76)
            for d in np.arange(0,rail.length,.37):
                fill(wear,rail.interpolate(d).buffer(.102),rng.integers(54,114))
            verge = drive.offset_curve(offset*2.7)
            for d in np.arange(0,min(7,verge.length),.63):
                q = verge.interpolate(d)
                fill(grass,q.buffer(rng.uniform(.68,1.35)),rng.integers(131,227))
                weeds(np.array(q.coords[0]),6,.31,["Straw"])
    red = ImageChops.darker(ImageChops.lighter(red,lawn.filter(ImageFilter.GaussianBlur(2.3))),
                            cut.filter(ImageFilter.GaussianBlur(2.1)))
    # Ограничиваем и размытие, иначе следы в соседних дворах смягчаются при каждом слое.
    for band,index,radius in [(green,1,.63),(blue,2,2.7)]:
        delta = ImageChops.difference(band,atlas.getchannel(index))
        touched = delta.point(lambda a: 255 if a else 0).filter(ImageFilter.MaxFilter(5))
        band.paste(band.filter(ImageFilter.GaussianBlur(radius)),mask=touched)
    result = Image.merge("RGB",(red,green,blue))
    protect = Image.new("L",atlas.size)
    fill(ImageDraw.Draw(protect),reserved.buffer(.12),255)
    result.paste(atlas,mask=protect)
    source = json.loads((HERE/"east.json").read_text())
    previous = HERE/"northwest.json"
    status = {r["id"]:r["status"] for r in json.loads(previous.read_text())} if previous.exists() else {}
    rows = []
    for row in source:
        if row["asset"] in points:
            key = "northwest_"+row["asset"].lower()
            rows.append(dict(row,id=key,points=points[row["asset"]],status=status.get(key,"trial")))
    # Стелим уже готовые стебли Hay на землю отдельным слоем у сараев.
    hay = next(row for row in rows if row["asset"]=="Hay")
    rows.append(dict(hay,id="northwest_straw",points=points["Straw"],status=status.get("northwest_straw","trial")))
    (work/"northwest.json").write_text("[\n"+",\n".join(json.dumps(row,separators=(",",":")) for row in rows)+"\n]\n")
    (work/"routes.json").write_text(json.dumps(routes))
    print([(r["id"],len(r["points"])) for r in rows])
    return result


if __name__=="__main__":
    folder = Path(sys.argv[1])
    finish(Image.open(sys.argv[2]),Model(MODEL).floor("SM_Boden_Stadt"),folder).save(folder/"gardens.png")
