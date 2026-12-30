"""Амбар № 2. Согласуемый чертёж. Размеры в метрах от торца с погрузкой."""
from pathlib import Path
import math
import sys
from PIL import Image,ImageDraw

WIDTH=math.hypot(11.95,.75)
LENGTH=math.hypot(45.90,2.85)
EAVE=6.24
RIDGE=14.18
DOORS=(12.45,30.8)
SLITS=(2.9,6.45,17.1,21.6,25.9,35.8,39.1,43.6)
HATCHES=(4.10,7.44,10.17)
SOURCES=["s2-hirtengasse19-1","s5-ochsenfurt-2","s1-pfruende-1","s7-dinkelsbuehl-muehle-1"]


def door(x,w=3.12):
    # Невысокая лучковая перемычка, боковые пяты на 2,78 м. Очертание C.
    radius=((w/2)**2+.59**2)/(2*.59)
    return [(x-w/2,0),(x+w/2,0)]+[(x+w*t/20,3.37-radius+math.sqrt(radius**2-(w*t/20)**2))
                                   for t in range(10,-11,-1)]


def drawing(scale=26):
    image=Image.new("RGB",(round(62*scale),round(17*scale)),"#faf7ed")
    pen=ImageDraw.Draw(image)
    ink="#273b3b"
    def shape(poly,color):
        pen.polygon([(round((x+origin)*scale),round((15.5-y)*scale)) for x,y in poly],color,ink,width=2)
    def rect(x,y,w,h,color):
        shape([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color)
    origin=1
    rect(0,0,LENGTH,EAVE,"#d4c4a8")
    rect(-.24,EAVE,LENGTH+.48,RIDGE-EAVE,"#a56648")
    for x in DOORS:
        shape(door(LENGTH-x), "#615349")
        rect(LENGTH-x-.71,4.14,1.42,1.66,"#615349")
    for x in SLITS:
        for y in (1.66,4.35):
            rect(LENGTH-x-.13,y,.26,.81,ink)
    origin=49
    shape([(0,0),(WIDTH,0),(WIDTH,EAVE),(WIDTH/2,RIDGE),(0,EAVE)],"#d4c4a8")
    shape([(0,EAVE),(WIDTH/2,RIDGE),(WIDTH,EAVE),(WIDTH+.23,EAVE),
           (WIDTH/2,RIDGE+.31),(-.23,EAVE)],"#a56648")
    shape(door(WIDTH/2,3.54),"#615349")
    for z in HATCHES:
        rect(WIDTH/2-.76,z,1.52,1.68,"#615349")
    for x in (2.12,WIDTH-2.12):
        for z in (1.67,4.3):
            rect(x-.13,z,.26,.81,ink)
    return image


def guide(folder):
    image=Image.new("RGB",(1612,1004),"white")
    image.paste(drawing(),(0,0))
    for j,key in enumerate(SOURCES):
        file=Path(__file__).resolve().parents[2]/"archiv/quellen/steinhaus/foto"/(key+".jpg")
        with Image.open(file) as photo:
            photo.thumbnail((801,277),Image.Resampling.LANCZOS)
            image.paste(photo,(403+806*(j%2)-photo.width//2,583+280*(j//2)-photo.height//2))
    image.save(folder/"reference.jpg",quality=92)


if __name__=="__main__":
    guide(Path(sys.argv[1]))
