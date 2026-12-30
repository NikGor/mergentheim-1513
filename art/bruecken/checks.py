"""Сводный лист измерений второй пробы. Кладка и размеры читаются из повторно открытого .blend."""
import sys
import numpy as np
from sheets import Page,INK,RUST,SEA,RULE,PAPER,LIGHT,BLUE
from contacts import scenes
from measure import RADIUS,EYE,CART,LENGTH,width,middle,footprint
from layout import L,WATER,deck
from site_data import route

STONE='#96afb1'
TIMBER='#bb8257'
FLOOR='#ebdfbf'
SHADOW='#f3d9d0'
OK='#427158'

def fmt(v,n=2):
    return f'{v:.{n}f}'.replace('.',',').replace('-','−')


def panel(g,x,y,no,title):
    g.rect(x,y-27,45,34,RUST)
    g.text(x+22,y-2,no,18,PAPER,'middle',True)
    g.text(x+60,y,title,24,INK,bold=True)


def polygon(g,points,pos,col,edge=INK):
    g.path([pos(*p) for p in points],col,edge,1.3,closed=True)


def track(g,key,pos,lo,hi):
    path = route(key)
    expr = [(x,y) for x,y in path if lo<y<hi]
    for v in (lo,hi):
        for a,b in zip(path,path[1:]):
            if a[1]<v<b[1]:
                expr.append((np.interp(v,[a[1],b[1]],[a[0],b[0]]),v))
    seq = [pos(*pair) for pair in sorted(expr,key=lambda p:p[1])]
    g.path(seq,stroke=PAPER,width=7)
    g.path(seq,stroke=RUST,width=3)
    for x,y in seq[1:-1]:
        g.dot(x,y,RUST,6)


def closure(g,T):
    panel(g,62,194,'01','Зазор между створками')
    x0,y0,k = 405,466,102
    pos = lambda x,y: (x0+x*k,y0-(y-T['LeafE'].low[1])*k)
    s = T['LeafE']
    reach,half,pivot = width(s,1),width(s)/2,middle(s,0)
    angle = np.pi/2
    g.dim(x0-pivot*k,x0+pivot*k,252,fmt(pivot*2,3)+'  между осями',y0)
    for sign,side in [(-1,'W'),(1,'E')]:
        a=T['Jamb'+side]
        y=a.low[1]
        l,r=a.low[0],a.high[0]
        polygon(g,[(l,y),(r,y),(r,y+1.98),(l,y+1.98)],pos,STONE)
        polygon(g,footprint(T['Leaf'+side]),pos,TIMBER)
        def rotate(deg):
            return [(sign*(pivot+u*np.cos(deg)-v*np.sin(deg)),y+.12+u*np.sin(deg)+v*np.cos(deg))
                    for u,v in [(-half,0),(half,0),(half,reach),(-half,reach)]]
        polygon(g,rotate(angle),pos,SHADOW,RUST)
        g.path([pos(*rotate(t)[2]) for t in np.linspace(0,angle,33)],stroke=RUST,width=1.6,dash='6 4')
        x=x0+sign*pivot*k
        g.dot(x,y0,INK,7)
        g.dot(x,y0,PAPER,3)
    g.rule(x0,265,x0,511,LIGHT,1.3,'4 5')
    g.text(405,332,'закрыто',18,RUST,'middle',True)
    g.text(405,360,fmt(np.degrees(angle),1)+'°',22,RUST,'middle',True)
    g.dot(x0,y0-(reach*np.cos(angle)-half*np.sin(angle))*k,RUST,5)
    g.text(742,310,'Открыто',17,INK,'middle',True)
    g.rule(690,322,559,335,INK,1.2)
    g.text(755,380,'Две створки',17,INK,'middle')
    g.text(755,404,'по '+fmt(reach,3),17,INK,'middle')
    g.bar(75,517,k,1)
    g.text(69,563,'При закрытии остаётся '+fmt(2000*(pivot-reach),0)+' мм между створками.',20,bold=True)
    g.text(69,595,'На всём ходе между кромками остаётся не менее 24 мм.',18)


def exit_gate(g,T):
    panel(g,933,194,'02','По оси под запором')
    x0,y0,k = 995,382,56
    pos = lambda x,y:(x0+(y-L)*k,y0+x*k)
    for name in ['RampN','Threshold','JambW','JambE','WingN0','WingN1','LeafE','LeafW']:
        obj=T[name]
        col = FLOOR if name in ['RampN','Threshold'] else (TIMBER if 'Leaf' in name else STONE)
        polygon(g,footprint(obj),pos,col)
    g.rule(*pos(0,L-1),*pos(0,L+11),SEA,2,'8 5')
    track(g,'T',pos,L-1,L+11)
    g.text(1280,277,'ЗАПАД',16,INK,'middle',True)
    g.text(1290,485,'ВОСТОК',16,INK,'middle',True)
    g.text(1692,316,'ось моста',18,SEA,'end',True)
    g.text(1692,449,'проба',18,RUST,'end',True)
    g.bar(1570,260,k,2)
    g.text(933,563,'Перемычка на 0,28 м опирается на каждый косяк.',20,bold=True)
    g.text(933,595,'После створок дорога остаётся прямой до выхода из ворот.',18)


