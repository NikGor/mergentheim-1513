"""Два возовых мостка, Ziegelmühle и кирпичный двор. Обмер — construction/wachbach_check.py."""
import importlib.util
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector as V

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build  # Пути мастерской для сборки в чистом Blender.
from mesh import Batch, X, Y, Z, BOARD, OAK, NEW, STONE, TILE, BLACK, IRON, SWATCH, frame
from sanzen import save_col
from stonework import ashlar

WATER='Water'
LIME='Lime'
ROCK='Limestone'
EARTH='Earth'
SWATCH.update(Bark='63513d',Water='547466',Clay='a56542',Sackcloth='b49d76',Rope='897552')


def passage(b,lod,info):
    start,end=info['start'],info['finish']
    run=math.dist(start[:2],end[:2])
    rise=end[2]-start[2]
    grade=rise/run
    width=2.28
    def top(y):return y*grade
    def slab(a,c,u,v,lo,hi,key,grain=None):
        b.solid(*[[(x,y,h+top(y)) for x,y in [(a,u),(c,u),(c,v),(a,v)]]
                  for h in (lo,hi)],key,grain)
    # Обе кромки съезда сняты с треугольников берега. Верх упирается
    # в торец настила, внизу подсыпка растекается в колеи дороги.
    for y,sgn,key in [(0,-1,'near'),(run,1,'far')]:
        h0,h1=[h-start[2]+.003 for h in info[key]]
        def p(x,t):
            w=width+(3.15-width)*t
            return V((x*w,y+sgn*t*2.35,(1-t)*top(y)+t*(h0+(h1-h0)*(x+1)*.5)))
        rim=[p(x,t) for x,t in [(-1,0),(1,0),(1,1),(-1,1)]]
        b.solid([q-.54*Z for q in rim],rim,EARTH,Y)
        if lod:continue
        for sign in (-1,1):
            for j in range(7):
                t=(j+.5)/7
                x,u,h=p(sign*.924,t)
                b.tone=b.rng.uniform(.78,.93)
                b.rod((x,u,h-.12),(x,u,h+.025),.175,ROCK,6,.12)
            b.tone=None
    if lod<0:
        slab(-width,width,0,run,-.29,0,OAK)
        slab(-2.222,-2.066,0,run,0,1.08,OAK)
        for t in (0.,run):
            slab(-2.26,2.26,t-.11,t+.11,-.84,-.14,STONE)
        for t in (run*.333,run*.667):
            for x in (-1.82,-.62,.62,1.82):
                slab(x-.145,x+.145,t-.145,t+.145,-4.32,-.32,OAK)
        return
    # Под привозную доску 100 мм. Два следа, неодинаковые ширины и
    # несколько заменённых плах. Поручень слева по пути из города.
    if lod==0:
        n=round(run/.261)
        breaks=[0]+[(j+b.rng.uniform(-.135,.135))*run/n for j in range(1,n)]+[run]
        for j,(u,v) in enumerate(zip(breaks,breaks[1:])):
            new=j in (7,34,35,n-10)
            key=NEW if new else BOARD
            tone=b.rng.uniform(.79,1.04)
            b.wet=.11 if new else .26
            xs=[-2.28+b.rng.uniform(-.02,.022),-1.11,-.862,-.667,-.455,.46,.694,.889,1.08,
                2.28+b.rng.uniform(-.018,.021)]
            # Лёгкая колея вместо наложенных полос.
            for k,(a,c) in enumerate(zip(xs,xs[1:])):
                b.tone=(1.09 if not new else 1.12) if k in (2,6) else tone
                def shape(i,x):
                    sink=(.011 if not new else .002) if i in (2,3,6,7) else .002
                    return [(x,y,top(y)+off) for y,off in [(u+.004,-.102),(v-.004,-.102),
                            (v-.004,-sink-.007),(v-.011,-sink),(u+.011,-sink),(u+.004,-sink-.008)]]
                b.solid(shape(k,a),shape(k+1,c),key,X,.27 if new else .82)
            b.tone=None
            for x in (-1.93,1.93):
                z=top((u+v)/2)
                b.rod((x,(u+v)/2,z-.009),(x,(u+v)/2,z+.004),.019,IRON,6)
    elif lod==1:
        for i in range(48):
            slab(-width,width,i*run/48,(i+1)*run/48-.006,-.104,0,BOARD,X)
    else:
        slab(-width,width,0,run,-.24,0,OAK,X)
    b.wet=0.
    positions=[.34,run/3,run*2/3,run-.34]
    for j,t in enumerate(positions):
        bank=j in (0,3)
        if not lod:
            b.wet=.42
            for x in (-1.90,-1.14,-.38,.38,1.14,1.90):
                if j<3:
                    slab(x-.129,x+.129,t,positions[j+1]-.008,-.459,-.10,OAK,Y)
            b.wet=0.
        slab(-2.25,2.25,t-.205,t+.205,-.77,-.44,OAK,X)
        if bank:
            slab(-2.30,2.30,t-.33,t+.33,-1.18,-.756,STONE)
        else:
            b.wet=.63
            for x in (-1.82,-.62,.62,1.82):
                b.box((x-.14,x+.14),(t-.14,t+.14),(-4.42,top(t)-.74),OAK,Z)
            if lod<2:
                for s in (-1,1):
                    b.beam((s*1.82,t+.21,top(t)-2.69),(s*.62,t+.21,top(t)-.745),.14,.176)
                    b.beam((s*1.81,t-.21,top(t)-1.63),(s*1.81,t-1.54,top(t-1.54)-.39),.139,.153)
            b.wet=0.
    for s in (-1,1):
        for j in range(3):
            a,c=positions[j],positions[j+1]
            if j==0:a=0
            if j==2:c=run
            slab(s*2.14-.09,s*2.14+.09,a,c-.006,0,.129,OAK,Y)
        if s>0:continue
        for j in range(9):
            y=.16+j*(run-.32)/8
            b.box((-2.223,-2.075),(y-.078,y+.078),(top(y)-.32,top(y)+1.112),OAK,Z)
            if j<8:
                slab(-2.24,-2.055,y,y+(run-.32)/8-.005,.98,1.113,OAK,Y)
                if lod<2:
                    slab(-2.097,-2.034,y,y+(run-.32)/8-.006,.488,.596,OAK,Y)
                    if j in (0,3,4,7):
                        b.beam((-2.15,y,top(y)+.132),(-2.15,y+.82,top(y+.82)+.979),.091,.119)
    # Плоскость струи между откосами, без невидимой стенки поперёк воды.
    flow=[V((x,y,h-start[2])) for x,y,h in info['water']]
    half=4.3 if b.name=='Weststeg' else 3.73
    banks=[]
    for j,p in enumerate(flow):
        direct=flow[min(j+1,len(flow)-1)]-flow[max(0,j-1)]
        cross=direct.cross(Z).normalized()
        banks.append((p-cross*half,p+cross*half))
    for (a,c),(u,v) in zip(banks,banks[1:]):
        b.add([a,c,v,u],[(0,1,2,3)],WATER,(u-a).normalized())


    if lod==2:return
    b.wet=.45
    for i,(x,y,z,r) in enumerate(info['rocks']):
        if lod and i%3:continue
        b.tone=b.rng.uniform(.73,.98)
        b.rod((x,y,z-r*1.94),(x+.19*r,y-.11*r,z+.48*r),r*1.21,STONE,5,r*.73)
    b.tone=None
    for x,y,z in info['plank']:
        b.rod((x,y,-4.75),(x+.047,y,z+1.195*b.rng.uniform(.62,1.12)),.125,OAK,7,.097)
    b.wet=.0
    for i,(x,y,z,h) in enumerate(info['grass']):
        if lod and i%2:continue
        for sign in (-1,1):
            t=b.rng.uniform(0.,math.pi)+sign*.77
            v=V((math.sin(t),math.cos(t),0))*h*.475
            base=V((x,y,z))
            tip=base+Z*h+V((v.y,-v.x,0))*.59
            b.add([base-v,base+v,tip+v,tip-v],[(0,1,2,3)],'Foliage')


