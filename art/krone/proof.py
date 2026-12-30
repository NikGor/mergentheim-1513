"""Перечитать замеры Blender. Приёмка I фиксирует фактические дефекты, не обнуляет их."""
from pathlib import Path
import sys
import json
from itertools import combinations
from collections import Counter
import numpy as np
from shapely import Polygon, LineString, Point, box
import shapely as sh
import court
from siteplan import (ROOT,HERE,page,atlas,INN,GROOM,COOK,WINGS,SOURCES,GATE,BORE,DRIVE,
                      PASSAGE,STAIR,BALCONY,TREADS,DOOR,STALLS)
from measure import bounds,contacts,Land,read_plan
from yard import sweep,bodies,axis_path,STANDS


def inspect(items,coords):
    """Сохранённые локальные координаты поворотов округляем к источнику только в пределах 10 мкм."""
    assert set(coords)==set(p.id for p in items)
    hits={}
    for w in dict.fromkeys(j.wing for j in items):
        members={}
        for j in items:
            if j.wing!=w: continue
            mesh=np.array(coords[j.id])
            spec=np.array(j.solid.vertices)
            assert np.max(abs(mesh-spec))<1.e-5,j.id
            if j.stage==9: continue
            if j.kind=="Stringer":
                # У двух вершин над одной риской один Y. После преобразований отличие ~1 мкм.
                for k in (0,1):
                    for y in np.unique(spec[:,k]):
                        mask=spec[:,k]==y
                        mesh[mask,k]=mesh[mask,k].mean()
            members[j.kind+"_"+j.id]=mesh
        bb={k:bounds(v) for k,v in members.items()}
        print("BODY",w.code,len(members))
        conflicts=contacts(members,bb)
        hits[w.code]=conflicts
        misses=[]
        for key,(a,b) in bb.items():
            name=key.split("_")[0]
            if name not in ("Stud","Chair","PorchPier","RoofPost","HipPost","StallPost","HoodPier",
                            "Joist","CollarFoot","ChairPost","Keel","VaultPier","PressPost","Post"):continue
            base=[other for other,(l,r) in bb.items() if abs(a[2]-r[2])<1.e-5 and
                  np.all(np.minimum(b[:2],r[:2])-np.maximum(a[:2],l[:2])>.026)]
            if len(base)<(2 if name in ("Joist","CollarFoot") else 1):
                misses.append(key)
        print("SEATS",len(misses),misses[:9])
    return hits


def terrain():
    return Land(ROOT/"art/stadtmodell/gelaende.npz",read_plan())


def survey():
    data=atlas()
    land=terrain()
    houses={o["id"]:o for o in data["buildings"]}
    walls={w:Polygon(w.footprint()) for w in WINGS}
    roofs={}
    for w in WINGS:
        cad=Polygon(houses[SOURCES[w.code]]["outline"])
        roof=Polygon(w.rect(-w.r-.30,w.r+.30,-.24,w.d+.24))
        roofs[w]=roof
        other=[(roof.distance(Polygon(ob["outline"])),ob["label"]) for key,ob in houses.items()
               if key not in SOURCES.values()]
        print("SITE",w.code,"extra",round(walls[w].difference(cad).area,4),
              "edge",round(walls[w].boundary.distance(cad.boundary),4),
              "nearest",min(other))
    for a,b in combinations(WINGS,2):
        print("DRIP",a.code,b.code,round(walls[a].distance(walls[b]),4),
              round(roofs[a].distance(roofs[b]),4),round(roofs[a].intersection(roofs[b]).area,4))
    for w,ranges in [(INN,[(GATE-BORE/2,GATE+BORE/2,0),(GATE-BORE/2,GATE+BORE/2,INN.d),
                            (DOOR-.58,DOOR+.58,0),(STAIR[0],STAIR[1],STAIR[3])]),
                    (GROOM,[(-1.55,-.39,0),(-3.32,-.5,GROOM.d)]),
                    (COOK,[(-.58,.58,0),(.8,2.16,COOK.d)])]:
        for a,b,y in ranges:
            pts=[w.plan(x,y) for x in np.linspace(a,b,13)]
            diff=land.boden(pts)-w.h
            print("HEIGHT",w.code,np.round(pts[6],4),np.round((min(diff),max(diff)),4))
    print("GATE",[(round(INN.local(*q)[0],4),round(INN.local(*q)[1],4)) for q in DRIVE[:2]])
    print("WAIT",box(6.35,29.3,8.85,36.3).distance(LineString(DRIVE).buffer(1.40)))
    print("REACH",[(x,round(Polygon(page()["kronenhof"][0][0]).distance(Point(GROOM.plan(x+.85,GROOM.d))),3))
                  for x in STALLS[:-1]])
    print("SUPPORT",np.round(land.boden([INN.plan(x,STAIR[3]-.12) for x in (STAIR[0]+.08,STAIR[1]-.08)])-INN.h,4))


