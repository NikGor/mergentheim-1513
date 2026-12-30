"""Доступные с земли узлы игровой оболочки. Одежда основания, вход и место ремонта C."""
from math import cos, sin, pi
import numpy as np
import frame as f
import scheme as s
import facades as g


def rough_block(x, y, z, width, depth, height, rng, material=g.CUT, bevel=.021):
    """Два неправильных восьмиугольника, небольшой скос к постели и у каждой кромки."""
    a,b=width*.5,depth*.5
    k=rng.uniform(.51,1.52,8)*min(bevel,depth*.21,width*.15)
    outline=np.array([(-a+k[0],-b),(a-k[1],-b),(a,-b+k[2]),(a,b-k[3]),
                      (a-k[4],b),(-a+k[5],b),(-a,b-k[6]),(-a,-b+k[7])])
    bottom=np.column_stack((outline+[x,y],np.full(8,z)))
    top=np.column_stack((outline*(1-rng.uniform(.011,.037,2))+[x,y],
                         z+height+rng.uniform(-.004,.004,8)))
    g.make(f.loft,material,bottom,top,lods=g.NEAR)


def entrance():
    """Западная дверь церкви. Утопленные створки, два навеса на створку, пяты на костылях."""
    rng=np.random.default_rng(1513)
    x0=-4.5
    # Сквозь швы досок видна заплечная доска. Стена начинается на глубине 39 см.
    g.prism(s.rect(-5.71,43.325,-3.29,43.397),-.165,3.04,g.DARK,g.MID)
    g.prism(s.rect(-5.65,43.288,-3.35,43.33),-.12,2.967,g.BOARD,(1,))
    for d in (-1,1):
        for j in range(6):
            x=x0+d*(.012+(j+.50)*.187)
            w=.089+rng.uniform(-.003,.002)
            y=43.238+rng.uniform(-.004,.004)
            section=np.array([(-w,y+.008),(-w+.008,y),(w-.008,y),(w,y+.009),
                              (w,43.33),(-w,43.33)])
            section[:,0]+=x
            g.make(f.extrude,"Oak_Fresh" if d<0 and j==4 else g.OAK,section,
                   -.107+rng.uniform(-.004,.004),2.96,lods=g.NEAR)
        # Камни откоса охватывают тыльную четверть. Длинные и короткие ряды чередуются.
        x=x0+1.314*d
        g.prism(s.rect(x-.174,42.856,x+.174,43.39),-.21,2.98,g.STONE,g.MID)
        for j in range(8):
            w=.356 if j%2 else .437
            rough_block(x0+d*(1.125+w/2),43.053,j*.392-.153,
                        w,.514+rng.uniform(-.02,.024),.379,rng)
        for h in (.435,2.295):
            # Кованая полоса с суженным носком и четырьмя шляпками.
            x=x0+1.066*d
            wing=[(x-d*a,h+b) for a,b in
                  ((0,-.055),(.65,-.035),(.74,-.06),(.847,0),(.74,.06),(.65,.035),(0,.055))]
            g.make(f.extrude,g.IRON,wing,43.202,43.249,1,lods=g.MID)
            for a in (.06,.26,.48,.74):
                g.make(f.rod,g.IRON,(x-a*d,43.203,h),(x-a*d,43.177,h),.023,7,lods=g.NEAR)
            g.make(f.rod,g.IRON,(x,43.196,h-.11),(x,43.196,h+.095),.037,10,lods=g.NEAR)
            g.make(f.rod,g.IRON,(x,43.196,h-.08),(x+.154*d,43.196,h-.08),.024,8,lods=g.NEAR)
        x=x0+.155*d
        z=1.22
        outline=[(x+a,z+b) for a,b in ((-.061,-.127),(0,-.18),(.061,-.127),(.061,.108),
                                        (0,.176),(-.061,.108))]
        g.make(f.extrude,g.IRON,outline,43.206,43.246,1,lods=g.NEAR)
        g.make(f.rod,g.IRON,(x,43.23,z+.049),(x,43.124,z+.049),.024,9,lods=g.NEAR)
        g.make(f.rod,g.IRON,(x,43.131,z+.048),(x,43.131,z+.093),.022,8,lods=g.NEAR)
        # Оси кольца и проушины взаимно перпендикулярны.
        g.links(np.array([x,43.161,z-.028]),np.array([x,43.161,z+.025]),1,.085,.103,.015,
                horizontal=np.array([1.,0.,0.]))
    g.prism(s.rect(-5.994,42.776,-3.006,43.40),2.982,3.247,g.CUT,g.MID)
    for d in (-1,1):
        x=x0+1.396*d
        rough_block(x,42.77,3.018,.281,.38,.225,rng)
    # Отлив профилирован в сечении. Низ выступает за шов на 80 мм.
    g.make(f.extrude,g.CUT,[(42.803,3.235),(42.556,3.346),(42.556,3.424),
                            (43.045,3.519),(43.045,3.235)],-6.126,-2.874,0,lods=g.MID)
    # Вогнутая ступень из трёх камней. След ноги глубже перед каждой створкой.
    for j in range(3):
        x=x0+(j-1)*1.012
        rough_block(x,42.876,-.411,.998,.994,.302 if j!=1 else .282,rng,bevel=.058)
    for d in (-1,1):
        for j in range(3):
            edges=np.linspace(1.53,4.49,5+j%2)
            for a,b in zip(edges,edges[1:]):
                rough_block(x0+(a+b)*d*.5,42.929,-.224+.332*j,b-a-.016,.206,
                            .317,rng,g.CUT if j==0 else g.STONE,.04)
        for j in range(4):
            rough_block(x0+d*(1.56+(j+.5)*.732),42.898,.789,.724,.249,.174,rng)
    repairs(rng)


