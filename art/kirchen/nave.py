"""Аркады, прорезанные стены, южный портал и крыша H50."""
from math import cos, sin, pi
from parts import Wall, arc, box, section, strut
from layout import AXES, END, ENTRY, FRAMES, HALF, NORTH, PIER, SOUTH

FOOT, PILLARS, ARCS, AISLES='01_Footings','05_Piers','06_Arcades','07_Aisles'
WEST, HIGH, LEDGER, TIMBER='07_Gable','08_Clerestory','09_Plates','10_Trusses'
LOW, LATHS, SHELL='11_AisleRoof','12_Battens','13_RoofPlanes'


def arcade(s,code):
    y=s*PIER
    upper=Wall((0,y),(END,y),1.10)
    for i,x in enumerate(AXES[1:-1],1):
        a=f'{code}_Pier{i}'
        box(a+'_Sole',FOOT,'foot',x-.98,y-.98,-2.16,x+.98,y+.98,-.38)
        box(a+'_Base',PILLARS,'cut',x-.75,y-.75,-.38,x+.75,y+.75,.32)
        box(a+'_Plinth',PILLARS,'cut',x-.66,y-.66,.32,x+.66,y+.66,.56)
        box(a,PILLARS,'masonry',x-.55,y-.55,.56,x+.55,y+.55,4.76)
        box(a+'_Impost',PILLARS,'cut',x-.67,y-.67,4.76,x+.67,y+.67,5)
    upper.rect(code+'_Respond',PILLARS,'cut',.95,1e-4,1.15,5)
    for i,(l,r) in enumerate(zip(AXES,AXES[1:]),1):
        m=(l+r)/2
        a=f'{code}_Arc{i}'
        # Арка начинается на импостах, без стоек проёма под ней.
        for sign in (-1,1):
            tag=f'{a}_{sign}'
            inner=arc(m,2.515,3.54,5.,sign,0)
            outer=arc(m,2.515,3.54,5.,sign,.46)
            for j in range(10):
                upper.form(f'{tag}_Ring{j:02}',ARCS,'cut',[inner[j],inner[j+1],outer[j+1],outer[j]])
            bound=l if sign<0 else r
            if bound==AXES[0]: bound=.60
            if bound==AXES[-1]:bound=31.25
            poly=outer+[(m,9.52),(bound,9.52),(bound,5)]
            upper.form(tag+'_Spandrel',ARCS,'masonry',poly)
        start=.95 if i==1 else l
        stop=30.70 if i==5 else r
        upper.rect(a+'_High',HIGH,'masonry',start,9.52,stop,13.27)
        # Малое окно верхнего света. Нижняя линия открыта.
        u=m
        for sign in (-1,1):
            name=f'{a}_Upper{sign}'
            edge=u+sign*.55
            end=stop if sign>0 else start
            upper.rect(name+'_Wall',HIGH,'masonry',min(end,edge),13.27,max(end,edge),15.66)
            p=arc(u,.55,.88,14.46,sign,0)
            upper.form(name+'_Head',HIGH,'masonry',p+[(u,15.66),(edge,15.66)])
        upper.foil(f'{a}_Upper',HIGH,u,14.46,.55,.88)
    upper.rect(code+'_Plate',LEDGER,'fir',.95,15.66,30.70,15.9,0,.32)


