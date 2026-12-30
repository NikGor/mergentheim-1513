"""Игровая оболочка и постоянная коллизия ратуши. Центр порога обращён к рынку."""
import frame
from rooms import COUNCIL,opening
from infill import fill,rect
from frame import D, X, Y, MARCH, WIDTH, TOP, BOTTOM, EDGE
from workshop import Shop, OAK, NEW, BOARD, BLOCK, STONE, LIME, GLASS, IRON, DARK, PAVE, TILE, axis
from roof import cover, gable

DOOR = TOP+1.79
LEFT,RIGHT = MARCH-WIDTH/2,MARCH+WIDTH/2


def collision():
    s = Shop(-1)
    def block(*q):
        s.box("solid","",*q)
    block(-7.5,7.5,0,D,-.28,0)
    block(-7.5,-6.82,0,D,0,3.98)
    block(-6.82,7.5,D-.68,D,0,3.98)
    for i,x in enumerate(X[1:],1):
        for j,y in enumerate(Y[:-1]):
            r = .316 if j==0 or i==3 else .31
            block(x-r,x+r,y-r,y+r,0,3.98)
    # Не оставляем за стенками лестницы низкий лаз. Капсула идёт по плоскости марша.
    start = BOTTOM-.14
    s.cut("ramp","",0,LEFT,RIGHT,[(start,0),(TOP,0),(TOP,4)])
    block(LEFT,RIGHT,TOP,DOOR,0,4)
    for x in (LEFT-.18,RIGHT):
        block(x,x+.18,BOTTOM,DOOR,0,7.5)
    block(LEFT,RIGHT,DOOR,DOOR+.14,0,7.65)
    for x,u,y,v in ((-7.32,LEFT,0,D),(RIGHT,7.32,0,D),(LEFT,RIGHT,0,EDGE),(LEFT,RIGHT,DOOR+.14,D)):
        block(x,u,y,v,3.62,8.)
    block(-7.32,7.32,EDGE,DOOR+.14,7.50,7.68)
    s.cut("roof","",1,0,D,[(-7.5,8),(7.5,8),(0,17)])
    block(2.94,6.53,1.12,2.01,0,1.07)
    block(5.58,6.48,5.74,8.78,0,.98)
    return s


def hall_frame(s):
    """Из исходного остова отбираем части, открытые взгляду с улицы и снизу."""
    for p in frame.parts():
        k = p.key
        if p.group==1:
            if k in ("NorthStrip","RearStrip") or k.startswith("Pad_"):
                s.add(p,STONE)
            continue
        if p.group>6:
            if (not s.lod and p.group==7) or (p.group==10 and k.startswith("Tail_") and not s.lod):
                s.add(p,OAK)
            continue
        if p.group==6 and k.startswith(("MidBrace_","Foot_","CrossPlate_","LongHead_")):
            if k.startswith("MidBrace_") or k.startswith("Foot_"):
                continue
            if k.startswith("CrossPlate_") and not k.endswith(("_0","_4")):
                continue
            if k.startswith("LongHead_") and k.split("_")[1] in ("1","2"):
                continue
        if k.startswith(("Plate_1","Plate_2","Post_1_","Post_2_")) and not k.endswith(("_0","_4")):
            continue
        if s.lod==1 and k.startswith(("MidBrace_",)):
            continue
        if s.lod==1 and k.startswith("Joist_") and int(k.split("_")[1])%3:
            continue
        m = BLOCK if p.role=="stone" else BOARD if k.startswith("Step_") else OAK
        if k in ("NorthWall","RearWall"):
            m = STONE
        if not s.lod and k in ("Step_03","Cap_3_0"):
            m = NEW
        s.add(p,m,age=.09 if m==NEW else None)
    # Защитная доска по лицам торцов. Потолок прохода одновременно настил верхнего этажа.
    for a,b,y,v in ((-7.32,LEFT,0,D),(RIGHT,7.32,0,D),(LEFT,RIGHT,0,EDGE),(LEFT,RIGHT,TOP+.2,D)):
        s.box("deck",BOARD,a,b,y,v,3.95,4,axis(1))
    # Закрываем полосу между верхом глухой кладки и балками. С улицы зазора нет.
    for i in range(3):
        z=3.02+i*.2
        s.box("back-plank",BOARD,-6.82,7.50,D-.735,D-.68,z,z+.20)
        s.box("north-plank",BOARD,-6.82,-6.765,0,D-.735,z,z+.2)
    s.box("rear-skirting",STONE,-7.12,7.38,D-.691,D-.68,0,2.95)
    s.box("flagging",PAVE,-7.50,7.5,0,D,-.225,0)
    for sign in (-1,1):
        g=s.wall(0,7.32*sign,sign)
        g.box("drip-board",BOARD,0,D,3.62,3.96,0,.04)
        g.box("hood",OAK,0,D,3.96,4.02,0,.105)
    for end,sign in ((0,-1),(D,1)):
        f=s.wall(1,end,sign)
        f.box("deck-edge",OAK,-7.32,7.32,3.69,4.05,0,.07)
        f.box("hood",OAK,-7.38,7.38,4.05,4.122,0,.128)
        f.box("fascia",OAK,-7.36,7.36,7.36,8.0,-.21,.015)
    if s.lod:
        for i,x in enumerate(X):
            s.box("saddle",OAK,x-.2,x+.2,0,D,3.02,3.20)
    else:
        for i in range(24):
            y=(i+.5)*D/24.
            s.box("deck-joint",OAK,-3.865,7.25,y-.009,y+.009,3.937,3.95)