def collision_and_access(items,points):
    """Отдельно проверяем проход по вершинам файла до высоты кузова."""
    walls=[]
    entry=[]
    aisle=[]
    feed=[]
    flue=box(2.19,3.43,2.77,3.95)
    smoke=[]
    doorway=[]
    trimmer=[]
    for j in items:
        if j.stage==9: continue
        w=j.wing
        q=np.array(points[j.id])
        lo,hi=bounds(q)
        poly=sh.convex_hull(sh.multipoints(q[:,:2]))
        if w==COOK and j.stage in (3,5) and poly.intersects(flue):
            smoke.append(j.id)
        if w==INN and j.kind=="Voussoir" and lo[1]<.5:
            entry.append(Polygon(q[:4,[0,2]]))
        if w==GROOM and j.stage==2 and hi[1]>w.d-.35 and hi[2]>.01 and lo[2]<1.80:
            aisle.append(poly)
        if w==GROOM and j.kind=="Stud" and j.stage==2 and 4.<lo[1]<8. and abs(lo[0])<2.:
            feed.append((j.id,tuple((lo+hi)[:2]*.5)))
        if w==INN and j.stage==4 and lo[1]>w.d-.5 and lo[2]<w.deck+2.:
            doorway.append(poly)
        if w==GROOM and j.stage==3 and j.kind=="Trimmer":
            trimmer.append((lo,hi))
        if hi[2]>.035 and lo[2]<2.075:
            walls.append(sh.convex_hull(sh.multipoints([w.plan(*v[:2]) for v in q])))
    posts=sh.union_all(walls)
    stops=[]
    for x in reversed(STANDS):
        route=bodies(list(axis_path(x)))
        world=sh.union_all([posts,*stops])
        room=min(sh.distance(arr,world).min() for arr in route)
        stops.append(sh.union_all([part[-1] for part in route]))
        print("PASSAGE",x,round(room,5))
        assert room>.30
    arc=sh.union_all(entry)
    def roof(x):
        return min(arc.intersection(LineString([(x,0.),(x,4.)])).bounds[1],3.38)
    print("HEAD",np.round([roof(GATE+i) for i in [0.,1.03,1.4]],4))
    # Кольца и доска находятся на выносе. Сравнение со свободным створом.
    print("SIGN",round(roof(-2.31)-2.52,4),"projected loss at x=-2.31")
    print("SMOKE",smoke)
    print("HORSE",feed)
    for name,w,faces,span,z in (("DRIVE",GROOM,aisle,(-3.32,-.50),GROOM.d-.14),
                                ("LANDING",INN,doorway,(.26,1.45),INN.d-.14)):
        width=LineString([(x,z) for x in span]).difference(sh.union_all(faces)).length
        print(name,"net",round(width,4))
    trimmer.sort(key=lambda t:t[0][0])
    print("LIFT_HAY",round(trimmer[1][0][0]-trimmer[0][1][0],3),
          round(trimmer[0][1][1]-trimmer[0][0][1],3),round(GROOM.d-trimmer[0][1][1],3),"from back")
    # Минимум запаса у каждой доски марша на ширине капсулы.
    step=[q for q in items if q.kind=="Tread"]
    x=(STAIR[0]+STAIR[1])*.5
    space=[]
    for p in step:
        a,b=bounds(np.array(points[p.id]))
        for j in items:
            if j.wing!=INN or j.kind in ("Stringer","Tread") or j.stage==9: continue
            l,r=bounds(np.array(points[j.id]))
            if r[0]>x-.31 and l[0]<x+.31 and min(b[1],r[1])-max(a[1],l[1])>.001 and l[2]>b[2]:
                space.append(l[2]-b[2])
    print("RISE",TREADS,"MIN_AIR",round(min(space),4))
    assert min(space)>1.78


if __name__=="__main__":
    parts=court.make()
    pts=json.loads(Path(sys.argv[1]).read_text())
    hits=inspect(parts,pts)
    survey()
    collision_and_access(parts,pts)
    across=sweep()
    assert min(q[1] for q in across)>.32 and min(q[2] for q in across)>.32 and max(q[3] for q in across)<1.e-6
    print("REPORT Krone",len(parts),"members incl. shoring",sum(len(c) for h in hits.values() for c in h.values()),"clashes")
