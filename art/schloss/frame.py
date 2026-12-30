"""Тела обмерной сцены. Один элемент списка — одна деталь с собственным началом."""
from dataclasses import dataclass
from math import cos, sin, pi
import sys
import numpy as np

sys.dont_write_bytecode = True
import scheme as s

# Только условные цвета Workbench. Названия совпадают с ключами разборки.
COLORS = dict(
    pile="756454", grill="ab7756", foot="687b80", bedding="9aaba7", masonry="c3baa7",
    voussoir="d7a671", trim="dbccad", oak="ad7146", board="d9a968", iron="39505b",
    gear="a04025", roof="48797a", tie="679a94", shore="d1cdbd", water="6ca4b0",
    mass="b6b2a7", cap="727e7d", church="c7b489", works="948e6c", temporary="ae6252",
)
PARTS = []


@dataclass
class Piece:
    group: str
    name: str
    color: str
    vertices: np.ndarray
    faces: list
    pivot: np.ndarray


def mesh(group,name,color,verts,faces,pivot=None):
    v=np.asarray(verts,float)
    origin=v.mean(axis=0) if pivot is None else np.asarray(pivot,float)
    PARTS.append(Piece(group,name,color,v,list(faces),origin))


def loft(g,n,c,p,q,origin=None):
    """Два одинаково обойдённых контура. Нормали ориентируются при сборке Blender."""
    k=len(p)
    faces=[list(range(k)), list(reversed(range(k,2*k)))]
    for i in range(k):
        j=(i+1)%k
        faces.append([i,i+k,j+k,j])
    mesh(g,n,c,[*p,*q],faces,origin)


def extrude(g,n,c,pts,a,b,axis=2,origin=None):
    def layer(t):
        return np.insert(np.asarray(pts,float),axis,t,axis=1)
    loft(g,n,c,layer(a),layer(b),origin)


def box(g,n,c,x,y,z,X,Y,Z,origin=None):
    assert x<X and y<Y and z<Z, n
    extrude(g,n,c,s.rect(x,y,X,Y),z,Z,origin=origin)


def ends(a,b):
    v=np.array(b)-np.array(a)
    w=v/np.linalg.norm(v)
    u=np.cross(w,[0,0,1] if abs(w[2])<.98 else [0,1,0])
    u/=np.linalg.norm(u)
    return u,np.cross(u,w)


def beam(g,n,c,a,b,width,height):
    u,v=ends(a,b)
    d=np.array([i*width*u+j*height*v for i,j in ((-1,-1),(-1,1),(1,1),(1,-1))])*.5
    loft(g,n,c,d+a,d+b)


def rod(g,n,c,a,b,r,count=10):
    u,v=ends(a,b)
    d=np.array([r*(cos(t)*u+sin(t)*v) for t in np.arange(count)*2*pi/count])
    loft(g,n,c,d+a,d+b,a)


def arch(g,n,x,z,r,t,y,Y,top,k=15):
    """Конструктивное кольцо и заполнение пазух. Сечение поперёк проезда."""
    def arc(radius):
        return [(x+radius*cos(a),z+radius*sin(a)) for a in np.linspace(0,pi,k+1)]
    outer,inner=arc(r+t),arc(r)
    for i in range(k):
        extrude(g,f"{n}_wedge_{i:02}","voussoir",
                [outer[i],outer[i+1],inner[i+1],inner[i]],y,Y,1)
    if top:
        extrude(g,n+"_fill","masonry",outer+[(x-r-t,top),(x+r+t,top)],y,Y,1)


def perforated(g,n,y,Y,z,Z,x,X,gaps,c="masonry"):
    """Ряд стены между проёмами с заданной шириной в свету."""
    p=x
    for i,(l,r) in enumerate(gaps+[(X,X)]):
        if l>p:
            box(g,f"{n}_{i}",c,p,y,z,l,Y,Z)
        p=r


