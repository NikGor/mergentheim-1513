"""Лист формы двора из плана, двух игровых кадров и трёх датированных образцов."""
from pathlib import Path
import math
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
import shapely as sh
import plan1513 as p
from yard_form import WELL,HAY,HOUSES,plots,roads,garden

w=Path(sys.argv[1])
ink="#213a3c"
muted="#536467"
sea="#0e646a"
rust="#9c422b"
ochre="#97620c"
paper="#faf8ef"
rule="#c1c8b9"
cream="#fffdf3"
im=Image.new("RGB",(2360,1920),paper)
d=ImageDraw.Draw(im)


def label(x,y,s,size=24,color=ink,strong=False,anchor="lt",halo=False):
    f=ImageFont.truetype("DejaVuSans"+("-Bold" if strong else "")+".ttf",size)
    d.text((x,y),s,font=f,anchor=anchor,fill=color,stroke_fill=paper,stroke_width=3 if halo else 0)


def line(a,b,col=ink,width=2):
    d.line([a,b],fill=col,width=width)


def picture(file,x,y,size,box=None):
    with Image.open(file) as pic:
        if box:
            pic=pic.crop(box)
        im.paste(ImageOps.fit(pic,size,method=Image.Resampling.LANCZOS),(x,y))


def mark(x,y,s,fill=rust):
    d.ellipse((x-20,y-20,x+20,y+20),fill,outline=cream,width=2)
    label(x,y-1,str(s),22,cream,True,"mm")


def xy(pt):
    x,z=pt
    return 50+5.25*(x-140),130+5.25*(z+237)


crop=sh.box(140,-237,354,-51)


def area(geometry,fill,edge=None):
    for poly in sh.get_parts(geometry&crop):
        if poly.is_empty or poly.geom_type!="Polygon":
            continue
        d.polygon([xy(v) for v in poly.exterior.coords],fill,edge,width=2)
        for hole in poly.interiors:
            d.polygon([xy(v) for v in hole.coords],"#ecebdb")


def arrow(a,b,color,sz=13):
    direction=p.unit(np.subtract(b,a))
    tip=np.array(b)
    foot=tip-sz*1.35*direction
    side=sz*.72*direction[::-1]*[-1,1]
    d.polygon([tuple(tip),tuple(foot-side),tuple(foot+side)],color)


label(48,34,"Хозяйственный двор комменды",51,ink,True)
label(2310,54,"МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     /     ПРОБА ФОРМЫ",25,sea,True,"rt")
line((50,105),(2310,105),sea,4)
area(crop,"#ebeada")
for water in [p.G["burggraben"],p.wall_strip("graben-schloss")]:
    area(water,"#a3c6c7")
# Сохраняемый участок городской стены между двумя примыканиями ограды.
city_wall=p.PLAN["connections"]["stadtmauer"]
area(sh.LineString([city_wall[k] for k in ("branch","keep_to","splice_from")]).buffer(.8),"#697771")
for key in p.WALLS:
    area(p.wall_strip(key),"#4c5856")
for key in ("schloss","schlosstor","schloss-east","burgbruecke","schloss-footbridge"):
    area(p.G[key],"#b9b8ab",muted)
area(p.G["inneres-tor"],paper,muted)
area(garden(),"#b4c39f","#708765")
for x in range(258,297,4):
    for segment in sh.get_parts(garden()&sh.LineString([(x,-162),(x,-129)])):
        if segment.length>0:
            line(*map(xy,segment.coords),"#879968",5)
for i,b in enumerate(plots()):
    area(b,"#c78c66",rust)
    q=np.array(b.exterior.coords[:4])
    if np.linalg.norm(q[0]-q[1])<12.1:
        q=np.roll(q,-1,axis=0)
    line(xy((q[0]+q[3])/2),xy((q[1]+q[2])/2),cream,2)
    mark(*xy(b.centroid.coords[0]),i+1)
mark(*xy(WELL),6,sea)
mark(*xy([266,-150]),7,"#507244")
for trace,color in zip(roads(),[sea,sea,ochre]):
    path=trace&crop
    coords=[xy(v) for v in path.coords]
    d.line(coords,fill=color,width=7,joint="curve")
    for t in np.arange(12,path.length-1,36):
        arrow(xy(path.interpolate(t-1).coords[0]),xy(path.interpolate(t+1).coords[0]),color)
line(xy(HAY),xy((201.5,-157.74)),ochre,6)
arrow(xy(HAY),xy((201.5,-157.74)),ochre)
for point,s in [((179.67,-85.91),"А"),((230.68,-70.39),"Б")]:
    mark(*xy(point),s,ink)
