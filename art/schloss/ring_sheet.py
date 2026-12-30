"""Сопоставление оттисков и глиняной пробы. Читает поставленные на план границы."""
from pathlib import Path
import math
import re
import sys
import json

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString
from core_sheet import ROOT, INK, BG, GREEN, RUST, WHITE, label, C, Q

sys.path.insert(0,str(ROOT/"art/stadtmodell"))
from plan import read_plan

VIEWS = ROOT/"archiv/quellen/stadtansichten/mergentheim"
ROUTE = json.loads(Path(__file__).with_name("plan-1513.json").read_text())["routes"]["segments"]["east"]
L30 = {r["id"]:r["subs"][0][0] for r in read_plan()["L30"] if r["id"]}
FIELD = [ROUTE[0][0],(350,-225),(353,-250),(349,-305),(329,-360),(313,-376),L30["weg-herrenm"][-2]]
PARCHMENT = "#e8e3d6"


def proof(page, folder, name):
    for quality in range(94,35,-2):
        target = folder/(name+".jpg")
        page.save(target,quality=quality,optimize=True,progressive=True)
        if target.stat().st_size<600000:
            print(name,quality,target.stat().st_size)
            return
    raise ValueError(name)


def place(page, folder, name, x, y, w, h):
    with Image.open(folder/(name+".png")) as im:
        page.paste(im.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(x,y))


def engraving(page, stem, box, x, y):
    with Image.open(VIEWS/("mergentheim-"+stem+".jpg")) as im:
        crop = im.crop(box)
        page.paste(crop.resize((crop.width*3,crop.height*3),Image.Resampling.BICUBIC),(x,y))


def heading(page, title, right):
    ImageDraw.Draw(page).rectangle((0,0,page.width,98),INK)
    label(page,37,22,title,53,BG,True)
    label(page,page.width-39,39,right,29,BG,False,anchor="rt")


def key(page,x,y,s):
    d = ImageDraw.Draw(page)
    d.ellipse((x-26,y-26,x+26,y+26),fill=RUST,outline=BG,width=3)
    label(page,x,y-1,s,26,WHITE,True,anchor="mm")


def comparison(folder):
    im = Image.new("RGB",(4320,2400),BG)
    heading(im,"60    /    Замок со стороны города и со стороны поля","Мергентхайм    ·    июль 1513    /    D43    /    проба формы")
    label(im,36,128,"I    С запада     /     Matthäus Merian, 1656     ·     ×3",37,GREEN,True)
    label(im,2172,128,"От Burgstraße     /     к северу — слева",37,GREEN,True)
    engraving(im,"1656-merian",(2000,1220,2704,1495),36,194)
    place(im,folder,"west",2172,194,2112,825)
    for number,x,y,u,v in (("1",178,809,2402,760),("2",505,829,2761,761),
                            ("3",913,524,3063,510),("6",1744,812,3863,747),
                            ("7",2039,760,4021,696)):
        key(im,x,y,number)
        key(im,u,v,number)
    label(im,36,1044,"1   Угол ядра          2   Западное крыло          3   Bläserturm          6   Крытый ход          7   Бастея",34,INK,True)
    label(im,2172,1044,"У Мериана верх замка уже перестроен. Городские крыши перед стеной опущены.",32)
    label(im,36,1136,"II    С юга     /     LABW, XVII век     ·     ×3",37,GREEN,True)
    label(im,1272,1136,"Burggassentor и восточный излом",37,GREEN,True)
    engraving(im,"17jh-labw",(3120,1250,3524,1610),36,1202)
    place(im,folder,"south",1272,1202,1212,1080)
    key(im,927,2026,"12")
    key(im,2116,1955,"12")
    label(im,2510,1136,"7    Каменный бруствер     /     два решения по Шёнхуту, с. 46–47",37,GREEN,True)
    for i,letter in enumerate("AB"):
        x = 2510+i*900
        place(im,folder,letter,x,1202,874,694)
        label(im,x,1927,("А    Под общим шатром","Б    Открытый обход")[i],37,RUST,True)
        label(im,x,1994,("Кровля закрывает весь верх.","Под шатром только середина.")[i],33)
        label(im,x,2046,("За бруствером стоят простенки.","Вдоль края остаётся 1,5 м.")[i],33)
    label(im,2510,2157,"У стены около 8 м над землёй. У башни ствол шириной 10 м,",32)
    label(im,2510,2207,"верх вынесен на 46 см. Бастея упомянута в 1525 году без указания места.",32)
    label(im,36,2322,"Landesarchiv Baden-Württemberg, StA Ludwigsburg EL 228 a II Nr. 63 Bild 1, CC BY 3.0     ·     Вырезки из листов, нумерация по листу 59",27)
    label(im,4284,2322,"Места и высоты 1513 года предположительны    /    60 а",27,GREEN,True,anchor="rt")
    proof(im,folder,"60-ring")