def foundation():
    # Непрерывная опора со стороны воды, три ряда. Концы поперечин связывают ряды.
    a,b=-4.6,28.6
    g="01_Piles"
    axes=np.linspace(a+.36,b-.36,43)
    for i,x in enumerate(axes):
        for j,y in enumerate((-.06,.75,1.56)):
            rod(g,f"pile_{i:02}_{j}","pile",(x,y,-9),(x,y,-6.76),.165,8)
        box("02_Raft",f"sleeper_{i:02}","grill",x-.145,-.43,-6.76,x+.145,1.93,-6.50)
    for i,(l,r) in enumerate(zip((a,axes[11],axes[22],axes[33]),(axes[11],axes[22],axes[33],b))):
        for j,y in enumerate((-.08,.48,1.04,1.6)):
            box("02_Raft",f"runner_{i}_{j}","oak",l,y-.2,-6.50,r,y+.2,-6.20)
        box("03_Foot",f"base_{i}","foot",l,-.36,-6.20,r,1.86,-5.35)
        box("03_Foot",f"offset_{i}","bedding",l,-.18,-5.35,r,1.74,-4.40)
        box("03_Foot",f"quay_{i}","foot",l,0,-4.40,r,1.55,0)
    # Отдельная лента со двора, продольные стенки проезда, цоколи торцов.
    box("03_Foot","back_foot","foot",a,10.05,-2.05,b,11.6,0)
    for side,x,X in (("l",-4.6,-2.55),("r",2.55,4.6),("end",27.7,28.6),("party",4.6,5.5)):
        box("03_Foot","return_"+side,"foot",x,1.55,-2.05,X,10.05,0)
    box("03_Foot","road","bedding",-2.55,1.55,-.42,2.55,10.05,0)


