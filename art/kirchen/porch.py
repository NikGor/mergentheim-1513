"""Два южных входа. Мелкий ремонт, скамья и объявления — предположения о быте."""
from math import cos, sin, pi
from random import Random
from mathutils import Vector
from mesh import CUT, OAK, BOARD, IRON, TILE, BLACK, STONE, X, Z
from parts import arc
from survey import Land, CITY, read_plan, town

SEAT=(17.97,20.23)
FACE=-10.30


def bench_envelope(b):
    b.box(SEAT,(-11.09,-10.51),(-.54,.35),OAK)


def yard_furniture(b,terrain):
    # Две трапециевидные ноги, обвязка, выпуски шипов и настил из двух плах.
    x,y=19.10,-10.80
    top=terrain(x,y)+.48
    for side in (-1,1):
        a=x+side*.84
        section=[(-.248,-.62),(-.18,-.07),(.18,-.07),(.242,-.62),(.087,-.62),
                 (.064,-.36),(0,-.309),(-.085,-.36),(-.095,-.62)]
        b.solid(*[[(u,y+d,top+h) for d,h in section] for u in (a-.06,a+.06)],OAK,Z)
        b.beam((x+side*.87,y-.16,top-.074),(x+side*.87,y+.16,top-.074),.12,.09,OAK)
        b.beam((a,y,top-.30),(a-side*.27,y,top-.08),.076,.071,OAK)
        b.beam((a+side*.124,y-.041,top-.26),(a+side*.14,y-.041,top-.121),.034,.037,BOARD)
        for t in (-.122,.12):
            b.rod((a,y+t,top-.009),(a,y+t,top+.003),.017,OAK,7)
    b.beam((x-1.024,y,top-.21),(x+1.036,y,top-.21),.074,.095,OAK)
    for i in range(2):
        v=y-.24+i*.243
        edge=[(0,-.023),(.014,-.003),(.216,0),(.235,-.011),(.232,-.075),(0,-.078)]
        b.solid(*[[(u,v+d,top+h) for d,h in edge] for u in (SEAT[0]+.011*i,SEAT[1]-.036*i)],BOARD,X)
    # Доска за скамьёй. Два свёрнутых листа под гвоздями, без читаемого текста.
    for j in range(5):
        a=18.40+j*.244
        b.profile([(a,.94),(a+.24,.93),(a+.24,1.793),(a+.013,1.80),(a,1.75)],
                  (-10.40-.002*j,-10.351),BOARD,Z)
    for h in (.99,1.717):
        b.beam((18.352,-10.33,h),(19.671,-10.33,h+.01),.070,.083,OAK)
        for a in (18.454,19.564):
            b.rod((a,-10.38,h),(a,-10.432,h),.023,IRON,7,.014)
    for x1 in (18.36,19.65):
        b.beam((x1,-10.31,1.46),(x1,-10.622,1.756),.074,.087,OAK)
    b.solid(*[[(u,v,h) for v,h in [(-10.755,1.742),(-10.32,1.91),(-10.296,1.84),(-10.756,1.69)]]
              for u in (18.21,19.79)],BOARD,X)
    for a,h,w,k,lean in [(18.585,1.646,.345,.479,.038),(19.116,1.562,.287,.332,-.042)]:
        def sheet(s,t,off):return (a+s*w+t*lean,-10.419-off,h-t*k+s*lean)
        pts=[sheet(i,j,d) for j,d in [(0,0),(.68,.014),(.92,.046),(1,.028)] for i in (0,1)]
        b.add(pts,[(i,i+2,i+3,i+1) for i in (0,2,4)],'Lime',age=.08)
        b.rod(sheet(.5,.033,0),sheet(.5,.033,.021),.014,IRON,7)
        b.rod(sheet(.69,.75,.007),sheet(.69,.84,.062),.033,TILE,8)


def path(b,terrain):
    # Камни именно по отметкам земли. Неровный ряд рассеивается в сторону калитки.
    rand=Random(1391)
    r=rand.uniform
    for u,a in ((6.50,1.18),(15.95,.97)):
        y=-10.88
        for j in range(9):
            count=5 if j<3 else 4
            x=u-a+.05*j+(.10 if j%2 else -.06)
            depth=r(.30,.48)
            for i in range(count):
                w=(2*a-.085*j)/count*r(.85,1.11)
                if j<3 or rand.random()>.055*j:
                    c=q=r(.032,.096)
                    pts=[(x+.01,y-c),(x+q,y),(x+w-.065,y-.01),(x+w-.008,y-.036),
                         (x+w-.012,y-depth+.052),(x+w-.077,y-depth+.025),(x+.012,y-depth+.013)]
                    lift=r(.012,.036)
                    upper=[(s,t,terrain(s,t)+lift+r(0,.01)) for s,t in pts]
                    b.solid([(s,t,h-.108) for s,t,h in upper],upper,CUT if j<3 or i in (1,2) else STONE)
                x+=w
            y-=depth
    # Несколько щепок камня у начала дорожки.
    for _ in range(52):
        x=rand.choice((15.95,6.50))+r(-1,1)
        y=r(-15.53,-13.6)
        z=terrain(x,y)+.007
        q=r(.015,.074)
        b.add([(x-q,y,z),(x+.53*q,y-q,z),(x+q,y+.3*q,z),(x,y+.6*q,z),(x+.2*q,y,z+q*.5)],
              [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],STONE)


