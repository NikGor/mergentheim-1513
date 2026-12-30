"""Аксонометрия остова. Дальняя грань идёт первой, глубину сравниваем на участке перекрытия."""
from itertools import chain
from pathlib import Path
import numpy as np
from shapely import Polygon, STRtree
from draw import Sheet,PAPER,INK,LINE,SOFT,JADE,BLUE,RUST
from timber import TINT
from siteplan import HERE,INN,GROOM,COOK
from court import make


def shade(hex_color,normal):
    base=np.array([int(hex_color[i:i+2],16) for i in [1,3,5]])
    white=max(0,normal@(-.5,-.35,.76))
    rgb=base*(.73+.27*white)+white*37.
    return "#%02x%02x%02x"%tuple(np.clip(rgb,0,255).astype(int))


def draw(s,parts,rect,ray=(.43,-1.,.34),offset=lambda p:0,width=.72):
    eye=np.array(ray)/np.linalg.norm(ray)
    right=np.cross((0,0,1),eye)
    right/=np.linalg.norm(right)
    proj=np.stack((right,np.cross(right,eye),eye)).T
    values=[]
    planes=[]
    fills=[]
    for p in parts:
        body=p.solid
        xyz=(np.asarray(body.vertices)+offset(p))@proj
        for indices in body.faces:
            q=xyz[list(indices)]
            area=np.cross(q,np.roll(q,-1,axis=0)).sum(axis=0)
            if area[2]>=-1.e-7: continue
            normal=-area/np.linalg.norm(area)
            values.append(q[:,:2])
            planes.append(np.r_[-normal[:2],normal@q[0]]/normal[2])
            fills.append(shade(TINT[body.role],proj@normal))
    extent=np.concatenate(values,axis=0)
    x,y,w,h=rect
    k=min(w/np.ptp(extent[:,0]),h/np.ptp(extent[:,1]))
    a=np.array([x+w*.5,y+h*.5])-(extent.max(axis=0)+extent.min(axis=0))*(.5*k)
    # Сортировка по центру детали скрывает ближнюю половину длинной балки.
    # Определяем нужную последовательность попарно в плоскости листа.
    mask=[Polygon(q) for q in values]
    tree=STRtree(mask)
    deps=[set() for _ in values]
    for i,face in enumerate(mask):
        for j in tree.query(face):
            if j<=i: continue
            common=mask[j].intersection(face)
            if common.area<.000003: continue
            pos=common.representative_point()
            after,before=(i,j) if (planes[i]-planes[j])@[pos.x,pos.y,1.]>0. else (j,i)
            deps[after].add(before)
    seen=set()
    def paint(i):
        if i in seen: return
        seen.add(i)
        for j in sorted(deps[i]): paint(j)
        s.poly(a+values[i]*k,fills[i],"#283c40",width)
    for i in range(len(values)): paint(i)
    return lambda x,y,z:a+k*(np.array([x,y,z])@proj)[:2]


def lift(p):
    return [0.,0.,(0.,3.55,7.2,10.,13.4,16.3,20.3,3.55,0.)[p.stage-1]]


def key(s,x,y,t,n,color,caption):
    s.rect(x,y-25,34,32,color)
    s.text(x+17,y-1,n,18,PAPER,"middle",True)
    s.text(x+49,y,t,22,INK,b=True)
    s.text(x+49,y+29,caption,18,SOFT)


def sheet(parts):
    s=Sheet("03","От кружала до полувальмы","Разборка   /   размеры — в сечениях 02     •     синие балки связывают рамы     •     красные леса и кружала после работы снимают")
    def group(wing,stages):
        return [q for q in parts if q.wing==wing and q.stage in stages]
    s.line(1023,201,1023,1264)
    s.text(62,222,"156   /   Дом над проездом",25,JADE,b=True)
    draw(s,group(INN,range(1,8)),(60,251,467,989),offset=lift,width=.68)
    for i,(name,mat,t) in enumerate([
        ("Пары и нарожники","roof","Первые ноги укорочены у ребра."),
        ("Два стула","post","Поднять с продольными подкосами."),
        ("Затяжки","tie","Оставить проём к верхнему ярусу."),
        ("Рама верхнего зала","brace","Связать торцы, подпереть вдоль."),
        ("Пол зала","floor","Над проездом два ряда опор."),
        ("Две арки","jamb","Последним положить верхний клин."),
        ("Ленты и подпятники","base","Отдельные камни под галереей.")]):
        key(s,545,302+i*141,name,f"{7-i:02}",TINT[mat],t)
    s.text(1061,222,"08   /   Дворовый вход",25,JADE,b=True)
    draw(s,group(INN,[8])+[p for p in group(INN,[1]) if p.kind in ("PorchPad","StepPad")],
         (1060,253,419,439),ray=(.97,.59,.53),width=.9)
    s.block(1519,321,["Прогон на выпусках,","снаружи три стойки.","После настила ставят","две тетивы и ступени.","","Подъём 0,204.","Проступь 0,267.","Площадка 4,50 × 1,50.","Скат во двор."],21,35)
    s.line(1058,741,1852,741)
    s.text(1061,789,"09   /   Временная работа",25,RUST,b=True)
    draw(s,[p for p in group(INN,[9]) if min(v[1] for v in p.solid.vertices)<1],
         (1061,817,572,302),ray=(.5,-1.,.51),width=.92)
    s.block(1061,1175,["Сначала стойки с кружалом по профилю арки и выносные леса.","После схватывания раствора опустить кружало и вынести его."],21,34)
    s.write(HERE,"assembly")
    s=Sheet("04","Сено над стойлами, очаг через переулок","Разборка   /   красным — подмости     •     у конюха и в кухне свои оси и свой порог     •     положение кормушек и колпака условно")
    for x,w,title,labels in [
        (55,GROOM,"157   /   Конюшня с сеновалом",[
            ("Кровля","Стул на затяжках.","Подавать с торца."),
            ("Сеновал","Проём в перекрытии","обрамлён балками."),
            ("Кони","Стойки на камнях.","Перегородки отдельно.")]),
        (1001,COOK,"173   /   Кухня",[
            ("Дым","Здесь пока нет прохода","до конька. См. ошибку."),
            ("Верх","Запас у задней стены,","ход через люк к залу."),
            ("Очаг","У колпака две пяты.","Плита лежит отдельно.")])]:
        s.text(x,225,title,25,JADE,b=True)
        draw(s,group(w,range(1,8)),(x+10,259,453,973),offset=lift,width=.68)
        for j,(text,line1,line2) in enumerate(labels):
            y=291+j*207
            s.text(x+523,y,text,23,INK,b=True)
            s.block(x+523,y+37,[line1,line2],21,34)
        sub=[p for p in parts if p.wing==w and (p.stage==8 or p.kind in ("StallStone","HoodPier","Hearth","HoodSill"))]
        draw(s,sub,(x+516,854,296,198),ray=(.66,.97,.72))
        draw(s,group(w,[9]),(x+532,1101,196,141))
    s.line(962,201,962,1264)
    s.write(HERE,"outbuildings")


if __name__=="__main__":
    sheet(make())
