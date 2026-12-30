"""Лист 55. До и после с парных камер Godot. Цель не является свидетельством."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw
from core_sheet import label,photo,A,GREEN,BG,INK,WHITE,save


def comparison(folder):
    goal=A/"55-ziel.jpg"
    if not goal.exists():
        goal=folder/goal.name
    with Image.open(goal) as image:
        sw,sh=image.size
    page=Image.new("RGB",(2392,1722),BG)
    draw=ImageDraw.Draw(page)
    draw.rectangle((0,0,page.width,87),INK)
    label(page,32,24,"55    /    Деревянные службы внешнего двора",36,WHITE,True)
    label(page,page.width-32,32,"МЕРГЕНТХАЙМ     /     1513",23,"#ecd5ae",True,anchor="rt")
    for j,title in enumerate(["До    ·    Godot 4.8","Цель    ·    OpenAI image_gen","После    ·    Godot 4.8"]):
        label(page,32+784*j,113,title,26,GREEN,True)
    for k,(i,caption,text) in enumerate([
        (1,"1    /    Конюшня с сенником    ·    1468","Трое ворот на склоне. Под левым щипцом разгружают сено. Часть ската переложили в 1496 году."),
        (3,"3    /    Склад бочек    ·    1492","Один широкий въезд и три продуха. В 1509 году сменили створки. На щипце дверь под блоком.")]):
        y=163+532*k
        name=f"shed{i}_court.jpg"
        photo(page,folder/"before"/name,32,y,760,428)
        photo(page,goal,816,y,760,428,(0,sh*k//2,sw,sh*(k+1)//2))
        photo(page,folder/"shots"/name,1600,y,760,428)
        label(page,32,y+451,caption,26,GREEN,True,756)
        label(page,816,y+453,text,23,INK,False,1544)
    for j,(key,title) in enumerate([("shed1_gate","Ворота конюшни"),("shed1_loft","Подача сена"),
                                    ("shed3_gate","Въезд на склад"),("shed3_joint","У косяка")]):
        x=32+588*j
        photo(page,folder/"shots"/(key+".jpg"),x,1210,564,317)
        label(page,x,1549,title,24,GREEN,True,562)
    draw.line((32,1600,2360,1600),"#b9b6aa",2)
    label(page,32,1623,"Высота взгляда со двора 1,65 м. Свет листа 15. Внизу крупные планы, в том числе с уровня сенника. Оба места условны (C), годы и ремонт придуманы (F).",22,INK,True,2328)
    label(page,32,1664,"Рельеф Б. Заглубление ворот от косяка 161 мм. На цели гуще трава, заметнее тропы, сильнее выступают отдельные ряды черепицы.",23,INK,False,2328)
    save(page,folder/"55-wirtschaft.jpg")


if __name__=="__main__":
    comparison(Path(sys.argv[1]))