def surface_history(b):
    rand=Random(1438)
    r=rand.uniform
    def mark(n,x,z,w,h,d=-10.3027):
        b.patch([(x-w/2,d,z-h),(x+w/2,d,z-h),(x+w/2,d,z),(x-w/2,d,z)],n,rand.random()>.5)
    # Гнёзда пальцев лесов. Часть забита тёсаной вставкой, часть закрыта новой известью.
    for j,h in enumerate((2.29,3.98,5.63,7.36)):
        for i,x in enumerate((1.33,3.32,4.76,8.48,9.49,11.94,13.43,14.3,17.92,19.02,21.90)):
            if (j==1 and i in (2,7)) or (i+j*3)%7==3:continue
            u=x+r(-.054,.05)
            z=h+r(-.056,.047)
            w=r(.057,.092)
            outline=[(u-w,z-w*.63),(u-w*.66,z-w),(u+w,z-w*.87),(u+w*.94,z+.87*w),
                     (u+w*.51,z+1.04*w),(u-.86*w,z+.74*w)]
            if (i+j)%3==1:mark(10,u,z+.112,w*3.48,w*2.96)
            if rand.random()<.30:continue
            b.profile(outline,(-10.309,-10.296),STONE)
            b.profile([(u+(a-u)*.865,z+(t-z)*.82-.005) for a,t in outline],
                      (-10.313-r(.001,.012),-10.306),CUT)
    # Под карнизом, под отливами, у основания и под снятой опорой. Альфа из общей карты.
    for x,w in ((10.65,1.5),(20.42,2.04)):
        for side in (-1,1):
            mark(13,x+side*(w*.5+.088),3.037,r(.81,1.56),r(.98,1.95),-10.306)
    for x,z,w,h,n in ((1.85,4.,1.4,1.3,10),(4.2,2.52,1.45,1.20,8),(3.36,2.25,1.59,.70,10),
                        (8.75,6.23,.86,1.95,9),(12.48,5.85,1.83,.78,10),(13.37,5.51,1.13,.77,10),
                        (12.57,2.32,1.3,1.4,8),(11.81,2.09,1.04,.60,10),(17.96,2.71,.85,1.1,8),
                        (17.82,3.19,.74,.98,9),(20.98,1.74,1.00,.72,8),(2.,8.81,1.09,1.7,13),
                        (7.94,8.81,1.48,1.23,13),(13.99,8.81,1.05,2.,13),(17.85,8.81,1.78,1.73,13)):
        mark(n,x,z,w,h,-10.3045-r(.0001,.001))
    for lo,hi in ((.1,4.77),(8.2,14.4),(17.61,22.53)):
        x=lo
        while x<hi-.2:
            w=min(hi-x,r(.55,1.78))
            mark(14,x+w/2,r(.5,.77),w,r(.37,.85),-10.377)
            x+=w
    # Швы и сбитые углы лицевых клиньев. Под лицом остаётся глубокий архивольт.
    for x,a in ((6.5,1.18),(15.95,.97)):
        for side in (-1,1):
            outer=arc(x,a,2*a*.86,2.92,side,.337)
            inner=arc(x,a,2*a*.86,2.92,side,.151)
            for k in range(10):
                p,q,s,t=map(Vector,(inner[k],outer[k],outer[k+1],inner[k+1]))
                def corners(i,j):
                    return p*(1-i)*(1-j)+q*i*(1-j)+s*i*j+t*(1-i)*j
                b.profile([corners(i,j) for i,j in [(.02,.16),(.13,.027),(.945,.017),
                          (.98,.088),(.98,.86),(.82,.979),(.065,.971),(.025,.85)]],
                          (-10.56-r(.016,.039),-10.557),CUT)
            for j in range(6):
                h=2.92+j*.236
                def boundary(z):return x+side*(a-((z-2.92)/(a*1.72))**2*a)
                p=x+side*(.014 if j%2 else -.002)
                end=boundary(h+.226)
                b.profile([(p,h+.011),(boundary(h)-.052*side,h+.006),(end-.064*side,h+.197),
                           (end-.105*side,h+.224),(p+.02*side,h+.22),(p,h+.20)],
                          (-10.015-r(.018,.030),-10.014),CUT)
        # Профиль нижнего уступа притолоки со случайными выщербинами.
        edge=[(x-a,2.917),(x-a,2.636)]
        for i in range(1,21):
            z=2.623+r(-.01,.006)
            pos=x-a+i*a*.094
            edge.extend([(pos-.026,z),(pos,z+r(.002,.047)),(pos+.016,z+.001)])
        b.profile(edge+[(x+a,2.63),(x+a,2.917)],(-10.333,-10.29),CUT)
    land=Land(CITY/'gelaende.npz',read_plan())
    zero=land.boden([town(6.5,FACE)])[0]+.15
    def terrain(x,y):return float(land.boden([town(x,y)])[0]-zero)
    yard_furniture(b,terrain)
    path(b,terrain)
