"""Лист 04. Геометрия конфликтов в первой сборке без правки исходных сеток."""
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
from audit import axis, bounds, height, move_yz
from cuts import Cut, section, load
from drawing import Paper, INK, RUST, DARK, LINE, SUB, HONEY
from frame import COLORS


def entrance(db):
    # Разбивка на первом плане. Новая ось больше не пересекает боковую грань.
    if "pivot" not in db:
        raise SystemExit("Лист 04 требует обмера первой версии из 848dc26. Для текущей используй audit.py.")
    x=bounds(db["ramp"])[0][0]
    a,b=np.array([(-5.,-25.),(0.,-22.)])
    assert a[0]<x<b[0]
    return a+(b-a)*((x-a[0])/(b[0]-a[0]))


def issue(p,x,y,n,title,note):
    p.code(x+24,y-10,str(n),RUST,22)
    p.text(x+69,y,title,30,INK,True)
    p.text(x+69,y+42,note,22,SUB)


def shade(cut,obj,x,tone,stroke=INK,angle=0,centre=None):
    for poly in section(obj,0,x):
        if angle:
            poly=move_yz(poly,centre,angle)
        cut.p.path([cut.xy(*v) for v in poly],tone,stroke,2)


def errors(db,out):
    p=Paper("04","Где сборка не работает","Четыре узла из ведомости ошибок  •  миллиметры",edition="ПЕРВАЯ")
    p.line([(1200,202),(1200,1580)],LINE)
    p.line([(72,873),(2328,873)],LINE)
    issue(p,72,232,"17","Заезд с поворота","Y = −23,530. Слева путь от Schloßthor, справа насыпь.")
    issue(p,1252,232,"01","Подъём полотна","X = +2,070. Срез наружного края доски при подъёме.")
    issue(p,72,943,"03","Рычаг барабана","X = +0,500. Вертикальный рычаг в нижней точке хода.")
    issue(p,1252,943,"11","Крышка отхожего места","X = +9,405. Две крайние пробы на одной боковине.")

    c=Cut(p,db,(1037,398),180)
    c.clip((76,312,1149,715))
    x,y=entrance(db)
    vals=np.linspace(-5.4,.84,100)
    z=[height(db["terrain"],u,y).max() for u in vals]
    p.path([c.xy(a,b) for a,b in zip(vals,z)]+[c.xy(vals[-1],-2.20),c.xy(vals[0],-2.20)],"c8c0ab",INK,2)
    for poly in section(db["ramp"],1,y):
        p.path([c.xy(*v) for v in poly],COLORS["bedding"],INK,2)
    here=height(db["terrain"],x,y).max()
    there=height(db["ramp"],x+1e-5,y).max()
    c.line((x,here),(x,there),RUST,9)
    c.line((x-.29,there),(x+.25,there),RUST,2)
    p.arrow(c.xy(-5.08,here+.21),c.xy(-3.65,here+.21),DARK,5)
    c.label((x,(here+there)/2),(x+.57,here+.33),f"{(there-here)*1000:.0f} мм","l",RUST)
    p.text(151,385,"Кромка насыпи",23,INK,True)
    p.line([(276,410),(395,438),c.xy(x,there)],INK,1.8)
    c.close()
    p.text(82,773,"Маршрут приходит к боку насыпи выше её нижнего конца.",24,INK)
    p.text(82,813,"Продлить площадку на поворот и проверить оба следа колёс.",24,DARK,True)

    c=Cut(p,db,(2010,453),697)
    c.clip((1240,316,2328,714))
    h=axis(db,"pivot")
    x=2.07
    shade(c,db["quay_0"],x,"9aaba7")
    shade(c,db["gate_wall_0_1"],x,"c3baa7")
    c.line((0,-.52),(0,.2),INK,3)
    for i in range(13,18):
        shade(c,db[f"moving_plank_{i:02}"],x,"e2c29d",SUB)
    for angle in (30,90):
        for poly in section(db["moving_plank_17"],0,x):
            p.path([c.xy(*v) for v in move_yz(poly,h,angle)],None,SUB,1.9,(6,6))
    for j in (16,17):
        shade(c,db[f"moving_plank_{j:02}"],x,HONEY,INK,61.1,h)
    c.clip((2010,316,2328,714))
    shade(c,db["moving_plank_17"],x,RUST,RUST,61.1,h)
    c.close()
    p.disc(*c.xy(*h),11,DARK,INK,2)
    p.text(*c.xy(-.35,-.28),"ось",23,DARK,True)
    angles=np.linspace(0,90,120)
    tip=np.array([move_yz([-.044,0],h,ang) for ang in angles])
    p.line([c.xy(*v) for v in tip],RUST,3,(4,5))
    c.label((tip[:,0].max(),-.21),(.13,-.11),f"{tip[:,0].max()*1000:.1f}".replace(".",",")+" мм","l",RUST)
    p.text(1350,426,"0°",22,INK,True)
    p.text(1770,356,"61,1°",22,INK,True)
    p.text(2115,689,"цоколь",22,INK,True)
    c.close()
    p.text(1258,773,"Даже без тяжей доски задевают камень до полного подъёма.",24,INK)
    p.text(1258,813,"Увести ось от стены и выбрать четверть под полотно.",24,DARK,True)

    c=Cut(p,db,(-85,2875),273)
    c.clip((83,1015,1140,1410))
    shade(c,db["landing"],.5,"9aaba7")
    shade(c,db["drum"],.5,COLORS["gear"])
    shade(c,db["lever_0"],.5,HONEY)
    q=axis(db,"drum")
    bottom=bounds(db["lever_0"])[0][2]
    base=bounds(db["landing"])[1][2]
    p.line([c.xy(q[0]+.9*np.sin(t),q[1]-.9*np.cos(t)) for t in np.linspace(-np.pi/2,np.pi/2,80)],RUST,2,(8,6))
    c.clip((88,c.xy(0,base)[1],1150,1412))
    shade(c,db["lever_0"],.5,RUST,RUST)
    c.close()
    c.label((q[0],(bottom+base)/2),(3.1,5.95),f"{(base-bottom)*1000:.0f} мм","l",RUST)
    c.label((q[0],q[1]),(1.97,6.12),"Барабан")
    c.close()
    p.text(82,1494,"Плечо 0,90 м не проходит над плитой при зазоре 0,77 м.",24,INK)
    p.text(82,1534,"Проверить съёмную рукоять и место для перестановки.",24,DARK,True)

    c=Cut(p,db,(2074,3630),368)
    c.clip((1252,1015,2328,1436))
    x=9.405
    shade(c,db["arc_sill_1"],x,COLORS["masonry"])
    for n in ("arc_jamb_1","arc_band_0"):
        shade(c,db[n],x,COLORS["masonry"])
    shade(c,db["hood_side_0_1"],x,"d6c6a9")
    shade(c,db["hood_top_0"],x,"48797a")
    z=bounds(db["hood_side_0_1"])[1][2]
    for i,y in enumerate((-1.54,-.01)):
        cover=height(db["hood_top_0"],x,y)[0]
        c.line((y,z),(y,cover),RUST,6)
        c.label((y,(z+cover)/2),((-1.75,6.66),(.09,6.69))[i],
                f"{(cover-z)*1000:+.0f} мм","l" if i else "r",RUST)
    c.close()
    p.text(1258,1494,"У свеса камень пересекает крышку, у стены остаётся щель.",24,INK)
    p.text(1258,1534,"Согласовать верх обеих боковин с уклоном крышки.",24,DARK,True)
    p.footer("Узлы показаны в разных масштабах. Пересечение выделено красным, предложения относятся к следующей пробе.","Номера  /  audit.py")
    p.write(out/"conflicts.png")


if __name__=="__main__":
    errors(load(sys.argv[1]),Path(sys.argv[2]))