def bridge():
    g="04_Jetties"
    # Земляное примыкание и каменный устой, три деревянные опоры.
    extrude(g,"ramp","shore",[(-31,-2.22),(-17.8,-2.22),(-17.8,0),(-31,s.APPROACH)],-2.55,2.55,0)
    box(g,"abutment","foot",-2.9,-17.8,-6.6,2.9,-16.55,-.42)
    box(g,"lip","bedding",-2.55,-17.8,-.42,2.55,-17.6,0)
    for i,y in enumerate(s.PIERS):
        for j,x in enumerate((-2,-1,0,1,2)):
            rod(g,f"bent_{i}_{j}","pile",(x,y,-8.32),(x,y,-.78),.18)
        for side in (-1,1):
            rod(g,f"raker_{i}_{side}","pile",(3.32*side,y,-7.48),(2.42*side,y,-.78),.14)
            beam(g,f"brace_{i}_{side}","grill",(2*side,y+side*.21,-3.65),(0,y+side*.21,-.85),.16,.19)
        box(g,f"cap_{i}","oak",-2.67,y-.24,-.78,2.67,y+.24,-.42)
    g="05_Spans"
    for i,(y,Y) in enumerate(zip((-17.6,*s.PIERS[:-1]),s.PIERS)):
        for j,x in enumerate((-2.25,-1.5,-.75,0,.75,1.5,2.25)):
            box(g,f"stringer_{i}_{j}","oak",x-.115,y,-.42,x+.115,Y,-.10)
        for j in range(16):
            p=y+j*(Y-y)/16
            box("06_Way",f"plank_{i}_{j:02}","board",-2.54,p+.004,-.10,2.54,p+(Y-y)/16-.004,0)
        for side in (-1,1):
            x=2.63*side
            for j,u in enumerate((y+.10,(y+Y)/2,Y-.10)):
                a,b=sorted((2.365*side,2.73*side))
                box("05_Spans",f"rail_support_{i}_{side}_{j}","oak",a,u-.08,-.32,b,u+.08,-.10)
                box("06_Way",f"railpost_{i}_{side}_{j}","oak",x-.07,u-.07,-.10,x+.07,u+.07,1.01)
            box("06_Way",f"rail_{i}_{side}","grill",x-.08,y,1.01,x+.08,Y,1.15)
    # Боковые цапфы на уровне настила, в открытых седлах за пределом досок.
    for side in (-1,1):
        x=side*2.35
        box("07_Axle",f"heel_stone_{side}","bedding",x-.22,-.47,-.85,x+.22,0,-.17)
        box("07_Axle",f"bearing_{side}","iron",x-.13,-.39,-.17,x+.13,-.05,-.08)
        for k,y in enumerate((-.34,-.10)):
            box("07_Axle",f"cheek_pin_{side}_{k}","iron",x-.09,y-.04,-.08,x+.09,y+.04,.08)
        box("07_Axle",f"keeper_{side}","iron",x-.09,-.38,.08,x+.09,-.06,.12)
        rod("08_Leaf",f"pivot_{side}","iron",(2.09*side,-.22,0),(2.51*side,-.22,0),.08,16)
        a,b=sorted((2.08*side,2.12*side))
        box("08_Leaf",f"lug_{side}","iron",a,-.74,-.31,b,-.12,.08)
        a,b=sorted((1.95*side,2.08*side))
        box("08_Leaf",f"packing_{side}","oak",a,-.74,-.31,b,-.12,-.1)
    g="08_Leaf"
    for j,x in enumerate((-1.85,-.95,0,.95,1.85)):
        box(g,f"blade_{j}","oak",x-.10,-4.67,-.42,x+.10,-.04,-.10)
    for i,y in enumerate(np.linspace(-4.67,-.012,19)[:-1]):
        box(g,f"moving_plank_{i:02}","board",-2.08,y+.004,-.10,2.08,y+4.658/18-.004,0)
    # От точки крепления к внешней касательной и по дуге на барабан.
    for side in (-1,1):
        x=1.86*side
        box(g,f"strap_{side}","iron",x-.061,-4.61,0,x+.061,-.09,.025)
        rod(g,f"pin_{side}","gear",(x,-4.40,.025),(x,-4.40,.14),.052)
        h="12_Hoist"
        centre=np.array([-.31,6.45])
        d=np.array([-4.40,.14])-centre
        r=.264
        t=np.arctan2(d[1],d[0])-np.arccos(r/np.linalg.norm(d))
        path=[(x,*(centre+r*np.array([cos(a),sin(a)]))) for a in np.linspace(t,-1.5*pi,8)]
        rod(h,f"chain_{side}","gear",(x,-4.40,.14),path[0],.034,8)
        for i,(a,b) in enumerate(zip(path,path[1:])):
            rod(h,f"wrap_{side}_{i}","gear",a,b,.034,8)
        rod(h,f"sheave_{side}","iron",(x-.075,*centre),(x+.075,*centre),.23,24)
        rod(h,f"sheave_axle_{side}","iron",(x-.27,*centre),(x+.27,*centre),.045)
        for k in (-1,1):
            u=x+.19*k
            box(h,f"sheave_arm_{side}_{k}","iron",u-.04,-.42,6.37,u+.04,0,6.53)
            beam(h,f"shoe_{side}_{k}","iron",(u,0,6.10),(u,-.28,6.37),.064,.064)
        rod(h,f"return_chain_{side}","gear",path[-1],(x,2.55,6.714),.034,8)
        box(h,f"winch_stand_{side}","oak",2.16*side-.12,2.38,5.65,2.16*side+.12,2.72,6.32)
        rod(h,f"winch_axle_{side}","iron",(1.96*side,2.55,6.42),(2.38*side,2.55,6.42),.10)
    rod(h,"drum","gear",(-1.96,2.55,6.42),(1.96,2.55,6.42),.26,16)
    for j,t in enumerate((.5,1.1)):
        rod(h,f"lever_{j}","oak",(t,2.55-.58*j,5.84+.58*j),(t,2.55+.58*j,7-.58*j),.052)
    rod(h,"ratchet","iron",(-1.32,2.55,6.42),(-1.23,2.55,6.42),.335,18)
    for j,t in enumerate(np.arange(16)*pi/8):
        pts=[(2.55+r*cos(a),6.42+r*sin(a)) for r,a in ((.32,t),(.39,t),(.32,t+.34))]
        extrude(h,f"tooth_{j}","iron",pts,-1.32,-1.23,0)
    box(h,"pawl_stand","oak",-1.45,3.04,5.65,-1.1,3.31,6.55)
    beam(h,"pawl","iron",(-1.27,3.12,6.49),(-1.27,2.86,6.61),.065,.07)