def layby(g,T):
    panel(g,62,689,'03','Место для встречи над быком')
    k=97
    box=T['P2_Layby']
    y=middle(box,1)
    pos=lambda x,s:(420+(s-y)*k,910+x*k)
    left,right=T['S2_WallW1'].high[0], T['S2_WallE1'].low[0]
    span=LENGTH/2+.05
    polygon(g,[(left,y-span),(right,y-span),(right,y+span),(left,y+span)],pos,FLOOR)
    for side in ['E','W']:
        for name in [f'S2_Wall{side}1',f'S3_Wall{side}0']:
            pts=footprint(T[name])
            pts[:,1]=np.clip(pts[:,1],y-span,y+span)
            polygon(g,pts,pos,STONE)
    for name in ['P2_Breast','P2_Return0','P2_Return1','P2_Layby']:
        polygon(g,footprint(T[name]),pos,STONE if name!='P2_Layby' else FLOOR)
    polygon(g,[(x,y+w) for x,w in [(-CART/2,-LENGTH/2),(-CART/2,LENGTH/2),
                                    (CART/2,LENGTH/2),(CART/2,-LENGTH/2)]],pos,BLUE,SEA)
    g.arrow(284,904,550,904,SEA)
    g.text(420,873,'Габарит воза  '+fmt(CART)+' × '+fmt(LENGTH,3),20,INK,'middle',True)
    g.text(420,955,'по оси',18,SEA,'middle',True)
    g.text(187,1037,fmt(right-CART/2,3),16,RUST,'middle',True)
    g.dot(*pos(box.high[0]-RADIUS,y),OK,RADIUS*k)
    g.text(420,1108,'0,62',16,PAPER,'middle',True)
    g.dim(420-width(box,1)*k/2,420+width(box,1)*k/2,1205,fmt(width(box,1)),1157)
    g.bar(630,1183,k,1)
    g.text(64,1259,'До каждой боковины кармана остаётся 30 мм.',20,bold=True)
    g.text(64,1291,'Круг — капсула игрока. Для входа с поклажей нужен запас.',18)


def eye(g,T):
    panel(g,933,689,'04','Почему с моста не видно острия')
    x0,z0,k=982,897,61
    p=lambda x,z:(x0+x*k,z0-z*k)
    n=T['P4_Nose']
    y=middle(n,1)
    curb=T['S4_WallE1']
    cx=curb.low[0]-RADIUS
    eye=(cx,deck(y,cx)+EYE)
    point=(n.high[0],n.high[2])
    water=(9,WATER)
    polygon(g,[(0,deck(y)),(curb.low[0],deck(y,curb.low[0])),(curb.low[0],-.23),(0,-.23)],p,FLOOR)
    polygon(g,[(0,-.23),(n.low[0],-.23),(n.low[0],WATER),(0,WATER)],p,'#cad7d6')
    crown=deck(y,curb.low[0])+.84
    polygon(g,[(curb.low[0],-.23),(curb.high[0],-.23),(curb.high[0],crown),(curb.low[0],crown)],p,STONE)
    polygon(g,[(n.low[0],n.high[2]),point,(n.high[0],WATER),(n.low[0],WATER)],p,STONE)
    for j in range(3):
        q=T[f'P4_Coping{j}']
        polygon(g,[(q.low[0],q.high[2]),(q.high[0],q.high[2]),(q.high[0],q.low[2]),(q.low[0],q.low[2])],p,STONE)
    g.rect(x0,p(*water)[1],676,17,BLUE)
    g.rule(x0,p(*water)[1],x0+676,p(*water)[1],SEA,2)
    for target,c in [(point,RUST),(water,SEA)]:
        g.rule(*p(*eye),*p(*target),c,3)
        g.dot(*p(*target),c,6)
    g.dot(*p(*eye),INK,7)
    g.text(1078,783,'глаз 1,65 м над дорогой',18,INK,bold=True)
    g.text(1248,1142,'нос  −3,57',18,RUST,bold=True)
    g.text(1434,1223,'вода',18,SEA,'end',True)
    g.bar(1542,852,k,2)
    g.text(1301,910,'Линия к воде',18,SEA,bold=True)
    g.text(1301,937,'проходит над оградой.',18)
    g.text(1301,981,'Линию к острию',18,RUST,bold=True)
    g.text(1301,1008,'перекрывает парапет.',18)
    g.text(933,1301,'Сечение по P4. Оба луча начинаются в 0,31 м от парапета.',18)


s=scenes(sys.argv[1])
g=Page('05','Повторная проверка четырёх узлов','Измерения по остову    /    метры',1420)
g.rule(894,164,894,1329)
g.rule(63,629,1737,629)
closure(g,s['01'])
exit_gate(g,s['01'])
layby(g,s['01'])
eye(g,s['01'])
g.save(sys.argv[2],'checks','Лист 05    •    Контуры взяты из Bruecken.blend     •     Условный воз и круг капсулы служат только для проверки габарита')
