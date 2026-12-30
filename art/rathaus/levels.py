"""Одна разметка этажей и проёмов для трёх расстояний."""
from math import sin
from random import Random
from workshop import OAK,NEW,BOARD,BLOCK,STONE,LIME,TILE,IRON,GLASS,axis


def handwork(s,name):
    # Рёбра и примыкающие поля получают одну поправку в плоскости стены.
    # Вертикальная координата общая на обеих щеках каждого стойкового узла.
    rng=Random(name)
    hall=name=="Rathaus"
    r=7.5 if hall else 5.107 if name=="Tuchhaus" else 4.17
    height=3.02 if hall else 3.68 if name=="Tuchhaus" else 3.86
    for side in (-1,1):
        for back in (False,True):
            d=(18.75 if hall else 16.56 if name=="Tuchhaus" else 18.64) if back else 0
            h=0.
            while h<height-.01:
                top=min(height,h+rng.uniform(.25,.42))
                if height-top<.12:
                    top=height
                reach=rng.uniform(.22,.40)
                depth=rng.uniform(.009,.039)
                if name=="Gewuerz" and not back and h>.24:
                    depth=min(depth,.014)
                x=side*r
                y=d+(-1 if back else 1)*rng.uniform(.24,.48)
                if hall and side==-1 and not back:
                    # У простенка 68 см один торцовый камень на всю ширину.
                    # Внутреннюю щёку доводим только до лица сплошной стены.
                    s.cut("quoin",STONE,2,h,top-.007,[
                        (x-depth,-depth),(x+.68,-depth),(x+.68,0.),
                        (x+reach,0.),(x+reach,y),(x+.008,y)])
                elif not (hall and side==1 and not back):
                    # Обе щеки камня уходят в кладку. Нет открытого торца
                    # толщиной в сантиметр, ловящего солнце вдоль всего ряда.
                    # У открытого угла галереи уже есть восьмигранный столб.
                    inward=-1 if back else 1
                    s.cut("quoin",STONE,2,h,top-.007,[
                        (x+side*depth,d-inward*depth),(x-side*reach,d+inward*.008),
                        (x-side*reach,y),(x-side*.008,y)])
                h=top
    from hew import hew
    hew(s,name)


def reduce_house(h,s,lod):
    s.lod=lod
    oak=OAK if h.cloth else NEW
    if not lod:
        return s
    old=s.pieces
    s.pieces=[]
    panels={"panel","cheek","blind","gable-fill","whitewash"}
    flat=panels|{"stud","post","rail","gable-knee","gable-stud","gable-rail","gable-rafter",
                 "room-light","jamb","plate","sill","side-brace","side-belt","infill"}
    roof={"pitched","bellcast","half-hip","bell-end","eave-seat"}
    if lod==1:
        for p in old:
            key=p.solid.key
            if key in {"lock","knocker","lead","peg","ring","jar","binding","wool","core",
                       "ridge-lap","eave-course","stick","bar","clamp","wheel","hook","light"}:
                continue
            if p.material in {BOARD,IRON,NEW,OAK}:
                p.material=oak
            if key=="room-light":
                p.material=GLASS
            s.pieces.append(p)
        return s
    for p in old:
        key=p.solid.key
        vs=p.solid.vertices
        xx,yy,zz=zip(*vs)
        x,y,z=[(min(q)+max(q))/2 for q in (xx,yy,zz)]
        side=abs(x)>h.r-.24 and .22<y<h.d-.22
        i,sign=(0,1 if x>0 else -1) if side else (1,-1 if y<h.d/2 else 1)
        i,sign=getattr(p,"wall_side",(i,sign))
        if key=="infill" and max(zz)-min(zz)<.23:
            continue
        if key in flat:
            if key in panels:
                # На расстоянии достаточно плоской грани исходной призмы.
                from frame import prism
                count=next(k for k,q in enumerate(vs) if abs(q[i]-vs[0][i])>.001)
                p.solid=prism(key,0,"",i,vs[0][i],vs[count][i],[(q[1-i],q[2]) for q in vs[:count]])
            p.outer=i,sign
        elif key not in roof|{"rim"}:
            continue
        if key=="room-light" and lod==2:
            p.solid.vertices=[(a,b+sign*.16,c) for a,b,c in p.solid.vertices]
        if p.material in {BOARD,IRON,NEW,OAK}:
            p.material=oak
        s.pieces.append(p)
    if lod==2:
        # Изнанка объединённого дальнего заполнения. С внешней стороны
        # остаются те же отдельные поля, проёмы и перекрытия.
        for k,z in enumerate(h.floors[:2]):
            s.box("lining",STONE,-h.r+.035,h.r-.035,.035-h.offsets[k],h.d-.035,
                  z-.01,h.floors[k+1]-.20)
        s.cut("loft-lining",STONE,1,(1.82 if h.cloth else .04-h.offsets[2]),h.d-.04,
              [(-h.r+.04,h.floors[2]-.01),(h.r-.04,h.floors[2]-.01),(0,h.ridge-.18)])
        if not h.cloth:
            for z,e in zip(h.floors,h.offsets):
                s.box("rim",oak,-h.r,h.r,-e,h.d,z-.22,z,axis(0))
        s.box("base",STONE,-h.r,h.r,0,h.d,-1.55,h.floors[0]-.22)
        for key,a,b,z,t,end,sign in (("door",h.left,h.right,0,2.58 if h.cloth else 2.42,0,-1),
                                    ("yard-door",.78,2.05,0,2.18,h.d,1),("shop",*h.shop,0,-1)):
            s.wall(1,end,sign).box(key,STONE,a,b,z,t,0,.026)
    return s