def route():
    w,h = 580,751
    page = Image.new("RGB",(w,h),PARCHMENT)
    d = ImageDraw.Draw(page)
    def xy(p):
        return (round((p[0]-172)*2.1),round((p[1]+421)*2.1))
    def line(points,color,stroke):
        d.line(list(map(xy,points)),color,stroke,joint="curve")
    for wall in ("schlossmauer","schlossmauer-ost-sued"):
        line(C[wall]["path"],INK,5)
    line(C["graben-schloss"]["path"],"#8db3ba",25)
    line(L30["weg-herrenm"],GREEN,9)
    line(ROUTE[0]+ROUTE[1],GREEN,8)
    line(C["schloss-footbridge"]["axis"],INK,9)
    length = LineString(FIELD).length
    clearance = LineString(FIELD).distance(LineString(C["graben-schloss"]["path"]))
    print("Ветка через луг",round(length,2),"до оси рва",round(clearance,2))
    assert clearance > 6+2
    for t in range(0,int(length),10):
        line([LineString(FIELD).interpolate(i).coords[0] for i in (t,t+6)],RUST,7)
    for x,y in map(xy,(FIELD[-1],C["schloss-east"]["center"])):
        d.ellipse((x-11,y-11,x+11,y+11),RUST,WHITE,2)
    label(page,27,32,"Дорога к Herrenmühle",27,GREEN,True)
    label(page,33,232,"Через луг",29,RUST,True)
    label(page,33,275,"186 м  ·  гипотеза",25,RUST)
    label(page,39,333,"Нижние ворота",27,INK,True)
    d.line([(192,368),(253,420),(302,472)],INK,2)
    label(page,33,606,"Во двор",27,GREEN,True)
    label(page,33,651,"к № 5",25,GREEN)
    label(page,518,23,"С ↑",23,INK,True,anchor="rt")
    d.line((419,677,524,677),INK,5)
    label(page,471,697,"50 м",22,INK,True,anchor="mt")
    return page


def survey():
    svg = (ROOT/"docs/history/maps/stadtplan-1513.svg").read_text()
    part = next(row for row in svg.splitlines() if 'd="M176.9,-60.6 ' in row)
    arc = np.array(re.findall(r"[ML]([.0-9]+),(-[.0-9]+)",part)[:22],float)
    x,z,t = np.linalg.lstsq(np.c_[arc*2,np.ones(len(arc))],(arc**2).sum(axis=1),rcond=None)[0]
    r = math.sqrt(t+x*x+z*z)
    print("H25",x,z,2*r)
    assert np.allclose((x,z,r),(173.763,-58.909,3.596),atol=.001)
    with Image.open(Q/"DOP20_556120_5482270.tif") as src:
        tile = src.crop((166,347,306,487)).convert("RGB").resize((526,526))
    for u,v in arc:
        px,py = ((u-129)*5-166)*526/140,((v+140)*5-347)*526/140
        ImageDraw.Draw(tile).ellipse((px-4,py-4,px+4,py+4),WHITE,RUST,2)
    return tile


def details(folder):
    im = Image.new("RGB",(2680,2070),BG)
    heading(im,"60    /    Ход и два выхода","Кольцо замка    ·    1513    /    проба формы")
    label(im,36,132,"1    Северо-западная башенка",34,GREEN,True)
    label(im,1333,132,"6    Путь стражника со стороны двора",34,GREEN,True)
    place(im,folder,"corner",36,192,669,788)
    im.paste(survey(),(737,192))
    label(im,737,749,"H25   /   22 точки на дуге",29,INK,True)
    label(im,737,804,"Диаметр по кадастру 7,19 м.",28)
    label(im,737,855,"Точки наложены на DOP20.",28)
    label(im,737,918,"LGL-BW (2026)  ·  www.lgl-bw.de",24)
    label(im,737,955,"dl-de/by-2-0  ·  фрагмент",24)
    place(im,folder,"guard",1333,192,1310,808)
    label(im,1333,1023,"От ворот слева через № 7 к спуску у рва. Настил на отметке +7,18 м.",29)
    label(im,36,1111,"Нижние ворота     /     восточный мост",34,GREEN,True)
    label(im,1792,1111,"Потайной выход     /     под Burgbrücke",34,GREEN,True)
    place(im,folder,"east",36,1175,1126,709)
    im.paste(route(),(1187,1175))
    place(im,folder,"exit",1792,1175,852,645)
    label(im,36,1914,"Проезд 3,60 м, настил 4,40 м. На плане есть мосток.",28)
    label(im,36,1962,"За ним предложена ветка через луг к дороге Herrenmühle.",28)
    label(im,1792,1858,"За сваями у восточного устоя, без дороги.",28)
    label(im,1792,1905,"Дверь 89 × 176 см. Над водой 38 см.",28)
    label(im,36,2021,"Апрель 1525 года   /   H139, с. 46–47     ·     Существование в 1513 году B, привязка C, устройство F",25,GREEN,True)
    label(im,2643,2021,"60 б",25,GREEN,True,anchor="rt")
    proof(im,folder,"60-wege")


if __name__=="__main__":
    comparison(Path(sys.argv[1]))
    details(Path(sys.argv[1]))

