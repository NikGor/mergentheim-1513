"""Листы 62 и 63. Кадры наружной стены при свете листа 15 и проход с высоты глаз."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw
from core_sheet import ROOT,INK,BG,GREEN,WHITE,label,photo,save,A

W=2460
M=36
HALF=1180


def heading(title,height):
    im=Image.new("RGB",(W,height),BG)
    ImageDraw.Draw(im).rectangle((0,0,W,108),fill=INK)
    label(im,M,28,title,47,WHITE,True)
    label(im,W-M,41,"МЕРГЕНТХАЙМ     /     1513     ·     D43",27,"#e1bd8b",True,anchor="rt")
    return im


def pair(im,w,y,captions,frames):
    for i,(caption,frame) in enumerate(zip(captions,frames)):
        x=M+i*(HALF+28)
        label(im,x,y,caption,30,GREEN,True,HALF)
        photo(im,w/(frame+".jpg"),x,y+52,HALF,664)


def finish(im,w,name):
    for width in (W,2260,2060,1860):
        try:
            save(im.resize((width,round(im.height*width/W)),Image.Resampling.LANCZOS),w/(name+".jpg"))
            return
        except ValueError:
            continue
    raise ValueError(name)


def bastei(w):
    im=heading("62   /   Бастея № 7 со стороны города",2766)
    label(im,M,142,"Мериан, 1656    /    фрагмент ×4",30,GREEN,True)
    label(im,844,142,"Burgstraße    /    X 153 м, высота глаз 1,65 м",30,GREEN,True)
    engraving=ROOT/"archiv/quellen/stadtansichten/mergentheim/mergentheim-1656-merian.jpg"
    photo(im,engraving,M,198,780,760,(2534,1310,2729,1500))
    photo(im,w/"burg153.jpg",844,198,1580,760)
    label(im,M,993,"На повороте башня открывается за последним домом. Над бруствером 15 открытых пролётов, один заложен.",32,INK,True,W-2*M)
    pair(im,w,1078,("У стены    /    наружный диаметр 10 м","На уровне бруствера    /    вынос 46 см"),("bank","top"))
    for i,(title,key) in enumerate((("№ 1    /    предыдущая проба","61"),("После    /    тёплая побелка","window"),
                                     ("Крыло со стороны рва","bend"))):
        x=M+804*i
        label(im,x,1848,title,29,GREEN,True,780)
        if key=="61":
            photo(im,A/"61-nordwest.jpg",x,1903,780,439,(1683,1765,2483,2215))
        else:
            photo(im,w/(key+".jpg"),x,1903,780,439)
    label(im,M,2383,"Вместо гнёзд лесов оставлены два скола до бута. У основания край обмазки меняет высоту по окружности.",31,INK,False,W-2*M)
    ImageDraw.Draw(im).line((M,2470,W-M,2470),fill=GREEN,width=3)
    label(im,M,2508,"Место башни в 1513 году предположительно. У Шёнхута на с. 46–47 есть бастея с каменным бруствером в 1525 году.",28,INK,False,W-2*M)
    label(im,M,2578,"Matthäus Merian, Margentheim, лист 081, общественное достояние. На гравюре верх более плоский, проёмы темнее.",28,INK,False,W-2*M)
    label(im,M,2655,"Godot 4.8    /    Forward+    /    свет листа 15    ·    Замок и соседние модели в отдельной сцене",28,GREEN,True,W-2*M)
    finish(im,w,"62-bastei")


def walk(w):
    im=heading("62   /   Ход от Burggassentor к замку",3220)
    label(im,M,142,"Со двора    /    справа лестница к берегу, слева открытый настил к городским воротам",31,GREEN,True,W-2*M)
    photo(im,w/"overlook.jpg",M,203,W-2*M,1343)
    pair(im,w,1590,("1    /    От площадки у ворот","2    /    Через башню мимо двух стоек"),("fromgate","inside"))
    for i,(title,key) in enumerate((("3    /    Крытый ход","slits"),("4    /    Поворот у стены","step"),
                                     ("5    /    Спуск к берегу","feet"))):
        x=M+804*i
        label(im,x,2358,title,30,GREEN,True,780)
        photo(im,w/(key+".jpg"),x,2416,780,439)
    label(im,M,2890,"По оси стены 47,14 м, до нижней площадки 29 ступеней. Настил на 4,72 м выше проезда. Ворота показаны в прежней версии.",30,INK,False,W-2*M)
    ImageDraw.Draw(im).line((M,2976,W-M,2976),fill=GREEN,width=3)
    label(im,M,3026,"Проверка от площадки до земли и обратно    /    Walker 1,78 м    ·    радиус 0,31 м    ·    1 130 положений капсулы в каждую сторону",29,INK,True,W-2*M)
    label(im,M,3116,"Июль 1513    /    ход на консолях со стороны двора    ·    1,65 м от настила до глаз",28,GREEN,True,W-2*M)
    finish(im,w,"62-wehrsteg")


def court(w):
    im=heading("63   /   От ворот к берегу",2910)
    for i,caption in enumerate(("До    /    лист 62","После    /    в обход бастеи к мосту")):
        label(im,M+i*(HALF+28),142,caption,30,GREEN,True,HALF)
    photo(im,A/"62-wehrsteg.jpg",M,194,HALF,664,(36,203,2424,1546))
    photo(im,w/"overlook.jpg",M+HALF+28,194,HALF,664)
    pair(im,w,895,("От лестницы    /    тропа у башни","Burgstraße    /    с высоты глаз"),("slope","burg153"))
    for i,(caption,key) in enumerate((("К лестнице","chip7"),("Перед башней","chip13"),("К воротам","chip29"))):
        x=M+804*i
        label(im,x,1651,caption,29,GREEN,True,780)
        photo(im,w/(key+".jpg"),x,1702,780,380,(227,276,1387,841))
    pair(im,w,2120,("Новые ворота    /    с хода","Затвор    /    порог на 4,72 м выше проезда"),("door","joint"))
    label(im,M,2860,"Godot 4.8    /    Forward+    ·    дневной свет листа 15    ·    Burggassentor и ход замка в отдельной сцене",28,GREEN,True,W-2*M)
    finish(im,w,"63-hof")


if __name__=="__main__":
    folder=Path(sys.argv[1])
    if "court" in sys.argv:
        court(folder)
    else:
        bastei(folder)
        walk(folder)