def tower():
    g="09_Portal"
    for side in (-1,1):
        x=3.575*side
        box(g,f"cheek_{side}","masonry",x-1.025,1.55,0,x+1.025,10.05,2.45)
        for i,(y,Y) in enumerate(((0,1.55),(10.05,11.6))):
            a,b=sorted((1.6*side,2.05*side))
            box(g,f"jamb_{i}_{side}","trim",a,y,0,b,Y,2.70)
            a,b=sorted((2.05*side,4.6*side))
            box(g,f"gate_wall_{i}_{side}","masonry",a,y,0,b,Y,5.65)
        # Раскрытые створки с осями у внутренней грани портала.
        u=1.632*side
        box("10_Doors",f"door_{side}","oak",u-.07,1.65,.045,u+.07,3.282,2.685,(u,1.65,0))
        for j,z in enumerate((.32,2.30)):
            rod("10_Doors",f"pintle_{side}_{j}","iron",(u,1.65,z-.12),(u,1.65,z+.12),.071)
            box("10_Doors",f"band_{side}_{j}","iron",u-.09,1.65,z-.04,u+.09,2.91,z+.04)
    for i,(y,Y) in enumerate(((0,1.55),(10.05,11.6))):
        arch("11_Vault",f"portal_{i}",0,2.70,1.60,.45,y,Y,5.65)
    extrude("10_Doors","fan","oak",[(1.6*cos(a),2.70+1.6*sin(a)) for a in np.linspace(0,pi,16)],1.46,1.55,1)
    arch("11_Vault","vault",0,2.45,2.55,.38,1.55,10.05,5.38,21)
    for side,(x,X) in enumerate(((-4.6,-2.93),(2.93,4.6))):
        box("11_Vault",f"spring_fill_{side}","masonry",x,1.55,2.45,X,10.05,5.38)
    box("11_Vault","landing","bedding",-4.6,1.55,5.38,4.6,10.05,5.65)
    g="13_Watch"
    perforated(g,"chain_slot",0,1.55,5.65,6.88,-4.6,4.6,[(-2.01,-1.71),(1.71,2.01)])
    for i,(a,b,base) in enumerate(((5.65,10.13,6.88),(10.13,14.61,10.13),(14.61,s.WATCH,14.61))):
        bottom,top=a+1.36,a+2.86
        for j,(y,Y) in enumerate(((0,1.55),(10.05,11.6))):
            z=base if j==0 else a
            box(g,f"watch_sill_{i}_{j}","masonry",-4.6,y,z,4.6,Y,bottom)
            gaps=[(x-.21-i*.14,x+.21+i*.14) for x in (-2.4,0,2.4)]
            perforated(g,f"watch_gap_{i}_{j}",y,Y,bottom,top,-4.6,4.6,gaps)
            box(g,f"watch_head_{i}_{j}","masonry",-4.6,y,top,4.6,Y,b)
        for side,(x,X) in enumerate(((-4.6,-3.35),(3.35,4.6))):
            box(g,f"flank_{i}_{side}","masonry",x,1.55,a,X,10.05,b)
            a0,A0=(-3.35,-3.04) if not side else (3.04,3.35)
            box(g,f"ledger_{i}_{side}","oak",a0,1.55,b-.56,A0,10.05,b-.33)
            for k in range(5):
                y=1.9+k*1.92
                box(g,f"console_{i}_{side}_{k}","trim",a0,y-.16,b-.81,A0,y+.16,b-.56)
        for j in range(9):
            y=1.9+j*.96
            box(g,f"watch_beam_{i}_{j}","oak",-3.35,y-.11,b-.33,3.35,y+.11,b-.06)
        box(g,f"watch_deck_{i}","board",-3.35,1.55,b-.06,3.35,10.05,b)



