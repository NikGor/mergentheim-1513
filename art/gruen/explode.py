"""Workbench → монтажный лист SVG в рабочем каталоге. Проект не меняется."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import aim
from plates import Sheet, DIM, INK, SOIL, MOSS, WATER, RULE, PAPER

WORK = Path(sys.argv[sys.argv.index("--")+1]).resolve()
WORK.mkdir(parents=True,exist_ok=True)
PLANTS, BANKS = bpy.data.scenes["01_Growth"], bpy.data.scenes["02_Banks"]


def render(scene, name, width, height, group=None, target=None, zoom=None, a=18, e=14):
    for ob in scene.objects:
        if ob.type == "MESH":
            ob.hide_render = group is not None and ob not in group
    if target is not None:
        aim(scene.camera,target,a,e,zoom)
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filepath = str(WORK / (name+".png"))
    bpy.ops.render.render(scene=scene.name, write_still=True)


def amount(group):
    return sum(len(ob.data.loop_triangles) for ob in group)


def fmt(n):
    return f"{n:,}".replace(","," ")


def parts(scene, name, layer=None):
    return [ob for ob in scene.objects if ob.type=="MESH" and ob["sample"]==name
            and (layer is None or ob["layer"]==layer)]


def image(p,name,x,y,w,h):
    p.lines.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                   f'xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="{name}.png"/>')


def center_view(scene, objs, aspect, a, e):
    """Единый масштаб трёх слоёв. Общую ось сохраняем по горизонтали."""
    aim(scene.camera,(0,0,0),a,e,1)
    rot = scene.camera.rotation_euler.to_matrix()
    local = np.asarray([tuple(rot.transposed() @ (o.matrix_world @ v.co)) for o in objs for v in o.data.vertices])
    extent = np.ptp(local,axis=0)
    center = (local.min(0) + local.max(0))/2
    return center, max(extent[0],extent[1]*aspect), rot


def growth(p):
    bpy.context.window.scene = PLANTS
    PLANTS.frame_set(65)
    labels = [
        ("Apple","Яблоня", "Malus domestica", ["Корни и штамб","Семь плеч с побегами","Широкие листья"]),
        ("Willow","Ива", "Salix alba", ["Корни и голова","Пятнадцать прутьев","Узкие листья"]),
        ("Vine","Виноград","Vitis vinifera", ["Голова и кол","Дуга, петли, побеги","Лопастные листья"]),
        ("Bed","Грядка","Brassica oleracea", ["Земляной гребень","Восемь стеблей","Розетки и сердцевины"])]
    for j,(no,title,col,hint) in enumerate([("03","Листва",MOSS,["Сверху видна","форма листа."]),
                                           ("02","Опора",SOIL,["Открой места","развилок","и подвязки."]),
                                           ("01","Основа",INK,["Начинай здесь,","с земли","и корней."])]):
        y = 287 + 345*j
        p.text(57,y+87,no,54,col,serif=True)
        p.text(58,y+130,title,25,col,bold=True)
        for k,line in enumerate(hint):
            p.text(58,y+169+k*27,line,18,DIM)
        if j<2:
            p.line(60,y+323,1742,y+323,RULE,1.3)
    for col,(name,ru,latin,captions) in enumerate(labels):
        x = 420 + col*378
        p.text(x,238,ru,29,INK,"middle",True)
        p.text(x,269,latin,19,DIM,"middle",serif=True)
        p.line(x,303,x,1201,"#b7bda8",1.25,"4 7")
        a,e = {"Bed":(31,30),"Vine":(16,8)}.get(name,(18,13))
        rows = [parts(PLANTS,name,k) for k in (3,2,1)]
        frames = [center_view(PLANTS,row,350/260,a,e) for row in rows]
        xmid = np.mean([item[0][0] for item in frames])
        scale = max(w + 2*abs(mid[0]-xmid) for mid,w,rot in frames)*1.055
        for j,(row,(mid,w,rot)) in enumerate(zip(rows,frames)):
            mid[0] = xmid
            key = name+str(j)
            render(PLANTS,key,840,624,row,rot@Vector(mid),scale,a,e)
            y = 287 + 345*j
            image(p,key,x-175,y,350,260)
            p.rect(x-171,y+258,342,58,PAPER)
            p.text(x,y+278,captions[2-j],19,INK,"middle")
            p.text(x,y+307,fmt(amount(row)) + " тр.",20,[MOSS,SOIL,INK][j],"middle",True)
        p.text(x,1328,fmt(amount(parts(PLANTS,name))) + " тр.",24,INK,"middle",True)
    p.text(58,1328,"ВСЕГО",19,INK,bold=True)


def banks(p):
    bpy.context.window.scene = BANKS
    BANKS.frame_set(65)
    p.line(58,1362,1742,1362,INK,2)
    for i,(name,ru,which,col) in enumerate([("Ditch","А   Пласты дёрна","Sod",SOIL),
                                          ("Stream","Б   Плетень у воды","Weave",WATER)]):
        x = 58+862*i
        p.text(x,1415,ru,26,col,bold=True)
        rows = [parts(BANKS,name,k) for k in (1,2,3)]
        mode = rows[1]
        a,e = (-39,19) if not i else (-55,16)
        mid,w,rot = center_view(BANKS,mode,376/242,a,e)
        render(BANKS,which,940,605,mode,rot@Vector(mid),w*1.05,a,e)
        image(p,which,x,1442,376,242)
        txt = ["Грунт","Дёрн, колышки","Трава"] if not i else ["Грунт","Колья, прутья, засыпка","Вода и трава"]
        for j,group in enumerate(rows):
            p.text(x+398,1483+j*43,txt[j],18,DIM)
            p.text(x+802,1483+j*43,fmt(amount(group)),19,INK,"end",True)
        p.line(x+398,1594,x+802,1594,RULE)
        p.text(x+398,1634,"На 20 м",19,col,bold=True)
        p.text(x+802,1634,fmt(amount(parts(BANKS,name)))+" тр.",21,col,"end",True)
    p.text(58,1731,"Остов в Blender   /   1 — сборка, 65 — разборка. Крупность по столбцам разная. Ива у ручья учтена отдельно вверху.",19,DIM)


def motion_check():
    for scene in [PLANTS,BANKS]:
        bpy.context.window.scene = scene
        for f in (1,17,33,49,65):
            scene.frame_set(f)
            render(scene,scene.name+str(f),800,480)


if __name__ == "__main__":
    motion_check()
    # Проекции листа снимаются после просмотра движения, в памяти временного процесса.
    for scene in [PLANTS,BANKS]:
        scene.camera.animation_data_clear()
        scene.camera.data.animation_data_clear()
    page = Sheet(3, "Как держится крона", "Сборка снизу вверх   •   в каждом столбце один масштаб   •   цена слоя в треугольниках",1850)
    growth(page)
    banks(page)
    (WORK/"exploded.svg").write_text("\n".join(page.lines+["</svg>"]),encoding="utf-8")
