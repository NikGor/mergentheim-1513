"""Дворы города и погост. Вход — маски yards, выход — отдельная ведомость и маска дёрна для Godot."""
import json
from collections import defaultdict
from pathlib import Path
import runpy
import random
import sys

import numpy as np
import shapely as s
from shapely import affinity
from shapely.ops import substring
from PIL import Image, ImageDraw, ImageFilter

from plant import CITY, MODEL, ROOT, Model, SEED, xyz

EAST = {"block-3", "block-7", "block-8", "block-9"}
TREES = ("AppleA", "AppleB", "Pear", "Plum", "Walnut")
BEDS = ("Bed", "Onion", "Pulse", "Herbs")
OLD = {"Bed", "Onion", "Hurdle"}


def exclusions(data):
    sites = json.loads((ROOT/"art/strassen/winkel/plaetze.json").read_text())["sites"]
    keep = [s.Point(p["at"][:2]).buffer(p["width"]*.5+p["depth"]+.4) for p in sites]
    routes = [e for y in data["yards"] for e in y["exits"]]
    routes.extend(data["drives"].values())
    routes.extend(data["passages"])
    for well in data["wells"]:
        keep.append(s.Point(well["at"]).buffer(1.6))
        routes.append(well["approach"])
    for e in routes:
        keep.append(s.LineString(e["path"]).buffer(max(.5, e["width"]*.5+.15)))
    for y in data["yards"]:
        keep.extend(s.Point(f["at"]).buffer(f["radius"]+.1) for f in y["fixtures"])
    return s.union_all(keep)


def grid(area, dx, dz, rng):
    if area.is_empty:
        return []
    x, z, u, v = area.bounds
    return [s.Point(a,b) for a in np.arange(x+rng.random()*dx,u,dx)
            for b in np.arange(z+rng.random()*dz,v,dz) if s.contains_xy(area,a,b)]


def validate(rows, keep):
    """Проверка уже округлённых точек со всеми углами гряд и оград."""
    solid = []
    for row in rows:
        key = row["asset"]
        for x,z,_,yaw,scale in row["points"]:
            if key in BEDS:
                shape = s.box(-.60,-1.2,.60,1.2)
            elif key in ("GardenWall","GardenEnd","Hurdle"):
                shape = s.box(-.9,-.12,.9,.12)
            elif key=="Linen":
                shape = s.box(-1.64,-.22,1.64,.22)
            else:
                shape = s.Point(0,0).buffer(.24*scale if row["kind"]=="tree" else .04)
            world = affinity.translate(affinity.rotate(shape,-yaw),x,z)
            assert world.disjoint(keep), (key,x,z)
            if row["collision"]:
                solid.append(world)
    index = s.STRtree(solid)
    for i,shape in enumerate(solid):
        for j in index.query(shape,predicate="intersects"):
            if j<i:
                assert shape.intersection(solid[j]).area<=.001, (i,j)
    print("PASS footprints",len(solid))