def council_face(f,axes,end=False,dark=False):
    for i,(l,r) in enumerate(zip(axes,axes[1:])):
        mid=(l+r)/2
        for n,(a,b) in enumerate(((l+.14,mid-.09),(mid+.09,r-.14))):
            light=COUNCIL[end,dark].get(i*2+n)
            if f.lod==2:
                opening(f,light,a,b,5.29,6.415)
                continue
            edge,sign=(a,1) if not n else (b,-1)
            foot=(edge,4.18,sign*(.77 if end else .87),.74 if end else .82,.14)
            head=(edge,7.08,sign*.48,-.435,.14) if end else (edge,7.36,sign*.76,-.66,.16)
            fill(f,rect(a,b,4.18,5.13),"sill-field",foot)
            fill(f,rect(a,b,6.554,head[1]),"head-field",head)
            f.box("head-rail",OAK,a,b,6.415,6.554,-.22,0)
            opening(f,light,a,b,5.29,6.415)
        if not f.lod:
            for x in (l+.055,mid,r-.055):
                for h in (4.29,5.20,7.005):
                    f.pin(x,h,0,.014)
    if not end and f.lod<2:
        f.box("tie-ends",BOARD,0,D,7.68,8.014,-.15,.011)


def passage(s):
    """Лестница до запертой двери, ограждение, короткое продление площадки над низом."""
    for sign,x in ((-1,LEFT),(1,RIGHT)):
        f=s.wall(0,x,sign)
        f.poly("under-stair",BOARD,[(BOTTOM,0),(TOP,0),(TOP,3.77),(BOTTOM,.07)],-.006,.048)
        f.box("landing-side",BOARD,TOP,DOOR+.12,0,3.95,-.017,.054)
        f.poly("string",OAK,[(BOTTOM,.0),(TOP,3.59),(TOP,3.81),(BOTTOM,.19)],-.014,.086)
        for a,b in ((EDGE+.126,TOP-.14),(TOP-.014,DOOR-.15),(DOOR-.024,DOOR+.1)):
            f.box("stairwell",LIME,a,b,4.17,7.47,-.026,.14)
        f.box("landing-sill",OAK,EDGE,DOOR+.1,3.96,4.17,-.015,.145)
        for y in (EDGE,TOP-.14,DOOR-.15):
            f.box("stairwell-post",OAK,y,y+.126,4.17,7.47,-.026,.144)
        for i in (0,5,10,15,19):
            y = BOTTOM+i*.28+.034
            z = .2*i
            f.box("newel",OAK,y-.056,y+.056,z,z+1.19,-.077,.051)
            if not s.lod:
                f.box("cap",OAK,y-.072,y+.072,z+1.176,z+1.238,-.09,.065)
                f.pin(y,z+.87,-.085,.024)
        for h in (.55,1.05):
            f.beam("handrail",OAK,BOTTOM,h,TOP,h+3.8,.103,-.063,.045)
            f.box("rail-end",OAK,TOP,DOOR,3.8+h-.04,3.8+h+.049,-.067,.049)
    f=s.wall(1,DOOR,-1)
    f.box("under-landing",BOARD,LEFT,RIGHT,0,3.95,-.103,-.009)
    f.box("header",LIME,LEFT,RIGHT,6.20,7.55,-.176,-.04)
    f.door(LEFT,RIGHT,4.,6.20)
    s.box("stair-ceiling",BOARD,LEFT,RIGHT,EDGE,DOOR+.16,7.47,7.58)
    # Замыкаем обращённую к лестнице кромку переднего простенка на уровне пола зала.
    s.box("well-front",LIME,LEFT,RIGHT,EDGE-.136,EDGE,4.,7.53)
    if not s.lod:
        for n in range(19):
            y = BOTTOM+n*.28
            s.box("riser",BOARD,LEFT+.026,RIGHT-.026,y+.012,y+.038,n*.20,n*.20+.145)
            s.box("worn-nose",OAK,MARCH-.385,MARCH+.29,y-.008,y,n*.2+.163,n*.2+.194,age=.18)
        for k in range(3):
            s.box("patched-slab",BLOCK,-5.51+k*.465,-5.053+k*.465,.082,.56,.001,.012,age=.28)
    # Места ремонта просадки. Под углом сменён конец бруса, старую грань стянули скобами.
    if not s.lod:
        f=s.wall(1,.025,-1)
        f.poly("settlement",BLOCK,[(6.85,.08),(7.47,.08),(7.47,.29),(6.85,.245)],-.004,.013,.32)
        f.poly("shim",NEW,[(6.84,2.77),(7.47,2.807),(7.47,2.825),(6.84,2.825)],0,.037,.075)
        for u in (-2.4,2.4,7.16):
            for x in (u-.17,u+.17):
                f.box("cramp",IRON,x-.02,x+.02,2.88,3.43,.026,.057)
                f.pin(x,3.38,.058)
                f.pin(x,2.93,.058)


