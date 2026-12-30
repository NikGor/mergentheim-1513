"""Лист 20. Точки садов по Garten_0…3 и луг от северной дороги до калитки."""
import json
from math import atan2, cos, degrees, dist, exp, sin
from pathlib import Path
from random import Random
import sys

from plant import Model, MODEL, xyz, SEED
from survey import ITEM
from shapely.geometry import LineString, Point

SITES = [(-291,-29),(295,96),(17,-302),(-64,248)]
FENCES = ["Rails","ThornHedge","Withies","Paling"]


def position(ground,x,z,angle,size):
    return [*xyz(ground,(x,z)),round(angle,3),round(size,3)]


def rows(ground):
    # Сохраняем решения о приёмке, исходные девять яблонь и их порядок.
    original = json.loads(Path(__file__).with_name("baeume.json").read_text())
    status = {r["id"]:r["status"] for r in original}
    result = original[:3]
    for row,p in zip(result,[(10,-301,284,1.08),(18,-306,61,1.03),(23,-299,165,.97)],strict=True):
        row["points"][3:] = [position(ground,*p)]
    def add(key,asset,points,distance,solid=True):
        result.append(dict(id=key,source="art/gruen/Orchards.blend",scene="03_Game",
                           asset=asset,kind="prop",distance=distance,collision=solid,points=points,
                           status=status.get(key,"trial")))
    gates,hay,tufts = [],[],[]
    rng = Random(SEED)
    for i,(x,z) in enumerate(SITES):
        spans = []
        corners = [((4,8),(12,8),4),((12,8),(12,-9),9),((12,-9),(-12,-9),12),
                   ((-12,-9),(-12,8),9),((-12,8),(2,8),7)]
        for a,b,n in corners:
            dx,dz = (b[0]-a[0])/n,(b[1]-a[1])/n
            for j in range(n):
                u,v = x+a[0]+(j+.5)*dx,z+a[1]+(j+.5)*dz
                spans.append(position(ground,u,v,degrees(atan2(-dz,dx)),dist(a,b)/(2*n)))
        if i==1:
            add("orchard_repair","BrushPatch",[spans.pop(0)],105)
        add(f"orchard_fence_{i}",FENCES[i],spans,225)
        angle = 1.77+i*.054
        gates.append(position(ground,x+2+cos(angle),z+8-sin(angle),degrees(angle),1))
        for dx,dz,s in [(-5,5,.88),(-7,4.35,1.13)]:
            hay.append(position(ground,x+dx+rng.uniform(-.45,.45),z+dz,rng.uniform(0,360),s))
        for j in range(96):
            a = rng.uniform(-11.6,11.6)
            if 1<a<5:
                continue
            b = rng.choice([-8.67,7.77])
            if j%2:
                a,b = rng.choice([-11.67,11.67]),rng.uniform(-8.8,7.65)
            tufts.append(position(ground,x+a,z+b,rng.uniform(0,360),rng.uniform(.45,.88)))
    road = LineString(ITEM["weg-nord"]["subs"][0][0])
    # Та же ось, что у следа в summer.gd. Пучки не растут на проходе и проезжей части.
    for i in range(1550):
        x,z = rng.uniform(-5,82),rng.uniform(-324,-248)
        q = Point(x,z)
        if dist((x,z),(49,-249))>60 or road.distance(q)<4.4 or (4<x<30 and -312<z<-293):
            continue
        if 35<x<53 and -279<z<-263:
            continue
        lead = x-20
        bend = exp(-.144*max(0,lead))
        trail = -281-13*bend+.51*sin(lead*.22)
        d = abs(z-trail)/(1+(1.872*bend)**2)**.5
        if -.6<lead<48 and d<1.04:
            continue
        growth = .54+.19*sin(x*.49+z*.37)+.19*cos(x*.21-z*.52)
        if rng.random()<growth*.7 or (0<lead<48 and d<2.1):
            tufts.append(position(ground,x,z,rng.uniform(0,360),rng.uniform(.49,.92)*(.46+growth)))
    add("orchard_wicket","Wicket",gates,36)
    add("orchard_windrow","Windrow",hay,35,False)
    add("orchard_meadow","Aftergrass",tufts,55,False)
    return result


if __name__=="__main__":
    path = Path(sys.argv[-1])
    data = rows(Model(MODEL).floor("SM_Boden_Stadt"))
    # Отдельная строка для каждой точки — пересадки видны при сравнении ведомостей.
    lines = []
    for i,r in enumerate(data):
        if i<3:
            lines.append(json.dumps(r,indent=2))
            continue
        coords = ",\n".join("    "+json.dumps(p) for p in r["points"])
        lines.append(json.dumps(dict(r,points=[]),indent=2).replace("[]","[\n"+coords+"\n  ]"))
    path.write_text("[\n"+",\n".join("  "+line.replace("\n","\n  ") for line in lines)+"\n]\n")
    print([(r["id"],len(r["points"])) for r in data])
