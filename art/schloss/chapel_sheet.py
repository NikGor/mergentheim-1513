"""Лист 57. Виды из копии Godot и источники для четырёх частей пробной сцены."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
from core_sheet import label,photo,A,C,ROOT,GREEN,BG,INK,WHITE,RUST,save

W,H=2544,2304
GOLD="#d9b786"
PAPER="#fdfbf4"
GRID="#bdc2b9"
GREY="#4f615f"


def plan(page,folder):
    x0,y0=1874,1292
    panel=Image.new("RGB",(638,445),"#edece3")
    draw=ImageDraw.Draw(panel)
    def point(p):
        return round(62+8.1*(p[0]-200)),round(8.1*(69-p[1]))
    def area(poly,fill):
        draw.polygon([point(p) for p in poly],fill,outline=INK,width=2)
    def contour(key):
        return np.array(C[key]["outline"])*[1,-1]
    bank=contour("burggraben")
    draw.polygon([point(p) for p in bank],fill="#bad4d6")
    for key in ["palas","northeast","north","bergfried"]:
        area(contour(key),"#d0cdc3")
    p=contour("schlosskapelle")
    a,b,c=p[9],p[7],p[3]
    normal=(p[0]-a)/np.linalg.norm(p[0]-a)
    end=a+normal*((c-a)@normal)
    area([a,p[8],b,p[6],c,end],"#d4b77d")
    area([end,c,p[2],p[1],p[0]],"#a6c1a8")
    area(p[3:7],"#e4ad85")
    data=json.loads((folder/"chapel.json").read_text())
    for q in data["parts"]["Curtain"]:
        if all(abs(x[2]-4.72)<.001 for x in q):
            area(q,RUST)
    for x,z,key in [(231,49,"1"),(231,55.8,"2"),(246,53,"3"),(242,32,"4")]:
        xx,yy=point((x,z))
        if key=="4":
            draw.line((xx,yy,*point((234.4,32))),INK,2)
        draw.ellipse((xx-16,yy-16,xx+16,yy+16),fill=INK)
        label(panel,xx,yy,key,21,WHITE,True,anchor="mm")
    page.paste(panel,(x0,y0))
    draw=ImageDraw.Draw(page)
    label(page,2476,1316,"С",22,GREEN,True,anchor="mt")
    draw.polygon([(2476,1343),(2468,1378),(2476,1370),(2484,1378)],fill=GREEN)
    label(page,1910,1530,"Двор",23,GREY,True)
    label(page,2435,1438,"Ров",21,GREEN,True)
    draw.line((2404,1704,2485,1704),INK,4)
    for x in (2404,2485):
        draw.line((x,1697,x,1711),INK,3)
    label(page,2444,1668,"10 м",22,INK,True,anchor="mt")


def make(folder):
    page=Image.new("RGB",(W,H),BG)
    draw=ImageDraw.Draw(page)
    draw.rectangle((0,0,W,90),fill=INK)
    label(page,32,24,"57    /    Замковая капелла и юго-восточный угол",36,WHITE,True)
    label(page,W-32,32,"МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513",23,GOLD,True,anchor="rt")
    goal=A/"57-ziel.jpg"
    with Image.open(goal) as im:
        w,h=im.size
    for j,title in enumerate(["До    ·    Godot 4.8","Цель    ·    OpenAI image_gen","Серая форма    ·    Godot 4.8"]):
        label(page,32+834*j,116,title,27,GREEN,True)
    for i,(name,caption,detail) in enumerate([
        ("court","А    /    Внутренний двор","Слева северный придел. Справа между капеллой и паласом открыт участок двора."),
        ("moat","Б    /    Юго-восточный берег рва","Хор выступает к воде. Низкая ограда поворачивает по линии острова.")]):
        y=164+i*527
        photo(page,folder/"views"/(name+"_before.jpg"),32,y,812,457)
        photo(page,goal,866,y,812,457,(0,h*i//2,w,h*(i+1)//2))
        photo(page,folder/"views"/(name+"_form.jpg"),1700,y,812,457)
        label(page,32,y+473,caption,27,GREEN,True)
        label(page,866,y+476,detail,24,INK,False,1645)
    y=1222
    draw.rectangle((32,y,2512,y+55),fill=GREEN)
    label(page,50,y+15,"Что известно к 1513 году",27,WHITE,True)
    label(page,1836,y+17,"A  документ     B  описание     C  гипотеза     F  условная деталь",23,WHITE,False,1360,anchor="rt")
    label(page,1892,y+17,"План пробы    ·    север вверху",23,WHITE,True)
    # Таблица читается по строкам. Нет свидетельства — нет буквенной оценки A.
    columns=[48,360,807,1188,1567]
    for x,title in zip(columns,["Часть","A  /  свидетельство","B  /  признаки","C  /  в модели","F  /  выбрано"]):
        label(page,x,1310,title,24,GREEN,True)
    rows=[
        [["1   Неф","и портал"],["Капелла в замке.","Грамоты 07.03.1479","и 19.09.1495.","StAL B 279 II U 6, 7."],
         ["Восток двора (H02).","Около 30 м вместе","с хором (K1)."],["Ось 30,54 м. Щипец","на запад. Портал","по St. Wolfgang."],["Конёк +16,76 м.","Вход в свету","1,84 м."]],
        [["2   Северный","придел"],["Дата пристройки","неизвестна."],["Один боковой неф","с севера (K1)."],["Один скат","у стены ворот.","Ширина 4,31 м."],["Одна щель.","Низ ската","+6,19 м."]],
        [["3   Хор"],["Точный обмер","на 1513 год","неизвестен."],["Прямоугольный","выступ восточнее","нефа (K1)."],["Свой щипец.","Длина около 10 м,","ширина 8,30 м."],["Два окна с юга.","Конёк","+11,65 м."]],
        [["4   Юго-восток"],["Что стояло у паласа","в 1513 году, неизвестно.","Переход 1605/06 (H18)."],["Замкнутый периметр","ядра (H02, H03).","Шов неизвестен."],["Только стена.","Длина 27,82 м.","Обход за бруствером."],["Верх +6,64 м.","Три щели."]]]
    for i,row in enumerate(rows):
        top=1358+156*i
        draw.rectangle((32,top,1853,top+155),PAPER if i%2==0 else "#e9ebe3")
        for j,(x,cell) in enumerate(zip(columns,row)):
            for k,line in enumerate(cell):
                label(page,x,top+20+k*31,line,23,GREEN if j==0 else INK,j==0,
                      (columns+[1864])[j+1]-x-18)
    plan(page,folder)
    photo(page,ROOT/"docs/history/denkmale/img/1191020.jpg",1874,1754,374,341)
    for i,s in enumerate(["St. Wolfgang","1508–1510","LAD 1191020","","Образец портала","и щипца.","","Фото K. Ratzke","CC0"]):
        label(page,2268,1769+34*i,s,22,GREEN if i<3 else GREY,i in (0,1),245)
    label(page,32,2016,"Поздние формы исключены",26,GREEN,True)
    for i,s in enumerate([
        "Южное крыло удлинили в 1599–1605 годах. Переход к церкви построили в 1605/06 (LAD 1191028).",
        "K1 упоминает две башни предшественницы. Дата пары неизвестна, K2 относит пристройку башни к Ренессансу.",
        "В пробе нет башен, соседней Maximilianskapelle около 1600 года и вогнутого фасада Hofkirche 1730–1736."]):
        label(page,32,2066+i*35,s,24,INK,False,1818)
    draw.line((32,2194,2512,2194),GRID,3)
    label(page,32,2218,"Высота взгляда 1,65 м. Свет листа 15. Отметки от пола двора. Новые объёмы показаны без отделки. Фотографическая цель условна.",24,GREEN,True,2476)
    label(page,32,2260,"H02  Weiss, Beschreibung     ·     H03  Schloss Mergentheim     ·     H18  LAD     ·     K1  EBIDAT 7585     ·     K2  Buchali, с. 5     ·     H48  Trentin-Meyer, § 3",22,GREY,False,2476)
    save(page,folder/"57-kapelle.jpg")


if __name__=="__main__":
    make(Path(sys.argv[1]))