def aisles(s,code):
    v=s*9.88
    wall=Wall((0,v),(END,v),.84)
    if s>0:
        box(code+'_Foot',FOOT,'foot',.95,v-.62,-1.80,30.70,v+.62,0)
    else:
        # Непрерывная лента с пониженной постелью под обе входные плиты.
        wall.rect('S_Foot',FOOT,'foot',.95,-1.8,30.70,-.18,-.03,1.3)
        wall.rect('S_FootIn',FOOT,'foot',.95,-.18,30.70,0,.1,1.04)
        for j,(l,r) in enumerate(((.95,5.32),(7.68,14.98),(16.92,30.7))):
            wall.rect(f'S_FootOut{j}',FOOT,'foot',l,-.18,r,0,-.55,.26)
    last=.95
    for i,(u,w) in enumerate(SOUTH if s<0 else NORTH):
        role='Portal' if u in (ENTRY,15.95) and w>=1.9 else 'Window'
        name=f'{code}_{role}{i}'
        is_door=role=='Portal'
        base,h,rise=(0,2.92,w*.86) if is_door else (3.17,6.36,w*.93)
        band=.39 if is_door else .22
        detailed=s<0 and i>=2
        left,right=wall.opening(name,AISLES,u,w,base,h,rise,9,band,detailed,rebate=.31 if is_door and s<0 else 0)
        wall.rect(name+'_West',AISLES,'masonry',last,0,left,9)
        last=right
        if not is_door:
            if detailed:
                wall.tracery(name,AISLES,u,w,h,rise,base)
            wall.rect(name+'_Sill',AISLES,'cut',u-w/2-.14,base-.17,u+w/2+.14,base,s*.504,.168)
        else:
            # Ступенчатый внешний архивольт и опоры у южных входов.
            for j in range(2 if s<0 else 1):
                for sign in (-1,1):
                    tag=f'{name}_Reveal{j}_{sign}'
                    t=.115+j*.145
                    a=w/2
                    d=s*(.42+.065+.13*j)
                    col='cut'
                    pts=arc(u,a,rise,h,sign,t-.11)+arc(u,a,rise,h,sign,t+.08)[::-1]
                    wall.form(tag+'_Orders',AISLES,col,pts,d,.13)
                    x=u+sign*(a+t-.015)
                    wall.rect(tag+'_Shaft',AISLES,col,x-.095,.28,x+.095,h-.14,d,.13)
                    for suffix,z1,z2 in [('Base',0,.28),('Impost',h-.14,h)]:
                        wall.rect(tag+'_'+suffix,AISLES,col,x-.13,z1,x+.13,z2,d,.13)
            if s<0:
                wall.rect(name+'_Lintel',AISLES,'cut',u-a-.16,h-.31,u+a+.16,h)
                pts=arc(u,a,rise,h,-1,0)[:-1]+arc(u,a,rise,h,1,0)[::-1]
                wall.form(name+'_Tympanum',AISLES,'cut',pts,0,.27)
                if i==2:
                    # H06. Трёхлопастная накладка на тимпане и щипец с фиалами.
                    wall.foil(name+'_Carving',AISLES,u,h+.31,.70,1.04,-.19,.11)
                    for side in (-1,1):
                        key=name+'_Gable'+str(side)
                        x=u+side*1.54
                        wall.form(key,AISLES,'cut',[(u,5.48),(x,3.54),(x,3.87),(u,5.81)],-.54,.23)
                        wall.rect(key+'_Finial',AISLES,'cut',x-.115,2.85,x+.115,4.14,-.54,.23)
                        wall.form(key+'_Point',AISLES,'cut',[(x-.13,4.14),(x+.13,4.14),(x,4.83)],-.54,.23)
                wall.rect(name+'_Threshold',AISLES,'cut',u-a,-.18,u+a,0,-.55,.26)
    if s>0:
        wall.rect('N_End',AISLES,'masonry',last,0,30.7,9)
        for i,x in enumerate((25.1,30.6)):
            box(f'N_Spur{i}_Foot',FOOT,'foot',x-.64,10.5,-1.8,x+.64,11.38,0)
            box(f'N_Spur{i}',AISLES,'masonry',x-.45,10.3,0,x+.45,11.1,7.85)
    else:
        wall.rect('S_AnnaNear',AISLES,'masonry',last,0,23.5,9)
        wall.rect('S_AnnaFar',AISLES,'masonry',30.20,0,30.70,9)
        wall.rect('S_AnnaPier',AISLES,'cut',26.55,0,27.15,4.65)
        for i,(l,r) in enumerate(((23.5,26.55),(27.15,30.2))):
            for sign in (-1,1):
                m=(l+r)/2
                ps=arc(m,(r-l)/2,1.95,4.65,sign,0)
                wall.form(f'S_AnnaOpening{i}_{sign}',AISLES,'masonry',
                          ps+[(m,9),(l if sign<0 else r,9)])


