"""Листы 64 и 65. Два подхода игрока, первоисточник и контроль маршрута."""
import sys
from pathlib import Path
from PIL import ImageDraw
from bastei_sheet import heading,pair,finish,M,W,HALF,label,photo,INK,GREEN,ROOT


def strip(im,w,y,items):
    for i,(caption,key) in enumerate(items):
        x=M+i*806
        label(im,x,y,caption,28,GREEN,True,776)
        photo(im,w/(key+".jpg"),x,y+51,776,437)


def text(im,y,message,bold=False):
    label(im,M,y,message,30,GREEN if bold else INK,bold,W-2*M)


def tower(w):
    im=heading("64   /   Башенка № 12 к востоку от Burggassentor",2762)
    label(im,M,148,"LABW    /    XVII век",31,GREEN,True)
    label(im,836,148,"С берега у городских ворот    /    высота глаз 1,65 м",31,GREEN,True)
    source=ROOT/"archiv/quellen/stadtansichten/mergentheim/mergentheim-17jh-labw.jpg"
    photo(im,source,M,203,772,924,(3172,1176,3516,1605))
    photo(im,w/"field.jpg",836,203,1588,924)
    text(im,1163,"Пара окон под свесом, ниже два одиночных проёма. У башенки диаметром 6,66 м шатёр в полторы ширины.")
    pair(im,w,1241,("Burgstraße    /    из-за бастеи видно остриё с флажком",
                    "С городского моста    /    примыкание к AueRain"),("burg153","portal"))
    strip(im,w,2000,(("Над стеной    /    утопленные рамы","lights"),
                     ("Старое покрытие    /    дранка","cap"),
                     ("Со двора    /    дверь в кладке","wicket")))
    ImageDraw.Draw(im).line((M,2526,W-M,2526),fill=GREEN,width=3)
    text(im,2560,"Landesarchiv Baden-Württemberg, StA Ludwigsburg EL 228 a II Nr. 63 Bild 1. Фрагмент увеличен. CC BY 3.0.")
    text(im,2621,"Гравюра поздняя. Для 1513 года место предположительно. Высота, проёмы, дверь и флажок условны.")
    text(im,2686,"Godot 4.8    /    Forward+    /    свет листа 15    ·    Замок и соседние прясла в отдельной сцене",True)
    finish(im,w,"64-ostturm")


def gate(w):
    im=heading("64   /   Нижние ворота и мост через сухой ров",3194)
    text(im,147,"С полевой стороны    /    игрок на мосту, высота глаз 1,65 м",True)
    photo(im,w/"gate.jpg",M,202,W-2*M,1190)
    text(im,1427,"Под аркой видна дорога через двор к ядру замка. В створе 3,60 м, на мосту между перилами 4 м.")
    pair(im,w,1503,("Со двора    /    низкий проезд в ограде",
                    "Со стороны поля    /    створки открыты внутрь"),("gatehouse","under"))
    strip(im,w,2267,(("Внизу    /    стойки и подкосы","ditch"),
                     ("Встреча у перил    /    воз 2,06 м","gear_wagon"),
                     ("За мостом    /    первые колеи","joint")))
    ImageDraw.Draw(im).line((M,2795,W-M,2795),fill=GREEN,width=3)
    text(im,2831,"Мост длиной 23 м. Перепад между досками и берегом до 11 мм. Игрок прошёл и пробежал в обе стороны.")
    text(im,2902,"Привязка выхода предположительна. Устройство ворот и моста условно. Серые участки стены остаются макетом.")
    text(im,2973,"Дальше к Herrenmühle намечен просёлок через луг. На листе показан только съезд с настила.")
    text(im,3055,"Godot 4.8    /    Forward+    /    свет листа 15    ·    Замок, вырезы плана и проба с возом в отдельной сцене",True)
    finish(im,w,"64-feldtor")


def curtains(w):
    im=heading("65   /   Каменная ограда у нижних ворот",3153)
    pair(im,w,149,("С моста    /    до замены серых прясел","С моста    /    кладка до двух поворотов"),
         ("before/gate","gate"))
    pair(im,w,918,("Со двора    /    прежние примыкания","Со двора    /    после замены"),("before/along","along"))
    pair(im,w,1686,("Калитка    /    закладка за клиньями","Черепица    /    просадка и починка над стеной"),
         ("postern","crest"))
    strip(im,w,2456,(("Запад    /    47,07 м","west"),("За воротами    /    сухой ров","long"),("Восток    /    30,77 м","east")))
    text(im,2990,"Привязка по L60. Служебная калитка и её закладка при переделке ворот в 1501 году условны.")
    text(im,3069,"Godot 4.8    /    Forward+    /    свет листа 15    ·    Прежний и новый виды сняты с одних точек на высоте 1,65 м",True)
    finish(im,w,"65-feldmauer")
    im=heading("65   /   Побелка и выгон во внешнем дворе",3165)
    pair(im,w,149,("Ворота    /    до","Сейчас    /    сток под скатом и старая известь"),
         ("before/lime","lime"))
    pair(im,w,918,("Башенка № 12    /    до","Сейчас    /    старый слой у места утраты"),("before/field","field"))
    pair(im,w,1686,("Со стороны улицы    /    X 153 м","Под свесом башенки    /    следы воды"),
         ("burg153","lights"))
    strip(im,w,2456,(("Из ворот    /    двор","pen"),("Вход в выгон    /    со стороны дороги","rails"),
                     ("Внутри    /    корыто на двух лежнях","water")))
    text(im,2990,"Место выгона условно. Ограда собрана из 21 трёхметровой секции. Вход со стороны колеи оставлен открытым.")
    text(im,3069,"Godot 4.8    /    Forward+    /    свет листа 15    ·    Сцена проверки в отдельной копии",True)
    finish(im,w,"65-kalk")


if __name__=="__main__":
    folder=Path(sys.argv[1])
    if "curtain" in sys.argv:
        curtains(folder)
    else:
        tower(folder)
        gate(folder)
