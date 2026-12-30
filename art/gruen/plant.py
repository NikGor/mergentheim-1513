"""Воспроизводимые точки, проходы и небольшой стенд по фактическим поверхностям города."""
from collections import Counter
import hashlib
import json
from math import atan2, cos, degrees, radians, sin
from pathlib import Path
import random
import sys

import numpy as np
import shapely as geo

sys.dont_write_bytecode = True
from survey import STREAM, DITCH, VINE, SLOPE, SPACING, TOWN, YARD, BED, ring, drain, south_edge
ROOT = TOWN.parents[1]
sys.path.insert(0,str(ROOT/"tools/stadtaufbau"))
from geometry import Model, Surface

SEED = 15130719
YARD_ID = "yard_house_-1020_72_1"
CITY = ROOT/"art/haeuser/stadt.json"
MODEL = ROOT/"game/assets/stadt.glb"
ORIGIN = VINE[:2]
ACROSS = np.array([SLOPE[1],SLOPE[0]]) / np.linalg.norm(SLOPE)
UPHILL = np.array([ACROSS[1],-ACROSS[0]])
SITES = {"yard":YARD,"slope":ORIGIN,"river":STREAM.center,"outlet":ring("stadtgraben")[8]}


def angle(v):
    return degrees(atan2(-v[1],v[0]))


def vectors(row):
    x,z,h,a,size = row[:5]
    t = radians(a)
    return np.array([x,z]),np.array([cos(t),-sin(t)])*size


def xyz(h,xz):
    return [round(float(xz[0]),5),round(float(xz[1]),5),round(h.height(xz),5)]


def canopy(ground,points):
    return [xyz(ground,p) for p in points]


def submesh(m,name,site,radius):
    for v,n,f in m.triangles(name):
        pts = v[f]
        d = pts[:,:,[0,2]]-site
        ids = np.all((d.min(1)<=radius)&(d.max(1)>=-radius),axis=1)
        if ids.any():
            yield pts[ids]


def patch(h,poly):
    # Все вершины общего ребра получают одну отметку макета.
    out = []
    for tri in geo.get_parts(geo.constrained_delaunay_triangles(poly)):
        if tri.area>1e-6:
            out.extend(canopy(h,list(tri.exterior.coords)[:3]))
    return out


def masses(m):
    """Только фон кадра. Уже существующие объёмы макета, без серой коробки на входе."""
    layers = {"MAT_Lime":[],"MAT_Tile":[]}
    for name in sorted(m.nodes):
        if not name.startswith("SM_Haus_"):
            continue
        p,basis = m.pose(name)
        if np.linalg.norm(p[:2]-YARD)>48 or np.linalg.norm(p[:2]-[-102.,7.2])<2:
            continue
        for i,(v,n,f) in enumerate(m.triangles(name)):
            q = v[:,[0,2,1]].astype(float)
            q[:,:2] = q[:,:2] @ basis.T
            layers["MAT_Tile" if i else "MAT_Lime"].extend((q+p)[f].reshape(-1,3).round(4).tolist())
    return layers