def trade(s):
    # Две независимые лавки, одну развернули к улице в сторону замка.
    for f,a,b in ((s.wall(1,1.12,-1),2.94,6.53),(s.wall(0,6.48,1),5.74,8.78)):
        f.box("bench-plank",BOARD,a,b,.826,.906,-.86,0)
        f.box("bench-rail",OAK,a,b,.67,.825,-.161,-.05)
        for x in (a+.16,b-.16):
            for e in (-.81,-.15):
                f.box("bench-foot",OAK,x,x+.106,.0,.826,e,e+.102)
            f.box("trestle",OAK,x,x+.106,.27,.39,-.81,-.048)
        if f.lod:
            continue
        f.box("lip",OAK,a,b,.90,1.005,-.864,-.82)
        for i in range(5):
            x = a+.07+(b-a-.14)*i/4
            f.box("tray",BOARD,x-.011,x+.011,.907,.961,-.815,-.073)
        for x in (a+.19,b-.13):
            f.beam("bench-knee",OAK,x,.44,x+(.354 if x<a+.3 else -.354),.81,.076,-.109,-.04)
        # Неподписанная мерная рейка. Длины местных мер по этой модели не выводить.
        f.box("rule",NEW,a+.11,b-.11,.735,.807,-.05,-.015,.13)
        for i in range(31):
            x=a+.16+(b-a-.32)*i/30
            f.box("notch",IRON,x,x+.007,.749,.798 if i%5==0 else .779,-.015,-.009)
    f = s.wall(1,.022,-1)
    f.box("notice",OAK,-2.974,-1.826,1.04,2.17,-.018,.04)
    f.box("notice-hood",BOARD,-3.055,-1.745,2.16,2.245,-.044,.176)


def low(s):
    s.box("north",STONE,-7.5,-6.82,0,D,-1.55,3.7)
    s.box("rear",STONE,-6.82,7.5,D-.68,D,-1.55,3.7)
    s.box("floor",STONE,-7.5,7.5,0,D,-.24,0)
    for i,x in enumerate(X[1:],1):
        for j,y in enumerate(Y[:-1]):
            s.box("support",STONE if i==3 or j==0 else OAK,x-.30,x+.30,y-.30,y+.30,0,3.18)
    for x in X:
        s.box("beam",OAK,x-.22,x+.22,0,D,3.18,3.62)
    s.box("floor",OAK,-7.33,7.33,0,D,3.62,4.17)
    from infill import distant
    def subdivide(axes):
        return sorted(list(axes)+[(l+r)/2 for l,r in zip(axes,axes[1:])])
    s.cut("stair",OAK,0,LEFT,RIGHT,[(BOTTOM,0),(TOP,0),(TOP,4)])
    for sign,end in ((-1,.128),(1,D-.128)):
        f=s.wall(1,end,sign)
        distant(f,subdivide(X),4.17,7.68,False)
        council_face(f,X,True,sign>0)
        f.box("belt",OAK,-7.48,7.48,7.6,8.04,-.23,.14)
        gable(f,7.5,8.,17.,"hall",sign>0)
    for sign in (-1,1):
        f=s.wall(0,sign*7.189,sign)
        distant(f,subdivide(Y),4.17,7.68,False)
        council_face(f,Y,False,sign<0)
        f.box("eave",OAK,0,D,7.64,8.04,-.245,.24)
    cover(s,7.5,D,8,17,hall=True)


def exterior(lod):
    s=Shop(lod,.44)
    if lod==2:
        low(s)
        return s
    hall_frame(s)
    for sign in (-1,1):
        f=s.wall(1,.18 if sign<0 else D-.18,sign)
        council_face(f,X,True,sign>0)
        gable(f,7.5,8.,17.,"hall",sign>0)
        council_face(s.wall(0,sign*7.32,sign),Y,False,sign<0)
    passage(s)
    trade(s)
    cover(s,7.50,D,8.,17.,hall=True)
    return s
