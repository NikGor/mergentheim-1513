"""Июльское утро на рынке. Мелочь каждого места собрана вместе для трёх LOD."""
import sys
import json
from pathlib import Path
from math import sin, cos, pi, tau, floor
from random import Random
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from game_mesh import asset, OAK, STRAW, CLAY, BRASS, ROPE, IRON, CLOTH, COLORS
from parts import ry, rz, loft
from handwerk import counter, weather, timber, BOTH, FRONT, dyed

EARTH='MAT_Earth'
GREEN='MAT_Grass'
COLORS[EARTH]='847158'


def ground(m,x,y):
    # Blender Y направлена противоположно Z в городе.
    u,v=x*10,-y*10
    i,j=floor(u),floor(v)
    return sum(m.heights[f'{a},{b}']*(1-abs(u-a))*(1-abs(v-b))
               for a in (i,i+1) for b in (j,j+1))


def litter(m,seed):
    """Щепа и солома по контуру из strassen/markt/paving.py."""
    rng=Random(seed)
    for j in range(63):
        a=rng.uniform(0,tau)
        x,y=rng.uniform(-1.28,1.28),rng.uniform(-1.23,.7)
        chip=j%4==0
        length=rng.uniform(.058,.222)
        w=rng.uniform(.005,.011)*(2.6 if chip else 1)
        ring=[]
        for r,t in ((-.45,0),(.55,0),(.49,.49),(-.37,1)):
            u=x+length*r*cos(a)-w*t*sin(a)
            v=y+length*r*sin(a)+w*t*cos(a)
            ring.append((u,v,ground(m,u,v)+.004))
        m.add((ring,[(0,1,2,3)]),OAK if chip else STRAW,0,wet=.16,tone=1.13)


