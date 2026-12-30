"""Сначала каменный двор, затем каркасы конюшни и кухни. Никаких материалов в остове."""
from siteplan import (INN,GROOM,COOK,WINGS,NAME,MASTER,TITLE,GATE,BORE,DOOR,STALLS,
                      BALCONY,STAIR,TREADS,ANCHORS)
from timber import Kit,runs


def host(k):
    w=k.w
    r,d,z=w.r,w.d,w.deck-.30
    k.strip(.44)
    for x in (-r,r-.44):
        k.block("Party",2,"stone",x,x+.44,.44,d-.44,0,z)
    a=GATE-BORE/2
    b=GATE+BORE/2
    for x in (a-.29,b):
        k.block("LaneStrip",1,"base",x,x+.29,.44,d-.44,-1.55,0.)
        k.block("Passage",2,"stone",x,x+.29,.44,d-.44,0,z)
    for y in (0,d-.44):
        k.portal(y,.44,GATE,BORE,0.,2.34,.66,z)
        k.block("Corner",2,"stone",-r,a-.25,y,y+.44,0,z)
        for l,h in runs(b+.25,r,[(DOOR-.58,DOOR+.58),(2.10,3.65)]):
            k.block("Pier",2,"stone",l,h,y,y+.44,0,z)
        k.block("Apron",2,"stone",2.10,3.65,y,y+.44,0,1.04)
        for l,h in ((DOOR-.58,DOOR+.58),(2.10,3.65)):
            k.block("Lintel",2,"jamb",l,h,y,y+.44,2.34,2.59)
            k.block("Crown",2,"stone",l,h,y,y+.44,2.59,z,on="перемычка над окном или входом")
    k.floor()
    k.frame(4,w.deck,w.tie-.24,center=-.16,openings=[(1,.26,1.45)])
    k.floor(True,opening=(6,9,1.55,3.29))
    k.roof()
    gallery(k)
    k.scaffold(1.48,-1.33,2.57)
    for y in (.22,d-.22):
        for x in (GATE-.83,GATE+.83):
            k.leg("CenterPost",9,x,y,0,2.13,.14,"shores",on="грунт в воротах")
        k.block("CenterRail",9,"shores",GATE-1.5,GATE+1.5,y-.1,y+.1,2.13,2.27)
        from math import pi,cos,sin
        ring=[(GATE+BORE/2*cos(j*pi/13),2.34+.66*sin(j*pi/13)) for j in range(14)]
        k.cut("Former",9,"shores",1,y-.085,y+.085,[(GATE-BORE/2,2.27),(GATE+BORE/2,2.27)]+ring,
              on="стойки и ригель",how="до арки, опустить клинья после замыкания")