# Дверь на восточной стене, +Y на север по течению Wachbach.
AXLE=V((2.05,6.6,-1.69))
BED=-3.70
GATE=-2.40
UP=-2.29
JET=-3.44


def drive_parts():
    """Поднять тот же учебный пролёт, перенести его детали до объединения уровней."""
    folder=HERE.parent/'muehlen'
    spec=importlib.util.spec_from_file_location('mill_workshop',folder/'build.py')
    mill=importlib.util.module_from_spec(spec)
    # У мастерских разные одноимённые модули соединений.
    old=sys.modules.pop('joinery')
    try:
        spec.loader.exec_module(mill)
    finally:
        sys.modules['joinery']=old
        if str(folder) in sys.path:sys.path.remove(str(folder))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mill.asset='Pfaffenmuehle'
    scene=mill.active=mill.scene('01_Exercise',True)
    mill.race()
    mill.bearings()
    mill.wheel()
    mill.lantern()
    mill.joinery.machine(scene,mill.asset)
    shift=AXLE-V((mill.L.WX,mill.L.WY,mill.L.WZ))
    result=[]
    for ob in scene.objects:
        if ob.type!='MESH':continue
        order=ob['order']
        if order not in (2,3,6):continue
        name=ob.name.removeprefix('SM_Pfaffenmuehle_')
        moving=ob.parent and ob.parent.name=='GATE_Lift'
        stone=name.startswith(('Punt','Weir','Bypass'))
        key=NEW if order==6 else BOARD if moving else STONE if stone else OAK
        grain=ob.matrix_world.to_3x3()@((X,Y,Z)[max(range(3),key=lambda j:ob.dimensions[j])])
        pos=[ob.matrix_world@v.co+shift for v in ob.data.vertices]
        # Здесь дом на западе. Сброс справа от жёлоба, в свободной половине русла.
        if name.startswith(('Weir','Bypass')):
            for p in pos:p.x+=5.76
        faces=[tuple(f.vertices) for f in ob.data.polygons]
        result.append((name,key,grain,pos,faces))
    blades=[p for n,_,_,pts,_ in result if n.startswith('Float') for p in pts]
    radius=max(math.hypot(p.y-AXLE.y,p.z-AXLE.z) for p in blades)
    end_play=.80-max(abs(p.x-AXLE.x) for p in blades)
    assert len(blades)==24*8 and AXLE.z-BED-radius>.069 and end_play>.0199
    print('Радиус, просвет над дном и у щёк',radius,AXLE.z-BED-radius,end_play)
    return result


def power(b,lod,parts):
    b.wet=.62
    for name,key,grain,vertices,faces in parts:
        if lod and name.startswith(('Punt','RaceTie','Bracket','Cleat','PullBar')):continue
        if key==NEW:
            if lod:continue
            b.tone=.82
        else:b.tone=None
        b.add(vertices,faces,key,grain,.82)
    b.tone=None
    for k in (-1,1):
        p=AXLE+k*.59*X
        if lod:
            b.rod(p-X*.126,p+X*.126,.32,NEW,12)
            for i in range(24):
                r=Matrix.Rotation(math.tau*i/24,3,'X')
                v=p+r@Z*1.59
                b.beam(v-r@Y*.211,v+r@Y*.211,.15,.2,NEW,X)
                if i%3==0:b.beam(p,p+r@Z*1.514,.116,.127,NEW,X)
                if k==1:
                    a=AXLE+r@Z*1.815
                    b.beam(a-.78*X,a+.78*X,.048,.25,NEW,r@Y)
        p=AXLE+k*1.73*X
        b.rod(p-.40*X,p+.40*X,.082,NEW,12)
        x,y,z=p
        b.box((x-.26,x+.26),(y-.38,y+.38),(-4.81,z-.34),STONE)
        b.box((x-.25,x+.25),(y-.335,y+.335),(z-.34,z-.17),OAK)
        b.box((x-.215,x+.215),(y-.125,y+.125),(z-.17,z-.08),OAK)
        for q in (-.166,.166):
            b.box((x-.21,x+.21),(y+q-.056,y+q+.056),(z-.17,z+.083),OAK)
    b.box((.63,3.47),(6.41,6.79),(-1.88,-1.50),NEW,X)
    b.box((-.4,.13),(6.41,6.79),(-1.88,-1.50),NEW,X)
    if not lod:
        # Шины вала и клинья в ступицах вращаются вместе с ободом.
        for x in (.724,3.362):
            b.tone=.69
            b.box((x-.048,x+.048),(6.386,6.814),(-1.904,-1.476),NEW,X)
        b.tone=None
    # Плотина, устой у затвора, порог водосброса и гребень у берега.
    for a,c in [(-.4,1.19),(2.93,3.92),(5.97,9.34)]:
        b.box((a,c),(-2.78,-2.02),(-4.48,-2.13),STONE)
        b.box((a,c),(-2.83,-1.97),(-2.172,-2.024),OAK,X)
        if not lod:
            for i in range(math.ceil((c-a)*2)):
                x=a+.074+.5*i
                b.rod((x,-1.91,-4.43),(x,-1.91,-2.04+b.rng.uniform(-.08,.09)),.115,OAK)
    # Верхний бьеф, действующий пролёт и отдельный свободный перелив.
    def water(a,c,y,h,y2,h2):
        b.add([(a,y,h),(c,y,h),(c,y2,h2),(a,y2,h2)],[(0,1,2,3)],WATER,Y)
    water(-.12,9.66,-18.68,UP+.046,GATE-.051,UP)
    water(1.25,2.85,GATE-.05,BED+.298,GATE+.21,JET)
    water(1.25,2.85,GATE+.21,JET,9.11,JET)
    water(1.25,2.85,9.11,JET,13.50,JET-.17)
    for a,c in [(-.26,1.17),(2.93,3.96),(5.88,9.65)]:
        water(a,c,-2.1,JET,13.5,JET-.17)
    water(3.96,5.88,GATE-.051,UP,-2.08,-2.338)
    water(3.96,5.88,-2.08,-2.338,-1.62,-2.592)
    water(3.96,5.88,-1.62,-2.592,-1.13,JET+.038)
    water(3.96,5.88,-1.13,JET+.038,13.50,JET-.17)
    water(-.26,9.65,13.50,JET-.17,27.,-4.39)
    # Брёвна прямо за щитом, поперечины над берегом и тёмные мокрые доски.
    for x in (1.095,3.028):
        for y in (-3.46,-.61,1.28,3.32,6.6,9.28,12.76):
            b.box((x-.095,x+.095),(y-.11,y+.11),(-4.44,-2.999 if y>GATE else -2.05),OAK,Z)
    for i in range(16 if not lod else 6):
        x=b.rng.uniform(3.975,5.864)
        b.rod((x,-1.155,JET+.021),(x+.018,-.72+b.rng.random()*.55,JET+.041),
              b.rng.uniform(.019,.044),WATER,5,.008)
    b.wet=0.


def distant_drive(b):
    for k in (-.57,.57):
        for i in range(12):
            r=Matrix.Rotation(math.tau*i/12,3,'X')
            p=AXLE+X*k+r@Z*1.59
            b.beam(p-r@Y*.43,p+r@Y*.43,.18,.23,NEW,X)
            if i%3==0:b.beam(AXLE+X*k,p,.15,.15,NEW,X)
            if k>0:
                v=AXLE+r@Z*1.80
                b.beam(v-X*.78,v+X*.78,.065,.28,NEW,r@Y)
    b.box((-.08,3.87),(6.41,6.79),(-1.88,-1.5),NEW)
    b.box((3.52,4.04),(6.2,7.),(-4.5,-1.84),STONE)
    b.box((0.,9.2),(-2.78,-2.03),(-4.48,-2.11),STONE)

