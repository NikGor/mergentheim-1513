"""Лист 58. Исходная и новая приватные сборки, камеры листа 57."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw
from core_sheet import label,photo,A,GREEN,BG,INK,WHITE,save


def make(work):
    page=Image.new("RGB",(2544,2434),BG)
    v=work/"views"
    draw=ImageDraw.Draw(page)
    draw.rectangle((0,0,page.width,91),fill=INK)
    label(page,32,24,"58    /    Капелла и боевой ход у паласа",38,WHITE,True)
    label(page,2512,32,"МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513",23,"#d9b786",True,anchor="rt")
    goal=A/"57-ziel.jpg"
    with Image.open(goal) as im:
        w,h=im.size
    for j,title in enumerate(["До    ·    Godot 4.8","Цель    ·    лист 57","После    ·    Godot 4.8"]):
        label(page,32+834*j,116,title,27,GREEN,True)
    for i,(name,caption,detail) in enumerate([
        ("court","А    /    Внутренний двор","Под щипцом новый портал. Из двора лестница ведёт на боевой ход."),
        ("moat","Б    /    Юго-восточный берег рва","Над хором черепица моложе. Башенка с одним колоколом и стена с тремя щелями условны.")]):
        y=164+i*527
        photo(page,v/(name+"_before.jpg"),32,y,812,457)
        photo(page,goal,866,y,812,457,(0,h*i//2,w,h*(i+1)//2))
        photo(page,v/(name+"_after.jpg"),1700,y,812,457)
        label(page,32,y+473,caption,27,GREEN,True)
        label(page,866,y+476,detail,24,INK,False,1645)
    draw.rectangle((32,1222,2512,1279),fill=GREEN)
    label(page,52,1239,"Устройство и вид с улицы",26,WHITE,True)
    label(page,2496,1239,"Камеры А и Б и улица на высоте 1,65 м    /    летний день листа 15",23,WHITE,False,anchor="rt")
    shots=[("portal","Песчаник и створки","Нижние камни правого косяка сменены."),
           ("walk","Ход со двора","24 ступени до площадки на +4,72 м."),
           ("blick91","Burgstraße    /    X 91 м","В центре над западной крышей виден шатёр."),
           ("moat_top","Южная стена нефа","Средний из трёх проёмов заложен."),
           ("outlet","Придел у стены ворот","Желоб выходит с востока к откосу рва."),
           ("bell","Деревянная звонница","Четыре стойки несут шатёр и колокол.")]
    for i,(name,title,detail) in enumerate(shots):
        x=32+834*(i%3)
        y=1301+551*(i//3)
        photo(page,v/(name+".jpg"),x,y,812,457)
        label(page,x,y+470,title,26,GREEN,True,800)
        label(page,x,y+507,detail,22,INK,False,803)
    try:
        save(page,work/"58-kapelle.jpg")
    except ValueError:
        save(page.resize((2264,2166),Image.Resampling.LANCZOS),work/"58-kapelle.jpg")


if __name__=="__main__":
    make(Path(sys.argv[1]))