def gallery(k):
    a,b,y,v=BALCONY
    x1,x2,_,end=STAIR
    deck=k.w.deck
    z=deck-.42
    h=deck+2.35
    for x in (a+.12,2.21,b-.12):
        k.leg("PorchPad",1,x,v-.13,-1.55,.21,.38,"base")
        k.leg("PorchPier",8,x,v-.13,.21,z,.20,on="подпятник галереи")
        k.leg("RoofPost",8,x,v-.13,deck,h,.16,on="краевой прогон галереи")
        for d in (-1,1):
            if a<x+d*.85<b:
                k.brace(8,1,v-.13,x+d*.10,z,d*.51,.43)
                k.brace(8,1,v-.13,x+d*.08,h,d*.45,.45)
    for j in (y+.11,v-.13):
        k.block("PorchBeam",8,"tie",a,b,j-.11,j+.11,z,z+.22,on="выпуски либо стойки")
    for x in (a+.13,1.53,2.93,4.36):
        k.block("PorchSocket",8,"tie",x-.087,x+.087,y,y+.22,z-.22,z,on="гнездо кладки")
    for i in range(9):
        x=a+.12+i*(b-a-.24)/8
        k.block("PorchJoist",8,"gallery",x-.074,x+.074,y,v,z+.22,deck-.05,on="оба прогона")
    k.block("PorchDeck",8,"gallery",a,b,y,v,deck-.05,deck,on="лаги галереи")
    k.block("PorchHead",8,"tie",a,b,v-.215,v-.045,h,h+.17,on="головы стоек")
    k.block("HighPlate",8,"tie",a,b,y,y+.145,h+.57,h+.74,on="рама зала")
    for i in range(8):
        x=a+.13+i*(b-a-.26)/7
        def zroof(u):
            return h+.74-(u-y-.145)*.57/(v-.045-y-.145)
        k.cut("Awning",8,"roof",0,x-.066,x+.066,
              [(y,zroof(y)),(v+.24,zroof(v+.24)),(v+.24,zroof(v+.24)+.139),(y,zroof(y)+.139)],
              on="верхняя обвязка и наружный прогон")
    rise=deck/TREADS
    run=(end-v)/(TREADS-1)
    for x in (x1+.08,x2-.08):
        k.leg("StepPad",1,x,end-.12,-1.55,rise-.065,.34,"base")
        # Цельная боковина с площадками под доски. Для обмера режется по подъёмам.
        chain=[(v,deck-.36),(end-.26,0),(end,0)]
        for j in range(1,TREADS):
            h=j*rise-.065
            chain.extend([(end-(j-1)*run,h),(end-j*run,h)])
        k.cut("Stringer",8,"gallery",0,x-.075,x+.075,chain,on="подпятник, торец галереи")
    for i in range(1,TREADS):
        k.block("Tread",8,"gallery",x1,x2,end-run*i,end-run*(i-1),rise*i-.065,rise*i,
                on="две боковины",how="от нижней ступени вверх")


def timber_house(k):
    w=k.w
    stall=w==GROOM
    k.strip(.32)
    r,d=w.r,w.d
    door=[(0,-1.55,-.39),(1,-3.32,-.50)] if stall else [(0,-.58,.58),(1,.80,2.16)]
    for x in (-r,r-.32):
        k.block("Plinth",2,"stone",x,x+.32,.32,d-.32,0,.37)
    for j,y in enumerate((0,d-.32)):
        for a,b in runs(-r,r,[(x,v) for f,x,v in door if f==j]):
            k.block("Plinth",2,"stone",a,b,y,y+.32,0,.37)
    cx=.34 if stall else -.95
    for y in w.frames[1:-1]:
        k.leg("BasePad",1,cx,y,-1.55,.37,.38,"base")
    k.frame(2,.37,w.deck-.30,cx,ends=(-3.42,2.41) if stall else (-2.67,2.75),openings=door)
    k.floor(opening=(1,4,1.62,3.12) if stall else (5,8,-3.15,-1.48))
    k.frame(4,w.deck,w.tie-.24,center=cx)
    k.floor(True,opening=(5,8,-3.,-1.27) if stall else (1,4,1.02,2.76))
    k.roof()
    if stall:
        # Пять стойл спиной к кормовой полосе, у ворот общая галерея для вывода коней.
        for x in STALLS:
            for y in (d-5.96,d-2.48):
                k.leg("StallStone",1,x,y,-1.55,.17,.265,"base")
                k.leg("StallPost",8,x,y,.17,1.62,.135,on="индивидуальный камень")
            k.block("StallRail",8,"gallery",x-.056,x+.056,d-5.96+.0675,d-2.48-.0675,1.12,1.25,
                    on="два столбика секции",how="в пазы при установке второго столбика")
    else:
        k.block("Hearth",1,"base",1.3,3.8,2.35,4.,-1.55,.12)
        for x in (1.43,3.67):
            k.leg("HoodPier",2,x,3.82,.12,2.32,.25,"stone",on="плита очага")
        k.block("HoodSill",2,"jamb",1.30,3.8,3.68,3.97,2.32,2.52,on="две пяты колпака")
    k.scaffold(1.16,-1.25,2.4)


def make():
    result=[]
    for w in WINGS:
        k=Kit(w)
        (host if w==INN else timber_house)(k)
        result+=k.parts
    return result
