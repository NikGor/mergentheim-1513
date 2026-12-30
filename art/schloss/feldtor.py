"""Восточная ограда замка, D43. Башенка у Burggassentor и выход к лугу."""
from pathlib import Path
import json
import sys
import numpy as np
import shapely as sh
from core_wall import Panel
from feldmauer import section,WALLS
from northwest import Tower,circle,erosion,spire
from east_wear import HINGE,EAVE,EAST_RADIUS as R,EAST_FLOOR,LIGHTS

HERE=Path(__file__).resolve().parent
HEIGHT=10.
AXIS=np.array([50.,-35.])/np.hypot(50.,35.)
PLACE=np.array([248.,58.499992])+5.2*AXIS
FIELD=np.array([-AXIS[1],AXIS[0]])
SPRING=2.65
CLEAR=1.80
JAMB=2.11
RIDGE=8.35
EAVES=5.36
IDS=("schloss_ostturm","schloss-east","schloss-footbridge",*WALLS)


def old_wash(x,z,w,h,phase):
    # Небольшие отслоения по направлению постельных швов, растянутые
    # вширь. Оба слоя делят один контур без наложения граней.
    a=np.linspace(0,2*np.pi,73)[:-1]
    r=1.+.096*np.sin(7*a+phase)+.065*np.cos(5*a)+.048*np.cos(13*a-phase)+.037*np.sin(27*a)
    return sh.Polygon(np.column_stack((x+w*r*np.cos(a),z+h*r*np.sin(a)+.11*np.sin(3*a))))


class GatePanel(Panel):
    def face(self,mat,poly,depth,kind=""):
        if mat!="Lime" or kind!="lime" or self.lod=="2":
            return super().face(mat,poly,depth,kind)
        # След предыдущей побелки с разных сторон ворот на разной высоте.
        if self.sign<0:
            old=old_wash(6.51,1.46,.81,.65,1.3)
        else:
            old=old_wash(.16,1.78,.53,.683,4.52)|old_wash(.52,1.41,.418,.559,1.23)
        if self.lod=="1":
            old=old.simplify(.063)
        super().face(mat,poly&old,depth,"wash")
        step=.125 if self.lod=="0" else .323
        # Нужны точки у конца свеса и под двумя щелями для разных потёков.
        if poly.is_empty:
            return
        a,b,c,d=poly.bounds
        xx=np.arange(a,c+step,step)
        zz=np.arange(b,d+step*1.72,step*1.72)
        cells=sh.box(xx[:-1],zz[:-1,None],xx[1:],zz[1:,None]).ravel()
        super().face(mat,sh.intersection(poly-old,cells),depth,kind)