def repairs(rng):
    # У глухой части стены остаётся место для снятых камней и обработки замены.
    # Козлы на распёртых ногах с поперечиной и продольной связью.
    z=float(s.court((-1.65,42.22)))
    for x in (-2.388,-1.056):
        for d in (-1,1):
            g.bar((x,42.23+d*.286,z-.036),(x,42.23+d*.153,z+.683),.104,g.OAK,g.MID)
        g.bar((x,41.914,z+.613),(x,42.532,z+.613),.127,g.OAK,g.MID)
        g.bar((x,41.974,z+.187),(x,42.49,z+.187),.074)
        g.make(f.rod,g.OAK,(x,42.01,z+.534),(x,42.061,z+.534),.025,7,lods=g.NEAR)
    g.bar((-2.54,42.23,z+.265),(-.90,42.23,z+.265),.098,g.OAK,g.MID)
    for j in range(3):
        y=41.994+.215*j
        p=[(-2.732+.01*j,y-.106),(-.71-.017*j,y-.102),(-.702-.022*j,y+.094),(-2.74,y+.099)]
        g.prism(p,z+.671,z+.783,g.OAK,g.MID)
    # Киянка и железное зубило рядом с недостроенным блоком. Лёгкие осколки
    # распределены под краем козел, в колею и в створ ничего не попадает.
    rough_block(-1.452,42.185,z+.783,.62,.374,.284,rng,bevel=.068)
    # Отлетевшие от грани сколы лежат под зубилом.
    for k in range(12):
        x,y=rng.uniform(-2.01,-1.80),rng.uniform(42.245,42.457)
        r=rng.uniform(.009,.029)
        pts=[(x-r,y,z+.782),(x+.7*r,y-r,z+.782),(x+.46*r,y+.81*r,z+.782),
             (x,y,z+.785+.54*r)]
        g.make(f.mesh,g.CUT,pts,[[0,1,2],[0,1,3],[2,1,3],[0,2,3]],lods=g.NEAR)
    for j in range(2):
        rough_block(-.441,42.28,z-.032+.233*j,.432,.49,.229,rng,bevel=.032)
    g.make(f.rod,g.OAK,(-2.48,42.12,z+.813),(-2.089,42.26,z+.878),.028,9,lods=g.NEAR)
    g.make(f.rod,g.OAK,(-2.066,42.107,z+.88),(-2.152,42.371,z+.88),.096,12,lods=g.NEAR)
    g.make(f.rod,g.IRON,(-2.083,42.023,z+.804),(-1.867,42.203,z+.804),.021,7,lods=g.NEAR)
    g.prism(s.rect(-2.70,41.91,-.216,42.56),z-.04,z+.79,g.OAK,g.COL)
    # Верхние торцы у извести, нижние вынесены за карниз цоколя с учётом наклона.
    for j,top in enumerate((1.417,1.56,1.39,1.85,1.488)):
        x=-8.035+.214*j
        first=(x,41.897+.042*j,z-.032)
        second=(x-.065+.031*j,42.982,top)
        g.bar(first,second,.181,g.BOARD if j!=2 else g.OAK,g.NEAR,.042)
        timber=g.OUT[g.asset][-1][0].vertices
        timber[:,1]+=43.-timber[:,1].max()
        timber[:,2]+=float(s.court(first[:2]))-timber[:,2].min()-.012
        assert np.min(timber[:,2])<=s.court(first[:2])
        assert abs(timber[:,1].max()-43.)<1.e-6
        for low,high in zip(timber[:4],timber[4:]):
            at_belt=low+(high-low)*((.97-low[2])/(high[2]-low[2]))
            assert at_belt[1]<42.767
    g.prism(s.rect(-8.242,41.82,-7.045,42.98),z-.04,1.36,g.BOARD,g.COL)
    gravel(rng,-1.605,42.155,1.504,.592,86)
    gravel(rng,-7.577,42.548,1.334,.56,55)
    # Вытоптанная площадка. На дальнем краю камень уже ушёл в землю.
    for j in range(5):
        edge=-5.869+.107*(j%2)
        while edge<-3.529:
            width=rng.uniform(.31,.59)
            x=edge+width*.5
            edge+=width
            y=42.184-.352*j+rng.uniform(-.021,.021)
            rough_block(x,y,float(s.court((x,y)))-.134,width-.021,
                        rng.uniform(.306,.339),.168-.008*j+rng.uniform(-.007,.007),rng,bevel=.062)