def meadow(regions, data, points, keep, east):
    """Отдельно от размещения кочек. В травяном покрове учитываем рабочие проходы."""
    from ground import streets
    mask = Image.new("L",(5120,4608))
    draw = ImageDraw.Draw(mask)

    def paint(shape, value):
        def pixels(line):
            return [(round((x+240)*10), round((z+256)*10)) for x,z in line.coords]
        for patch in s.get_parts(shape):
            if not isinstance(patch,s.Polygon) or patch.is_empty:
                continue
            draw.polygon(pixels(patch.exterior),fill=value)
            for hole in patch.interiors:
                draw.polygon(pixels(hole),fill=0)

    # Сторожевые полосы и особые участки сохраняют контуры из district().
    for patch in regions:
        paint(patch,255)
    # Сами гряды имеют землю и листву. Без их сеток вдали сохраняется зелень,
    # а не ряд голых прямоугольников. Одна тропа от выхода к ближайшей гряде.
    beds = s.STRtree([s.Point(x,z) for key in BEDS for x,z,*_ in points.get(key,[])])
    for y in data["yards"]:
        if y["kind"]!="court" or (not east and y["block"]!="block-13"):
            continue
        yard = s.Polygon(y["polygon"][0],y["polygon"][1:])
        paint(yard,255)
        plots = beds.query(yard,predicate="contains")
        if len(plots) and y["exits"]:
            entry = s.Point(y["exits"][0]["path"][0])
            bed = min(beds.geometries[plots],key=entry.distance)
            route = s.LineString([entry,bed])
            if yard.buffer(.08).covers(route) and route.length>1.3:
                trail = substring(route,0,route.length-1.0)
                paint(trail.buffer(.33),0)
    paint(keep,0)
    for house in data["buildings"]:
        door = house.get("door")
        if door:
            paint(s.LineString(door["path"]).buffer(.47*door["width"]),0)
        if house["id"].startswith("barn_"):
            paint(s.Polygon(house["outline"]).buffer(.59),0)
    for key in ("Pippin","Russet","Pear","Plum","Walnut"):
        for x,z,_,_,scale in points.get(key,[]):
            paint(s.Point(x,z).buffer(.79*scale),0)
    paint(s.box(-87.25,36.8,-80.67,57).union(s.box(-87.25,40.5,-79.75,43.3)),0)
    paint(s.box(-136,-68,-97,-65),0)
    paint(s.Point(123.2151,122.9734).buffer(.78),0)

    if east:
        # Вся трава кладбища до ограды, включая осевшие холмики.
        layout = runpy.run_path(str(ROOT/"art/kirchen/layout.py"))
        yard = next(y for y in data["yards"] if y["kind"]=="cemetery")
        paint(s.Polygon(yard["polygon"][0],yard["polygon"][1:]),255)
        paint(church_paths(layout)[0],0)
        for i,(x,z) in enumerate(layout["PLOTS"]):
            # Самые высокие насыпи по art/kirchen/build.py, возраст условный.
            if (7*i+i//4)%5==4:
                paint(affinity.scale(s.Point(x,z).buffer(1.),.92,.44),0)
    # От 10 до 90 % покрытия примерно за 0,7 м.
    lawn = mask.filter(ImageFilter.GaussianBlur(2.7))
    print("Sward",round(sum(lawn.histogram()[128:])*.01,1))
    return streets(lawn)


def district(data,ground,buildings,keep,zone):
    west = zone=="west"
    far = zone=="far"
    rng = random.Random(SEED+{"west":0,"east":6,"south":13,"north":17,"far":21}[zone])
    points = defaultdict(list)
    sod, crowns, seeds = [], [], []
    age = {b["id"]: b["age"] for b in data["buildings"]}
    if west:
        yards = [y for y in data["yards"] if y["block"]=="block-13"]
    elif zone=="east":
        yards = [y for y in data["yards"] if y["block"] in EAST and y["kind"]!="inn"]
    else:
        south = {"block-5","block-14","block-16"}
        north = {"block-4","block-10","block-11","block-12","block-18"}
        rest = {b["id"] for b in data["blocks"]}-south-north-EAST-{"block-13","kirchhof"}
        blocks = {"south":south,"north":north,"far":rest}[zone]
        yards = [y for y in data["yards"] if y["block"] in blocks and y["kind"] in {"court","abbey_estate"}]
        # Монастырские гряды и двор у кухни уже в friary_sward и Dominikaner.
        precinct = [s.Polygon(y["polygon"][0]) for y in data["yards"]
                    if y["kind"] in {"monastery_garden","monastery_gate","cloister"}]
        keep = keep.union(s.union_all(precinct).buffer(.35))
    masks = []
    # Подход к арке и боковой въезд от улицы. Дёрн остаётся у дома 120/1.
    apron = s.box(-87.25,36.8,-80.67,57).union(s.box(-87.25,40.5,-79.75,43.3))

    def put(key, p, yaw=0, size=1):
        assert not keep.intersects(p), (key,p)
        points[key].append([*xyz(ground,(p.x,p.y)),yaw,round(size,3)])

    def cover(mask):
        # Утоптанные прогалины сохраняют исходную поверхность с коллизией.
        base = mask.buffer(-.08,quad_segs=2)
        scars = [line.interpolate(d).buffer(rng.uniform(.09,.36),quad_segs=2)
                 for line in s.get_parts(base.boundary)
                 for d in np.arange(.18,line.length,.58) if rng.random()<.54]
        grass = base.difference(s.union_all(scars)).simplify(.11).intersection(mask)
        # Маска независима от кочек. Локальные выбоины задают лишь места семян.
        sod.extend(g for g in s.get_parts(mask.difference(apron)) if g.area>.11)
        spacing = 1.48 if zone in ("south","north") else 1.
        for p in grid(grass.buffer(-.24),.83*spacing,.77*spacing,rng):
            q = s.Point(p.x+rng.uniform(-.22,.22),p.y+rng.uniform(-.22,.22))
            if grass.contains(q) and rng.random()<.65:
                seeds.append((q,rng.randrange(360),rng.uniform(.43,1.08)))

    for i,y in enumerate(yards):
        permitted = y["garden"]
        if not permitted:
            continue
        mask = s.union_all([s.Polygon(p[0],p[1:]) for p in y["planting"]]).difference(keep)
        if y["kind"]=="abbey_estate":
            # Обе подачи воза из art/schoental/haul.py и выступ давильни до Z −66,55.
            mask = mask.intersection(s.box(-136,-76,-97,-68))
        masks.append(mask)
        free = mask
        if "fruit" in permitted:
            for j in range(2 if y["area"]>260 else 1):
                candidates = grid(free.buffer(-.66),.75,.75,rng)
                if not candidates:
                    break
                species = "Walnut" if not j and y["area"]>400 else TREES[(i+j)%4]
                old = age.get(y["owner"],0)>45
                scale = rng.uniform(1.23,1.42) if old else rng.uniform(1.02,1.23)
                radius = (3.4 if species=="Walnut" else 2.67)*scale
                def clearance(p):
                    nearest = min((p.distance(c)-r for c,r in crowns),default=100)
                    return min(buildings.distance(p),nearest)
                p = max(candidates,key=lambda p:min(radius,clearance(p))+.22*mask.boundary.distance(p))
                if clearance(p)<radius*.72:
                    continue
                scale *= min(1.,clearance(p)/radius)
                put(species,p,rng.randrange(360),scale)
                crowns.append((p,min(radius,clearance(p))))
                free = free.difference(p.buffer(2.2))
        if far:
            sod.extend(g for g in s.get_parts(mask) if g.area>.11)
            continue
        if i%3==0:
            corners = grid(free.buffer(-.93),1.,1.,rng)
            if corners:
                p = min(corners,key=mask.boundary.distance)
                put("Elder",p,rng.randrange(360),.86)
                free = free.difference(p.buffer(1.3))
        if "vegetable" in permitted:
            count = 0
            for turn in (0,90):
                dx,dz = (1.72,3.05) if turn==0 else (3.05,1.72)
                for p in grid(free,dx,dz,rng):
                    a,b = (.66,1.26) if turn==0 else (1.26,.66)
                    bed = s.box(p.x-a,p.y-b,p.x+a,p.y+b)
                    if free.covers(bed):
                        # Проход в монастырь по dominikaner/walk.gd оставляем вытоптанным.
                        # Резервируем место как прежде, чтобы не сдвинуть соседние посадки.
                        angle = turn+rng.choice([0,180])
                        if bed.distance(s.Point(123.2151,122.9734))>.36:
                            put(BEDS[(i+count)%4],p,angle)
                        count += 1
                        free = free.difference(bed.buffer(.16,quad_segs=1))
                        mask = mask.difference(bed.buffer(.16,quad_segs=1))
                if count:
                    break
        # Короткие пролёты на дальнем краю, проходы и открытые створки исключены.
        edge = free.buffer(-.24,quad_segs=1)
        if not edge.is_empty and y["area"]>80:
            for part in s.get_parts(edge):
                line = part.exterior.simplify(.11)
                spans = list(zip(line.coords,line.coords[1:]))
                a,b = max(spans,key=lambda ab:s.distance(s.Point(ab[0]),s.Point(ab[1])))
                axis = s.LineString([a,b])
                n = int(axis.length/1.8)
                sections = []
                for k in range(min(n,5)):
                    p = axis.interpolate(.9+1.8*k)
                    yaw = round(float(-np.degrees(np.arctan2(b[1]-a[1],b[0]-a[0]))),3)
                    if free.covers(s.LineString([axis.interpolate(k*1.8),axis.interpolate((k+1)*1.8)]).buffer(.13)):
                        if not apron.intersects(p.buffer(1)):
                            sections.append((p,k))
                # Только непрерывная кладка. Оба торца убывают в осыпь с порослью.
                if len(sections)>=2 and sections[-1][1]-sections[0][1]+1==len(sections):
                    for j,(p,_) in enumerate(sections):
                        if y["boundary"]=="wattle":
                            put("Hurdle",p,yaw)
                        elif j in (0,len(sections)-1):
                            put("GardenEnd",p,yaw+(180 if j==0 else 0))
                        else:
                            put("GardenWall",p,yaw)
                if n:
                    break
        cover(mask)

    if west:
        wall = s.LineString([(-232,6.5),(-222,28.5),(-212,46.5)])
        # Между двумя полосами оставляем сторожу 1,6 м.
        strip = wall.offset_curve(-4.65).buffer(1.35,cap_style="flat")
        strip = strip.union(wall.offset_curve(-1.31).buffer(.38,cap_style="flat"))
        strip = strip.difference(keep.union(s.union_all(masks)).union(s.Point(-208,44).buffer(7)))
        cover(strip)
        for d,key in [(6,"AppleA"),(14,"Linen"),(24,"AppleB")]:
            p = wall.offset_curve(-4.65).interpolate(d)
            if strip.covers(p.buffer(.65)):
                put(key,p,-66,1.15 if key!="Linen" else 1.)
        for p in grid(strip.buffer(-.26),.64,.55,rng):
            if wall.distance(p)<1.9:
                put("Nettle",p,rng.randrange(360),rng.uniform(.65,1.1))
    # Сухая тень под кроной и вытоптанные места вокруг комля.
    plants = [s.Point(p[:2]) for key in TREES for p in points[key]]
    trunks = s.MultiPoint(plants)
    dust = s.union_all([p.buffer(rng.uniform(.65,1.18),quad_segs=5) for p in plants])
    sod = [part for g in sod for part in s.get_parts(g.difference(dust)) if part.area>.03]
    print("yards, grass, area",len(yards),len(masks),round(sum(g.area for g in sod),1))
    # Кочки растут семьями, в первую очередь вдоль оград и возле стволов.
    line = s.MultiPoint([p[:2] for key in ("Hurdle","GardenWall","GardenEnd","Linen") for p in points[key]])
    sites = s.STRtree(sod)
    s.prepare(keep)
    for p,yaw,size in seeds:
        sheltered = buildings.distance(p)<1.9 or line.distance(p)<1.6 or trunks.distance(p)<2.2
        if not sheltered and rng.random()<.66:
            continue
        for k in range(rng.randint(3,6) if sheltered else rng.randint(1,3)):
            q = s.Point(p.x+rng.gauss(0,.27),p.y+rng.gauss(0,.26))
            if keep.intersects(q) or not len(sites.query(q,predicate="within")):
                continue
            if keep.distance(q)<.055:
                continue
            key = rng.choice(("Plantain","Burdock","Dandelion","Nettle")) if rng.random()<.1 else "Hay"
            scale = min(1.1,size*rng.uniform(.5,1.22)) if sheltered else rng.uniform(.16,.71)
            put(key,q,yaw+rng.randrange(-60,61),scale)
    for original,new in [("AppleA","Pippin"),("AppleB","Russet")]:
        points[new] = points.pop(original)
    return points,sod


def church_paths(layout):
    # Локальные оси порогов согласно art/kirchen/survey.py.
    angle = np.radians(5.5)
    axis = np.array([[np.cos(angle),-np.sin(angle)],[-np.sin(angle),-np.cos(angle)]])
    return [s.LineString([(-32.85,-68.35)+axis@door,*ends]).buffer(1.02)
             for door,ends in layout["ROUTES"]]


def churchyard(data,ground,keep,points,sod):
    layout = runpy.run_path(str(ROOT/"art/kirchen/layout.py"))
    y = next(y for y in data["yards"] if y["kind"]=="cemetery")
    area = s.union_all([s.Polygon(p[0],p[1:]) for p in y["planting"]])
    # Все 39 могил, вход с юга и проходы к обеим калиткам.
    graves = [s.box(x-1.22,z-.92,x+1.22,z+.92) for x,z in layout["PLOTS"]]
    paths = church_paths(layout)
    clear = keep.union(s.union_all(graves+paths))
    lawn = area.buffer(-.47).difference(clear)
    tree = s.Point(3.2,-55.15)
    assert lawn.contains(tree.buffer(.6)), tree
    points["Linden"].append([*xyz(ground,(tree.x,tree.y)),39,1.])
    lawn = lawn.difference(tree.buffer(.82))
    sod.extend(g for g in s.get_parts(lawn) if g.area>.04)
    rng = random.Random(SEED+119)
    for p in grid(lawn.buffer(-.16),.49,.47,rng):
        if rng.random()<.30:
            continue
        points["Hay"].append([*xyz(ground,(p.x,p.y)),rng.randrange(360),round(rng.uniform(.96,1.72),3)])
    print("Kirchhof",len(graves),"graves, south path area",round(paths[0].area,2),round(lawn.area,2))


def fringe(points,sod,ground,keep):
    """Пять ближних плетней. У основания густо, снаружи прогалины."""
    rng = random.Random(SEED+235)
    grass = s.STRtree(sod)
    for x,z in [(-115,11),(64,36),(58,103),(-57,151),(-30,-204)]:
        for a,b,_,angle,_ in points["Hurdle"]:
            if (a-x)**2+(b-z)**2>5**2:
                continue
            axis = np.radians(-angle)
            along = np.array([np.cos(axis),np.sin(axis)])
            across = np.array([-along[1],along[0]])
            for side in (-1,1):
                for i in range(32):
                    offset = side*(.12+.57*rng.random()**2)
                    q = [a,b]+along*rng.uniform(-.9,.9)+across*offset
                    pt = s.Point(q)
                    if len(grass.query(pt,predicate="within")) and keep.distance(pt)>.06:
                        growth = rng.uniform(.86,1.66)-abs(offset)*.68
                        points["Hay"].append([*xyz(ground,q),rng.randrange(360),round(growth,3)])


def main(work,east=True):
    data = json.loads(CITY.read_text())
    ground = Model(MODEL).floor("SM_Boden_Stadt")
    buildings = s.union_all([s.Polygon(b["outline"]) for b in data["buildings"]])
    # Известные границы проезда и ограды «Короны» по art/krone/hof/form.py, FENCE.
    inn = next(y for y in data["yards"] if y["id"]=="yard_house_196_436_1")
    court = s.Polygon(inn["polygon"][0]).union(s.box(30.14,27.34,45.8,43.32))
    protected = exclusions(data).union(court.buffer(.3))
    keep = protected.union(buildings.buffer(.3))
    points,sod = district(data,ground,buildings,keep,"west")
    for zone in (("east","south","north","far") if east else ()):
        extra,regions = district(data,ground,buildings,keep,zone)
        sod.extend(regions)
        for key,pts in extra.items():
            points[key].extend(pts)
    if east:
        churchyard(data,ground,keep,points,sod)
        fringe(points,sod,ground,keep)
    atlas = meadow(sod,data,points,protected.union(buildings),east)
    if east:
        from friary import finish
        atlas = finish(atlas,points,ground,keep)
        import east as patrol
        atlas = patrol.finish(atlas,ground,work)
        import northwest
        atlas = northwest.finish(atlas,ground,work)
        import wach
        atlas = wach.finish(atlas,ground,work)
        import tauber
        atlas = tauber.finish(atlas,ground,work)
    atlas.save(work/"gardens.png")
    rows = []
    for key, pts in sorted(points.items()):
        if not pts:
            continue
        tree = key in TREES or key in ("Pippin","Russet","Linden")
        herb = key in {"Hay","Plantain","Burdock","Dandelion","Nettle"}
        distance = 188 if tree else 19 if herb else 42
        source = "Gruen" if key in OLD else "West"
        rows.append(dict(id="west_"+key.lower(),source=f"art/gruen/{source}.blend",scene="03_Game",
                         asset=key,kind="tree" if tree else "prop",status="accepted",distance=distance,
                         collision=not herb and key not in {"Elder","Linen"},points=pts))
        print(key,len(pts))
    validate(rows,protected.union(buildings))
    (work/"west.json").write_text(json.dumps(dict(items=rows),separators=(",",":"))+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),"--west-only" not in sys.argv)