def gables():
    box('West_Foot',FOOT,'foot',-.18,-10.48,-1.88,1.15,10.48,0)
    front=Wall((.475,-HALF),(.475,HALF),.95)
    lo,hi=front.opening('West_Window',WEST,HALF,4.66,4.05,10.48,4.52,15.9,.37)
    front.tracery('West_Window',WEST,HALF,4.66,10.48,4.52,4.05,count=4)
    for sign in (-1,1):
        v=sign*PIER
        key=f'West_{sign}'
        box(key+'_Toe',FOOT,'foot',-1.42,v-.7,-1.88,-.18,v+.7,0)
        box(key+'_Spur',WEST,'masonry',-1.22,v-.5,0,0,v+.5,11.70)
        box(key+'_Step',WEST,'cut',-.86,v-.43,11.70,0,v+.43,14.80)
        section(key+'_Aisle',WEST,'masonry',.475,.95,
                [(sign*5.2,0),(sign*10.30,0),(sign*10.30,9.10),(sign*5.2,12.88)])
        edge=5.20
        # Отступ в тыльной грани под пазуху первой арки.
        for j,(y1,y2,z1,z2,t) in enumerate(((4.1,edge,5,9.52,.60),(2.7,4.1,0,15.9,.95),
                                            (4.1,edge,0,5,.95),(4.1,edge,9.52,15.9,.95))):
            section(key+'_Face'+(str(j) if j else ''),WEST,'masonry',t/2,t,
                    [(sign*y1,z1),(sign*y2,z1),(sign*y2,z2),(sign*y1,z2)])
        if sign>0:
            box('East_N_Foot',FOOT,'foot',30.60,4.1,-1.9,31.98,10.5,0)
            section('East_N_Aisle',WEST,'masonry',31.25,1.10,
                    [(4.1,0),(10.3,0),(10.3,9.10),(5.2,12.88),(5.2,15.90),(4.1,15.90)])
    for name,x,t in [('West',.475,.95),('East',31.25,1.10)]:
        if name=='East':
            # Нижний южный угол щипца упирается в башню.
            section('East_Gable',WEST,'masonry',30.9,.4,[(-5.20,15.90),(5.20,15.90),(0,24.38)])
            section('East_GableReturn',WEST,'masonry',31.45,.70,
                    [(-4.05,15.90),(5.20,15.90),(0,24.38),(-4.05,24.38-4.05*8.48/5.20)])
        else:
            section(name+'_Gable',WEST,'masonry',x,t,[(-5.20,15.90),(5.20,15.90),(0,24.38)])
    # Триумфальная арка. Южная пята над ранней башней.
    for sign in (-1,1):
        p=arc(0,4.1,4.96,7.83,sign,0)
        section('ChancelArch_'+str(sign),WEST,'cut',31.25,1.10,
                p+[(0,15.9),(4.1*sign,15.90)])
    box('East_S_Return',WEST,'masonry',30.7,-10.30,0,31.1,-4.10,9.)
    box('East_S_Respond',WEST,'masonry',30.7,-5.20,9.,31.1,-4.10,15.9)


def truss(i,x):
    tag=f'T{i:02}'
    wood='oak' if i<=8 else 'fir'
    low=i==28
    g=TIMBER+('_East' if i<=8 else '_West' if not low else '_Gable')
    tie=box(tag+'_Tie',g,'fir',x-.125,-4.97,15.90,x+.125,4.97,16.30)
    tie['pair']=i
    tie['reference_face']='E' if i<=10 else 'W'
    tie['evidence']='H50, 7/8 + 19 + 1. West brace species C.' if low else 'H50'
    hand=1 if i<=10 else -1
    for s,k in ((-1,'S'),(1,'N')):
        # Пятка горизонтальна, верх срезан по отвесу конька.
        section(tag+'_'+k+'_Rafter',g,'fir',x,.16,
                [(0,24.0),(s*(24-16.3)/1.64,16.3),(s*(24.42-16.3)/1.64,16.3),(0,24.42)])
        # Короткая кобылка сбоку от ноги, до крайней латы.
        # Щека над затяжкой, узкая часть проходит за наружной гранью.
        for suffix,delta,w,end in [('',.1575,.065,5.40),('Lap',.1025,.045,4.75)]:
            section(tag+'_'+k+'_Eave'+suffix,g,'fir',x+hand*delta,w,
                    [(s*y,z-1.64*y) for y,z in [(4.12,24.42),(end,24.42),(end,24.10),(4.12,24.10)]])
        a=3.54 if low else 3.04
        foot=1.96 if low else 1.43
        section(tag+'_'+k+'_Strut',g,wood,x,.135,
                [(s*(foot-.09),16.3),(s*(foot+.09),16.3),
                 (s*(a+.06),24-(a+.06)*1.64),(s*(a-.06),24-(a-.06)*1.64)])
        # Диагонали разведены по сторонам плоскости разбивки.
        start,finish=(4.44,2.05) if low else (4.11,1.61)
        strut(tag+'_'+k+'_Cross',g,wood,
              (x+hand*s*.133,s*start,24.21-start*1.64),
              (x+hand*s*.133,-s*finish,24.21-finish*1.64),.106,.155)
    section(tag+'_Collar',g,wood,x,.144,
            [(s*(24-z)/1.64,z) for s,z in [(-1,21.77),(1,21.77),(1,21.97),(-1,21.97)]])