def lower_hall():
    g="14_Undercroft"
    box(g,"slit_sill","masonry",4.6,0,0,28.6,1.55,1.06)
    # Бойницы расширяются внутрь. Простенки составляют замкнутые объёмы.
    inner,outer=4.6,4.6
    for i,x in enumerate((*s.SLITS,None)):
        a,b=(x-.11,x-.51) if x else (28.6,28.6)
        extrude(g,f"slit_pier_{i}","masonry",[(outer,0),(a,0),(b,1.55),(inner,1.55)],1.06,2.08)
        if x:
            inner,outer=x+.51,x+.11
    box(g,"slit_head","masonry",4.6,0,2.08,28.6,1.55,3.18)
    tails=[(x+d-.16,x+d+.16) for x in s.GARDEROBES for d in (-.67,.67)]
    perforated(g,"slit_socket",0,.88,3.18,3.98,4.6,28.6,tails)
    box(g,"slit_back","masonry",4.6,.88,3.18,28.6,1.55,3.88)
    for i,x in enumerate((4.6,27.7)):
        box(g,f"crosswall_{i}","masonry",x,1.55,0,x+.90,10.6,4.25)
    perforated(g,"yard_access",10.6,11.6,0,2.53,4.6,28.6,[(15.4,17.8)])
    box(g,"yard_head","masonry",4.6,10.6,2.53,28.6,11.6,3.88)
    # Центральная линия стоек на подкладных камнях.
    for i,x in enumerate((8.6,12.6,16.6,20.6,24.6)):
        box(g,f"pad_{i}","foot",x-.39,5.41,-1.34,x+.39,6.19,.28)
        box(g,f"post_{i}","oak",x-.17,5.63,.28,x+.17,5.97,3.52)
        for side in (-1,1):
            extrude(g,f"strut_{i}_{side}","grill",[(x+side*u,h) for u,h in
                    ((.17,2.40),(1.29,3.52),(1.05,3.52),(.17,2.64))],5.715,5.885,1)
    for j,(a,b) in enumerate(((5.5,12.6),(12.6,20.6),(20.6,27.7))):
        box("15_Floor",f"summer_{j}","oak",a,5.6,3.52,b,6.,3.88)
    # Отдельные тела простенков между концами балок.
    for i,x in enumerate(s.JOISTS):
        box("15_Floor",f"joist_{i:02}","oak",x-.115,1.19,3.88,x+.115,10.92,4.18)
    for i,(y,Y) in enumerate(((0,1.55),(10.6,11.6))):
        yy=1.19 if i==0 else 10.92
        if i==0:
            box(g,"beam_wall_0","masonry",4.6,0,3.98,28.6,yy,4.18)
            box(g,"beam_return","masonry",4.6,.88,3.88,28.6,yy,3.98)
        else:
            box(g,"beam_wall_1","masonry",4.6,yy,3.88,28.6,Y,4.18)
        perforated(g,f"socket_{i}",yy if i==0 else y,Y if i==0 else yy,3.88,4.18,
                   4.6,28.6,[(x-.115,x+.115) for x in s.JOISTS])
        box(g,f"fill_{i}","masonry",4.6,y,4.18,28.6,Y,4.25)
    for i in range(31):
        y=1.55+i*9.05/31
        box("15_Floor",f"floor_{i:02}","board",5.5,y,4.18,27.7,y+9.05/31,4.25)