class EastTower(Tower):
    def project(self,pts,depth):
        s,z=np.asarray(pts).T
        a=s/R
        return np.column_stack(((R-depth)*np.sin(a),R-(R-depth)*np.cos(a),z))

    def wicket(self,u):
        # С двора одна запертая дверь. Камень перемычки сидит в обеих щеках.
        z=-.091
        a,b=u-.481,u+.481
        if self.lod=="2":
            self.face("Dark",sh.box(a,z,b,1.86),0)
            return sh.box(a,z,b,1.86)
        for t in (a-.15,b):
            self.block("Limestone",t,z-.19,t+.15,1.86,-.042,.4)
        # Длинная притолока по хорде. Средняя точка остаётся перед
        # наружной дугой стены, в пяте у порога есть собственная постель.
        Panel.block(self,"Limestone",a-.15,1.86,b+.15,2.1,-.106,.4)
        Panel.block(self,"Limestone",a-.16,z-.21,b+.16,z,-.189,.41)
        self.block("Dark",a,z,b,1.86,.28,.31)
        xx=np.linspace(a,b,7)
        for i,(x,y) in enumerate(zip(xx,xx[1:])):
            self.block("Board",x+.005,z+.022,y-.005,1.846,.208+.004*np.cos(2.27*i),.282)
        for h in (.18,1.47):
            for x,y in zip(xx[:-2],xx[1:-1]):
                self.block("Iron",x,h,y,h+.057,.19,.218)
        self.block("Iron",b-.22,.67,b-.06,.85,.187,.219)
        if self.lod=="0":
            # Обойма поворачивается вокруг штыря, уходящего в косяк.
            for h in (.18,1.47):
                self.block("Iron",a-.062,h-.026,a+.057,h+.085,.17,.222)
                self.block("Iron",a-.031,h-.056,a+.026,h+.11,.133,.206)
                for x in xx[1:-2]:
                    self.block("Iron",x+.051,h+.016,x+.075,h+.04,.176,.198)
            def ring(t):
                return self.project([(b-.141+.072*np.cos(t),.686+.083*np.sin(t))],.152)[0]
            angles=np.linspace(0,2*np.pi,13)
            for l,r in zip(angles,angles[1:]):
                self.m.beam("Iron",ring(l),ring(r),.018,.018,"0")
            self.block("Iron",b-.166,.747,b-.124,.789,.129,.226)
        return sh.box(a-.15,z-.19,b+.15,2.1)

    def drum(self):
        length=2*np.pi*R
        field=sh.box(-length/2,-7.5,length/2,EAVE-.065)
        for s,d,w,h,kind in LIGHTS:
            field-=self.window(s,EAVE-d,w,h,kind)
        field-=self.wicket(-8.98)
        loss=erosion(length,2.65,1493,self.lod,[(-2.01,5.08,.76),(1.72,3.06,1.13),
                                               (6.51,7.89,.5),(-7.12,3.49,.86)])
        old=old_wash(-1.61,4.91,1.39,.87,2.4)|old_wash(2.84,8.35,.73,.451,.9)
        old|=old_wash(-8.57,2.64,.95,.416,1.6)
        self.shell(field,loss,{"0":104,"1":56,"2":24}[self.lod],R,EAVE,"ost",
                   old.simplify(.066) if self.lod=="1" else old)


def tower(m):
    at=PLACE+FIELD*R
    assert abs(m.GROUND.height(at)-EAST_FLOOR)<.001
    m.frame(IDS[0],"SchlossEastTower","tower",[],at,-FIELD,EAST_FLOOR,
            house_tone=.61,oak_finish="silver_grey",landmark=True)
    for lod in "012":
        EastTower(m,lod).drum()
        spire(m,lod,R,EAVE,HEIGHT)
    # Существующее прясло AueRain входит в башню целиком. Под дверью
    # пропускаем траву и оставляем место для подхода со двора.
    rng=np.random.default_rng(1496)
    points=[]
    for a in rng.uniform(-np.pi,np.pi,186):
        if abs(a*R+8.98)<.87 or abs(np.cos(a))<.227:
            continue
        r=R+.015+rng.exponential(.325)
        points.append((r*np.sin(a),R-r*np.cos(a)))
    verge(m,points,1432)
    k=EAVE+HEIGHT
    m.prism("Iron",[(0,k+.478),(.78,k+.442),(.52,k+.303),(.73,k+.174),(0,k+.212)],
            R-.015,R+.015,"01",axis=1)
    m.prism("Rubble",circle(R,48,0,[0.,R])[:,:2],-7.5,EAVE,"3")