def roof(b,lod,x1,x2,y1,y2,eave,rise,hip,key=TILE):
    """Конёк вдоль Y. Щипец или короткая вальма. Низ приподнят над мауэрлатом."""
    mid=(x1+x2)/2
    crown=eave+rise
    low=V((mid,y1+hip,crown))
    high=V((mid,y2-hip,crown))
    for side,x in [(-1,x1),(1,x2)]:
        lip=[V((x,y1,eave)),V((x,y2,eave))]
        panel=[lip[0],lip[1],high,low]
        b.solid([p-.138*Z for p in panel],panel,key)
        if lod==2:continue
        b.beam(lip[0]-.139*Z-side*.092*X,lip[1]-.139*Z-side*.092*X,.14,.12)
        for a,c in zip(lip,(low,high)):
            b.beam(a-.216*Z,c-.216*Z,.18,.16)
            if hip:
                b.rod(a+.027*Z,c+.027*Z,.116,key,7)
        if lod:continue
        # Разбивка на краю черепицы, выборочные поднятые носы выше.
        count=round((y2-y1)/.179)
        length=math.hypot(mid-x,rise)
        def tile(u,d):
            return V((x+(mid-x)*d/length,u,eave+rise*d/length))
        for j in range(count):
            u=y1+j*(y2-y1)/count
            for pocket in [0,b.rng.randrange(2,round(length/.164)-1)]:
                d=pocket*.164
                if u-y1<hip*(d+.17)/length or y2-u<.19+hip*(d+.17)/length:continue
                if pocket and b.rng.random()<.54:continue
                d+=b.rng.uniform(-.041,-.015)
                ring=[tile(u+s,d+off) for s,off in [(0,.168),(0,.03),(.026,0),(.138,.001),(.17,.032),(.17,.168)]]
                b.tone=b.rng.uniform(.78,1.08)
                b.solid([p-Z*.014 for p in ring],[p+Z*(.006 if i in (0,5) else .027) for i,p in enumerate(ring)],key)
        b.tone=None
        for j in range(1,round((y2-y1)/.68)):
            y=y1+j*.68
            if min(y-y1,y2-y)<.93:continue
            p=V((x-side*.066,y,eave-.127))
            b.beam(p,p+V((-side*.89,0,rise*.89/abs(mid-x))),.107,.145)
    if hip:
        for y,target in [(y1,low),(y2,high)]:
            p=[V((x1,y,eave)),V((x2,y,eave)),target]
            b.solid([q-.14*Z for q in p],p,key)
            if lod!=2:b.beam(p[0]-.14*Z,p[1]-.14*Z,.148,.135)
    if lod!=2:
        n=1 if lod else round((y2-y1-2*hip)/.43)
        for i in range(n):
            a=low.lerp(high,i/n)+Z*.05
            b.rod(a,low.lerp(high,(i+1)/n)+Z*.05,.143,key,8,.117)


def casing(b,lod,width,intervals,windows,door=False):
    """Фасад в плоскости местной оси X. Дверь в первом полном пролёте над подклётом."""
    b.box((0,width),(-.083,.116),(.28,.513),OAK)
    b.box((0,width),(-.08,.12),(3.25,3.51),OAK)
    for x in intervals:
        b.box((x-.089,x+.089),(-.077,.107),(.461,3.265),OAK,Z)
    for i,(l,r) in enumerate(zip(intervals,intervals[1:])):
        center=(l+r)/2
        if door and i==1:
            b.box((l+.06,r-.06),(-.096,.08),(2.18,2.411),OAK)
            b.box((l+.08,r-.08),(-.098,.041),(.017,2.19),BLACK)
            n=2 if lod else 11
            for j in range(n):
                b.tone=b.rng.uniform(.79,.99)
                b.box((l+.105+j*(r-l-.21)/n,l+.092+(j+1)*(r-l-.21)/n),(-.137,-.094),(.043,2.157),OAK,Z)
            b.tone=None
            if lod:continue
            for hand in (-1,1):
                for h in (.29,1.84):
                    p=center+hand*.95
                    b.box((p-.051,p+.051),(-.218,-.122),(h-.096,h+.083),IRON)
                    b.beam((p,-.17,h),(center+hand*.276,-.17,h+.011),.033,.065,IRON)
                    for f in (.35,.58,.84):
                        b.rod((center+hand*f,-.2,h),(center+hand*f,-.168,h),.025,IRON,7)
            b.box((center-.044,center+.044),(-.16,-.134),(.042,2.15),OAK)
            b.eye((center+.19,-.227,1.037),.096,.066,.028,Y,10,IRON)
            b.rod((center+.19,-.135,1.12),(center+.19,-.238,1.12),.03,IRON)
            continue
        if i not in windows:
            if i in (0,3,len(intervals)-2) or door:
                start,end=(l+.05,r-.05) if i==0 else (r-.05,l+.05)
                b.beam((start,-.022,.51),(end,-.022,3.247),.10,.137)
            continue
        if i==0 or i==len(intervals)-2:
            inward=1 if i==0 else -1
            q=l if i==0 else r
            b.beam((q+inward*.057,-.041,.48),(q+inward*.993,-.041,1.35),.098,.131)
            # Короткий подкос упирается в ближайший оконный косяк.
            edge=center+.109-inward*.507
            b.beam((q+inward*.057,-.041,3.246),(edge,-.041,2.454),.098,.131)
        x=center+.109
        b.box((l+.06,r-.06),(-.058,.10),(1.32,1.454),OAK)
        b.box((x-.467,x+.467),(-.107,.02),(1.44,2.53),BLACK)
        b.box((x-.621,x+.62),(-.183,.08),(1.34,1.47),OAK)
        b.box((x-.59,x+.59),(-.107,.08),(2.512,2.655),OAK)
        for s in (-1,1):
            t=x+s*.507
            b.box((t-.05,t+.05),(-.129,.08),(1.429,2.537),OAK,Z)
        if lod:continue
        for dx in (-.216,0,.218):
            b.box((x+dx-.022,x+dx+.022),(-.143,-.098),(1.443,2.535),OAK,Z)
        b.box((x-.458,x+.46),(-.135,-.107),(2.138,2.18),OAK)
        for s in (-1,1):
            # Наружная створка, у части окон одна половина прикрыта.
            a=x+s*.565
            saved=b.mat.copy()
            angle=math.radians(s*(-10 if (i+s)%3 else -159))
            b.mat=saved@frame((a,-.163,0),angle)
            for k in range(3):
                b.box(sorted((s*k*.158,s*(k+.97)*.158)),(-.044,.0),(1.455,2.495),OAK,Z)
            for h in (1.576,2.27):
                b.box(sorted((0,s*.479)),(-.086,-.041),(h,h+.092),OAK)
            b.mat=saved