def hall():
    g="16_Hall"
    doors=[(x-.43,x+.43) for x in s.GARDEROBES]
    perforated(g,"arc_sill",0,1.55,4.25,5.12,4.6,28.6,doors)
    windows=[(x-.44,x+.44) for x in s.ARCADE]
    perforated(g,"arc_jamb",0,1.55,5.12,6.37,4.6,28.6,sorted(doors+windows))
    for i,x in enumerate(s.ARCADE):
        arch(g,f"arc_{i}",x,6.37,.44,.185,0,1.55,7.15,9)
    perforated(g,"arc_band",0,1.55,6.37,7.15,4.6,28.6,[(x-.625,x+.625) for x in s.ARCADE])
    box(g,"arc_head","masonry",4.6,0,7.15,28.6,1.55,s.WALL_HEAD)
    box(g,"yard_parapet","masonry",4.6,10.6,4.25,28.6,11.6,5.12)
    perforated(g,"yard_window",10.6,11.6,5.12,6.95,4.6,28.6,[(x-.69,x+.69) for x in (8,12,16,20,24)])
    box(g,"yard_plate","masonry",4.6,10.6,6.95,28.6,11.6,s.WALL_HEAD)
    for i,x in enumerate((4.6,27.7)):
        box(g,f"gable_wall_{i}","masonry",x,1.55,4.25,x+.90,10.6,s.WALL_HEAD)
        extrude(g,f"gable_{i}","masonry",[(.24,s.WALL_HEAD),(5.8,15.46),(11.36,s.WALL_HEAD)],
                x,x+.55,0)
    # Навесные отхожие места. Открытая вертикаль выпуска между плитами.
    g="17_Oriels"
    for i,x in enumerate(s.GARDEROBES):
        for j,side in enumerate((-1,1)):
            a=x+.67*side
            extrude(g,f"corbel_{i}_{j}","voussoir",
                    [(-1.45,3.98),(.88,3.98),(.88,3.18),(0,3.18),(-1.45,3.71)],a-.16,a+.16,0)
            a=x+.61*side
            box(g,f"seat_side_{i}_{j}","bedding",a-.30,-1.55,3.98,a+.30,-.60,4.25)
            a=x+.805*side
            extrude(g,f"hood_side_{i}_{j}","trim",[(-1.55,4.25),(0,4.25),(0,6.72),
                    (-1.55,6.72-1.55*.36/1.69)],a-.105,a+.105,0)
        box(g,f"step_{i}","bedding",x-.91,-.6,3.98,x+.91,0,4.25)
        extrude(g,f"hood_{i}","trim",[(-1.55,4.25),(-1.34,4.25),(-1.34,6.72-1.34*.36/1.69),
                (-1.55,6.72-1.55*.36/1.69)],x-.70,x+.70,0)
        extrude(g,f"hood_top_{i}","roof",[(-1.69,6.36),(0,6.72),(0,6.91),(-1.69,6.55)],
                x-1.0,x+1.0,0)


def roofs():
    g="18_Ties"
    for i,y in enumerate((.76,11.0)):
        box(g,f"plate_{i}","oak",4.93,y-.17,8.6,27.71,y+.17,8.82)
    # Нижние затяжки, парные ноги с вертикальной подрезкой в коньке, ригели.
    for i,x in enumerate(s.JOISTS):
        box(g,f"tie_{i:02}","tie",x-.10,.12,8.82,x+.10,11.48,9.12)
        for side in (0,1):
            def rev(y):
                return 11.6-y if side else y
            pts=[(rev(.43),9.12),(rev(.73),9.12),(5.8,15.34),(5.8,s.RIDGE)]
            extrude("19_Rafters",f"rafter_{i:02}_{side}","roof",pts,x-.10,x+.10,0)
            pts=[(rev(-.62),8.43),(rev(-.62),8.67),(rev(1.37),10.27),(rev(1.37),10.03)]
            extrude("19_Rafters",f"eave_{i:02}_{side}","tie",pts,x+.10 if i<22 else x-.282,x+.282 if i<22 else x-.10,0)
        r=.73+(11.82-9.12)*5.07/6.22
        extrude("19_Rafters",f"collar_{i:02}","oak",[(r,11.82),(11.6-r,11.82),
                (11.6-r-.16,12.02),(r+.16,12.02)],x-.092,x+.092,0)
    for i,y in enumerate((3.36,8.24)):
        box("19_Rafters",f"purlin_{i}","grill",5.5,y-.12,11.57,27.7,y+.12,11.82)
        for j,x in enumerate((6.6,11.6,16.6,21.6,26.6)):
            box("19_Rafters",f"king_{i}_{j}","oak",x-.12,y-.12,9.12,x+.12,y+.12,11.57)
            for d in (-1,1):
                if 5.5<x+d*1.5<27.7:
                    beam("19_Rafters",f"wind_{i}_{j}_{d}","tie",(x+d*.12,y,10.2),(x+d*1.49,y,11.57),.16,.16)
    g="20_Spire"
    for x in (-4.2,4.2):
        box(g,f"watch_plate_{int(x)}","oak",x-.16,.4,19.2,x+.16,11.2,19.48)
    for i,y in enumerate(np.linspace(.6,11,11)):
        box(g,f"watch_tie_{i:02}","tie",-4.48,y-.11,19.48,4.48,y+.11,19.78)
    # Четыре накосных ноги до торцов короткого конька. Нарожники кончаются у рёбер.
    box(g,"spire_ridge","oak",-.16,4.7,25.47,.16,6.9,s.TIP)
    for side in (-1,1):
        for end in (-1,1):
            beam(g,f"hip_{side}_{end}","roof",(side*4.22,5.8+end*5.2,19.78),
                 (side*.10,5.8+end*1.1,25.59),.19,.22)
        for j,y in enumerate(np.linspace(1.64,9.96,9)):
            x=max(0,abs(y-5.8)-1.1)
            beam(g,f"jack_long_{side}_{j}","roof",(side*4.22,y,19.78),
                 (side*(x+.16),y,25.60-x*1.41),.17,.20)
        for j,x in enumerate(np.linspace(-3.1,3.1,9)):
            beam(g,f"jack_end_{side}_{j}","roof",(x,5.8+side*5.2,19.78),
                 (x,5.8+side*(1.1+abs(x)),25.60-abs(x)*1.41),.17,.20)
    for j,y in enumerate((3.72,7.88)):
        box(g,f"hoop_{j}","oak",-1.95,y-.11,22.58,1.95,y+.11,22.81)


