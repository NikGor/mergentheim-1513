"""Двор доминиканцев и внешний обход. Новых сеток нет, следы движения условны."""
from pathlib import Path
import runpy
import numpy as np
import shapely as geo
from PIL import Image, ImageDraw, ImageFilter
from plant import xyz
from survey import ITEM


def finish(atlas, points, ground, keep):
    c = runpy.run_path(str(Path(__file__).resolve().parents[1]/"dominikaner/setting.py"))
    a = np.radians(c["ANGLE"])
    axes = np.array([[np.cos(a),-np.sin(a)],[-np.sin(a),-np.cos(a)]])

    def site(u,v):
        return c["WEST"]+axes@[u,v]

    def pixels(line):
        return [(round((x+240)*10),round((z+256)*10)) for x,z in line.coords]

    def paint(draw,shape,value):
        for part in geo.get_parts(shape):
            if isinstance(part,geo.Polygon) and not part.is_empty:
                draw.polygon(pixels(part.exterior),value)
                for hole in part.interiors:
                    draw.polygon(pixels(hole),0)

    red, green, blue = atlas.split()
    lawn = Image.new("L",atlas.size)
    turf = ImageDraw.Draw(lawn)
    dirt = ImageDraw.Draw(green)
    damp = ImageDraw.Draw(blue)
    rng = np.random.default_rng(151319)
    # От калитки до сеней по walk.gd. В ограде к западу от зала нет прохода.
    gate = site(*c["CENTER"])
    entry = geo.LineString([gate,site(-13,-23.84),site(6,-20.4),site(10.4,-20.4)])
    door = geo.LineString([site(-8,-22.94),site(-3,-20),site(3,-16.3),
                           site(7,-12.1),site(8.62,-9.6),site(8.62,-7.36)])
    porch = geo.LineString([(5.55,159.3),(6.1,147),(6.7,140.6),(10.1,135),
                            (15.4,133.7),site(-2.2,0.)])
    service = geo.LineString([site(6,-20.4),site(7.5,-25.1),site(7.2,-32.7)])
    front = geo.Polygon([site(*p) for p in [*c["WALL"],(10.4,-7.8)]])
    outside = geo.Polygon([(8,138.7),(10,132),(17,126.8),(21,125.9),
                           site(0,0),site(0,-7.8)])
    court = front.union(outside)
    # Полоса меж стенами сужается у башни 14. Одна шина тачки, рядом травяной гребень.
    rampart = geo.LineString(ITEM["stadtmauer"]["subs"][0][0])
    wall = rampart.intersection(geo.box(7,140,111,196))
    rim = wall
    lower = [site(*p) for p in c["WALL"][2:]]+[site(47,-35.71),site(83,-32.55)]
    lane = geo.Polygon([*lower,*sorted(wall.coords,reverse=True)]).buffer(0)
    patrol = geo.LineString([(7,178.4),(18,179.1),(26,177.64),(34,174.8),
                             (42,170.8),(48,169.7),(58,167.75),(72,164.5),
                             (84,160.8),(97,156.3),(109.6,152.1)])
    routes = [(entry,1.31),(door,.91),(porch,1.04),(service,.54),(patrol,.39)]
    reserve = geo.union_all([axis.buffer(width+.47) for axis,width in routes])
    for shape in [court,lane]:
        paint(turf,shape,232)
    # Середина двора выбита заездом телег, в углах покров сплошной.
    for depth,value in [(1.4,197),(2.6,154),(4.1,117),(5.5,91)]:
        paint(turf,front.buffer(-depth),value)
    # Две вытоптанные площадки у развилки и у дров. Пристенная зелень
    # не образует одинаковую по ширине кайму вокруг двора.
    traffic = geo.LineString([site(-16,-23.8),site(-7,-22),site(4,-22),site(6,-30)])
    for d in np.arange(1.,traffic.length,.35):
        q = traffic.interpolate(d)
        radius = rng.uniform(.47,2.1)
        p = geo.Point(np.array(q.coords[0])+rng.normal(0,1.66,2))
        paint(turf,p.buffer(radius).intersection(front),int(rng.integers(10,83)))
    worn = []
    for axis,width in routes:
        chain = axis.segmentize(.46)
        worn.append((geo.LineString(np.array(chain.coords)+rng.normal(0,.067,(len(chain.coords),2))),width))
    for delta,value in [(.57,138),(.19,52),(0,0)]:
        for path,width in worn:
            paint(turf,path.buffer(width+delta),value)
    for path,width in worn:
        paint(dirt,path.buffer(width*.94),190)
        paint(dirt,path.buffer(width*.58),238)
    # Узкая тёмная борозда одной шины на светлой утоптанной полосе.
    paint(dirt,patrol.buffer(.10),24)
    # Сырость на затенённой стороне ограды, там же скучены розетки.
    shade = [geo.LineString([site(*p) for p in c["WALL"][2:]]),
             geo.LineString([site(10.4,-36.54),site(47,-35.71),site(83,-32.55)]),
             geo.LineString([site(0,-7.8),site(10.4,-7.8)]),rim]
    for line in shade:
        paint(damp,line.buffer(1.13).difference(reserve),185)
        paint(damp,line.buffer(.54).difference(reserve),232)
    # Существующие входы оставляем свободными. Ни одна новая точка не даёт коллизию.
    def weeds(edge,area,start,stop):
        for d in np.arange(start,stop,1.83):
            if rng.random()<.22:
                continue
            root = edge.interpolate(d)
            for _ in range(int(rng.integers(3,8))):
                p = geo.Point(np.array(root.coords[0])+rng.normal(0,.33,2))
                if not area.contains(p) or reserve.intersects(p) or keep.distance(p)<.12:
                    continue
                key = rng.choice(["Hay","Hay","Nettle","Burdock"])
                points[key].append([*xyz(ground,p.coords[0]),int(rng.integers(360)),
                                    round(float(rng.uniform(.72,1.32)),3)])
    foot = rim.offset_curve(-1.64)
    weeds(foot,lane.difference(rim.buffer(1.09)),0,foot.length)
    for edge in shade[:3]:
        for side in (-.81,.81):
            line = edge.offset_curve(side)
            weeds(line,court.union(lane).difference(edge.buffer(.5)),0,line.length)

    # Снаружи Hadertor и у основания стены замка. Не заходить на мост или к лестнице.
    north = rampart.intersection(geo.box(10,-245,82,-214))
    banks = north.offset_curve(3.65).buffer(4.05).union(north.buffer(2.4)).difference(geo.box(39,-251,53,-222))
    castle = geo.LineString([(200.,18.5),(221.02359,44.117687)])
    bank = castle.offset_curve(1.87).buffer(1.74).difference(geo.Point(208.97,37.31).buffer(6.3))
    for strip in [banks,bank]:
        for depth,value in [(0,92),(.42,158),(.85,220)]:
            paint(turf,strip.buffer(-depth),value)
    # Неровная кромка под стеной. Не образовывать прямой шов у моста.
    for shape in [banks,bank]:
        for part in geo.get_parts(shape):
            line = part.exterior
            for d in np.arange(0,line.length,.47):
                root = line.interpolate(d)
                paint(turf,root.buffer(rng.uniform(.25,1.07)),int(rng.integers(43,157)))
    # Ступни меняют плотность, отдельные островки земли не рисуем.
    for path,width in worn:
        for d in np.arange(0,path.length,.36):
            if rng.random()<.54:
                p = geo.Point(np.array(path.interpolate(d).coords[0])+rng.normal(0,width+.44,2))
                paint(turf,p.buffer(rng.uniform(.09,.48)),int(rng.integers(0,80)))
    # Размываем лишь изменённые места. G и B принятой площади остаются побайтно прежними.
    from PIL import ImageChops
    grass = lawn.filter(ImageFilter.GaussianBlur(2.3))
    border = (2410,80,3300,420)
    grass.paste(grass.crop(border).filter(ImageFilter.GaussianBlur(6)),border)
    # Различие между выкошенными, сухими и более густыми местами в проулке.
    box = (2400,3790,3530,4440)
    size = grass.crop(box).size
    noise = Image.fromarray(rng.integers(0,256,(131,226),dtype=np.uint8))
    field = np.array(noise.filter(ImageFilter.GaussianBlur(1.2)).resize(size,Image.Resampling.BICUBIC))
    patch = np.asarray(grass.crop(box),np.float32)*np.clip(.95+(field.astype(float)-128)*.007,.61,1.24)
    grass.paste(Image.fromarray(np.minimum(patch,255).astype(np.uint8)),box)
    red = ImageChops.lighter(red,grass)
    for channel,radius in [(green,1.35),(blue,5.6)]:
        channel.paste(channel.crop(box).filter(ImageFilter.GaussianBlur(radius)),box)
    return Image.merge("RGB",(red,green,blue))
