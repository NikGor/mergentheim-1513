"""Действительные сечения тел из сохранённой сцены, без скрытых проекций."""
from collections import defaultdict
from pathlib import Path
import math
import sys

import bpy

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plates import Sheet,INK,RUST,SEA,MUTED,WOOD,STONE,BRICK,PAPER,RULE,TEAL,LIGHT
from layout import WX,WY,WZ

COLORS={1:STONE,2:"#74b8b2",3:"#499a96",4:STONE,5:"#c79957",6:BRICK,
        7:BRICK,8:"#de8d59",9:WOOD,10:"#b2b9b6",11:WOOD,12:"#6b857b"}


def loops(ob,axis,value):
    """Пересечение многоугольников, затем сборка отрезков в контуры со сквозными отверстиями."""
    verts=[ob.matrix_world @ v.co for v in ob.data.vertices]
    edges=defaultdict(list)
    for poly in ob.data.loop_triangles:
        pts=[]
        ids=tuple(poly.vertices)
        for i,j in zip(ids,ids[1:]+ids[:1]):
            a,b=verts[i],verts[j]
            if (a[axis]<value)==(b[axis]<value):
                continue
            t=(value-a[axis])/(b[axis]-a[axis])
            uv=tuple(round(a[k]+(b[k]-a[k])*t,6) for k in (1-axis,2))
            pts.append(uv)
        if len(pts)==2 and pts[0]!=pts[1]:
            a,b=pts
            edges[a].append(b)
            edges[b].append(a)
    out=[]
    while edges:
        p=next(iter(edges))
        ring=[p]
        while True:
            q=edges[p].pop()
            edges[q].remove(p)
            for x in (p,q):
                if not edges[x]:
                    del edges[x]
            if q==ring[0]:
                break
            ring.append(q)
            p=q
        if len(ring)>2:
            out.append(ring)
    return out


def draw(a,mill,axis,value):
    n=0
    for ob in mill.objects:
        if ob.type!="MESH":
            continue
        data=loops(ob,axis,value)
        if not data:
            continue
        n+=1
        color=COLORS[ob["order"]]
        d=" ".join("M"+" L".join("%.3f,%.3f"%a.v(*q) for q in ring)+" Z" for ring in data)
        a.items.append(f'<path fill="{color}" fill-rule="evenodd" stroke="{INK}" stroke-width="1.45" d="{d}"/>')
    return n


def main():
    out=Path(sys.argv[sys.argv.index("--")+1])
    out.mkdir(exist_ok=True,parents=True)
    import plates
    plates.OUT=out
    mill=bpy.data.scenes["01_Mill"]
    bpy.context.window.scene=mill
    mill.frame_set(1)
    mill.view_layers[0].update()
    a=Sheet(9,"Обмер   /   Сечения остова",
            "Только пересечённые тела.  Кадр 1, нижний ярус.  Положение и размеры механизмов в метрах от порога мельницы.")
    for i,(axis,val,x,y,unit) in enumerate(((0,WX,560,317,52),(1,WY,598,783,70))):
        top=(234,720)[i]
        clip=f"zone{i}"
        a.items.append(f'<clipPath id="{clip}"><rect x="68" y="{top}" width="1087" height="420"/></clipPath>')
        a.items.append(f'<g clip-path="url(#{clip})">')
        a.view(x,y,unit)
        for z in range(-4,1):
            a.line([(78,y-z*unit),(1151,y-z*unit)],RULE,1,dash="6 6")
        n=draw(a,mill,axis,val)
        a.items.append('</g>')
        print("SECTION",i+1,"objects",n)
    a.text(75,220,"А    /    X = −1,60",22,RUST,True)
    a.text(75,703,"Б    /    Y = +3,10",22,RUST,True)
    a.view(560,317,52)
    a.label(a.v(-5.9,-3.99),a.v(-4.43,-3.08),"Щель",SEA)
    a.label(a.v(WY,WZ),a.v(3.79,-1.74),"Вал")
    a.label(a.v(5.5,-.4),a.v(6.64,-1.10),"Прогон")
    a.label(a.v(6.28,-4.31),a.v(7.5,-3.15),"Дно",SEA)
    a.scale(940,410,52,2)
    a.line([(67,665),(1164,665)],RULE)
    a.view(598,783,70)
    a.label(a.v(-3.22,WZ),a.v(-4.2,-1.37),"Ложе вала")
    a.label(a.v(-1.6,-4.24),a.v(-.28,-3.56),"Лопасть",RUST)
    a.label(a.v(1.64,-3.56),a.v(3.92,-3.91),"Венец",RUST)
    a.label(a.v(2.04,-.85),a.v(4.4,-.54),"Веретено")
    a.scale(897,925,70,2)
    a.note(239,"01    Два вида","Листы А и Б дают замысел.","Здесь контуры построены прямо","по рёбрам сохранённых сеток.","Опоры за плоскостью скрыты.")
    a.note(430,"02    Под щитом","Лопасть на −4,24, дно на −4,31.","В этом сечении нет боковых","направляющих. Их необходимо","проверить отдельным обмером.",ink=SEA)
    a.note(621,"03    На колесе","Плоскость А проходит между","ободами. Поэтому видны срезы","лопастей и бруса вала, а обе","пары спиц остались по бокам.")
    a.note(812,"04    На передаче","Плоскость Б проходит через ось","цевочной шестерни и попадает","между цевками. Видны диски,","торцовые зубья и ось бегуна.",ink=RUST)
    a.note(1003,"05    Граница метода","Пересечения в других местах и","на остальных фазах вращения","проверяются отдельным скриптом.")
    a.save("measured")


if __name__=="__main__":
    main()