def mass_roof(name,poly,z,rise,ridge=False,c="cap",g="30_Context"):
    """Щипец по короткой стороне прямоугольника. В контексте достаточно объёма."""
    a,b,d,e=np.asarray(poly)
    if np.linalg.norm(b-a)>np.linalg.norm(e-a):
        a,b,d,e=b,d,e,a
    points=[(*p,z) for p in (a,b,d,e)]
    if ridge:
        points.extend([(*((a+b)/2),z+rise),(*((d+e)/2),z+rise)])
        faces=[[3,2,1,0],[0,1,4],[1,2,5,4],[2,3,5],[3,0,4,5]]
    else:
        points.append((*np.mean(poly,axis=0),z+rise))
        faces=[[3,2,1,0]]+[[i,(i+1)%4,4] for i in range(4)]
    mesh(g,name+"_roof",c,points,faces)


def rank(name,poly,floor,eave,rise,col="mass",g="30_Context"):
    extrude(g,name,col,poly,floor,eave)
    mass_roof(name,poly,eave,rise,True,g=g)


def gate_mass(name,centre,dx,dy,w,d,floor,rise,top,passage):
    g="32_Forecourt"
    def footprint(a,b,y,Y):
        return [centre+dx*x+dy*t for x,t in s.rect(a,y,b,Y)]
    base=footprint(-w/2,w/2,-d/2,d/2)
    for i,(a,b) in enumerate(((-w/2,-passage/2),(passage/2,w/2))):
        extrude(g,f"{name}_side_{i}","mass",footprint(a,b,-d/2,d/2),floor-1.7,floor+top)
    extrude(g,name+"_head","mass",footprint(-passage/2,passage/2,-d/2,d/2),floor+4.4,floor+top)
    mass_roof(name,base,floor+top,rise,g=g)