def roofs():
    for i,x in enumerate(reversed(FRAMES),1):
        truss(i,x)
    box('FlatCeiling',LEDGER,'fir',.95,-4.10,15.82,30.7,4.10,15.90)
    for s,code in [(-1,'S'),(1,'N')]:
        for i,x in enumerate(FRAMES):
            # Опора нижнего ската и подшивка бокового нефа.
            extension=s<0 and 22.65<x<31.10
            v=9.87 if extension else 10.76
            # Стык на постели продольного бруса, перелом ската снаружи.
            tip=[] if extension else [(v,16.48-.74*v),(10.3,8.858),(10.3,9),(9.99,9),(9.99,9.2576)]
            section(f'{code}_Shed{i:02}',LOW,'fir',x,.15,
                    [(s*y,h) for y,h in [(5.2,12.992),(v,16.84-.74*v)]+tip+
                        [(min(v,9.99),9.2576),(9.76,9.2576),(5.47,12.4322),(5.47,12.632),(5.2,12.632)]
                        [0 if extension else 1:]])
            if extension:
                section(f'Anna_Shed{i:02}','16_AnnaRoof','fir',x,.15,
                        [(-v,16.84-.74*v),(-10.76,8.8776),(-14.38,6.778),
                         (-14.38,6.418),(-14,6.6384),(-14,6.74),(-13.8248275862,6.74),
                         (-10.76,8.5176),(-10.30,8.858),(-10.30,9),(-9.99,9),(-9.99,9.2576),(-v,9.2576)])
        def strip(name,y1,y2,z,h):
            a,b=sorted([s*y1,s*y2])
            box(code+name,LOW,'fir',.95,a,z,30.7,b,z+h)
        strip('_ShedCeiling',5.2,9.46,8.48,.08)
        strip('_ShedSeat',9.76,9.99,9,.2576)
        strip('_ShedTop',5.2,5.47,12.38,.252)
        for i in range(33):
            v=5.36*i/32
            section(f'{code}_Batten{i:02}',LATHS,'fir',15.84,29.83,
                    [(s*y,z-1.64*y) for y,z in [(v,24.42),(v+.028,24.42),(v+.028,24.52),(v,24.52)]])
        for kind,name,width,mid,y1,y2,m,z in [
                (SHELL,'High',32.32,15.90,0,5.46,1.64,24.52),
                (SHELL,'Low',31.36,15.42,5.2,10.76,.74,16.84)]:
            if s<0 and name=='High':
                width,mid=31.36,15.42
                section('S_RidgeReturn',kind,'cover',31.58,.96,
                        [(0,z),(-3.75,z-m*3.75),(-3.75,z+.12-m*3.75),(0,z+.12)])
                from parts import drain
                drain('S_WestDrain',kind,31.1,32.06,3.75,18.49,18.13,18.23)
            section(code+'_'+name+'Cover',kind,'cover',mid,width,
                    [(s*y,h-m*y) for y,h in [(y1,z),(y2,z),(y2,z+.12),(y1,z+.12)]])
    section('Anna_Cover','16_AnnaRoof','cover',26.845,8.51,
            [(-10.76,8.8776),(-14.38,6.778),(-14.38,6.898),(-10.76,8.9976)])


def build():
    for s,code in ((-1,'S'),(1,'N')):
        arcade(s,code)
        aisles(s,code)
    gables()
    roofs()
