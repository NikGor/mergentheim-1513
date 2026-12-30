"""Лист 45. Две камеры проверки и две дополнительные, метры из плана."""
from pathlib import Path
import math
import sys
import json
from PIL import Image,ImageDraw,ImageFont,ImageOps
from detail_sheet import ROOT,INK,BG,save

HERE=Path(__file__).resolve().parent
Q=ROOT/"archiv/quellen/schloss"
A=ROOT/"archiv/werkstatt/schloss"
C=json.loads((HERE/"plan-1513.json").read_text())["contours"]
GREEN="#265d57"
RUST="#963f27"
STONE="#dfceb2"
WHITE="#ffffff"
COLD="#dcebe6"
W=2224

def label(im,x,y,s,size=25,col=INK,bold=False,width=None,anchor="lt"):
    d=ImageDraw.Draw(im)
    f=ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
    if width:
        while d.textlength(s,font=f)>width:
            size-=1
            f=f.font_variant(size=size)
        assert size>=19,(s,size)
    d.text((x,y),s,font=f,fill=col,anchor=anchor)

def photo(im,path,x,y,width,height,box=None):
    with Image.open(path) as src:
        p=src.crop(box) if box else src
        im.paste(ImageOps.fit(p,(width,height),Image.Resampling.LANCZOS),(x,y))

def plan():
    im=Image.new("RGB",(722,698),"#ecebe2")
    d=ImageDraw.Draw(im)
    scale=5.75
    def xy(x,z):
        return round((x-140)*scale),round((z+100)*scale)
    def line(p,c,w=4):
        d.line([xy(*v) for v in p],c,w,joint="curve")
    def fill(key,color):
        d.polygon([xy(*v) for v in C[key]["outline"]],fill=color,outline=INK,width=2)
    fill("burggraben","#aecdd1")
    fill("burgbruecke","#b29573")
    fill("schlosstor","#ad9c84")
    line(C["schlosswehrgang"]["path"],INK,7)
    for k in C["schloss"]["parts"]:
        fill(k,{"west":"#b9cbbe","palas":"#d6a387","schlosskapelle":"#cebf90"}.get(k,STONE))
    fill("blaeserturm",GREEN)
    fill("bergfried",RUST)
    line(C["inneres-tor"]["axis"],"#eeeae0",20)
    # Стык бывшей западной стены паласа, видимость в 1513 не установлена.
    line([C["palas"]["outline"][i] for i in [5,0]],RUST,5)
    def marker(x,y,name):
        a,b=xy(x,y)
        d.ellipse((a-17,b-17,a+17,b+17),fill=INK)
        label(im,a,b,name,23,WHITE,True,anchor="mm")
    for x,z,n in [(204.5,-48,1),(213,-12,2),(188.4,-21,3),(191,-63,4),
                  (220,-61,5),(237,-50,6),(229,-36,7)]:
        marker(x,z,str(n))
    def camera(x,z,t,u,name,dx,dy):
        a,b=xy(x,z)
        ang=math.atan2(u-z,t-x)
        tri=[(a,b)]+[(a+46*math.cos(ang+v),b+46*math.sin(ang+v)) for v in [-.27,.27]]
        d.polygon(tri,fill=RUST)
        d.ellipse((a-7,b-7,a+7,b+7),fill=RUST)
        label(im,a+dx,b+dy,name,21,RUST,True,anchor="mm")
    camera(182.1,-86.6,191,-61,"A",16,-14)
    camera(147,-14.19,188.4,-21,"B",5,26)
    camera(214.7,-26.5,205,-49,"C",20,1)
    camera(204.85,-41.45,214,-17,"D",-20,12)
    camera(220.76,-48.11,199,-35,"E",-14,-19)
    label(im,276,12,"Schloßthor",23,INK,True)
    label(im,526,89,"Внешний двор",21,GREEN,True)
    label(im,22,337,"Ров",23,GREEN,True)
    label(im,16,543,"Точка B",22,INK,True)
    label(im,16,575,"вне плана",21,INK)
    label(im,443,643,"Старый торец паласа",21,RUST,True,width=262)
    a,b=xy(194,0)
    d.line([(a,b),(a+42,651),(431,651)],RUST,3)
    d.line((44,87,44,40),INK,4)
    d.polygon([(34,55),(44,34),(54,55)],INK)
    label(im,44,18,"N",20,INK,True,anchor="mm")
    d.line((20,660,135,660),INK,4)
    for x in [20,77,135]:
        d.line((x,651,x,668),INK,3)
    label(im,155,650,"20 м",22,INK,True)
    return im

