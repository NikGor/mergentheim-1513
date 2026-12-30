"""Ломаная ограда с дубовым ходом. Размеры от наружной кромки, в метрах."""
import numpy as np
from chapel_form import Sketch,at,unit
from core_wall import Panel
import shapely as sh

FLOOR=4.72
LOW,HIGH=2.10,8.70
LAND=10.16
STAIRS=24
EDGE,OUT=2.32,3.68


def lines(p,width):
    s,t,u=p[:3]
    es,et=unit(t-s),unit(u-t)
    ns,nt=es[::-1]*[-1,1],et[::-1]*[-1,1]
    def cross(x,d,y,e):
        return x+d*np.linalg.solve(np.stack([d,-e],axis=1),y-x)[0]
    return np.array([cross(s+ns*width,es,s,p[4]-s),cross(t+ns*width,es,t+nt*width,et),
                     cross(u+nt*width,et,u,p[3]-u)])


class Coping(Sketch):
    def __init__(self,m):
        self.m=m
        self.parts={"Curtain":[]}

    def face(self,key,loop):
        if key=="Curtain":
            super().face(key,loop)
            return
        mat="Limestone" if key=="CurtainCap" else "Rubble"
        self.m.add(mat,loop,[list(range(len(loop)))],"012","skin/walk")

    def facet(self,key,a,b,h,holes=(),ridge=None,base=-7.5):
        for lod in "012":
            panel=Panel(self.m,a,b,1,lod)
            panel.face("Lime",sh.box(0,base,panel.length,h),0,"lime")


def stair(m,xy):
    rise=FLOOR/STAIRS
    tread=(HIGH-LOW)/STAIRS
    def top(x):
        return (x-LOW)*FLOOR/(HIGH-LOW)
    # Две наклонные тетивы с вертикальным верхним запилом.
    def plank(profile,y,Y,lod="01",mat="Oak_Old"):
        def side(t):
            return [at(xy(x,t),z) for x,z in profile]
        m.loft(mat,side(y),side(Y),lod)
    slope=[(LOW,0),(HIGH,FLOOR),(HIGH,FLOOR-.31),(LOW,-.31)]
    plank(slope,EDGE,OUT,"2")
    # Общая оболочка марша с площадкой. Вертикальный торец отдельного
    # параллелепипеда цепляет нос капсулы в последней ступени Godot.
    plank([(LOW,0),(HIGH,FLOOR),(LAND,FLOOR),(LAND,4.51),
           (HIGH,4.51),(LOW,-.21)],EDGE,OUT,"3")
    for x in (EDGE+.092,OUT-.091):
        plank([(LOW-.14,.131),(HIGH,FLOOR+.231),(HIGH,FLOOR-.14),(LOW+.07,-.086),
               (LOW-.14,-.086)],x-.091,x+.091)
        m.beam("Oak_Old",at(xy(LOW,x),1.054),at(xy(HIGH,x),FLOOR+1.054),.127,.106,"012")
        for a in np.linspace(LOW,HIGH,5):
            m.beam("Oak_Old",at(xy(a,x),top(a)+.11),at(xy(a,x),top(a)+1.053),.127,.127,"01")
        # Непроходимая узкая щека по перилам. Под лестницей можно пройти.
        plank([(LOW,0),(HIGH,FLOOR),(HIGH,FLOOR+1.068),(LOW,1.068)],x-.061,x+.061,"3")
    for i in range(STAIRS):
        x=LOW+tread*i
        z=(i+1)*rise
        plank([(x-.024,z-.084),(x-.024,z),(x+tread,z),(x+tread,z-.084)],
              EDGE+.151,OUT-.151,"01","Board")
    for x in (HIGH+.109,LAND-.09):
        # Стойки под площадкой. Нижние пятки на собственных камнях.
        y=OUT-.116
        stone=[xy(x+a,y+b) for a,b in [(-.185,-.184),(.185,-.184),(.185,.184),(-.185,.184)]]
        m.prism("Limestone",stone,-.09,.21,"01")
        m.beam("Oak_Old",at(xy(x,y),.21),at(xy(x,y),4.404),.209,.208,"01")
        m.beam("Oak_Old",at(xy(x,y-.10),3.493),at(xy(x,y-.964),4.41),.168,.168,"01")
        m.beam("Oak_Old",at(xy(x,1.538),4.515),at(xy(x,OUT+.05),4.515),.213,.236,"01")
        m.prism("Rubble",stone,-.07,4.72,"3")
    # Две встречные подбалки на лицевой стороне площадки.
    for sign,x in [(1,HIGH+.109),(-1,LAND-.09)]:
        a=xy(x,OUT-.116)
        b=xy(x+sign*.564,OUT-.116)
        m.beam("Oak_Old",at(a,3.54),at(b,4.403),.143,.164,"01")
    m.beam("Oak_Old",at(xy(HIGH,OUT-.116),4.377),at(xy(LAND,OUT-.116),4.377),.219,.168,"01")
    for y,Y in zip(np.linspace(EDGE,OUT,8),np.linspace(EDGE,OUT,8)[1:]):
        m.prism("Board",[xy(HIGH,y),xy(LAND,y),xy(LAND,Y-.006),xy(HIGH,Y-.006)],4.633,FLOOR,"01")
    m.prism("Board",[xy(HIGH,EDGE),xy(LAND,EDGE),xy(LAND,OUT),xy(HIGH,OUT)],4.51,FLOOR,"2")


