"""Дорога к St. Wolfgang. Маска троп, межи и посадки по треугольникам города."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import shapely as geo
from shapely.ops import substring

from plant import ROOT, MODEL, Model, angle, xyz
from survey import ITEM
from wach import fill

HERE = Path(__file__).parent
ROAD = geo.LineString(ITEM["weg-nord"]["subs"][0][0])
FORK = [geo.LineString(ITEM[k]["subs"][0][0]) for k in ("weg-wue","weg-ost")]
CANAL = geo.LineString([(108,-530),(114.781,-543.251),(122.919,-559.949),(137,-590),(145.33,-593.071)])
ENTRY = geo.LineString([(175.1,-665.9),(177.91,-666.02),(178.46,-667.98),(179.,-667.8)])
WATER = [geo.LineString(q) for q in [[(126.6,-571),(132,-565),(136,-556.5)],
                                    [(147,-600),(137,-607),(136,-615),(139,-624)]]]
ACROSS = np.array([3.,1.])/np.sqrt(10.)
UP = np.array([ACROSS[1],-ACROSS[0]])


def site(u,v):
    return [180.,-685.]+u*ACROSS+v*UP


def trail(v):
    return 3.2*np.sin(v*.096)-.14*v


def pixel(q):
    return round((-q[1]-236)*8),round((q[0]-24)*4)


def lanes(put):
    rng = np.random.default_rng(151324)
    sod,wear,strength = Image.new("RGB",(5120,1024),(0,128,0)).split()
    grass,dirt,reach = map(ImageDraw.Draw,(sod,wear,strength))
    # Ось старой дороги расходится с мостком. Дёрн закрывает её
    # под съездами, затем проводим колеи по фактическому настилу.
    old = substring(ROAD,ROAD.project(geo.Point(108,-530)),ROAD.length)
    fill(reach,old.buffer(7.5),pixel,255)
    fill(grass,old.buffer(8.),pixel,223)
    paths = [(substring(ROAD,33,ROAD.project(geo.Point(108,-530))),4.8),
             (CANAL,4.4),(geo.LineString([(145.33,-593.071),(151.615,-608.866)]),4.6),
             (geo.LineString([(174.235,-665.717),(180.3,-680.94)]),3.7)]
    paths.extend((substring(q,0,124),3.8) for q in FORK)
    for line,width in paths:
        fill(reach,line.buffer(width+.4),pixel,255)
        fill(grass,line.buffer(width+.8),pixel,226)
        fill(grass,line.buffer(2.07),pixel,82)
        fill(grass,line.buffer(1.59),pixel,12)
        for d in np.arange(0,line.length,.32):
            q = np.array(line.interpolate(d).coords[0])
            p = geo.Point(q+rng.normal(0,.19,2))
            fill(grass,p.buffer(rng.uniform(.18,.51)),pixel,97+64*np.sin(.43*d))
            fill(dirt,p.buffer(rng.uniform(.08,.26)),pixel,rng.integers(87,188))
        for sign in (-1,1):
            rail = line.offset_curve(sign*.77)
            fill(grass,rail.buffer(.31),pixel,2)
            fill(dirt,rail.buffer(.32),pixel,193)
            fill(dirt,rail.buffer(.16),pixel,64)
            for d in np.arange(.1,rail.length,.33):
                fill(dirt,rail.interpolate(d).buffer(rng.uniform(.12,.22)),pixel,rng.integers(40,108))
            verge = line.offset_curve(sign*2.85)
            for d in np.arange(0,verge.length,.58):
                q = verge.interpolate(d)
                fill(grass,q.buffer(rng.uniform(.48,1.04)),pixel,rng.integers(126,242))
    for toe in [(112.9,-539.3),(124.7,-563.2),(149.5,-603.4),(175.8,-670)]:
        for i in range(52):
            q = geo.Point(toe+rng.normal(0,1.38,2))
            fill(dirt,q.buffer(rng.uniform(.18,.63)),pixel,rng.integers(42,120))
            fill(grass,q.buffer(.49),pixel,12)
    # От калитки по южной стороне дома стражи, затем к западному порталу.
    climb = geo.LineString([site(trail(v),v) for v in np.arange(-3,87,.71)])
    for path,width in [(ENTRY,1.),(climb,1.07),*( (q,1.26) for q in WATER)]:
        fill(reach,path.buffer(width+1.23),pixel,255)
        fill(grass,path.buffer(width+1.4),pixel,208)
        fill(grass,path.buffer(width),pixel,64)
        fill(grass,path.buffer(width*.63),pixel,9)
        fill(dirt,path.buffer(width*.61),pixel,168 if path not in WATER else 66)
        for d in np.arange(0,path.length,.31):
            q = geo.Point(np.array(path.interpolate(d).coords[0])+rng.normal(0,.55,2))
            fill(dirt,q.buffer(rng.uniform(.10,.36)),pixel,rng.integers(61,205))
    for i in range(120):
        p = geo.Point([176.2,-668.2]+rng.normal(0,[1.55,1.45]))
        fill(grass,p.buffer(.44),pixel,rng.integers(7,86))
        fill(dirt,p.buffer(.35),pixel,rng.integers(88,172))
        fill(reach,p.buffer(.52),pixel,255)
    # Примятая земля вдоль цоколя и трава на стыке подошвы со склоном.
    wall = geo.LineString([(180.27,-671.57),(189.22,-668.51),(192.3,-666.13)])
    fill(reach,wall.buffer(1.47),pixel,255)
    fill(grass,wall.buffer(1.78),pixel,207)
    fill(grass,wall.buffer(.71),pixel,69)
    fill(dirt,wall.buffer(.91),pixel,66)
    for i in range(40):
        q = wall.interpolate(rng.uniform(.25,wall.length-.6))
        p = np.array(q.coords[0])+[.4,-1.03]+rng.normal(0,.29,2)
        put("Grass",p,rng.uniform(0,360),rng.uniform(.54,1.22))
    for line in WATER:
        for d in np.arange(0,line.length,.37):
            if rng.random()>.46: continue
            q = line.interpolate(d)
            p = np.array(q.coords[0])+[rng.choice([-1.5,1.5]),0]+rng.normal(0,.17,2)
            if ROAD.distance(geo.Point(p))>3.1:
                put("Grass",p,rng.uniform(0,360),rng.uniform(.52,1.14))
    return Image.merge("RGB",[band.filter(ImageFilter.GaussianBlur(radius)) for band,radius in
                              [(sod,1.3),(wear,.55),(strength,2.1)]])


def rivers(put):
    rng = np.random.default_rng(241513)
    trees = np.load(ROOT/"art/stadtmodell/umland.npz")["trees"]
    for x,z,h,k in trees:
        if ROAD.distance(geo.Point(x,z))<150:
            put("Grove",(x,z),k*53.1,[.93,1.17,1.08,.88][int(k)%4],h)
    mill = geo.box(93,-578,120,-550)
    keep = geo.union_all([ROAD.buffer(6.6),CANAL.buffer(6.1),mill,geo.box(170,-675,199,-659),
                          geo.box(104,-528,134,-498),*[p.buffer(2.2) for p in WATER]])
    geo.prepare(keep)
    for name in ("tauber","herrenmuehlkanal"):
        line = geo.LineString(ITEM[name]["subs"][0][0])
        main = name=="tauber"
        for sign in (-1,1):
            bank = line.offset_curve(sign*(19.3 if main else 9.5))
            edge = line.offset_curve(sign*(16.7 if main else 6.63))
            for d in np.arange(0,bank.length,6.6):
                q = bank.interpolate(d+rng.uniform(-1.3,1.3))
                if not (82<q.x<221 and -675<q.y<-510) or keep.intersects(q) or rng.random()>.51:
                    continue
                # В одной ячейке расстановки делим сетку ивы между стволами.
                variety = "WillowA" if (int(q.x//24)+int(q.y//24))%2 else "WillowB"
                put(variety,q.coords[0],rng.uniform(0,360),rng.uniform(.72,1.13))
            for d in np.arange(0,edge.length,.8):
                q = edge.interpolate(d)
                if not (91<q.x<207 and -667<q.y<-516) or rng.random()>.44:
                    continue
                for i in range(rng.integers(3,10)):
                    p = np.array(q.coords[0])+rng.normal(0,.34,2)
                    if not keep.intersects(geo.Point(p)):
                        put("Sedge",p,rng.uniform(0,360),rng.uniform(1.22,2.24))
    # Оставляем вид на мосты и колесо с дороги, у самого съезда
    # за линией перил стоят две ивы. Бузина севернее стены на 0,95 м.
    for q,a,s in [((124.7,-541.23),72,.92),((131.,-559.7),156,.82),
                  ((164.55,-659.53),31,.81),((165.43,-622.19),271,.92)]:
        assert keep.disjoint(geo.Point(q))
        variety = "WillowA" if (int(q[0]//24)+int(q[1]//24))%2 else "WillowB"
        put(variety,q,a,s)
    for x,z,yaw,size in [(183.04,-671.47,117,.74),(188.12,-669.75,63,.91)]:
        put("Elder",(x,z),yaw,size)


def terraces(put,ground):
    rng = np.random.default_rng(15132401)
    # Ряды идут вверх. На поперечных межах плоский камень, в середине проход.
    for j in range(-28,28):
        u = 1.77*j+.56+rng.uniform(-.12,.12)
        for v in np.arange(6.4+rng.uniform(-.2,.2),68,1.14):
            if abs(u-trail(v))<2.1 or min(abs(v-k) for k in (19,36,54))<1.34:
                continue
            p = site(u+rng.uniform(-.085,.085),v+rng.uniform(-.09,.09))
            if min(q.distance(geo.Point(p)) for q in FORK)<4.5: continue
            put("Vine",p,angle(UP)+rng.uniform(-20,20)+rng.choice([0,180]),rng.uniform(.86,1.04))
    for v in (19,36,54):
        for j in range(-27,28):
            u = j*1.77
            if abs(u-trail(v))<3. or abs(u+(25 if v!=36 else -31))<1.6: continue
            a,b = ground.height(site(u-.9,v)),ground.height(site(u+.9,v))
            put("Wall",site(u,v),angle(ACROSS),1.,min(a,b)-.026)


def finish(atlas,ground,work):
    data = defaultdict(list)
    def put(key,p,yaw,size,h=None):
        pos = xyz(ground,p) if h is None else [round(float(x),5) for x in [*p,h]]
        data[key].append([*pos,round(float(yaw),3),round(float(size),3)])
    rivers(put)
    terraces(put,ground)
    strip = lanes(put)
    result = Image.new("RGB",(5120,6144))
    result.paste(atlas)
    result.paste(strip,(0,5120))
    path = HERE/"tauber.json"
    status = {r["id"]:r["status"] for r in json.loads(path.read_text())} if path.exists() else {}
    rows = []
    for key,asset,source,distance in [
            ("Grove","Walnut","West",1450),("WillowA","WillowA","Gruen",179),
            ("WillowB","WillowB","Gruen",179),("Sedge","Tuft","Gruen",44),
            ("Grass","Tuft","Gruen",26),("Elder","Elder","West",67),("Vine","Vine","Gruen",151),("Wall","GardenWall","West",157)]:
        name = "tauber_"+key.lower()
        tree = key in ("Grove","WillowA","WillowB")
        rows.append(dict(id=name,asset=asset,source=f"art/gruen/{source}.blend",scene="03_Game",
                         kind="tree" if tree else "prop",distance=distance,collision=tree or key in ("Vine","Wall"),
                         status=status.get(name,"trial"),points=data[key]))
    assert all(r["points"] for r in rows)
    (work/path.name).write_text("[\n"+",\n".join(json.dumps(r,separators=(",",":")) for r in rows)+"\n]\n")
    print([(r["id"],len(r["points"])) for r in rows])
    return result


if __name__=="__main__":
    folder = Path(sys.argv[1])
    finish(Image.open(sys.argv[2]),Model(MODEL).floor("SM_Boden_Stadt"),folder).save(folder/"gardens.png")