def sheet(folder):
    shots=folder/"core"
    im=Image.new("RGB",(W,2998),BG)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,97),INK)
    label(im,35,27,"45   /   Ядро замка     •     Мергентхайм, июль 1513 года",43,BG,True)
    label(im,W-35,40,"ПРОБА ФОРМЫ     29.12.2026",24,COLD,True,anchor="rt")
    label(im,36,125,"C    /    Из двора к Bergfried     •     Godot 4.8",33,GREEN,True)
    label(im,1124,125,"Цель по этому кадру     •     image_gen",33,GREEN,True)
    photo(im,shots/"entry.jpg",36,177,1064,599)
    photo(im,A/"45-ziel.jpg",1124,177,1064,599)
    label(im,36,796,"Ø 9,0 м. Вход +6,02 м, карниз +18,46 м, верх +25,76 м от двора. Всё C.",25,INK,False,1064)
    label(im,1124,796,"Ориентир для извести и дерева. Бут крупнее и светлее, чем у образца.",25,INK,False,1064)
    d.line((36,848,W-36,848),GREEN,3)
    label(im,36,877,"План ядра    /    Контуры C",32,GREEN,True)
    label(im,792,877,"Что старше 1513 года",32,GREEN,True)
    label(im,1522,877,"Камень и проёмы",32,GREEN,True)
    im.paste(plan(),(36,931))
    rows=[
        ("1   Bergfried     ·     H02, K1 и K2","Круглый ствол B. Сохранность спорна.","Место, высота и шатёр в 1513 году C."),
        ("2   Палас и Kapitelhaus     ·     H18, H03, K1","Ткань XIII века и две пары окон A.","Прежде западная наружная стена B."),
        ("3   Запад и Bläserturm     ·     H02, H18","Низ крыла XIII века A. Башня B.","Верх 1542 года снят. Проезд заложен C."),
        ("4   Север     ·     K1, H18","Излом старой ограды B. Дом над ней C.","Окна кладовой и гнёзда старого хода F."),
        ("5   Внутренние ворота     ·     H18, H48","Единственный вход из города B по H48.","Второй проезд в ядро на северо-востоке C."),
        ("6   Восточная капелла     ·     K8, H02, K1","Есть в грамоте 1479 года A. Восток B.","Придел B, контур хора C. Без башен XVIII в."),
        ("7   Юго-восток     ·     H18, H25","Низкая служба C. Возможна одна стена.","Удлинение 1599–1605 годов исключено.")]
    for i,(name,first,second) in enumerate(rows):
        y=932+101*i
        label(im,792,y,name,25,GREEN,True,700)
        label(im,792,y+32,first,24,INK,False,700)
        label(im,792,y+60,second,24,INK,False,700)
    photo(im,Q/"Reichelsburg_20070723_08.jpg",1522,931,270,367)
    label(im,1812,948,"Reichelsburg",29,RUST,True)
    for i,t in enumerate(["Bergfried XIV века","BLfD D-6-79-114-100","Круглая кладка,","высокий проём.","По руине нельзя","восстановить крышу."]):
        label(im,1812,1004+i*37,t,24,INK,i==0,372)
    label(im,1812,1250,"Rosenzweig, 2007",21,GREEN,True)
    label(im,1812,1278,"CC BY-SA 3.0, фрагмент",20,GREEN)
    photo(im,next((Q/"foto").glob("*Palas*0001.jpg")),1522,1315,380,278)
    for i,t in enumerate(["Мергентхайм","После 1219, XIII в.","Две пары окон","с трёхлопастным","верхом.","В пробе торец","скрыт крылом C."]):
        label(im,1920,1325+i*37,t,23,RUST if i==0 else INK,i<2,267)
    label(im,1522,1610,"Tilman2007, 2026    ·    CC BY-SA 4.0, фрагмент",21,GREEN,True,664)
    d.rectangle((36,1650,W-36,1710),fill=COLD)
    label(im,51,1669,"A   свидетельство или остаток        B   вывод по источникам        C   реконструкция        F   история детали",25,GREEN,True,1650)
    label(im,2170,1669,"Глаз 1,65 м    /    свет 15",25,GREEN,True,anchor="rt")
    items=[
        ("gate","A    /    От Schloßthor, выход во двор","Северное крыло скрывает Bergfried и палас. Выход на ход заложен F."),
        ("street","B    /    Burgstraße, x = 30 м","В просвете Bläserturm. От паласа только край крыши (418 пикселей)."),
        ("hall","D    /    Палас, со стороны двора","Три света зала, пара над клетью. Гнёзда навеса над закладкой F."),
        ("court","E    /    От капеллы на запад","Слева палас, за двором Bläserturm, справа Bergfried с лестницей C.")]
    for i,(name,heading,note) in enumerate(items):
        x=36+(i%2)*1088
        y=1741+(i//2)*593
        label(im,x,y,heading,30,GREEN,True,1064)
        photo(im,shots/(name+".jpg"),x,y+44,1064,466,(0,112,1536,785) if i<2 else (0,160,1536,833))
        label(im,x,y+535,note,24,INK,False,1064)
    d.rectangle((0,2922,W,2998),fill=INK)
    label(im,36,2936,"Без единого дворца и лестничных башен с 1568 года. По H48 вода от Wachbach. Башня на северо-западном углу не датирована, пропущена.",22,BG,True,2145)
    label(im,36,2968,"План по H25   •   LGL-BW (2026) Datenlizenz Deutschland – Namensnennung – Version 2.0, www.lgl-bw.de    /    Сверка Bestand 3 и 8. Снимки Wikimedia Commons.",20,BG,False,2145)
    save(im.resize((1920,2588),Image.Resampling.LANCZOS),folder/"45-kern.jpg")

if __name__=="__main__":
    sheet(Path(sys.argv[1]))