def archway(m,y,side,lod):
    # Возврат арки прячется за пятой, пяты доходят до цоколя.
    wall=GatePanel(m,np.array([-3.4,y]),np.array([3.4,y]),side,lod)
    count=20 if lod!="2" else 12
    curve=m.arch(JAMB,SPRING,JAMB,count)+[3.4,0.]
    face=sh.box(0.,-2.,6.8,EAVES)-sh.Polygon([(3.4-JAMB,-3.),(3.4+JAMB,-3.),*curve])
    for s in (-1,1):
        face-=wall.window(3.4+s*1.72,4.52,.234,.547,"slit")
    wall.finish(face,1.32,1470+side)
    # Кольцо с перевязью швов, каждый клин получает свою фаску на внутренней дуге.
    def wedge(a,b,front,radius,slant):
        # Утопленный постельный шов с узкой фаской к лицу камня.
        def profile(t,bevel):
            pairs=[(CLEAR,.52),(CLEAR,front+slant+bevel),(CLEAR+slant,front+bevel),
                   (radius,front+bevel),(radius,.52)]
            return [[r*np.cos(t),y+depth*side,SPRING+r*np.sin(t)] for r,depth in pairs]
        if lod!="0":
            m.loft("Limestone",profile(a,0),profile(b,0),lod)
            return
        rings=[profile(a,.023),profile(a+.006,0),profile(b-.006,0),profile(b,.023)]
        sides=[[k+j,k+(j+1)%5,k+(j+1)%5+5,k+j+5] for k in (0,5,10) for j in range(5)]
        m.add("Limestone",np.vstack(rings),[list(range(5)),*sides,list(range(15,20))],lod)
    aa=np.linspace(0,np.pi,count+1)
    for i,(a,b) in enumerate(zip(aa,aa[1:])):
        key=i in (count//2-1,count//2)
        front=-.048-.016*np.cos(1.89*i)-.032*key
        wedge(a,b,front,JAMB+.006,.041)
    for d in (-1,1):
        def post(bottom,top,front):
            def course(z):
                return [[d*x,y+side*t,z] for x,t in ((CLEAR,.52),(CLEAR,front+.039),
                        (CLEAR+.039,front),(JAMB+.009,front),(JAMB+.009,.52))]
            if lod=="0":
                face=np.array(course(bottom))
                foot=face.copy()
                foot[1:4,1]+=side*.022
                rings=[foot,face+[0,0,.013],face+[0,0,top-bottom-.013],foot+[0,0,top-bottom]]
                sides=[[k+j,k+(j+1)%5,k+(j+1)%5+5,k+j+5] for k in (0,5,10) for j in range(5)]
                m.add("Limestone",np.vstack(rings),[list(range(5)),*sides,list(range(15,20))],lod)
            else:
                m.loft("Limestone",course(bottom),course(top),lod)
        joints=[-.77,.28,.72,1.151,1.53,1.99,2.456,SPRING] if lod=="0" else [-.77,SPRING]
        for j,(a,b) in enumerate(zip(joints,joints[1:])):
            post(a,b,-.064-.018*np.sin(1.33*j+d))
        if lod=="0":
            wall.block("Limestone",3.4+d*1.98-.199,2.487,3.4+d*1.98+.199,2.632,-.114,.355)
    # Внутренние грани стены над проходом. Ниши продолжаются до балок перекрытия.
    back=Panel(m,np.array([-3.4,y+.52*side]),np.array([3.4,y+.52*side]),-side,lod)
    back.face("Rubble",sh.box(1.25,SPRING,5.55,4.85)-sh.Polygon(
        [(3.4-JAMB,SPRING),(3.4+JAMB,SPRING),*curve[1:-1]]),0.)


def leaf(m,sign,lod):
    # В открытом положении торцы смотрят во двор. В закрытом обе
    # створки заходят за каменную четверть полевой арки.
    name="right" if sign>0 else "left"
    axis,sill=HINGE
    def point(dx,t,z):
        return [sign*(axis+dx),sill-t,z]
    def height(t):
        return SPRING+np.sqrt(max(0,1.874**2-(axis-t)**2))
    def panel(mat,a,b,depth,back):
        profile=[(sill-a,.055),(sill-b,.055),
                 *((sill-t,height(t)) for t in np.linspace(b,a,max(2,round(16*(b-a)))))]
        m.prism(mat,profile,sign*(axis+depth),sign*(axis+back),lod,axis=0,tag=name)
    panel("Dark" if lod=="0" else "Board",.019,1.911,.022,.053)
    if lod=="2":
        return
    cuts=np.linspace(.016,1.911,11 if sign>0 else 10)
    if lod=="0":
        for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
            # Срезанные кромки, под ними тёмная внутренняя обшивка.
            # Торец каждой доски идёт по собственной хорде арки.
            front=-.041+.006*np.cos(i*2.7)
            def plank(top):
                points=[]
                for dx,t in ((.023,a+.004),(front+.009,a+.004),(front,a+.013),
                             (front,b-.013),(front+.009,b-.004),(.023,b-.004)):
                    z=height(t) if top else .053+.008*np.sin(3.12*i+sign)
                    points.append(point(dx,t,z))
                return points
            m.loft("Board",plank(False),plank(True),lod,name)
    def rod(mat,a,b,w,h,c=0):
        m.beam(mat,point(*a),point(*b),w,h,lod,c,name)
    for h in (.38,1.44,2.447):
        rod("Oak_Old",(.094,.032,h),(.094,1.885,h),.09,.168,.013)
        x=-.046 if lod=="0" else .013
        rod("Iron",(x,-.011,h),(x,1.546,h),.027,.076)
        if lod=="0":
            for dz in (-.058,.058):
                rod("Iron",(x-.008,1.47,h),(x-.008,1.59,h+dz),.033,.034,.005)
        rod("Iron",(0.,0.,h-.128),(0.,0.,h+.147),.115,.115,.029)
        m.beam("Iron",[sign*1.95,sill,h-.103],[sign*2.24,sill,h-.103],.095,.071,lod)
        if lod=="0":
            for a,b in zip(cuts[:-3],cuts[1:-2]):
                t=(a+b)/2
                rod("Iron",(-.053,t,h),(-.081,t,h),.039,.039,.011)
    rod("Oak_Old",(.102,.58,2.5),(.102,1.82,3.98),.081,.143,.009)
    rod("Oak_Old",(.093,.22,.46),(.093,1.78,1.37),.082,.142,.009)
    rod("Oak_Old",(.093,.21,1.52),(.093,1.79,2.37),.082,.143,.009)
    if lod=="0":
        rod("Iron",(-.053,1.618,1.042),(-.053,1.864,1.042),.044,.234,.013)
        for u in (1.652,1.828):
            for h in (.963,1.121):
                rod("Iron",(-.072,u,h),(-.087,u,h),.034,.034,.009)
        for t in np.linspace(0,2*np.pi,13)[:-1]:
            def handle(a):
                return (-.096,1.74+.086*np.cos(a),.97+.1*np.sin(a))
            rod("Iron",handle(t),handle(t+np.pi/6),.022,.022)
        rod("Iron",(-.123,1.74,1.063),(-.046,1.74,1.063),.04,.04)


def roof(m,lod):
    # Конёк поперёк проезда. Оба щипца заканчиваются под скатом.
    for sign in (-1,1):
        p=Panel(m,np.array([sign*3.4,0]),np.array([sign*3.4,6]),sign,lod)
        poly=sh.Polygon([(0,-2),(6,-2),(6,EAVES),(3,RIDGE),(0,EAVES)])
        p.finish(poly,1.58,1510+sign)
        x=sign*3.4
        m.box("Rubble",x-.094,2.34,-.81,x+.094,3.667,4.87,lod)
        # Малый выпуск на кобылках. Толщина кромки идёт под плоскость покрытия.
        edge=3.+3.432*sign
        m.prism("Tile",[(3,RIDGE-.039),(edge,EAVES-.479),(edge,EAVES-.359),(3,RIDGE+.097)],
                -3.584,3.584,lod,axis=0)
        if lod=="2":
            continue
        m.beam("Oak_Old",[-3.57,edge-.061*sign,EAVES-.496],[3.57,edge-.061*sign,EAVES-.496],
               .138,.115,lod,.011)
        for x in np.linspace(-3.469,3.469,13):
            m.beam("Oak_Old",[x,edge-.076*sign,EAVES-.497],[x,3,RIDGE-.161],.137,.172,lod,.014)
        if lod=="0":
            for i in range(1,17):
                d=i*3.432/17
                y=3+sign*d
                z=RIDGE+.097-d*(RIDGE-EAVES+.456)/3.432
                m.prism("Tile",[(y,z-.009),(y,z+.024),(y-sign*.072,z+.075)],
                        -3.586,3.586,lod,axis=0)
    if lod!="2":
        for x,X in zip(np.linspace(-3.665,3.665,19),np.linspace(-3.665,3.665,19)[1:]):
            a=np.linspace(0,np.pi,7)
            m.prism("Tile",np.array([3+.172*np.cos(a),RIDGE+.008+.164*np.sin(a)]).T,
                    x,X-.004,lod,axis=0)


def shoulders(m):
    # Возвраты у нижних ворот идут по двум разным направлениям L60.
    # Камни перевязки охватывают начало обоих прясел.
    for sign,key in ((-1,"schlossmauer"),(1,"schlossmauer-ost-sued")):
        path=m.local(m.C[key]["path"])
        start,tip=path[-2:][::-1] if sign<0 else path[:2]
        u=m.unit(tip-start)
        normal=np.array([-u[1],u[0]])
        def block(mat,a,b,w,z,h,lod):
            corners=[start+u*s+normal*d for s,d in ((a,-w),(a,w),(b,w),(b,-w))]
            m.prism(mat,corners,z,h,lod)
        for j in range(12):
            # Крупные камни перевязки и выступающее основание под пятой крыши.
            face=.828 if j<2 else .742
            z=.429*j-.151
            block("Limestone",-.088,.502+.155*(j%2),face,z,z+.426,"01")
        block("Limestone",-.112,.732,.838,4.918,5.16,"01")
    rng=np.random.default_rng(1512)
    verge(m,[(sign*rng.uniform(2.14,3.82),y+rng.normal(0.,.224))
             for sign in (-1.,1.) for y in (-.16,6.18) for _ in range(28)],1440)


def pavement(m,h):
    # Занижение колей между двумя каменными порогами. Пол следует
    # рельефу и едва выступает над общей границей двора и серой земли.
    def point(x,y):
        z=m.GROUND.height(m.origin+np.array([x,y])@m.basis)-h
        wheel=np.exp(-((abs(x)-.762-.022*np.sin(y))/.158)**2)
        return [x,y,z+.016-.009*wheel]
    for lod,n in (("0",24),("1",6),("2",1)):
        xx=np.linspace(-2.154,2.154,n+1)
        yy=np.linspace(-.073,5.999,n+1)
        grid=[point(x,y) for y in yy for x in xx]
        quads=[[j,j+1,j+n+2,j+n+1] for j in range(n*(n+1)) if j%(n+1)<n]
        m.add("Cobble" if lod!="2" else "Rubble",grid,quads,lod,"skin/ford")
    xx=np.linspace(-1.834,1.834,8)
    for y in (-.088,5.832):
        for l,r in zip(xx,xx[1:]):
            face=np.array([point(l+.003,y),point(r-.003,y),point(r-.003,y+.148),point(l+.003,y+.148)])
            m.loft("Limestone",face-[0,0,.079],face+[0,0,.009],"01")


def approach(m,h):
    # За последней доской следы колёс сходят на нет у начала
    # согласованного просёлка. Дальнейшую линию проводит мастер плана.
    rng=np.random.default_rng(1492)
    def soil(x,y):
        return m.GROUND.height(m.origin+np.array([x,y])@m.basis)-h
    def track(y):
        return -.018*(y-23.)**2+.031*np.sin(y*2.39)
    for sign in (-1,1):
        for lod,rows in (("0",59),("1",20)):
            grid=[]
            for i,y in enumerate(np.linspace(22.983,27.04,rows)):
                x0=sign*.79+track(y)
                width=.223+.041*np.cos(y*4.8+sign)+rng.uniform(-.041,.033)
                for u in (-1.,-.74,-.45,0.,.45,.74,1.):
                    x=x0+u*width
                    fade=(i/(rows-1))**2
                    z=soil(x,y)+.013-.019*abs(u)**3-fade*.021+rng.uniform(-.004,.003)
                    grid.append([x,y,z])
            faces=[[j,j+1,j+8,j+7] for j in range(len(grid)-7) if j%7!=6]
            m.add("Earth",grid,faces,lod,"skin/track")
        grass=[]
        for i in range(89):
            y=rng.uniform(23.01,27.09)
            x=track(y)+sign*.79+rng.choice([-1.,1.])*rng.uniform(.147,.423)
            if i%3:
                grass.append((x,y))
            else:
                r=rng.uniform(.016,.052)
                z=soil(x,y)
                a=np.arange(5)*np.pi*.4+np.sin(i)
                ring=np.column_stack((x+r*np.cos(a),y+r*.78*np.sin(a),np.full(5,z-.016)))
                m.loft("Rubble",ring,ring+[r*.18,r*.16,.023+r*.34],"0")
        verge(m,grass,1490+sign,scale=.38)
    # Две неглубокие подпорные плашки замыкают торец прогона.
    for sign in (-1.,1.):
        x=sign*1.056
        m.beam("Oak_Old",[x-1.051,23.084,LEVELS[-1]-.063],
               [x+1.051,23.084,LEVELS[-1]-.063],.174,.162,"01",.014)


def gate(m):
    a,b=np.array(m.C[IDS[1]]["axis"])
    h=m.GROUND.height(a)
    m.frame(IDS[1],"SchlossFieldGate","gate",[IDS[1]],a,b-a,h,house_tone=.65,oak_finish="silver_grey")
    for lod in "012":
        for sign in (-1,1):
            archway(m,3-3*sign,sign,lod)
            leaf(m,sign,lod)
            # Элементы за косяком. Кладка под деревянным перекрытием
            # обрывается у гнезда петель только со стороны поля.
            x=sign*2.135
            p=Panel(m,np.array([x,.52]),np.array([x,5.48]),-sign,lod)
            p.finish(sh.box(0.,-1.,4.96,4.81),1.46,1513+sign)
            for y in (.52,5.48):
                m.box("Rubble",min(x,sign*JAMB)-.008,y-.033,-.68,
                      max(x,sign*JAMB)+.008,y+.033,4.792,lod)
            if lod!="2":
                m.beam("Oak_Old",[sign*2.08,.376,4.64],[sign*2.08,5.62,4.64],.204,.227,lod,.021)
        m.box("Oak_Old",-2.23,.41,4.783,2.23,5.62,4.94,lod)
        if lod!="2":
            for y in np.linspace(.70,5.29,8):
                m.beam("Oak_Old",[-2.25,y,4.682],[2.25,y,4.682],.197,.219,lod,.014)
        roof(m,lod)
    shoulders(m)
    pavement(m,h)
    for x,X in ((-3.4,-CLEAR),(CLEAR,3.4)):
        m.box("Rubble",x,0,-2.,X,6.,4.32,"3")
    m.box("Rubble",-3.4,0,4.32,3.4,6.,EAVES,"3")

# Пять пролётов. По концам площадки проступают из земляной подсыпки.
SUPPORTS=np.array([0.,5.8,9.55,13.3,17.,23.])
LEVELS=np.array([0.,.22,.29,.28,.19,-.088])


def level(y):
    return float(np.interp(y,SUPPORTS,LEVELS))


def planks(m,a,b,seed):
    # Ровный ход по неровным доскам. Край каждого пролёта опирается на насадку.
    rng=np.random.default_rng(seed)
    n=round((b-a)/.277)
    joints=np.linspace(a,b,n+1)
    joints[1:-1]+=rng.uniform(-.041,.041,n-1)
    for i,(l,r) in enumerate(zip(joints,joints[1:])):
        gap=rng.uniform(.003,.0056)
        l+=gap
        r-=gap
        left,right=rng.uniform(2.162,2.2,2)
        lift=rng.uniform(-.002,.004)
        h=rng.uniform(.094,.109)
        def end(x):
            return [(x,y,level(y)+lift+z) for y,z in
                    ((l,-h),(l,-.007),(l+.008,0),(r-.008,0),(r,-.007),(r,-h))]
        wood="Oak_Fresh" if (seed,i) in ((1501,6),(1501,7),(1504,12)) else "Board"
        m.loft(wood,end(-left),end(right),"0")
        p,q=level(l),level(r)
        m.prism("Board",[(l,p-.105),(l,p),(r,q),(r,q-.105)],-left,right,"1",axis=0)
        t=(l+r)/2
        for sign in (-1,1):
            x=sign*1.847+rng.uniform(-.02,.02)
            z=level(t)+lift
            m.beam("Iron",[x,t,z-.023],[x,t,z+.004],.039,.039,"0",.011)
    m.prism("Board",[(a,level(a)-.19),(a,level(a)),(b,level(b)),(b,level(b)-.19)],
            -2.2,2.2,"2",axis=0)


def crib(m,y):
    top=level(y)-.46
    # Две крайние опоры стоят на наклонной щеке рва.
    if y in (SUPPORTS[1],SUPPORTS[-2]):
        direction=1. if y==SUPPORTS[1] else -1.
        def shelf(z,breadth):
            toe=y+direction*(breadth-1.72)
            return [(-breadth,y-direction*.42,z),(breadth,y-direction*.42,z),
                    (breadth,toe,z),(-breadth,toe,z)]
        m.loft("Rubble",shelf(-3.55,2.672),shelf(top-.244,2.19),"0123")
        for x in np.linspace(-2.208,2.208,7)[:-1]:
            m.box("Limestone",x+.003,y-.49,top-.252,x+.735,y+.49,top-.023,"01")
    else:
        for x in (-1.815,0.,1.815):
            m.beam("Oak_Old",[x,y,-3.69],[x,y,top-.224],.294,.317,"01",.024)
            m.beam("Oak_Old",[x,y,-3.69],[x,y,top],.3,.32,"23")
            m.box("Iron",x-.159,y-.165,top-.52,x+.159,y+.165,top-.43,"0")
            for sign in (-1.,1.):
                m.beam("Oak_Old",[x,y+sign*.044,top-1.86],[x,y+sign*1.37,top+.128],.18,.208,"01",.012)
        for sign in (-1.,1.):
            m.beam("Oak_Old",[1.901*sign,y+.213,top-2.539],[0.,y+.213,top-.27],.148,.18,"01",.017)
        m.beam("Oak_Old",[-2.103,y,-2.83],[2.103,y,-2.83],.31,.255,"01",.021)
    m.beam("Oak_Old",[-2.212,y,top-.136],[2.212,y,top-.136],.39,.308,"01",.021)


def rail(m,x,a,b):
    # Стойки ставятся в боковины прогонов, на концах усиливаются укосинами.
    joints=np.linspace(a,b,round((b-a)/1.93)+1)
    for y in joints:
        if y==b and b!=23.:
            continue
        z=level(y)
        m.beam("Oak_Old",[x,y,z-.399],[x,y,z+1.015],.158,.17,"01",.015)
        m.beam("Oak_Old",[x*.827,y,z-.247],[x,y,z-.247],.173,.172,"01",.015)
        m.box("Iron",x-.086,y-.09,z+.78,x+.086,y+.09,z+.861,"0")
        if y==a or y==23.:
            m.box("Oak_Old",x-.08,y-.085,z-.33,x+.08,y+.085,z+.934,"2")
        if y in (0.,23.):
            u=y+(1 if y==0 else -1)*.92
            m.beam("Oak_Old",[x,y,z+.744],[x,u,level(u)-.06],.113,.124,"01",.011)
    for z in (.434,.956):
        m.beam("Oak_Old",[x,a,level(a)+z],[x,b,level(b)+z],.139,.143,"01",.016)
    m.beam("Oak_Old",[x,a,level(a)+.933],[x,b,level(b)+.933],.143,.164,"2")


def verge(m,points,seed,scale=1.):
    rng=np.random.default_rng(seed)
    for x,y in points:
        z=m.GROUND.height(m.origin+np.array([x,y])@m.basis)-m.ROWS[-1]["origin"][2]
        for j in range(3):
            a=rng.uniform(0.,np.pi)
            h=scale*rng.uniform(.23,.67)
            d=np.array([np.sin(a),np.cos(a),0.])*h*.26
            base=np.array([x,y,z-.041])+rng.uniform(-.084,.084,3)*[1.,1.,0.]
            top=base+[.086*np.cos(a),.02,h]
            cell=rng.choice([7,7,7,12,12,13,15])
            m.add("Foliage",[base-d,base+d,top+d,top-d],[[0,1,2,3]],"0",f"plant/{cell}")


def bridge(m):
    a,b=np.array(m.C[IDS[2]]["axis"])
    h=m.GROUND.height(a)+.005
    m.frame(IDS[2],"Feldbruecke","bridge",
            ["Feldbruecke","Rampe_Feldbruecke_A","Rampe_Feldbruecke_B"],a,b-a,h,
            end=[*b,h+LEVELS[-1]],house_tone=.58,oak_finish="silver_grey")
    for y in SUPPORTS[1:-1]:
        crib(m,y)
    for i,(l,r) in enumerate(zip(SUPPORTS,SUPPORTS[1:])):
        planks(m,l,r,1500+i)
        p,q=level(l),level(r)
        for x in np.linspace(-1.854,1.854,5):
            m.beam("Oak_Old",[x,l,p-.273],[x,r,q-.273],.278,.372,"01",.018)
        # Рампы сплошные под зазорами досок. Отдельная пара граней у перил.
        breaks=np.linspace(l,r,5) if i in (0,4) else (l,r)
        for a1,b1 in zip(breaks,breaks[1:]):
            m.prism("Board",[(a1,level(a1)-.34),(a1,level(a1)),(b1,level(b1)),(b1,level(b1)-.34)],
                    -2.2,2.2,"3",axis=0)
        for sign in (-1,1):
            rail(m,sign*2.096,l,r)
            m.prism("Oak_Old",[(l,p),(l,p+1.),(r,q+1.),(r,q)],2.*sign,2.196*sign,"3",axis=0)
    # Снять поперечный уклон с каждой бровки отдельно. Тот же сдвиг
    # для настила, прогонов, перил и коллизии. Вывести уклон к устою.
    xx=np.linspace(-2.2,2.2,17)
    near,far=[np.array([m.GROUND.height(p+x*m.basis[0])-m.GROUND.height(p)
                        for x in xx]) for p in (a,b)]
    for mat,points,faces,lods,tag in m.parts:
        v=np.array(points)
        x,y=v[:,:2].T
        v[:,2]+=np.interp(x,xx,near)*np.clip(1.-y/SUPPORTS[1],0.,1.)
        v[:,2]+=np.interp(x,xx,far)*np.clip((y-SUPPORTS[-2])/6.,0.,1.)
        points[:]=v.round(7).tolist()
    approach(m,h)
    rng=np.random.default_rng(1287)
    verge(m,[(sign*(2.22+rng.exponential(.42)),rng.uniform(a,b))
             for sign in (-1.,1.) for a,b in ((.04,5.33),(17.16,26.55)) for _ in range(85)],1476)


def build(m):
    known={r["id"]:r["status"] for r in json.loads((HERE/"city.json").read_text())["items"]}
    for construct in (tower,gate,bridge):
        construct(m)
        m.ROWS[-1]["status"]=known.get(m.ROWS[-1]["id"],"trial")
    for west in (True,False):
        section(m,west)
        m.ROWS[-1]["status"]=known.get(m.ROWS[-1]["id"],"trial")


if __name__=="__main__":
    import layout as m
    from castle_age import passport
    out=Path(sys.argv[1])
    build(m)
    data=json.loads((HERE/"city.json").read_text())
    known={item["id"]:item for item in data["items"]}
    for row in m.ROWS:
        passport(row)
        known[row["id"]]=row
    data["items"]=list(known.values())
    (out/"city.json").write_text(json.dumps(data,indent=2)+"\n")
    (out/"geometry.json").write_text(json.dumps(m.GEOM,separators=(",",":")))