def gravel(rng,x,y,dx,dy,count):
    for j in range(count):
        a,b=rng.uniform(-1,1,2)*[dx,dy]+[x,y]
        z=float(s.court((a,b)))
        r=.021+.108*rng.random()**3
        t=rng.random()*pi
        pts=[(a+r*cos(t+k*pi*.4),b+r*sin(t+k*pi*.4)*.767,z-.019) for k in range(5)]
        g.make(f.mesh,g.STONE if j%3==0 else g.CUT,pts+[(a+.36*r,b+.12*r,z+.403*r)],
               [[0,1,2,3,4]]+[[k,(k+1)%5,5] for k in range(5)],lods=g.NEAR)


def keep():
    """Клиновидные камни нижних рядов Bergfried, лёгкое уширение к земле."""
    rng=np.random.default_rng(1250)
    x,y=s.BERG
    for j in range(7):
        n=35+2*(j%3)
        cuts=np.linspace(0,2*pi,n+1)+.076*j
        cuts[1:-1]+=rng.uniform(-.028,.028,n-1)
        z=-.257+j*.383
        for a,b in zip(cuts,cuts[1:]):
            # Отклонения граней от радиуса и просветы, обращённые к стене.
            r=5.065-.009*j+rng.uniform(-.019,.021)
            def p(t,d):
                return (x+d*cos(t),y+d*sin(t))
            edge=[p(a+.002,4.86),p(b-.002,4.86),p(b-.002,r-.04),p(b-.009,r),
                  p(a+.008,r),p(a+.002,r-.039)]
            g.prism(edge,z,z+.37+rng.uniform(-.004,.004),g.CUT,g.NEAR)
    for k in range(13):
        t=k*pi/6.5
        gravel(rng,x+5.23*cos(t),y+5.23*sin(t),.48,.46,15)


def mark(cell, centre, u, v):
    """Односторонняя накладка из MAT_Sign. Центр задан на 2–3 мм выше основы."""
    p=np.asarray(centre)
    u,v=np.asarray(u)*.5,np.asarray(v)*.5
    verts=np.array([p-u-v,p+u-v,p+u+v,p-u+v])
    g.put(f.Piece("mark",str(cell),"Sign",verts,[[0,1,2,3]],p),"Sign",g.NEAR)


def traces():
    for k,x,z,w,h in ((8,-7.41,1.26,.78,.63),(10,-8.12,2.77,.57,.45),
                      (9,-6.45,2.22,.39,1.16),(13,-5.084,3.8,.47,.63),
                      (13,-3.917,3.762,.35,.594),(8,-.72,1.134,.58,.45)):
        mark(k,(x,42.9975,z),(w,0,0),(0,0,h))
    for k,x,y,w,h in ((14,-6.314,42.286,1.44,.47),(14,-1.31,41.924,1.33,.81),
                      (14,-2.729,41.484,.714,.33),(15,1.553,15.77,.164,.182),
                      (15,1.293,15.036,.14,.192)):
        mark(k,(x,y,float(s.court((x,y)))+.0028),(w,0,0),(0,h,-.006*h))
    # Кустики с карты общего атласа только под кромкой стены, за пределами прохода.
    for j,x in enumerate((-8.63,-8.1,-7.88,-6.639,-.345,-.15)):
        y=42.57+.134*cos(j*2.59)
        h=.237+.09*sin(j*3.89)
        for t in (0.,.98):
            mark(11,(x,y,float(s.court((x,y)))+.348*h),
                 (.42*cos(t),.42*sin(t),0),(.025,-.054,h))
