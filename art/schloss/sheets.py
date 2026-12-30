"""Лист с разборкой. Печать рабочих видов с одного запуска Workbench."""
from pathlib import Path
import sys
import cairo
import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
from drawing import Paper, PALE, INK, RUST, DARK, LINE, SUB
from cuts import load
from assembly import project

STEPS=[
    ("I   МОКРАЯ СТОРОНА",[
        (1,"Сваи","Забить рядами в грунт.",(353,914),"pile_04_0"),
        (2,"Ростверк","Уложить на головы свай.",(353,838),"runner_0_0"),
        (3,"Подошва и цоколь","Расширить низ на ростверке.",(353,759),"quay_0")]),
    ("II   ПОДВОЗ НА ОСТРОВ",[
        (4,"Устой и опоры","Насадки связать со сваями.",(84,888),"bent_0_1"),
        (5,"Прогоны","Стыки над насадками.",(68,696),"stringer_1_0"),
        (6,"Стационарный настил","Положить поперёк прогонов.",(68,607),"plank_0_04")]),
    ("III   ПРОЕЗД И БАШНЯ",[
        (9,"Щёки и косяки","Вести от лент фундамента.",(376,684),"jamb_0_-1"),
        (11,"Арка и свод","Замкнуть на кружалах.",(392,495),"portal_0_wedge_07"),
        (13,"Дозорный ярус","Класть со вставкой балок.",(343,337),"watch_sill_1_0")]),
    ("IV   ЖИЛОЕ КРЫЛО",[
        (14,"Низ и стойки","Поставить на ленты и тумбы.",(975,712),"slit_head"),
        (15,"Межэтажные балки","Опереть на стены и прогон.",(976,588),"joist_22"),
        (17,"Выступы","Заложить консоли в стену.",(817,498),"hood_1"),
        (16,"Зал","Над окнами замкнуть арки.",(976,479),"gable_wall_1")]),
    ("V   КРЫШИ",[
        (18,"Затяжки","Связать продольные стены.",(975,372),"tie_22"),
        (19,"Стропильные пары","Раскрепить вдоль скатов.",(975,225),"rafter_22_0"),
        (20,"Шатёр","Поставить на верхний пояс.",(353,110),"hip_-1_1")]),
    ("VI   ЗАПИРАНИЕ",[
        (10,"Воротные створки","Навесить изнутри проезда.",(311,664),"door_-1"),
        (7,"Ось","Посадить в опоры порога.",(292,571),"bearing_-1"),
        (8,"Подъёмный пролёт","Свести ось и крайний ряд.",(168,503),"moving_plank_06"),
        (12,"Ворот и две тяги","Выбрать слабину с барабана.",(273,410),"drum")])
]


def plate(db,work,out):
    p=Paper("03","Как собран западный въезд","1 098 деталей остова  •  один масштаб  •  цвет по назначению",w=3000,h=2460)
    # Сетка привязки позиций на квадратном поле камеры.
    size=2184
    left,top=34,142
    def pos(q):
        return np.array([left,top])+np.asarray(q)*size/1000
    def target(name):
        return pos(project(np.mean(db[name]["exploded"],axis=0))*1000)
    def guide(steps):
        for a,b in zip(steps,steps[1:]):
            p.line([target(a),target(b)],"9aa6a1",1.7,(7,9))
    for k in (0,22):
        guide([f"joist_{k:02}",f"tie_{k:02}",f"rafter_{k:02}_0"])
    for side in (-1,1):
        guide([f"jamb_0_{side}","portal_0_wedge_"+("00" if side==1 else "14")])
    for i in (0,1,2):
        guide([f"cap_{i}",f"stringer_{i}_0",f"plank_{i}_15"])
    for i in (0,3):
        guide([f"quay_{i}",f"runner_{i}_0",f"pile_{i*11+4:02}_0"])
    guide(["watch_deck_2","watch_tie_05"])
    cap=cairo.ImageSurface.create_from_png(str(work/"parts.png"))
    p.c.set_source_surface(cap,left,top)
    p.c.paint()
    def pointer(n,q,name,col):
        a,b=pos(q),target(name)
        p.line([a,b],PALE,5)
        p.line([a,b],col,2)
        p.disc(*b,5,col,PALE,1.3)
        p.code(*a,str(n).zfill(2),col,25)
    p.line([(2234,206),(2234,2314)],LINE,2)
    y=230
    for j,(head,items) in enumerate(STEPS):
        col=(INK,DARK,INK,DARK,INK,RUST)[j]
        p.text(2290,y,head,26,col,True)
        y+=52
        for n,title,desc,at,name in items:
            assert db[name]["id"]==n
            pointer(n,at,name,col)
            p.code(2313,y,str(n).zfill(2),col,23)
            p.text(2361,y+1,title,28,INK,True)
            p.text(2361,y+32,desc,23,SUB)
            y+=82
        y+=25
    p.text(*pos((37,50)),"ВРЕМЕННАЯ РАБОТА",25,RUST,True)
    p.line([pos((37,65)),pos((298,65))],LINE,2)
    for n,at,k,txt,where in [(23,(44,123),"dam_board_8","Перемычка",(222,145)),
                            (22,(86,283),"stage_1_3","Леса",(153,366)),
                            (21,(316,286),"rib_0","Кружала",(270,366))]:
        pointer(n,at,k,RUST)
        p.text(*pos(where),txt,24,INK,True,"l" if n==23 else "c")
    p.line([pos((37,385)),pos((341,385))],LINE,2)
    p.text(*pos((38,937)),"Читать по этапам I–VI",29,INK,True)
    p.text(*pos((38,957)),"Номер у детали совпадает с номером группы в Blender.",22,SUB)
    p.text(*pos((38,975)),"Смещения показывают связи, не траекторию подъёма.",22,SUB)
    p.footer("Фрагмент  9,20 + 24,00 м     /     временные детали 21–23 убирают по мере готовности узлов","Blender   /   02_Assembly")
    p.write(out/"assembly.png")


def proof(work,out):
    for name in ("Entrance","Ensemble","Bank","Throat","Watch","Hall"):
        im=Image.open(work/(name+".png")).convert("RGBA")
        bg=Image.new("RGB",im.size,"#"+PALE)
        bg.paste(im,mask=im.getchannel("A"))
        bg.save(out/(name.lower()+".jpg"),quality=89,optimize=True,subsampling=0)


if __name__=="__main__":
    work,out=map(Path,sys.argv[1:3])
    plate(load(work/"full.json"),work,out)
    proof(work,out)