def planted(data,h,m):
    yard = next(y for y in data["yards"] if y["id"]==YARD_ID)
    assert yard["block"]=="block-13" and yard["boundary"]=="wattle"
    assert {"grass","vegetable","fruit"}<=set(yard["garden"])
    border = geo.Polygon(yard["polygon"][0],yard["polygon"][1:])
    free = geo.union_all([geo.Polygon(p[0],p[1:]) for p in yard["planting"]])
    assert free.is_valid
    trail = np.array(yard["exits"][0]["path"])
    approach = geo.LineString(trail)
    access = geo.LineString([*trail[:2][::-1],[-120.4,8.85],[-120.4,12.1],[-114.5,12.1]])
    paths = geo.union_all([access,approach])
    keep = paths.buffer(.46)
    for f in yard["fixtures"]:
        keep = keep.union(geo.Point(f["at"]).buffer(f["radius"]))
    # Чужие отверстия и границы не двигаем. Горизонтальные кромки пути свободны.
    breaks = geo.union_all([geo.LineString(o) for o in yard["openings"]]).buffer(.015)
    fence = border.exterior.difference(breaks.union(approach.buffer(.53)))
    free0 = free
    free = free.difference(keep)
    points = {}
    rng = random.Random(SEED)
    def place(name,q,yaw,size,*params):
        points.setdefault(name,[]).append([*xyz(h,q),round(float(yaw),3),round(float(size),5),*params])

    for seg in geo.get_parts(fence):
        if seg.length<.28:
            continue
        n = max(1,round(seg.length/1.80))
        samples = [np.array(seg.interpolate(i/n,normalized=True).coords[0]) for i in range(n+1)]
        for a,b in zip(samples,samples[1:]):
            length = np.linalg.norm(b-a)
            if length<.1:
                continue
            place("Hurdle",(a+b)*.5,angle(b-a),length/1.8)
    # Крона и подход к стволу проверяются раздельно, трава может расти в тени.
    tree_pts = [(YARD,"A",1.),((-119,15),"B",.92),((-109,17),"C",1.01),
                ((-113,4.9),"A",.82),((-103.8,16.3),"B",.81)]
    footprints = []
    for q,letter,size in tree_pts:
        crown = geo.Point(q).buffer(2.64*size)
        if not border.covers(crown) or not free.covers(geo.Point(q).buffer(.48)):
            continue
        place("Apple"+letter,q,rng.uniform(0,360),size)
        footprints.append(crown)
    assert len(footprints)>=3 and all(k in points for k in ("AppleA","AppleB","AppleC"))
    assert not any(a.intersects(b) for i,a in enumerate(footprints) for b in footprints[:i])
    beds = []
    for x,z in [BED,(-122.,5.02),(-120.3,5.02),(-118.6,5.02),(-116.9,5.02),(-122.,11.1),
                (-115.4,15.2),(-113.7,15.2),(-112.,15.2),(-125,11.9),(-128,6.1)]:
        bed = geo.box(x-.61,z-1.21,x+.61,z+1.21)
        if not free.covers(bed) or any(t.intersects(bed) for t in footprints+beds):
            continue
        crop = ("Bed","Bean","Onion","Bed","Onion","Bean","Bed")[len(beds)%7]
        place(crop,[x,z],rng.choice([0,180]),1.)
        beds.append(bed)
    assert len(beds)>=4
    # На гряде стеблей нет, к тропинке и к примятой полосе вокруг неё они мельчают.
    # Край покрова остаётся внутри planting, не меняет внешний контур участка и проход.
    grass = free.difference(geo.union_all(beds).buffer(.09)).buffer(-.056)
    # Следы обхода гряд выедают край дернины. Резерв тропы только расширяется.
    w = random.Random(SEED+75)
    scuffs = [line.interpolate(d).buffer(w.uniform(.046,.218),quad_segs=3)
              for line in geo.get_parts(grass.boundary)
              for d in np.arange(.17,line.length,.193) if w.random()<.66]
    grass = grass.difference(geo.union_all(scuffs)).simplify(.034)
    reg = grass.buffer(-.037)
    geo.prepare(reg)
    x,z = np.meshgrid(np.arange(-133,-97,.163),np.arange(-1,22,.163))
    q = np.column_stack((x.ravel(),z.ravel()))
    q += np.random.default_rng(SEED).uniform(-.079,.079,q.shape)
    q = q[geo.contains_xy(reg,*q.T)]
    edge = geo.distance(geo.points(q),reg.boundary)
    for (x,z),margin in zip(q,edge):
        cover = .68+.26*sin(x*2.7+z*.83)*cos(x*.69-z*1.35)
        if rng.random()<cover:
            size = rng.uniform(.56,1.08)*(.81+.37*cover)*min(1.,.51+margin*1.64)
            place("Tuft",(x,z),rng.uniform(0,360),size)
    fences = []
    for pos in points["Hurdle"]:
        q,v = vectors(pos)
        fences.append(geo.LineString([q-.9*v,q+.9*v]))
    d = min(paths.distance(f) for f in fences)
    assert min(paths.distance(f)-.18*p[4] for f,p in zip(fences,points["Hurdle"]))>.31,d
    assert min(paths.distance(p) for p in beds)>.31
    print("yard",yard["id"],"m2",yard["area"],"mask",round(free0.area,2),
          {k:len(v) for k,v in points.items()},"fence axis distance",round(d,3))
    surfaces = masses(m)
    # Сплошное покрытие через общие рёбра. Не накладывать второй грунт поверх первого.
    surfaces["MAT_Grass"] = patch(h,grass)
    surfaces["MAT_Earth"] = patch(h,border.buffer(15.,quad_segs=3).difference(grass))
    return dict(points=points,surfaces=surfaces,walk=canopy(h,list(access.coords)),
                id=yard["id"],area=yard["area"],width=yard["exits"][0]["width"])


