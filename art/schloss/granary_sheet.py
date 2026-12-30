"""Лист 31. Рабочие места только на плане. В игровой сцене двор не меняется."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
import shapely as sh
import plan1513 as p
from layout import Model
from granary_plan import drawing
from yard_form import plots,roads,garden,WELL

folder=Path(sys.argv[1])
photos=p.ROOT/"archiv/quellen/steinhaus/foto"
target=p.ROOT/"archiv/werkstatt/schloss/30-speicher-ziel.jpg"
counts=[]
for lod,cap in enumerate((20000,5000,600)):
    model=Model(folder/f"grain{lod}.glb")
    batches=model.batches("SM_GranaryStudy_LOD0")
    count=sum(model.data["accessors"][b["indices"]]["count"] for b in batches)//3
    assert 0<count<=cap
    counts.append(count)
    print(f"GLB формы № 2, проба {lod}",count,len(batches))

paper="#faf7ed"
ink="#203738"
teal="#126465"
red="#99452a"
gray="#536666"
tan="#d0a578"
green="#466544"
im=Image.new("RGB",(2420,2050),paper)
d=ImageDraw.Draw(im)


def text(x,y,s,size=24,color=ink,bold=False,anchor="lt",halo=False):
    f=ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
    box=d.textbbox((x,y),s,font=f,anchor=anchor)
    assert 0<=box[0] and box[2]<im.width,(s,box)
    d.text((x,y),s,fill=color,font=f,anchor=anchor,stroke_width=3 if halo else 0,stroke_fill=paper)


def pic(src,x,y,width,height,clip=None):
    with Image.open(src) as v:
        if clip:
            v=v.crop(clip)
        im.paste(ImageOps.fit(v,(width,height),method=Image.Resampling.LANCZOS,
                     centering=(.5,.03 if src.name=="grain0.jpg" else .5)),(x,y))


def rule(y):
    d.line([(46,y),(2374,y)],teal,3)


text(46,34,"02    Каменный зерновой амбар",49,ink,True)
text(2374,53,"ДВОР КОММЕНДЫ    /    ИЮЛЬ 1513    /    ФОРМА",26,teal,True,"rt")
rule(106)
text(46,130,"Цель    /    вид с юго-запада",28,red,True)
text(1228,130,"Проба в Godot    /    глаз 1,65 м",28,teal,True)
pic(target,46,222,1146,382,(0,0,1536,512))
pic(folder/"shots/grain0.jpg",1228,182,1146,540)
text(46,638,"Два въезда со двора, один с торца. Три люка на общей оси.",25)
text(46,683,"Свет и фактура по эскизу image_gen. Точное число проёмов условно.",23,gray)
rule(751)
text(46,776,"Чертёж    /    западная стена и южный щипец",28,ink,True)
im.paste(drawing(24),(35,820))
text(1516,861,"1484 F    /    Год в модели",29,red,True)
text(1516,916,"Запас зерна B  ·  H06, K10–11",26,ink,True)
text(1516,962,"Отдельный склад и его очертание C  ·  H16, H25",24)
text(1516,1007,"План 46 × 12 м. Карниз 6,24 м, конёк 14,18 м.",24)
text(1516,1052,"Створ 3,54 м с торца и 3,12 м со двора.",24)
text(1516,1097,"Вентиляция щелями. Крыша без слуховых окон.",24)
text(1516,1152,"Проба LOD 0 / 1 / 2      "+"   /   ".join(map(str,counts)),25,teal,True)
text(1516,1194,"Пределы треугольников      20 000   /   5 000   /   600",23,gray)
rule(1245)
text(46,1270,"Хозяйство на плане    /    места работ F",28,ink,True)
text(1490,1270,"Датированные образцы",28,ink,True)
bounds=sh.box(161,-195,344,-67)


def xy(point):
    x,z=point
    return (46+(x-161)*5.14,1326+(z+195)*5.14)


def area(shape,fill,outline=None,width=1):
    for poly in sh.get_parts(bounds&shape):
        if not poly.is_empty and poly.geom_type=="Polygon":
            d.polygon([xy(v) for v in poly.exterior.coords],fill,outline,width=width)


def tag(position,s,col=ink):
    x,y=xy(position)
    d.ellipse((x-17,y-17,x+17,y+17),col,paper,2)
    text(x,y-1,str(s),20,paper,True,"mm")


area(bounds,"#dbe1bf")
area(p.G["burggraben"],"#91baba")
for key in p.WALLS:
    area(p.wall_strip(key),gray)
for k in ("schloss","schlosstor","schloss-east"):
    area(p.G[k],"#afa998",ink)
# Северо-восточная ветвь идёт вдоль гряд к двум воротам длинной стороны.
# Съезды к погрузке из южного проезда подходят снаружи склада бочек.
paths=roads()
tracks=[*paths,sh.LineString([(251,-97),(274,-104),(300,-99),(327,-100),(327.17,-107.54)]),
        sh.LineString([(307,-99),(314,-108),(316,-139),(323.1,-138.64)]),
        sh.LineString([(315,-120.7),(321.97,-120.32)]),
        sh.LineString([(293,-100.5),(297,-96),(299,-86)]),
        sh.LineString([(215,-99),(216,-130),(218,-133)]),
        sh.LineString([(232,-99),(242,-111),(247,-118)])]
mud=sh.union_all([t.buffer(2.33) for t in tracks])
for x,z,r in [(188,-91,8),(315,-121,5.1),(316,-139,5),(327,-103,4.3),(216,-130,4.5),
              (226,-115,3.8),(199,-153,4.4),(247,-115,4.9)]:
    mud=sh.union_all([mud,sh.Point(x,z).buffer(r)])
dung=sh.Point(239,-170).buffer(2.46)
wood=sh.box(225.18,-139.8,226.53,-134.9)
garden_plot=garden()
for obj in (dung,wood,garden_plot):
    assert obj.disjoint(mud)
    assert all(obj.disjoint(b) for b in plots())
area(mud,tan)
for path in tracks:
    for side in (-.74,.74):
        for part in sh.get_parts(path.offset_curve(side)&bounds):
            if part.length>0:
                d.line([xy(v) for v in part.coords],"#986a41",2)
area(garden_plot,"#90aa71","#69512c",5)
for x in range(257,297,3):
    for seg in sh.get_parts(garden_plot.buffer(-1)&sh.LineString([(x,-163),(x,-128)])):
        if seg.length>0:
            d.line([xy(v) for v in seg.coords],green,4)
# Проходы в плетне обращены к дороге. Две калитки на разных сторонах.
for part in sh.get_parts(garden_plot):
    edge=part.exterior
    gap=edge.interpolate(edge.project(sh.Point(275,-142)))
    area(gap.buffer(1.05),paper)
for j,b in enumerate(plots()):
    area(b,red if j==1 else "#ac8766",ink)
    tag(b.centroid.coords[0],j+1,red if j==1 else ink)
tag(WELL,6,teal)
tag((264,-153),7,green)
area(dung,"#654129")
area(wood,"#824531")
for src,dest,name in [((239,-170),(253,-182),"Навоз"),((226,-137),(236,-146),"Дрова")]:
    d.line([xy(src),xy(dest)],ink,2)
    text(*xy(dest),name,19,ink,True,"mb",True)
text(*xy((178,-181)),"↑  С",24,ink,True,"mm")
x,y=xy((166,-171))
d.line([(x,y),(x+102.8,y)],ink,5)
text(x,y+11,"0      20 м",19)
for j,(name,desc) in enumerate([
    ("1   Конюшня","Куча у восточного выхода."),
    ("2   Зерновой амбар","Колея к трём воротам."),
    ("3   Склад бочек","Съезд с южной ветви."),
    ("4   Кузница","Дрова вдоль торца."),
    ("5   Навес","Укатано перед стойками."),
    ("6   Колодец","Вытоптанный круг."),
    ("7   Огород","Плетень и две калитки.")]):
    text(1012,1338+j*78,name,22,ink,True)
    text(1012,1368+j*78,desc,21,gray)
text(1012,1899,"Между проездами",22,green,True)
text(1012,1931,"Скошенная луговая трава,",21)
text(1012,1960,"у ограды крапива и злаки.",21)
pic(photos/"s2-hirtengasse19-1.jpg",1490,1326,425,279)
pic(photos/"s5-ochsenfurt-2.jpg",1936,1326,438,279)
text(1490,1625,"S2    /    Rothenburg",23,ink,True)
text(1936,1625,"S5    /    Ochsenfurt",23,ink,True)
text(1490,1665,"1445/46, дерево",22,red)
text(1936,1665,"1493/94, дерево",22,red)
text(1490,1702,"Погрузка с торца, скат.",21)
text(1936,1702,"Длинная каменная стена.",21)
text(1490,1740,"Tilman2007  ·  CC BY 3.0",20,gray)
text(1936,1740,"Georg Karl Ell  ·  CC BY-SA 4.0",20,gray)
text(1490,1802,"У отдельных проёмов и створок нет датировки.",22)
text(1490,1842,"Щипец Schafscheune обновлён около 1600 года.",22)
text(1490,1882,"С него форму не переносили.",22)
text(1490,1941,"Фрагменты. Атрибуция и ссылки в описании листа.",21,gray)
rule(2004)
text(46,2019,"Колея, навоз, поленница, плетень и растения намечены только на плане. Гряды отстоят от оси восточного проезда на 4,50 м.",20,gray)
im.save(folder/"31-speicher.jpg",quality=78,optimize=True)