for x,z,name in [(162,-65,"Schloßthor"),(269,-60,"Внутренние ворота"),(329,-221,"Из поля"),
                 (175,-135,"Сено к люку"),(228,-108,"Колодец"),(291,-111,"К ядру")]:
    label(*xy((x,z)),name,20,ink,True,"mm",True)
line(xy((278,-107)),xy((251,-97)),muted,2)
line(xy((254,-61)),xy((235,-67)),muted,2)
label(78,163,"ПЛАН   /   1–7",24,ink,True)
line((96,277),(96,221),ink,4)
arrow((96,277),(96,221),ink)
label(116,242,"С",22,ink,True)
for j,col in enumerate((ink,cream,ink)):
    d.rectangle((77+j*52.5,320,77+(j+1)*52.5,333),col,outline=ink)
label(76,346,"0      10     20    30 м",19)
for x,col,title in [(50,sea,"Воз  3,44 × 2,40 м"),(434,ochre,"Ветка к сеннику"),(799,ink,"А, Б   Точки съёмки")]:
    line((x,1148),(x+50,1148),col,7)
    label(x+66,1137,title,23,col,True)
for j,(key,name) in enumerate([("court_gate","А     От Schloßthor"),("court_inner","Б     От внутренних ворот")]):
    y=130+j*531
    picture(w/"shots"/(key+".jpg"),1205,y,(1105,466))
    label(1205,y+480,name,26,ink,True)
    label(2310,y+482,"Godot    /    глаз 1,65 м",22,muted,False,"rt")

line((50,1189),(2310,1189),sea,3)
label(50,1214,"Постройки и работа двора",31,ink,True)
label(1205,1214,"Ротенбург на Таубере   /   образцы",31,ink,True)
label(50,1267,"Год в модели F      Назначение и опора      •      Все места и силуэты C",23,muted)
rows=[
    ("Лошади B · K12, K13. Сено подают в торцевой люк.",1),
    ("Запас B · H06, K10–11. Верхняя погрузка C.",2),
    ("Вино B · H06, K10. Пресс не показан.",3),
    ("Подковка B · K12. Своя кузница с трубой C.",4),
    ("Укрытие для возов C · K12. Открыто на юг.",5),
    ("Вода во дворе C · H110. Короб, стойки, шатёр.",6),
    ("Гряды C · K12. Между грядами проезд 9 м.",7)]
for j,(desc,num) in enumerate(rows):
    y=1319+j*60
    year=str(HOUSES[j][-1]) if j<5 else ("1479" if j==5 else "1513")
    name=HOUSES[j][0] if j<5 else ("Колодец" if j==5 else "Огород")
    line((50,y-10),(1173,y-10),rule)
    mark(73,y+14,num,rust if j<5 else sea if j==5 else "#507244")
    label(109,y+4,year,22,muted)
    label(191,y+4,name,22,ink,True)
    label(482,y+4,desc,22,ink)
src=p.ROOT/"archiv/quellen"
for j,(path,clip,title,subject,credit) in enumerate([
    ("steinhaus/foto/01.jpg",None,"1406    Schafscheune","Поздняя кладка. Ядро 1406.","Tilman2007  ·  CC BY 3.0"),
    ("rothenburg/106.jpg",None,"1422    Fuchsengäßchen","Датировано дерево. Щипец.","Tilman2007  ·  CC BY-SA 3.0"),
    ("stadtbild/herlin-1466-rothenburg-markt.jpg",(2860,1450,3200,1740),"1466    Герлин, St. Jakob","Колодец у края площади.","Friedrich Herlin  ·  фото CC0")]):
    x=1205+373*j
    picture(src/path,x,1270,(358,283),clip)
    label(x,1574,title,22,ink,True)
    label(x,1612,subject,21,muted)
    label(x,1650,credit,20,muted)
label(1205,1700,"Фрагменты и уменьшение. Ссылки и лицензии в описании листа.",22,muted)
line((50,1750),(2310,1750),rule,2)
label(50,1775,"Свидетельства",24,sea,True)
label(50,1811,"H06 и K10–11  ·  запасы в 1525–1526.   K12  ·  счета Марбурга 1468/69 и 1486.   K13  ·  поздние службы 1579–1804 исключены.",23)
label(50,1857,"B  ·  вероятная функция         C  ·  реконструкция по аналогии         F  ·  условный год. Описи построек этого двора за 1513 год нет в подборке.",23,muted)
im.save(w/"yard-sheet.jpg",quality=84,optimize=True)