def rails(m,a,b,interval):
    # Стойки в выпусках балок, верхняя и промежуточная связи.
    n=round(np.linalg.norm(b-a)/interval)
    n=max(n,1)
    # Раскосы удерживают ограждение около изгиба и с обоих торцов.
    stations=np.linspace(a,b,n+1)
    if n>=2:
        for i,k in ((0,1),(-1,-2)):
            m.beam("Oak_Old",at(stations[i],4.754),at(stations[k],5.627),.108,.116,"01")
    for pt in stations:
        m.beam("Oak_Old",at(pt,4.483),at(pt,5.699),.142,.142,"01")
    m.beam("Oak_Old",at(a,5.754),at(b,5.754),.179,.113,"012")
    m.beam("Oak_Old",at(a,5.14),at(b,5.14),.089,.121,"01")
    m.beam("Oak_Old",at(a,5.252),at(b,5.252),.143,1.064,"3")
    for pt in np.linspace(a,b,n+1)[::2]:
        m.beam("Oak_Old",at(pt,4.427),at(pt,5.702),.154,.154,"2")


def curtain(m,p):
    Coping(m).curtain(p)
    base=lines(p,1.87)
    guard=lines(p,.62)
    edge=lines(p,EDGE)
    rail=lines(p,EDGE-.079)
    m.prism("Rubble",[*p[:3],*base[::-1]],-7.5,4.43,"3")
    m.prism("Rubble",[*p[:3],*guard[::-1]],4.43,6.64,"3")
    m.prism("Board",[*guard,*edge[::-1]],4.43,FLOOR,"3")
    for i in (0,1):
        j=i+1
        tangent=unit(p[j]-p[i])
        normal=tangent[::-1]*[-1,1]
        def xy(x,y):
            return p[i]+x*tangent+y*normal
        # Горизонтальная постель под тетивами между выпусками балок.
        m.add("Rubble",[at(q,4.43) for q in (p[i],p[j],base[j],base[i])],
              [[0,1,2,3]],"012","skin/walk")
        for lod in "012":
            for a,b in ((p[i],p[j]),(base[j],base[i])):
                side=Panel(m,a,b,1,lod)
                side.finish(sh.box(0,-7.5,side.length,4.43 if (b-a)@tangent<0 else 4.72),
                            1.91 if (b-a)@tangent>0 else 1.21,458+i+int(side.length*10))
        # Поперечные балки в гнёздах. Консоли на внешних выпусках.
        left,right=[(r-p[i])@tangent for r in rail[i:j+1]]
        spans=[(left+.097,right-.111)]
        if i==1:
            spans=[(left+.12,HIGH),(LAND,right-.122)]
        for l,r in spans:
            n=max(1,round((r-l)/1.66))
            for ix,x in enumerate(np.linspace(l,r,n+1)):
                if ix==0 or ix==n:
                    inner=np.clip(x,(guard[i]-p[i])@tangent+.144,(guard[j]-p[i])@tangent-.144)
                else:
                    inner=x
                m.beam("Oak_Old",at(xy(inner,.619),4.535),at(xy(x,EDGE+.056),4.535),.202,.202,"01")
                m.beam("Oak_Old",at(xy(x,1.79),3.766),at(xy(x,2.246),4.448),.162,.174,"01")
                m.beam("Iron",at(xy(x,2.339),4.515),at(xy(x,2.409),4.515),.048,.052,"0")
            rails(m,xy(l,EDGE-.079),xy(r,EDGE-.079),1.66)
        if i==0:
            for z,width,depth in [(5.754,.179,.113),(5.14,.089,.121)]:
                m.beam("Oak_Old",at(rail[1]-.111*tangent,z),at(rail[1]+.12*unit(p[2]-p[1]),z),width,depth,"01")
        for k in range(9):
            y=.62+k*(EDGE-.62)/9
            a,b=lines(p,y)[i:j+1]
            c,d=lines(p,y+(EDGE-.62)/9-.006)[i:j+1]
            # Поперечные стыки над балками, кромка за последней опорой.
            for l,r in zip([0,.36,.71],[.36,.71,1]):
                m.prism("Board",[a+(b-a)*l,a+(b-a)*r,c+(d-c)*r,c+(d-c)*l],4.636,FLOOR,"0")
        m.prism("Board",[guard[i],guard[j],edge[j],edge[i]],4.55,FLOOR,"12")
        m.beam("Oak_Old",at(edge[i],4.496),at(edge[j],4.496),.145,.241,"01")
        if i==1:
            stair(m,xy)
            rails(m,xy(HIGH,OUT-.091),xy(LAND-.079,OUT-.091),1.7)
            rails(m,xy(LAND-.079,OUT-.091),xy(LAND-.079,EDGE-.079),1.7)