def pots(m):
    # Подстилка по высоте земли. По краям обтрёпанные концы утка.
    rings=[]
    for i in range(11):
        x=-.93+.186*i
        path=[]
        for j in range(7):
            y=-.551+.182*j+.014*sin(i*3)
            path.append((x,y,ground(m,x,y)+.016+.006*cos(4*i+j)))
        rings.append(path+[(u,v,h-.024) for u,v,h in path[::-1]])
    if m.lod==2:
        m.box((0,0,.006),(1.85,1.11,.041),CLOTH)
    else:
        m.add(loft(rings),CLOTH,1,soot=.18)
    if not m.lod:
        for i in range(48):
            x=-.91+.038*i
            m.bar((x,-.519,.008),(x+.012*sin(i),-.606+.021*sin(i*3),.007),.004,STRAW,4)
        litter(m,9)
    # Гончарный круг. Дробные высоты, радиус брюха, доля горла.
    for i,(x,y,r,h,neck) in enumerate([(-.63,.213,.219,.434,.66),(-.084,.21,.239,.49,.59),
                                      (.512,.24,.207,.335,.81),(-.688,-.24,.177,.155,1),
                                      (-.286,-.23,.158,.24,.79),(.128,-.23,.171,.361,.42),
                                      (.439,-.23,.146,.297,.63)]):
        jug=i in (1,5,6)
        mat='MAT_Lime' if i in (0,2,4) and m.lod<2 else CLAY
        angle=rz(-.46 if i==1 else .27)
        origin=Vector((x,y,ground(m,x,y)+.019))
        if i==6:
            angle=rz(-.38)@ry(pi/2)
            origin.z+=r
        if i==2 and m.lod<2:
            for a in (0,tau/3,-tau/3):
                m.bar(origin+Vector((.137*cos(a),.137*sin(a),0)),
                      origin+Vector((.118*cos(a),.118*sin(a),.121)),.023,mat,7,soot=.91)
            # Полая ручка и три опоры, как у находки из Amtshausgasse.
            origin.z+=.076
            m.lathe(origin+Vector((.157,0,.196)),[(0,.043),(.168,.033),(.169,.022),(.028,.029)],
                    mat,14 if not m.lod else 7,ry(1.22),soot=.78)
        if i==3:
            profile=[(0,.44),(.07,.55),(.24,.69),(.46,.81),(.78,.93),(.9,.95)]
        else:
            profile=[(0,.43),(.05,.59),(.17,.82),(.32,.969),(.45,1),(.56,.975),
                     (.66,.906),(.71,.863),(.73,.827),(.75,.824),(.77,.784),(.79,.795),
                     (.86,neck*.96),(.91,neck*.946)]
            if jug:
                profile[5:]=[(.53,.967),(.61,.852),(.68,.697),(.71,.59),(.73,.62),
                             (.75,neck*1.04),(.8,neck*.935),(.9,neck*.91)]
        profile.extend([(.946,neck),(.971,neck*1.056),(1,neck*1.052),(1.004,neck*.97),
                        (.979,neck-.081),(.9,neck-.123),(.68,.76 if not jug else .54),
                        (.44,.89 if i!=3 else .695),(.12,.48)])
        if m.lod==2:
            profile=[profile[0],profile[len(profile)//3],profile[-7],profile[-5],profile[-1]]
        elif m.lod:
            profile=[profile[0],profile[2],profile[4],profile[-10],profile[-7],profile[-5],profile[-1]]
        n=(24,10,6)[m.lod]
        rings=[]
        for z,radius in profile:
            ring=[]
            for j in range(n):
                a=tau*j/n
                u=radius*r*(1+.012*sin(3*a+i))
                ring.append(origin+angle@Vector((u*cos(a),u*sin(a),z*(h+.003*cos(4*a+i)))))
            rings.append(ring)
        start=len(m.settings)
        m.add(loft(rings),mat,2,soot=.38 if mat==CLAY else .79,age=.44,tone=.91)
        if not m.lod:
            for j in range(len(profile)-1):
                for k in range(n):
                    t=start+j*n+k
                    color,axis,wet,age,soot,part,tone=m.settings[t]
                    if j<4:
                        soot+=.62*(1-j/4)
                    if i==1 and j>9+1.6*sin(k*.81)+cos(k*2):
                        wet=.96
                        soot=.26
                    m.settings[t]=(color,axis,wet,age,min(soot,1.),part,tone)
        if i in (0,1,5,6) and not m.lod:
            # Плоская лента от горла к плечу с прижатой пяткой.
            rows=[]
            for u,z in [(neck*.89,.92),(neck+.19,.92),(1.08,.88),(1.21,.8),(1.22,.7),(1.12,.6),(.88,.52)]:
                rows.append([origin+angle@Vector((r*u+.013*cos(a),.026*sin(a),h*z+.013*cos(a)*(u-1)*3))
                             for a in [tau*k/8 for k in range(8)]])
            m.add(loft(rows),mat,2,soot=.76 if mat=='MAT_Lime' else .42)
    if not m.lod:
        rng=Random(912)
        for j in range(124):
            x,y=rng.uniform(-.832,.832),rng.uniform(-.45,.45)
            a=rng.random()*tau
            z=ground(m,x,y)+.026
            m.bar((x,y,z),(x+.142*cos(a),y+.142*sin(a),z+rng.uniform(.003,.038)),.003,STRAW,3)


def weave(m,c,empty=False):
    """Прутья поочерёдно огибают стойки снаружи и изнутри."""
    n=(32 if empty else 16,12,7)[m.lod]
    def pt(a,t,dr=0):
        r=.174+.091*t+.012*sin(pi*t)+dr
        return c+Vector((r*cos(a),r*sin(a),.011+t*(.223+.022*sin(a+.7)+.008*cos(3*a))))
    rows=[[pt(tau*k/n,t,d) for k in range(n)] for t,d in
          [(0,0),(.98,0),(1,-.018),(.09 if empty else .86,-.019)]]
    m.add(loft(rows),ROPE,2,soot=.58)
    if m.lod:
        return
    count=12 if empty else 8
    for j in range(count):
        row=[]
        for k in range(n):
            a=tau*k/n
            r=.007*(-1)**(j+k)
            row.append([pt(a,(j+u)/count,r+dr) for u,dr in ((0,-.004),(.44,.008),(.96,-.004))])
        m.add(loft(row,True),ROPE,0,soot=.17+.13*sin(j))
    for k in range(n//2):
        a=tau*k/(n//2)
        m.bar(pt(a,0,.005),pt(a,1,.009),.007,OAK,5)
    for d in BOTH:
        m.cord([pt(tau*k/40,1+.027*d*sin(tau*k/5),.007*d*cos(tau*k/5)) for k in range(41)],.009,4)
    if empty:
        for i in range(9):
            m.ring(c+Vector((0,0,.033)),.018*i+.002,.018*i+.017,.009,ROPE,24,soot=.23)
        m.cord([pt(pi*k/18,1) if k in (0,18) else
                c+Vector((.267*cos(pi*k/18),0,.227+.322*sin(pi*k/18))) for k in range(19)],.015,7)


def peas(m):
    # Снята корзина гороха. Лук и вишня стоят на одной подстилке.
    for i,(x,y) in enumerate([(-.249,-.081),(.264,.113)]):
        c=Vector((x,y,ground(m,x,y)-.009))
        weave(m,c)
        if m.lod:
            m.lathe(c,[(.219,.222),(.319,.098)],ROPE,7,soot=.29+.5*i)
            continue
        if i==0:
            m.lathe(c,[(.194,.211),(.218,.218),(.279,.097)],CLAY,12,soot=.56)
            for j in range(16):
                a=j*2.4
                r=.046*j**.5
                v=c+Vector((r*cos(a),r*sin(a),.312-.41*r+.013*cos(j*4)))
                rot=rz(a)@ry(-.48+.21*sin(j))
                m.lathe(v,[(-.052,.019),(-.046,.037),(-.031,.049),(-.009,.055),
                           (.012,.054),(.032,.045),(.049,.024),(.061,.009)],CLAY,10,rot,
                        tone=1.21,soot=.13+.12*cos(j))
                tip=c+Vector((.039*cos(a),.039*sin(a),.373+.005*sin(j))) if j<8 else v+rot@Vector((.007,.002,.078))
                m.bar(v+rot@Vector((0,0,.048)),tip,.007,STRAW,4)
                m.bar(tip,tip+Vector((.011*cos(j),.009*sin(j),.012)),.004,STRAW,3)
            m.ring(c+Vector((0,0,.359)),.038,.044,.012,ROPE,14)
        else:
            dyed(m,loft([[c+Vector((size*cos(tau*k/16),size*sin(tau*k/16),h)) for k in range(16)]
                         for h,size in ((.19,.195),(.206,.186),(.272,.085))]),True,1.)
            for j in range(72):
                a=j*2.4
                r=.0236*j**.5
                v=c+Vector((r*cos(a),r*sin(a),.311-.324*r+.016*cos(j*4)))
                berry=loft([[v+Vector((size*cos(tau*k/7),size*sin(tau*k/7),h)) for k in range(7)]
                            for h,size in ((-.019,.008),(-.011,.017),(.002,.023),(.015,.016),(.019,.007))])
                dyed(m,berry,True,.81+.14*sin(j))
                if j%3==0:
                    tip=v+Vector((.039*cos(j),.033*sin(j),.062))
                    m.bar(v,tip,.0016,OAK,3)
                    if j%12==0:
                        m.add(loft([[tip+rz(j)@Vector((t,y*d,.018*sin(t*34)+z)) for y,z in
                                     ((-1,0),(0,.006),(1,0))] for t,d in [(0,.002),(.036,.02),(.084,.001)]]),GREEN)
    if not m.lod:
        litter(m,8)


def bucket(m):
    # Ведро ворота из small.well с опущенной дужкой.
    m.lathe((0,0,0),[(0,.12),(.276,.153),(.276,.134),(.019,.11)],OAK,14 if not m.lod else 8,wet=.87)
    for side in BOTH:
        m.bar((side*.15,0,.261),(0,-.142,.139),.009,OAK,5)
    if not m.lod:
        for z,r in ((.049,.13),(.224,.151)):
            m.ring((0,0,z),r-.009,r+.005,.022,IRON,14,wet=.55)
        m.bar((0,0,.212),(0,0,.217),.125,'MAT_Water',14)


def spill(m):
    bucket(m)
    if not m.lod:
        puddles(m,[(.28,0,.63,.392),(.89,.026,.29,.145),(1.32,.132,.16,.093)])


def cage(m):
    m.box((0,0,.054),(.782,.528,.084))
    for d in BOTH:
        m.box((0,d*.252,.542),(.802,.056,.059))
        m.box((d*.364,0,.536),(.056,.514,.059))
        for v in BOTH:
            m.box((d*.364,.245*v,.26),(.057,.062,.609))
        for k in range(7 if not m.lod else 4):
            x=(k-(3 if not m.lod else 1.5))*(.089 if not m.lod else .15)
            m.bar((x,.249*d,.078),(x+.008*sin(k),.251*d,.526),.014,OAK,5)
            if d==1 and m.lod<2:
                m.bar((x,-.25,.524),(x,.25,.524),.014,OAK,5)
        if m.lod<2:
            for k in range(5):
                m.bar((d*.363,.077*(k-2),.069),(d*.363,.077*(k-2),.53),.015,OAK,5)
    if m.lod<2:
        m.cord([(.163*cos(t*pi/10),0,.538+.162*sin(t*pi/10)) for t in range(11)],.017)
    if not m.lod:
        litter(m,17)
        # От мокрого лотка у соседнего рыбного стола до клетки.
        puddles(m,[(-2.16,-.16,1.127,.864),(-1.37,-.493,.413,.59),(-.814,-.534,.21,.161)])


def puddles(m,areas):
    for x,y,w,d in areas:
        rings=[]
        for j in range(1,8):
            ring=[]
            for k in range(23):
                a=tau*k/23
                r=j/7*(.91+.092*sin(7*a+j)+.064*cos(5*a))
                u=x+w*r*cos(a)
                v=y+d*r*sin(a)
                ring.append((u,v,ground(m,u,v)+.006))
            rings.append(ring)
        # Обод постепенно высыхает. Край не должен быть чёрным.
        for j in range(6):
            m.add((rings[j]+rings[j+1],[(k,(k+1)%23,(k+1)%23+23,k+23) for k in range(23)]),
                  EARTH,0,wet=.47-.077*j,soot=.06)
        m.add((rings[0],[tuple(range(23))]),EARTH,0,wet=.5,soot=.06)


def balance(m):
    counter(m,1.324,.676,.776)
    m.box((.28,.01,.811),(.428,.337,.067))
    m.box((.28,.01,1.133),(.041,.045,.609))
    m.box((.162,.01,1.426),(.291,.047,.046))
    if m.lod==2:
        return
    m.bar((.055,.01,1.43),(.055,.01,1.294),.009,IRON,5)
    m.box((.055,.01,1.281),(.557,.025,.023),IRON,ry(.056))
    for d in BOTH:
        x=.055+.253*d
        z=.913-.014*d
        m.lathe((x,.009,z),[(0,.039),(.051,.156),(.057,.14),(.012,.036)],BRASS,13 if not m.lod else 7)
        for k in range(3):
            m.bar((x,.009,1.28-.014*d),(x+.144*cos(tau*k/3),.009+.144*sin(tau*k/3),z+.051),.004,IRON,4)
    if not m.lod:
        # Рёберная полоса. Над срезом видны концы костей и прослойка сала.
        m.box((-.453,-.033,.811),(.382,.529,.069),wet=.75)
        rows=[]
        for j in range(13):
            y=-.221+.028*j
            r=.142-.069*(j/12)**2+.013*sin(j*1.7)
            rows.append([(-.457+r*cos(a),y,.9+.046*sin(a)+.012*cos(2*a)+.008*sin(j*1.7+a))
                         for a in [tau*k/16 for k in range(16)]])
        dyed(m,loft(rows),True,.88)
        # Светлый жировой край идёт по ближнему срезу.
        for edge in (-1,1):
            strip=[]
            for j in range(13):
                center=Vector(rows[j][0 if edge==1 else 8])
                strip.append([center+Vector((.012*cos(a),0,.017*sin(a)+.009*sin(j)))
                              for a in [tau*k/7 for k in range(7)]])
            m.add(loft(strip),'MAT_Lime',1,soot=.38)
        for j in range(6):
            y=-.191+.052*j+.005*sin(j*5)
            for bone in (True,False):
                line=[]
                for k in range(7):
                    t=k/6
                    x=-.557+.246*t-.027*t*sin(j) if bone else -.57+.026*sin(pi*t)
                    z=.923+.026*sin(pi*t)-.019*t+.008*sin(j) if bone else .864+t*.058
                    r=.011+.006*t**3 if bone else .011
                    line.append([(x+r*cos(a)*(not bone),y+r*sin(a)+.016*t*cos(j),z+r*cos(a)*bone)
                                 for a in [tau*l/7 for l in range(7)]])
                m.add(loft(line),'MAT_Lime',0,soot=.24)
        folds=[]
        for j in range(12):
            x=-.634+.028*j
            folds.append([(x,-y+.006*sin(2*j),z+.006*sin(j*2.7)+.003*cos(6*j))
                          for y,z in ((.213,.858),(.243,.874),(.291,.867),(.32,.856),
                                      (.34,.837),(.365,.798),(.376,.699),(.369,.699),
                                      (.358,.794),(.334,.831),(.315,.85),(.29,.86),(.243,.867),(.215,.85))])
        m.add(loft(folds),CLOTH,1,soot=.31)
        litter(m,71)
        m.ring((.055,.01,1.332),.034,.043,.012,IRON,9,FRONT)


def board(m):
    counter(m,1.912,.631,.766)
    # Скамья на длинном ребре перед козлами.
    m.box((0,-.418,.189),(1.678,.052,.377))
    for d in BOTH:
        m.box((d*.643,-.654,.166),(.071,.428,.33))
        m.box((d*.643,-.855,.17),(.112,.078,.358))
    if not m.lod:
        litter(m,32)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name='Markt'
    heights=json.loads((out/'heights.json').read_text())
    for i,(name,model,w,d,h,offset) in enumerate([
        ('PotMat',pots,1.83,1.09,.576,0),('Peas',peas,1.07,.75,.39,0),
        ('HenCrate',cage,.802,.56,.63,0),('HandScale',balance,1.329,.701,1.47,0),
        ('Willow',lambda m: weave(m,Vector(),True),.55,.55,.55,0),
        ('Pail',bucket,.31,.31,.28,0),('Spill',spill,.31,.31,.28,0),
        ('SawBench',board,1.93,1.218,.812,-.287)]):
        def draw(m):
            if m.lod<0:
                m.box((0,offset,h/2-.022),(w,d,h))
                return
            m.heights=heights.get(name)
            m.weather=weather
            model(m)
            make=m.create
            def smooth(key):
                mesh=make(key)
                for f in mesh.polygons:
                    if mesh.materials[f.material_index].name in (CLAY,'MAT_Lime','MAT_Sign'):
                        f.use_smooth=True
                return mesh
            m.create=smooth
        asset(name,((i%3)*5,(i//3)*6,0),draw,(15000,3000,450))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Markt.blend'),compress=True)


if __name__=='__main__':
    build(Path(sys.argv[-1]))