def slope(h,m):
    # Пятно плана задаёт внешний предел. Модель «Weinberge» группирует несколько рядов,
    # её полосы разделены просветами, поэтому не считаем просветы отдельными участками.
    region = geo.make_valid(geo.Polygon(ring("weinberge-nord")))
    paths = geo.union_all([geo.union_all(geo.polygons(t[:,:,[0,2]]),grid_size=.003)
                           for t in submesh(m,"SM_Wege",ORIGIN,80)])
    region = region.difference(paths.buffer(.8))
    groups = []
    rng = random.Random(SEED+1)
    yaw = angle(ACROSS)
    for j in range(-35,28):
        for i in range(-4,5):
            p = ORIGIN+ACROSS*(i*SPACING*9)+UPHILL*(j*SPACING+.99*(1 if j>=0 else -1))
            span = geo.LineString([p-ACROSS*4.92,p+ACROSS*4.92])
            if not region.covers(span) or span.bounds[1]<-778.:
                continue
            origins = [p+k*SPACING*ACROSS for k in range(-4,5)]
            vines = [[*xyz(h,q),round(yaw+rng.uniform(-26,26)+rng.choice((0.,180.)),3),
                      round(rng.uniform(.91,1.04),3)] for q in origins]
            rows = []
            for k in (1,4,7):
                grade = (vines[k+1][2]-vines[k-1][2])/(2*SPACING)
                base = min(vines[k][2],.5*(vines[k+1][2]+vines[k-1][2]))
                # Поворот корня по вертикали. Уклон самого ряда выбираем по ближайшему образцу.
                index = min(4,round(abs(grade)/.12))
                azimuth = yaw+180 if grade<0 else yaw
                rows.append([*vines[k][:2],round(base,5),round(azimuth,3),1.,12*index])
                assert abs(grade-.12*index*np.sign(grade))*SPACING<.11
            groups.append(dict(rows=rows,plants=vines))
    assert len(groups)>150
    # Полная межа параллельно горизонтали. Полуширина по ближайшему основанию.
    walk = [ORIGIN+ACROSS*s-UPHILL*.55 for s in np.linspace(-13.,12.,31)]
    path = geo.LineString(walk)
    gap = min(path.distance(geo.Point(p[:2])) for group in groups for p in group["plants"])
    print("vineyard",len(groups),"groups",len(groups)*9,"vines, min centre to path",round(gap,3))
    assert gap>.85
    terrain = np.concatenate(list(submesh(m,"SM_Boden_Stadt",ORIGIN,95))+
                             list(submesh(m,"SM_Boden_Nah",ORIGIN,95)))
    # Реальный треугольник города под каждым колом. На приёмке склон в 190 м.
    # Не засеваем весь виноградник. У дороги остаются две неровные полосы травы.
    tufts = []
    for _ in range(2600):
        s = rng.uniform(-19.,19.)
        distance = rng.uniform(.54,1.94)
        q = ORIGIN+ACROSS*s+UPHILL*(distance*rng.choice((-1,1))-.55)
        if not region.contains(geo.Point(q)) or rng.random()>.60+.32*sin(1.63*s+distance*3.1):
            continue
        scale = rng.uniform(.51,1.24)*min(1.,distance*.92)
        tufts.append([*xyz(h,q),round(rng.uniform(0.,360.),2),round(scale,4)])
    print("path tufts",len(tufts))
    return dict(groups=groups,points={"Tuft":tufts},walk=canopy(h,walk),
                surfaces={"MAT_Earth":terrain[:,:,[0,2,1]].reshape(-1,3).round(4).tolist()})


def banksides(h,m,center,cut):
    uv = geo.Polygon(cut)
    assert uv.is_valid
    result = []
    for group in submesh(m,"SM_Boden_Stadt",center,40):
        for tri in group:
            shape = geo.Polygon(tri[:,[0,2]])
            if shape.area<1e-7:
                continue
            if uv.intersects(shape):
                result.extend(patch(h,shape.difference(uv)))
            else:
                result.extend(tri[:,[0,2,1]].astype(float).round(5).tolist())
    return {"MAT_Grass":result}


def outlet(h,m):
    sections = list(drain())
    cut = [p+south_edge(s)*n for s,p,n,_,_ in sections]
    cut.extend(p+2.2*n for s,p,n,_,_ in sections[::-1])
    seam = geo.LineString([np.array([46.171,-243.534])+t*np.array([.807679722,.610437477])
                           for t in (-.48,.48)])
    assert geo.Polygon(cut).disjoint(seam)
    return dict(cut=cut_points(cut),surfaces=banksides(h,m,sections[1][1],cut),
                walk=canopy(h,[p+1.72*n for _,p,n,_,_ in sections[4:21:4]]))


def cut_points(cut):
    return np.round([*cut,cut[0]],5).tolist()


def edge(h,m):
    left,right = STREAM.point(0,-6.5),STREAM.point(7.,-6.46)
    cut = [STREAM.point(s,x) for x,side in ((-8,1),(8,-1)) for s in (-10*side,0,10*side)]
    return dict(cut=cut_points(cut),surfaces=banksides(h,m,STREAM.center,cut),
                points={"WillowA":[[*xyz(h,left),0,1.]],"WillowB":[[*xyz(h,right),146.,1.]]},
                walk=canopy(h,[STREAM.point(t,-6.) for t in (-9.,-6.,-4.)]))


def main(out):
    m = Model(MODEL)
    h = m.floor("SM_Boden_Stadt")
    data = json.loads(CITY.read_text())
    plan = dict(seed=SEED,source=hashlib.sha256(CITY.read_bytes()).hexdigest(),
                yard=planted(data,h,m),slope=slope(h,m),river=edge(h,m),outlet=outlet(h,m))
    out.write_text(json.dumps(plan,separators=(",",":"))+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
