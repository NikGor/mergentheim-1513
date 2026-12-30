"""Лист 56. Одни камеры Godot, верхний ряд от моста, нижний от конюшни."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw
from core_sheet import label,photo,A,GREEN,BG,INK,WHITE,save


def comparison(folder):
    goal=A/"56-ziel.jpg"
    if not goal.exists():
        goal=folder/goal.name
    with Image.open(goal) as image:
        sw,sh=image.size
    page=Image.new("RGB",(2392,1722),BG)
    draw=ImageDraw.Draw(page)
    draw.rectangle((0,0,page.width,87),INK)
    label(page,32,24,"56    /    Земля внешнего двора",36,WHITE,True)
    label(page,page.width-32,32,"МЕРГЕНТХАЙМ     /     1513",23,"#ecd5ae",True,anchor="rt")
    for j,title in enumerate(["До    ·    Godot 4.8","Цель    ·    OpenAI image_gen","После    ·    Godot 4.8"]):
        label(page,32+784*j,113,title,26,GREEN,True)
    for k,(key,caption,text) in enumerate([
        ("arch","А    /    От моста через Schloßthor","На выходе с мощения колея расходится к сеннику и к внутренним воротам."),
        ("stable","Б    /    От угла конюшни","Общий ход вдоль двора. Три коротких съезда к воротам, у порогов сырая земля и солома.")]):
        y=163+532*k
        name=key+".jpg"
        photo(page,folder/"before"/name,32,y,760,428)
        photo(page,goal,816,y,760,428,(0,sh*k//2,sw,sh*(k+1)//2))
        photo(page,folder/"shots"/name,1600,y,760,428)
        label(page,32,y+451,caption,26,GREEN,True,756)
        label(page,816,y+453,text,23,INK,False,1544)
    for j,(key,title) in enumerate([("manure","У первых ворот"),("store","Сухой въезд на склад"),
                                    ("barley","Зерновой амбар"),("inner","Внутренние ворота")]):
        x=32+588*j
        photo(page,folder/"shots"/(key+".jpg"),x,1210,564,317)
        label(page,x,1549,title,24,GREEN,True,562)
    draw.line((32,1600,2360,1600),"#b9b6aa",2)
    label(page,32,1623,"Взгляд с высоты 1,65 м. Свет листа 15. Пути по принятому плану, ответвления к створкам и состояние грунта условны.",22,INK,True,2328)
    label(page,32,1664,"Расстояние между колёсами 1,48 м. Все подходы проверены шагом и бегом в обе стороны. Внутренний мощёный двор сохранён.",23,INK,False,2328)
    save(page,folder/"56-hof.jpg")


if __name__=="__main__":
    comparison(Path(sys.argv[1]))