def building(b,lod):
    # Длинная стена параллельна руслу, ниже позднего контура L70.
    b.wet=.45
    b.box((-8.8,.0),(-4.42,12.58),(-5.41,.349),STONE)
    b.wet=0.
    b.box((-8.81,.004),(-4.43,12.59),(.347,3.63),LIME if lod!=2 else STONE)
    b.box((-8.8,0),(-4.41,12.57),(3.627,4.0),OAK)
    if lod<0:return
    if lod!=2:
        for x,y,angle,w,posts,holes,door in [
            (0,-4.42,90,17.,[.04,3.37,5.47,8.52,10.72,13.50,16.96],(0,3,5),True),
            (-8.8,-4.42,0,8.8,[.05,2.45,5.04,6.41,8.75],(1,),False),
            (-8.8,12.58,-90,17.,[.04,2.89,5.67,8.39,11.31,13.98,16.96],(2,5),False),
            (0,12.58,180,8.8,[.05,2.87,5.68,8.75],(1,),False)]:
            b.mat=frame((x,y,0),math.radians(angle))
            casing(b,lod,w,posts,holes,door)
        b.mat=Matrix.Identity(4)
        # Отдушины мельничного подклёта с глубокой тенью под плитой.
        for y in (-2.62,3.86,10.53):
            b.box((-.06,.023),(y-.266,y+.266),(-1.22,-.63),BLACK)
            b.box((-.14,.134),(y-.388,y+.388),(-.642,-.487),ROCK)
            b.box((-.08,.106),(y-.366,y+.366),(-1.32,-1.207),ROCK)
            for i in (-1,1):b.rod((.057,y+i*.092,-1.22),(.057,y+i*.092,-.618),.022,IRON,6)
    if lod==0:
        rng=random.Random(44)
        for y in (-4.414,12.571):
            for i in range(15):
                dy=rng.uniform(.362,.718)
                depth=rng.uniform(.241,.46)
                left,right=(y-.05,y+dy) if y<0 else (y-dy,y+.05)
                ashlar(b,left,right,.31-.28*(i+1),.295-.28*i,-rng.uniform(.027,.059),depth,rng,
                       lambda p:V((-p[1],p[0],p[2])),rng.uniform(.78,1.04),.83,True,ROCK)
        for i in range(21):
            y=-4.14+i*.817
            if abs(y)<1.17:continue
            b.box((-.144,.216),(y-.086,y+.086),(.215,.366),OAK)
    # Выносная крышка над приёмным помостом.
    if lod!=2:
        for s in (-1,1):
            b.beam((.08,s*1.286,1.89),(1.129,s*1.286,2.412),.122,.137)
            b.beam((.0,s*1.286,2.664),(1.28,s*1.286,2.385),.12,.153)
        rim=[V((x,y,2.79-.225*x)) for x,y in [(0,-1.53),(1.39,-1.53),(1.39,1.53),(0,1.53)]]
        b.solid([p-.107*Z for p in rim],rim,TILE)
    roof(b,lod,-9.438,.631,-5.052,13.211,3.54,4.81,3.91)

def sack(b,x,y,z,s):
    old=b.mat.copy()
    b.mat=old@frame((x,y,z),s*2.7)
    layers=[]
    for h,w,dx in [(0,.162,0),(.085,.232,0),(.337,.239,.019),(.517,.179,.037),
                   (.576,.063,.071),(.674,.112,.085)]:
        layers.append([(dx+math.cos(t)*w,math.sin(t)*w*.792,h+.011*math.cos(3*t+s))
                       for t in (math.tau*i/10 for i in range(10))])
    pts=sum(layers,[])
    faces=[tuple(reversed(range(10))),tuple(range(50,60))]
    for j in range(5):
        for i in range(10):
            a,c=j*10+i,j*10+(i+1)%10
            faces.append((a,c,c+10,a+10))
    b.tone=.78+.12*s
    b.add(pts,faces,'Sackcloth',Z)
    b.tone=None
    b.rod((.071,0,.565),(.074,0,.596),.078,'Sackcloth',10)
    b.mat=old


def landing(b,lod):
    # Дверной помост 3,56 м. Опоры по сторонам рабочей и сбросной струй.
    def h(x):return -.0583*x
    def slab(a,c,u,v,low,high,key,grain=X):
        b.solid(*[[(x,y,h(x)+dz) for x,y in [(a,u),(c,u),(c,v),(a,v)]]
                 for dz in (low,high)],key,grain)
    if lod:
        slab(-.02,10.,-1.78,1.78,-.235,.0,OAK)
    else:
        for i in range(39):
            a=i*10./39
            slab(a,a+10./39-.007,-1.784,1.784,-.093,0,OAK,Y)
            for s in (-1,1):
                b.rod((a+.137,s*1.468,h(a)-.022),(a+.137,s*1.468,h(a)),.021,IRON,6)
    if lod<0:
        for s in (-1,1):slab(.18,9.79,s*1.687-.066,s*1.687+.066,0,.986,OAK)
        for x in (.46,3.54,6.45,8.52):
            for y in (-1.47,1.47):
                b.box((x-.125,x+.125),(y-.125,y+.125),(-4.81,h(x)-.212),OAK)
        return
    if lod<2:
        for y in (-1.44,-.72,0.,.72,1.44):slab(.0,9.62,y-.113,y+.113,-.362,-.09,OAK)
        for x in (.46,3.54,6.45,8.52):
            slab(x-.145,x+.145,-1.822,1.822,-.628,-.355,OAK,Y)
            for y in (-1.47,1.47):
                b.box((x-.125,x+.125),(y-.125,y+.125),(-4.81,h(x)-.521),OAK)
                b.beam((x,y,-1.67),(x,y*.42,h(x)-.61),.129,.134)
    for s in (-1,1):
        y=s*1.687
        for x in (.18,2.52,4.87,7.23,9.78):
            b.box((x-.069,x+.069),(y-.069,y+.069),(h(x)-.35,h(x)+1.037),OAK)
        slab(.12,9.83,y-.076,y+.076,.92,1.023,OAK)
        if lod<2:slab(.12,9.83,y-.054,y+.054,.36,.441,OAK)
    if not lod:
        for x,y,s in [(.51,1.32,.2),(.974,1.34,.5),(1.386,1.29,.68),(.69,1.021,.88)]:
            sack(b,x,y,h(x)+.003,s)


def mill_house(b,lod,parts,info):
    building(b,lod)
    landing(b,lod)
    service(b,lod)
    if lod<0:
        # Доступ к цапфам закрыт опорами. Круговой габарит лопастей.
        b.rod((1.27,6.60,-1.69),(2.83,6.60,-1.69),1.943,STONE,16)
        b.box((.0,9.29),(-2.76,-2.059),(-4.8,-2.025),STONE)
        b.box((1.05,3.05),(-2.61,-2.23),(-3.73,-.125),STONE)
        for x in (.32,3.78):
            b.box((x-.247,x+.247),(6.21,6.99),(-4.79,-1.772),STONE)
        return
    if lod==2:distant_drive(b)
    else:power(b,lod,parts)
    if lod<2:
        for prev,after in zip(info,info[1:]):
            for j in range(6):
                b.add([prev[j],prev[j+1],after[j+1],after[j]],[(0,1,2,3)],EARTH)

    if lod==1:
        b.tags=[({ROCK:STONE,BLACK:OAK,IRON:OAK}.get(mat,mat),axis,age)
                for mat,axis,age in b.tags]

def service(b,lod):
    # Низкий причал плотника на восточном откосе. Спуск с середины
    # берега свободен, стойки вдоль воды оставляют вид на ось.
    b.box((7.07,8.993),(1.835,12.76),(-.873,-.553),OAK)
    if lod<0:
        b.box((7.082,7.196),(1.905,12.685),(-.84,.182),OAK)
        b.box((7.13,8.94),(12.48,12.65),(-.8,.165),OAK)
        for t in (2.,5.45,8.96,12.4):
            b.box((7.29,7.55),(t-.14,t+.14),(-4.84,-.755),OAK)
        return
    b.box((7.096,7.195),(1.905,12.685),(.14,.223),OAK,Y)
    b.box((7.12,8.86),(12.49,12.61),(.14,.225),OAK,X)
    for i in range(7):
        y=2.+i*1.749
        b.box((7.071,7.209),(y-.078,y+.078),(-1.04,.267),OAK)
    if lod==2:return
    for i in range(4):
        t=2.+i*3.49
        b.wet=.67
        b.rod((7.43,t,-4.84),(7.43,t,-.73),.179,OAK,9,.142)
        b.beam((7.43,t,-1.956),(8.44,t,-.841),.14,.167)
        b.wet=0.
    if not lod:
        for i in range(41):
            y=1.838+.266*i
            b.box((7.034+b.rng.uniform(-.041,.039),8.996),(y,y+.26),(-.578,-.529),OAK,X)
    # Подклет на прибрежной отмостке. Бутовые выступы и сваи удерживают грунт.
    b.wet=.58
    b.box((-.111,.644),(-4.68,12.94),(-4.95,-2.945),STONE)
    for i in range(24):
        t=-4.442+i*.744
        b.box((.0,.705), (t-.351,t+.366),(-3.645,-2.836+b.rng.uniform(-.046,.028)),STONE)
    b.wet=0.
    if lod:return
    for i in range(32):
        y=-5.634+i*.628
        x=8.014+b.rng.uniform(-.19,.084)
        b.wet=.70
        b.rod((x,y,-4.86),(x,y,b.rng.uniform(-3.16,-2.63)),b.rng.uniform(.093,.132),OAK,8)
        for j in range(2):
            x=b.rng.uniform(7.46,8.19)
            z=b.rng.uniform(-3.722,-3.45)
            b.rod((x,y,-4.54),(x+.074,y+.093,z+.223),.41,STONE,6,.25)
    b.wet=0.

