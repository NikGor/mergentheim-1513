"""Маски на плане 10 см/тексель. Цвет, щебень и нормали даёт общая палитра."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]


def spots(size, seed):
    """Два круга рассеивания на белом шуме. Нет оси, вытянутой вдоль волокон."""
    rng = np.random.default_rng(seed)
    def cloud(step, radius):
        shape = tuple(n//step for n in size[::-1])
        noise = Image.fromarray(rng.integers(0,256,shape,dtype=np.uint8))
        blur = noise.filter(ImageFilter.GaussianBlur(radius))
        return np.asarray(blur.resize(size,Image.Resampling.BICUBIC),dtype=np.int16)-128
    return 7*cloud(10,1.8)+5*cloud(2,1.95)


def streets(grass):
    """G — уплотнение и влага, B — мелкая фракция и мох. В обоих нейтраль 128."""
    import json
    import runpy
    import shapely as geo
    from PIL import ImageDraw

    data = json.loads((ROOT/"art/haeuser/stadt.json").read_text())
    goods = json.loads((ROOT/"art/geraete/market.json").read_text())["items"]
    water = runpy.run_path(str(ROOT/"art/strassen/water.py"))
    size = grass.size
    rng = np.random.default_rng(15130719)

    def xy(x,z):
        return round((x+240)*10), round((z+256)*10)

    def line(draw,points,width,value):
        draw.line([xy(x,z) for x,z in points],fill=value,width=width,joint="curve")

    def cloud(draw,x,z,r,n):
        for i in range(n):
            u,v = xy(x+r*rng.normal()*.45,z+r*rng.normal()*.56)
            a,b = rng.uniform(.14,.55,2)*10*r
            draw.ellipse((u-a,v-b,u+a,v+b),int(rng.integers(108,255)))

    # Уступы с водой, углы лавок и мокрый камень колодца.
    wet, grit, moss, wheel, path = [Image.new("L",size) for _ in range(5)]
    bank, stall, green, track, lane = map(ImageDraw.Draw,(wet,grit,moss,wheel,path))
    for k in ("WEST","EAST","OUTLET"):
        edge = geo.LineString(water[k]).segmentize(.45)
        coords = list(edge.coords)
        if k=="EAST":
            coords = [(min(x,16.31+.02*np.sin(z*.45)) if -29<z<69 else x,z) for x,z in coords]
        line(bank,coords,18,190)
        line(green,coords,15,243)
        for x,z in coords[::5]:
            if rng.random()<.54:
                cloud(bank,x,z,rng.uniform(.49,1.3),6)
    for well in data["wells"]:
        x,z = well["at"]
        cloud(bank,x,z,2.1,22)
        line(bank,well["approach"]["path"],10,201)
    for row in goods:
        for point in row["points"]:
            x,z = point["at"][:2]
            cloud(stall,x,z,1.45,11)
            if row["asset"] in ("Spill","Pail","Trough","Barrel","Dung"):
                cloud(bank,x,z,.88,7)
    for house in data["buildings"]:
        outline = house["outline"]
        line(green,[*outline,outline[0]],7,190)
        if house.get("door"):
            line(green,house["door"]["path"],16,0)

    # Контрольные точки осей по torweg/plan_roads.py, burg/road.py,
    # hader/north.py, funken/route.py. В центре выбор поворотов C.
    south = [(-9.60,186),(-8.88,177.9),(-9.05,166),(-9.16,148),(-6.85,129),
             (-4.6,108),(-1.8,87),(.35,70),(.38,62),(-.6,39),(-1,13)]
    burg = [(150,-63),(149,-56),(141,-47.5),(133.5,-44),(133.2,-34),
            (134.3,-10.35),(120,-9.6),(98,-8.08),(68,-6.84),(41,-5.95),(21,-7.35),(16,-7.65),(12,-8.87)]
    north = [(12,-24),(13,-32),(16,-38),(20.75,-46),(21.5,-54),(22.87,-62),(23.25,-67),
             (22.13,-76),(22.54,-97),(22.91,-104),(19.65,-119),(11.3,-127.6),(-7,-136.9),
             (-15.17,-146.5),(-15.54,-154),(-15.61,-170),(-10,-181),(7,-189),(29,-204.94),
             (40.65,-219),(42.06,-221.85),(45,-231)]
    through = [(-96,57.65),(-80,60.35),(-60,63.95),(-35,68.05),(-21.1,70.25),
               (-16,70.25),(-3,70.4),(10.6,70.28),(26,69.74),(33,69.26),
               (40,66.88),(50,65.48),(63,65.72),(71,65.08),(82,59.86),(107,54.15)]
    for route in [south+[(.3,0),(3,-10),(8,-19)]+north,
                  burg+[(9,-8.93),(5,-6.3),(1,-1.2),(-.82,7),(-1.03,13),(-.9,19)],
                  [(16,-7.65),(12,-8.87),(8,-8.93),(4.5,-8.96),(1,-12),(1,-21)],
                  [(-1,22),(-1.65,14),(-3.3,7),(-3.15,3),(-1,-2),(3,-4.76),(7.7,-7.8),(10,-8.8),(12,-8.87),(16,-7.65)],
                  through, [(-14,70.25),(-8,70.2),(-2.2,72.3),(-.45,77.4),(-1.8,87)]]:
        # Скруглённые стыки, одна ось на две шины. Промежуток 1,58 м.
        coords = np.array(geo.LineString(route).segmentize(3.).coords)
        for _ in range(3):
            a,b = coords[:-1],coords[1:]
            coords = np.vstack([coords[0],np.stack([.75*a+.25*b,.25*a+.75*b],axis=1).reshape(-1,2),coords[-1]])
        axis = geo.LineString(coords)
        line(lane,coords,26,169)
        for side in (-.79,.79):
            chain = axis.offset_curve(side).segmentize(.18)
            assert chain.distance(geo.Point(12,-6))>1.5
            rail = list(chain.coords)
            for a,b in zip(rail,rail[1:]):
                line(track,[a,b],int(rng.integers(2,5)),int(rng.integers(147,256)))
    # Две независимые маски разного масштаба разрывают след у кромки.
    noise = spots(size,151311)
    margin = path.filter(ImageFilter.GaussianBlur(65))
    pressure = Image.new("L",size)
    edge = Image.new("L",size)
    maps = [im.filter(ImageFilter.GaussianBlur(r)) for im,r in
            zip([wet,grit,moss,wheel,path],[3.3,4.2,1.1,1.05,6.])]
    for y in range(0,size[1],128):
        rect = (0,y,size[0],min(y+128,size[1]))
        rain,gravel,plant,tyre,base = [np.asarray(im.crop(rect),np.float32) for im in maps]
        n = np.clip(noise[y:y+128].astype(np.float32)/121,-1,1)
        packed = (tyre*.54+base*.19)*(.76+.46*n)
        traffic = np.minimum(1.,np.asarray(margin.crop(rect),np.float32)/5.)
        shade = 128+17*n*traffic+packed-rain*(.41-.19*n)
        grain = 128+plant*np.clip(.26-.74*n,0,.50)*np.clip(1.-base/90,0,1)-gravel*(.43+.13*n)
        for target,values in ((pressure,shade),(edge,grain)):
            target.paste(Image.fromarray(np.clip(values,0,255).astype(np.uint8)),rect)
    return Image.merge("RGB",(grass,pressure,edge))