def context():
    # Ров и двор показаны как разрезаемые пласты. Под берегом дан условный объём грунта.
    g="34_Land"
    extrude(g,"soil","shore",s.bank(13),-9.2,s.BED)
    # Вода с отверстием добавляется в build.py. Линия перелома двора y = 11,6.
    island=np.insert(np.array(s.ISLAND,float),2,(38,11.6),axis=0)
    island=np.insert(island,len(island)-1,(-27.5,11.6),axis=0)
    k=len(island)
    j=2  # правый край перелома y=11.6, второй конец перед (-26,8)
    faces=[list(range(k)), [k+i for i in [*range(j+1),k-2,k-1]], list(range(k+j,2*k-1))]
    faces += [[i,i+k,k+(i+1)%k,(i+1)%k] for i in range(k)]
    mesh(g,"island","shore",[[*p,s.BED] for p in island]+[[*p,s.court(p)] for p in island],faces)
    for i,(a,b) in enumerate(zip(s.bank(11.8),np.roll(s.bank(11.8),-1,axis=0))):
        d,e=s.bank(13)[i],s.bank(13)[(i+1)%len(s.MOAT)]
        extrude(g,f"bank_{i}","shore",[a,b,e,d],s.BED,-1.3)
    # Высота карнизов различна у корпусов разных фаз.
    rank("west",s.WEST,s.BED,10.2,6.55)
    rank("south",s.SOUTH,s.BED,9.8,6.1)
    extrude("30_Context","north_wing","mass",s.NORTH,s.BED,8.25)
    for i in range(3):
        q=np.array([s.NORTH[i],s.NORTH[i+1],s.NORTH[-2-i],s.NORTH[-1-i]])
        mass_roof(f"north_{i}",q,8.25,5.4,True)
    for j,line in enumerate(s.WALLS):
        for i,(a,b) in enumerate(zip(line,line[1:])):
            extrude("30_Context",f"curtain_{j}_{i}","mass",s.strip(a,b,1.75),s.BED,6.35)
    for i,(h,r) in enumerate(((10,6.8),(9.5,5.7),(6.1,2.7))):
        rank(f"church_{i}",s.CHURCH[i],s.BED,h,r,"church")
    x,y=s.BERG
    g="31_Bergfried"
    rod(g,"keep","mass",(x,y,-2.5),(x,y,21.5),s.RADIUS,32)
    mesh(g,"keep_roof","cap",[(x+5*cos(a),y+5*sin(a),21.5) for a in np.arange(32)*pi/16]+[(x,y,29.3)],
         [list(range(32))]+[[i,(i+1)%32,32] for i in range(32)])
    g="32_Forecourt"
    for i,q in enumerate([*s.BARNS,*s.EXTRA]):
        h=float(s.SITE.boden(s.city(q.mean(0)))[0])-s.LEVEL
        rank(f"barn_{i}",q,h-2,h+[4.6,6.1,5.3,3.5,3.2][i],[6,6.7,6,4.2,3.5][i],"works",g)
    dx=(s.GATE[1]-s.GATE[0])/np.linalg.norm(s.GATE[1]-s.GATE[0])
    gate_mass("schlosstor",s.CITY_AT,s.CITY_X,s.CITY_IN,7.98098,9.06110,s.GATE_FLOOR,4,10,3.1)
    east_z=float(s.SITE.boden(s.city(s.EAST_AT))[0])-s.LEVEL
    gate_mass("east_gate",s.EAST_AT,s.EAST_DIR,s.EAST_OUT,6.8,6,east_z,3.8,7.1,3.1)
    q=s.strip(s.EAST_AT+s.EAST_OUT*3,s.EAST_AT+s.EAST_OUT*22,4)
    h=np.array([east_z,s.FOOT_END,s.FOOT_END,east_z])
    loft(g,"east_path","works",np.column_stack([q,h-.36]),np.column_stack([q,h]))
    for j,line in enumerate(s.OUTER):
        heights=s.SITE.boden(s.city(line))-s.LEVEL
        for i,(a,b) in enumerate(zip(line,line[1:])):
            def band(l,r):
                n,m=s.SEAMS[j][i:i+2]
                return np.array([a+l*n,b+l*m,b+r*m,a+r*n])
            q=band(-.60,.60)
            z=np.array([heights[i],heights[i+1],heights[i+1],heights[i]])
            loft(g,f"enceinte_{j}_{i}","mass",np.column_stack([q,z-2.0]),np.column_stack([q,z+5.0]))
            if j==3:
                q=band(-.77,1.31)
                loft(g,f"walk_{i}","oak",np.column_stack([q,z+5.0]),np.column_stack([q,z+5.23]))
                q=band(-.77,1.31)
                q=np.array([q[0],q[1],q[1]+(q[2]-q[1])*.19,q[0]+(q[3]-q[0])*.19])
                loft(g,f"breast_{i}","works",np.column_stack([q,z+5.23]),np.column_stack([q,z+6.32]))


def design():
    PARTS.clear()
    for make in (foundation,bridge,tower,lower_hall,hall,roofs,context):
        make()
    assert len({p.name for p in PARTS})==len(PARTS)
    return PARTS


if __name__=="__main__":
    from collections import Counter
    print(Counter(p.group for p in design()))