def dryer(b,lod,half,length,level):
    """На всех расстояниях заготовки лежат на отдельных открытых полках."""
    n=round(length/3.2)
    span=length/n
    for s in (-1,1):
        x=s*(half-.13)
        def band(a,c):
            return sorted((x-s*a,x-s*c))
        if lod<0:
            b.box(band(-.10,1.05),(-.09,length+.09),(-1.76,level-.44),OAK)
            continue
        b.box(band(-.18,.18),(-.49,length+.49),(level-.174,level+.049),OAK)
        for j in range(n+1):
            y=j*span
            if lod==2:
                # На дальнем уровне стойка сохраняет сечение без промежуточного излома.
                b.beam((x,y,-1.76),(x,y,level),.206,.194)
                continue
            b.box((x-.103,x+.103),(y-.097,y+.097),(-1.76,level),OAK)
            if j<n:b.beam((x,y,level-.86),(x,y+.82,level-.18),.098,.131)
            if j:b.beam((x,y,level-.83),(x,y-.83,level-.18),.106,.13)
            b.beam((x,y,level),(0.,y,level+half*.76),.135,.145)
            if s>0:b.beam((-x,y,level-.23),(x,y,level-.23),.16,.19)
            if j==n:continue
            a,c=y+.18,y+span-.18
            for v in (a+.051,c-.051):
                b.box(band(.85,.96),(v-.05,v+.05),(-1.5,level-.62),OAK)
                if not lod:b.box(band(.036,.131),(v-.05,v+.05),(-1.5,level-.62),OAK)
            for k in range(5):
                z=level-2.44+k*.366
                b.box(band(-.009,1.02),(a,c),(z-.078,z),BOARD)
                if not lod:
                    for v in (a+.052,c-.052):
                        b.box(band(.006,.98),(v-.046,v+.046),(z-.16,z-.078),OAK)
                if not k and j%3==1:continue
                # В дальних рядах несколько соседних заготовок сливаются в пачку.
                count=int((c-a)/.186)
                skip=(j*5+k*7+s)%count
                if lod:
                    for part in range(3):
                        if k==4 and (part+j)%4==1:continue
                        v=a+part*(c-a)/3
                        b.tone=.83+.11*((k+part+j)%4)
                        b.box(band(.013,.85),(v+.028,v+(c-a)/3-.022),(z,z+.093),'Clay')
                else:
                    for t in range(count):
                        if t==skip or (k==4 and j%2 and t>count//2):continue
                        v=a+.012+t*(c-a)/count
                        front=b.rng.uniform(-.027,.023)
                        b.tone=b.rng.uniform(.82,1.21)
                        # Кромки выступают за край настила, в глубине плашки лежат плашмя.
                        b.box(band(front,front+.394),(v,v+.165),(z,z+b.rng.uniform(.053,.073)),'Clay')
                    if (k+j)%4:
                        b.box(band(.44,.846),(a+.08,c-.055),(z,z+.064),'Clay')
                b.tone=None
        if lod==2:
            # Доски с сырцом на ребро, с воздухом между ними даже из ворот.
            for k in range(4):
                z=level-2.44+k*.441
                b.box(band(.014,.93),(.18,length-.18),(z-.05,z+.122),EARTH)
    if lod>=0:roof(b,max(lod,1),-half-.44,half+.44,-.58,length+.58,level+.012,half*.784,0.)


def kiln_roof(b,lod):
    # Рама не опирается на горячую кладку. Передний щипец открыт.
    for s in (-1,1):
        x=s*2.88
        for y in (-2.77,2.43):
            b.box((x-.123,x+.123),(y-.123,y+.123),(-.69,3.37),OAK)
            if lod not in (0,1):continue
            b.beam((x,y,2.29),(x-s*1.04,y,3.18),.146,.17)
            b.beam((x,y,2.18),(x,y+(1.15 if y<0 else -1.15),3.24),.146,.16)
            if s==1:
                b.box((-3.05,3.05),(y-.116,y+.116),(3.10,3.315),OAK)
                b.box((-1.51,1.51),(y-.069,y+.069),(4.34,4.49),OAK)
                b.box((-.078,.078),(y-.08,y+.08),(3.21,5.63),OAK)
            if not lod:
                b.box((x-.182,x+.182),(y-.184,y+.184),(-.61,.086),ROCK)
                b.rod((x,y-.14,2.35),(x,y+.14,2.35),.026,NEW,7)
        if lod>=0:b.box((x-.12,x+.12),(-3.29,3.02),(3.25,3.47),OAK)
        if lod in (0,1):
            for j in range(9 if not lod else 3):
                y=-2.77+5.20*j/(8 if not lod else 2)
                b.beam((s*3.23,y,3.223),(0,y,5.762),.133,.161)
    if lod in (0,1):b.box((-.078,.078),(-3.33,2.96),(5.556,5.78),OAK)
    if lod>=0:roof(b,max(lod,1),-3.46,3.46,-3.47,3.10,3.32,2.65,0.)


def kiln(b,lod):
    kiln_roof(b,lod)
    if lod<0:
        b.box((-2.29,2.29),(-2.16,2.12),(-.61,1.96),STONE)
        return
    # Два сводчатых канала в широкой нижней части. Стенки и задняя перемычка.
    for a,c in [(-2.27,-1.52),(-.5,.5),(1.52,2.27)]:
        b.box((a,c),(-2.06,2.04),(-.74,1.15),STONE)
    b.box((-2.27,2.27),(1.67,2.06),(-.64,1.98),STONE)
    key=OAK if lod==2 else BLACK
    for x in (-1.01,1.01):
        b.soot=.94
        b.box((x-.51,x+.51),(1.60,1.68),(-.6,.98),key)
        # Лоток поднимается внутрь склона. Закопчённые стенки уходят в глубину.
        b.solid(*[[(x-.51,y,-.55),(x+.51,y,-.55),(x+.51,y,z),(x-.51,y,z)]
                  for y,z in [(-2.17,.094),(1.68,.342)]],EARTH)
        if lod!=2:
            for d in (-.496,.496):
                b.box((x+d-.016,x+d+.016),(-2.065,1.64),(-.16,.464),ROCK)
        # Малый подъём свода. С тыла устья щели в поде открываются вверх.
        n=(12,8,4)[lod]
        def arch(i,r=.51):
            t=math.pi*i/n
            return (x+r*math.cos(t),.45+r*math.sin(t))
        for j in range(n):
            l,r=arch(j+1),arch(j)
            b.soot=.68
            b.profile([l,r,(r[0],1.15),(l[0],1.15)],(-2.066,-1.57),STONE)
            if lod==2:continue
            b.soot=.32+.58*math.sin((j+.5)*math.pi/n)
            b.tone=b.rng.uniform(.78,1.13)
            # Покрасневшая кладка. Отколотые и спёкшиеся края на горячей стороне.
            edge=b.rng.uniform(.697,.756)
            b.profile([arch(j+.015),arch(j+.015,edge),arch(j+.985,edge),arch(j+.985)],
                      (b.rng.uniform(-2.213,-2.158),-2.01),'Clay')
            if not lod:
                b.soot=.92
                b.profile([arch(j,.489),arch(j,.546),arch(j+1,.541),arch(j+1,.501)],
                          (b.rng.uniform(-2.235,-2.215),-2.124),ROCK)
                for k in range(7):
                    y=-1.60+k*.462
                    b.profile([l,r,(r[0],1.15),(l[0],1.15)],(y,y+.388),ROCK)
            b.tone=None
        b.soot=0.
        if lod!=2:
            for s in (-1,1):
                for i in range(3):
                    b.soot=.28+.16*i
                    ashlar(b,*sorted((x+s*.51,x+s*.718)),i*.23-.235,i*.23-.009,
                           -2.202,-2.00,b.rng,key=ROCK,trim=not lod)
        b.soot=0.
    # Разомкнутый верх. Дно над сводами и передняя, боковые щеки.
    for s in (-1,1):
        b.box(sorted((s*1.74,s*2.27)),(-2.061,1.67),(1.149,1.98),STONE)
    b.box((-1.74,1.74),(-2.062,-1.57),(1.15,1.98),STONE)
    if lod:
        b.box((-1.74,1.74),(-1.57,1.67),(1.06,1.15),STONE)
        return
    # Неровная перевязка. Жар темнее всего над замками обеих арок.
    for i,(lo,hi) in enumerate([(1.15,1.406),(1.406,1.728),(1.728,1.979)]):
        n=(9,7,10)[i]
        edges=[-2.266]+[-2.266+4.532*j/n+b.rng.uniform(-.117,.117) for j in range(1,n)]+[2.266]
        for j,(a,c) in enumerate(zip(edges,edges[1:])):
            ashlar(b,a+.004,c-.004,lo,hi-.005,b.rng.uniform(-2.144,-2.10),
                   -2.014,b.rng,key=ROCK,tone=b.rng.uniform(.73,1.08))
    for a,c in [(-2.27,-1.69),(-.344,.344),(1.69,2.27)]:
        for i in range(5):
            ashlar(b,a,c,.23*i,.23*(i+1)-.006,b.rng.uniform(-2.146,-2.073),-2.01,
                   b.rng,key=ROCK,tone=b.rng.uniform(.78,1.075))
    # Огонь оставляет два пятна с неровным краем. Интерполяция по вершинам
    # объединяет полосы на стыках разных камней.
    b.fire_end=len(b.faces)
    b.soot=0.
    for s in (-1,1):
        for j in range(9):
            y=-2.07+j*.457
            b.box(sorted((s*1.722,s*2.302)),(y,y+.452),(1.954,b.rng.uniform(2.013,2.078)),ROCK)
        for j in range(6):
            x=-1.714+j*.573
            b.box((x,x+.566),sorted((s*1.59,s*2.074)),(1.954,b.rng.uniform(2.018,2.061)),ROCK)


def yard_grade(samples,x,y):
    """Высота девятого выпуска у вещи с учётом уклона к ручью."""
    u,v=x*2+72,y*2+52
    i,j=int(u),int(v)
    def row(k):return samples[k][i]*(1-u+i)+samples[k][i+1]*(u-i)
    return row(j)*(1-v+j)+row(j+1)*(v-j)


def clay_floor(b,lod,grade):
    # Растоптанные пятна сходят под дёрн, колея идёт от края дороги L30.
    if lod<0:return
    b.mat=Matrix.Identity(4)
    rand=random.Random(137)
    def soil(x,y,lift):return (x,y,grade(x,y)+lift)
    def patch(x,y,w,d,h,key,seed):
        n=(94,34,13)[lod]
        rings=(8,5,2)[lod]
        points=[soil(x,y,h)]
        faces=[]
        edge=random.Random(seed)
        factors=[edge.uniform(.94,1.06) for _ in range(n)]
        for j in range(1,rings+1):
            t=j/rings
            for i in range(n):
                a=math.tau*i/n
                k=t*(1+(factors[i]-1)*t)
                u,v=x+w*math.cos(a)*k,y+d*math.sin(a)*k
                points.append(soil(u,v,h+rand.uniform(-.005,.006) if j<rings else -.022))
                m=1+(j-1)*n+i
                p=1+(j-1)*n+(i+1)%n
                if j==1:faces.append((0,m,p))
                else:faces.extend(((m-n,m,p),(m-n,p,p-n)))
        b.tone=.97
        start=len(b.faces)
        b.add(points,faces,key)
        def worked(p):
            undulation=math.sin(.79*p.x+1.20*p.y)*.5+.5*math.sin(.51*p.x-1.11*p.y)
            return .152+.126*undulation,.107+.087*undulation
        for f in range(start,len(b.faces)):b.paints[f]=worked
        if not lod:
            # Стебли по границе дёрна, а не внутри рабочего круга.
            for x0,y0,z0 in points[-n:]:
                if x0>4. and y0< -6. or edge.random()<.30:continue
                for j in range(edge.randint(2,5)):
                    u=x0+edge.uniform(-.42,.42)
                    v=y0+edge.uniform(-.4,.4)
                    h=edge.uniform(.08,.27)
                    a=edge.random()*math.pi
                    across=V((math.cos(a),math.sin(a),0))*h*.59
                    foot=V(soil(u,v,-.033))
                    tip=foot+Z*h+X*.048
                    b.add([foot-across,foot+across,tip+across,tip-across],[(0,1,2,3)],'Foliage')
        b.tone=None
    patch(2.84,-.64,12.6,11.9,.023,EARTH,8)
    if lod==2:return
    patch(1.72,10.96,5.63,10.32,.041,EARTH,41)
    patch(-18.35,-12.63,14.7,6.52,.021,EARTH,118)
    # Пара ободов с колеёй 1,58 м, как у воза из мастерской geraete.
    prev=None
    steps=52 if lod==0 else 17
    def track(pt):
        # Утопленный след, растёртые плечи, прерывистая глина на дне.
        t=((pt.y+13.36)*.83-(pt.x-13.72)*.56)/11.5
        a=(pt.x-13.72+6.64*t+.35*math.sin(math.pi*t))*.83+(pt.y+13.36-9.39*t)*.56
        press=max(0.,1.-abs(abs(a)-.79)*4.65)
        press*=max(0.,min(1.,t*12,(1.-t)*8))*(.65+.24*math.sin(23*t+2.7*a)+.11*math.cos(61*t))
        return .15+.26*press,.14+.44*press
    for i in range(steps+1):
        t=i/steps
        x=13.72-6.64*t-.35*math.sin(math.pi*t)
        y=-13.36+t*9.39
        p=[]
        for a,z in [(-2.,-.02),(-1.39,.049),(-.94,.054),(-.865,.064),(-.74,.039),(-.65,.057),
                    (0.,.062),(.65,.057),(.74,.039),(.865,.064),(.94,.054),(1.39,.049),(2.,-.02)]:
            if abs(a)>1.3:a+=rand.uniform(-.24,.24)
            a+=.042*math.sin(t*19)+rand.uniform(-.015,.015)
            p.append(soil(x+a*.83,y+a*.56,z*min(1.,t*7)+(1.-min(1.,t*7))*(-.012)+.003*rand.random()))
        if prev:
            for j in range(len(p)-1):
                b.tone=.96
                b.add([prev[j],prev[j+1],p[j+1],p[j]],[(0,1,2),(0,2,3)],EARTH)
                for f in (-1,-2):b.paints[len(b.faces)+f]=track
        prev=p
    b.tone=None
    b.wet=0.


def hearth_scatter(b,lod,grade):
    """Выгребленная зола. Обломки обжига на пепле, часть присыпана."""
    if lod not in (0,1):return
    rng=random.Random(1430)
    for x in (-1.01,1.01):
        def bottom(u,v):
            p=b.mat@V((u,v,0))
            return grade(p.x,p.y)-p.z
        def ash(u,v):
            swell=max(0.,1-math.hypot((u-x)*1.12,(v+2.335)*.91))
            return bottom(u,v)+.027+.103*swell
        # Мелкий пепел растянут граблями, реже к краю.
        count=31 if not lod else 9
        rings=5 if not lod else 2
        points=[(x,-2.36,ash(x,-2.36))]
        faces=[]
        b.soot=.30
        for k in range(rings):
            for j in range(count):
                angle=math.tau*j/count
                extent=(k+1)/rings*rng.uniform(.90,1.12)
                u=x+math.cos(angle)*extent
                v=-2.36+1.23*math.sin(angle)*extent
                z=ash(u,v)+rng.uniform(-.011,.013)
                if k==rings-1:z-=.041
                points.append((u,v,z))
                a=1+k*count+j
                c=1+k*count+(j+1)%count
                if k:faces.extend(((a-count,a,c),(a-count,c,c-count)))
                else:faces.append((0,a,c))
        b.add(points,faces,ROCK)
        if lod:continue
        for j in range(87):
            u,v=x+rng.uniform(-1.06,1.06),-2.20-rng.uniform(.12,1.51)
            z=ash(u,v)
            size=rng.uniform(.022,.056)
            if j%5==1:
                b.soot=.05
                b.tone=rng.uniform(.83,1.21)
                t=rng.random()*math.tau
                r=rng.uniform(.056,.157)
                ring=[(u+r*math.cos(t+a),v+r*.78*math.sin(t+a),z+off)
                      for a,off in [(0,.061),(2.28,-.017),(4.08,.015),(5.12,.025)]]
                b.solid([(a,c,h-.032) for a,c,h in ring],ring,TILE)
            else:
                b.soot=rng.uniform(.19,.62)
                b.tone=rng.uniform(.82,1.14)
                b.rod((u,v,z-.045),(u+.009,v+.012,z+size*.39),size,
                      BLACK if j%3 else ROCK,4+j%3,size*.82)
    b.soot=0.
    b.tone=None


def firewood(b,lod):
    """Те же лежни, упоры, раскатка и поленья, что у уличного образца."""
    if lod==2:return
    if lod:
        b.box((-.83,.83),(-.278,.278),(-.068,.703),OAK)
        return
    folder=str(HERE.parent/'geraete')
    sys.path.insert(0,folder)
    try:
        spec=importlib.util.spec_from_file_location('street_stock',Path(folder)/'street.py')
        stock=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(stock)
    finally:
        sys.path.remove(folder)
    def billets(group,name,role,a,c,r,n):
        b.tone=b.rng.uniform(.70,1.19)
        # Разброс торцов в длину, ось и шаг поленьев образца сохранены.
        a=(a[0],a[1]+b.rng.uniform(-.041,.039),a[2])
        b.rod(a,c,r,'Bark',12)
        b.rod(a,(a[0],a[1]-.005,a[2]),r*.89,NEW,12)
        b.tone=None
    def support(group,name,role,center,size):
        spans=[(p-w/2,p+w/2) for p,w in zip(center,size)]
        if role=='support':spans[2]=(-.08,spans[2][1])
        b.box(*spans,OAK)
    stock.beam=billets
    stock.box=support
    stock.firewood(None)


def finished_tiles(b,lod):
    """Желоба на двух подкладках, стопы как внизу Mendel I, 24v."""
    if lod==2:return
    if lod<0:
        b.box((-.84,.84),(-.46,.46),(-.1,.71),OAK)
        return
    for y in (-.35,-.091,.091,.35):
        b.box((-.862,.862),(y-.047,y+.047),(-.086,.072),OAK)
    b.tile_stock=[]
    for i in range(6):
        x=(i-2.5)*.274
        for row in (-1,1):
            v=row*.24
            count=9+(2*i+row)%6
            if lod:
                start=len(b.faces)
                b.box((x-.125,x+.125),(v-.215,v+.215),(.071,.147+.04*count),TILE)
                b.tile_stock.append((start,len(b.faces),b.mat.inverted(),x,v))
                continue
            for j in range(count):
                u=x+b.rng.uniform(-.008,.008)
                y=v+b.rng.uniform(-.019,.019)
                z=.072+j*.041
                b.tone=b.rng.uniform(.74,1.23)
                profile=[(u+r*math.cos(a),z+r*math.sin(a)*.78)
                         for r,arc in ((.126,range(7)),(.099,range(6,-1,-1))) for indices in arc
                         for a in [math.pi*indices/6]]
                start=len(b.faces)
                b.profile(profile,(y-.213,y+.213),TILE)
                b.tile_stock.append((start,len(b.faces),b.mat.inverted(),u,y))
    b.tone=None


def pit(b,lod,grade):
    # Обвалованная яма для замочки глины. Мокрое дно над общим рельефом,
    # врезка сделана в насыпь двора. Неподвижная глина без течения.
    x,y=-.54,-6.62
    h=grade(x,y)
    b.mat=frame((x,y,h))
    if lod==2:return
    if lod<0:
        b.box((-1.58,1.58),(-1.06,1.06),(-.23,.29),OAK)
        return
    # Глиняная обваловка до середины щитов. На наружной кромке уходит под землю.
    ring=[]
    fs=[]
    n=48 if not lod else 20
    for j in range(3):
        for i in range(n):
            angle=math.tau*i/n
            # Один радиус на внутреннюю кромку и подошву, без перекрёстных складок.
            r=(abs(math.cos(angle))**9+abs(math.sin(angle))**9)**(-1/9)
            if j==2:r*=1.143+.041*math.sin(5*angle)+.023*math.cos(9*angle)
            u=r*math.cos(angle)*(1.34+.16*j)
            v=r*math.sin(angle)*(.79+.18*j)
            z=grade(x+u,y+v)-h-.018 if j==2 else .254-j*.059+b.rng.uniform(-.041,.039)
            ring.append((u,v,z))
            if j:
                a=n*j+i
                c=n*j+(i+1)%n
                fs.extend([(a-n,a,c),(a-n,c,c-n)])
    b.add(ring,fs,EARTH)
    b.wet=.92
    b.tone=.82
    b.box((-1.4,1.4),(-.88,.88),(-.19,.124),'Clay')
    b.wet=0.
    b.tone=None
    for s in (-1,1):
        b.box((-1.46,1.46),(s*.9-.044,s*.9+.044),(-.26,.345),BOARD,X)
        b.box((s*1.41-.05,s*1.41+.05),(-.867,.867),(-.27,.352),BOARD,Y)
        if lod:continue
        for t in (-1,0,1):
            b.rod((t*1.24,s*.986,-.21),(t*1.24+.022,s*.986,.464),.068,OAK,7,.056)
    if lod:return
    # Влажная масса с замятыми гребнями после лопаты, в середине гладкое дно.
    pts=[]
    faces=[]
    b.wet=.85
    for j in range(24):
        for i in range(39):
            u=(i-19)*.072
            v=(j-11.5)*.075
            t=math.hypot(u*.79,v*1.12)
            r=max(.0,min(1.,(t-.23)*1.7))
            z=.135+r*(.085+.041*math.sin(13*u+5*v)+.028*math.cos(15*v-4*u)+b.rng.uniform(-.02,.024))
            pts.append((u,v,z))
            if i and j:
                k=len(pts)-1
                faces.extend(((k-40,k-39,k),(k-40,k,k-1)))
    start=len(b.faces)
    b.add(pts,faces,'Clay')
    def mud(p):
        r=math.hypot((p.x-x)*.84,(p.y-y)*1.22)
        return .46+.29*max(0.,1.-r),.92
    for f in range(start,len(b.faces)):b.paints[f]=mud
    # Вода между гребнями. Плотная взвесь глины оставляет поверхность бурой.
    b.soot=.06
    b.tone=1.09
    b.box((-1.326,1.326),(-.83,.83),(.128,.162),EARTH)
    b.soot=0.
    b.wet=0.
    b.tone=None


def moulding_table(b,lod):
    if lod==2:return
    if lod<0:
        b.box((-.972,.972),(-.398,.398),(-.2,.92),OAK)
        return
    for s in (-1,1):
        for t in (-1,1):
            b.box((s*.78-.067,s*.78+.067),(t*.293-.064,t*.293+.064),(-.22,.866),OAK)
        b.box((-.86,.86),(s*.31-.04,s*.31+.04),(.706,.833),OAK)
    for i in range(4):b.box((-1.,1.),(-.426+i*.214,-.216+i*.214),(.832,.906),BOARD)
    if lod:return
    # Сквозная форма на столе Аммана, рядом мокрый ком и рейка для съёма излишка.
    for s in (-1,1):
        b.box((-.65,.107),(s*.138-.018,s*.138+.018),(.906,.996),NEW)
        b.box((-.27+s*.252-.018,-.27+s*.252+.018),(-.12,.12),(.906,.996),NEW)
    b.box((-.25,.35),(.21,.291),(.906,.932),BOARD)
    b.wet=.6
    b.rod((.54,-.093,.906),(.51,-.092,1.083),.268,'Clay',7,.159)
    b.wet=0.


def yard(b,lod,samples):
    def grade(x,y):return yard_grade(samples,x,y)
    clay_floor(b,lod,grade)
    b.mat=frame((5.38,.22,-.394),math.radians(35))
    b.fire_basis=b.mat.inverted()
    b.fire_start=len(b.faces)
    kiln(b,lod)
    hearth_scatter(b,lod,grade)
    pit(b,lod,grade)
    for x,y,angle,obj in [(.55,.35,22,firewood),(.18,-2.35,19,finished_tiles),
                          (-2.06,-2.61,81,moulding_table)]:
        b.mat=frame((x,y,grade(x,y)+.026),math.radians(angle))
        obj(b,lod)
    b.mat=frame((.69,5.75,-.088),math.radians(-7))
    dryer(b,lod,3.29,13.07,3.28)
    b.mat=frame((-11.64,-11.94,.97),math.radians(99))
    dryer(b,lod,2.84,18.55,3.88)
    b.mat=frame((-6.18,-5.66,.3),math.radians(5))
    b.box((-3.05,3.05),(0,10.93),(-2.,.84),STONE)
    b.box((-3.05,3.05),(0,10.93),(.84,3.42),OAK)
    if lod<0:return
    roof(b,max(lod,1),-3.48,3.48,-.47,11.44,3.32,2.89,2.68)
    if lod!=2:
        for i in range(27):
            b.box((-3.032+i*.224,-2.816+i*.224),(-.038,.018),(.669,3.27),BOARD,Z)
        for i in range(3):
            y=1.425+i*3.73
            b.box((3.042,3.112),(y-.46,y+.46),(1.65,2.46),BLACK)
            b.box((3.061,3.245),(y-.51,y+.51),(1.55,1.65),OAK)
            b.box((3.061,3.18),(y-.54,y+.54),(2.41,2.52),OAK)
            for s in (-1,1):b.box((3.065,3.16),(y+s*.46-.052,y+s*.46+.052),(1.63,2.43),OAK)
            if not lod:
                for j in range(5):
                    a=y-.41+j*.165
                    b.box((3.11,3.149),(a,a+.162),(1.666,2.393),BOARD)
                for z in (1.82,2.29):b.box((3.148,3.194),(y-.41,y+.408),(z-.046,z+.046),OAK)
        b.box((-.89,.89),(-.078,.1),(-.3,2.54),BLACK)
        b.box((-1.,1.),(-.146,.10),(2.44,2.66),OAK)

def heat_marks(b,mesh):
    # Отдельный желоб получает одну безразрывную ячейку карты (8 × 12).
    # Первая полоса имеет вертикальные швы в 0,516 и 1,516 ширины плитки.
    for a,c,inv,x,y in getattr(b,'tile_stock',()):
        for f in range(a,c):
            for loop in mesh.polygons[f].loop_indices:
                p=inv @ mesh.vertices[mesh.loops[loop].vertex_index].co
                mesh.uv_layers[0].data[loop].uv=(.202+(p.x-x)*.49,-.064-(p.y-y)*.179)
    if not hasattr(b,'fire_end'):return
    wear=mesh.color_attributes['Wear'].data
    for index in range(b.fire_start,b.fire_end):
        for loop in mesh.polygons[index].loop_indices:
            p=b.fire_basis @ mesh.vertices[mesh.loops[loop].vertex_index].co
            if p.y> -2.025 or p.z>2.04:continue
            u=abs(p.x)-1.01
            v=p.z-.96
            spot=math.exp(-3.15*u*u-1.82*v*v)
            d,g,w,a=wear[loop].color
            g=max(g,spot*(.91+.084*math.sin(11*p.x+19*p.z)))
            wear[loop].color=(max(d,.37+.17*math.sin(3*p.x+6*p.z)),g,w,a)


def make(out):
    survey=json.loads((out/'survey.json').read_text())
    parts=drive_parts()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    rows=[]
    states={row['id']:row['status'] for row in json.loads((HERE/'wachbach.json').read_text())}
    def item(key,name,build,refs,origin,**extra):
        rows.append(dict(id=key,asset=name,status=states.get(key,'trial'),source='art/stadtbefestigung/Wachbach.blend',
                         origin=origin,replaces=refs,**extra))
        for lod in range(3):
            b=Batch(name,'LOD'+str(lod))
            build(b,lod)
            o=b.finish()
            heat_marks(b,o.data)
            o.name=o.data.name='SM_'+name+'_Body_LOD'+str(lod)
            print(o.name,len(o.data.loop_triangles),len(o.material_slots))
        proxy=Batch(name,'Collision')
        build(proxy,-1)
        save_col(proxy)
        # В мастерской все объекты в плане относительно порога мельницы.
        # При экспорте asset.py снимает позу родителя у всех четырёх сеток.
        root=bpy.data.objects.new('Origin_'+name,None)
        bpy.context.scene.collection.objects.link(root)
        x,z,h=origin
        theta=0.
        if 'end' in extra:
            u,v,_=extra['end']
            theta=math.atan2(x-u,z-v)
        root.matrix_world=frame((x+317.4,28.8-z,h-3.80),theta)
        for obj in bpy.context.scene.objects:
            if obj.name=='COL_'+name or obj.name.startswith('SM_'+name+'_'):
                obj.parent=root
    for n,name in [(3,'Oststeg'),(2,'Weststeg')]:
        info=survey[name]
        refs=['SM_Steg_%02d'%n]+['SM_Rampe_Steg_%02d_'%n+s for s in 'AB']
        if n==3:refs+=['SM_Rampe_Steg_01_'+s for s in 'AB']
        item('wachbach_'+name.lower(),name,lambda b,l:passage(b,l,info),refs,
             info['start'],kind='bridge',end=info['finish'])
    item('obere_muehle','Ziegelmuehle',lambda b,l:mill_house(b,l,parts,survey['track']),
         ['SM_obere-muehle'],[-317.4,28.8,3.80],kind='complex',street=[-317.4,31.8],house_tone=.91)
    item('ziegelhof','Ziegelhof',lambda b,l:yard(b,l,survey['yard']),['SM_ziegelhuette','SM_ziegelscheuer'],
         [-344.,56.,4.755],kind='complex',street=[-344.,62.],house_tone=.78)
    for name in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[name]
        col.hide_viewport=col.hide_render=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Wachbach.blend'),compress=True)
    (out/'wachbach.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    assert not dest.is_relative_to(HERE.parents[1])
    make(dest)
