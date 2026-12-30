"""Münzgasse и Pfarrgang. Blender -P muenzgang.py -- внешняя_папка."""
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import CITY, Land, read_plan, combine, move_to, wall_collision
from curtain import curtain, corners, DECK
from mesh import Batch, X, Y, Z, BOARD, OAK, NEW, STONE, TILE, CUT, material, frame
from sanzen import save_col
from stonework import ashlar, rubble
from westzug import far_wall

LIME='Limestone'
POST=8.96
MID=(DECK+POST)/2
RUN=1.13


def layout():
    """X к южному торцу, Y от города. Ноль на оси стены против середины № 16."""
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    axis=next(e['subs'][0][0] for e in plan['L60'] if e['id']=='stadtmauer')
    points=[V((x,-z)) for x,z in axis[:6]][::-1]
    assert points[-2]==V((148,122)) and points[1]==V((148.5,165))
    root=points[-2]
    dx=(points[-1]-root).normalized()
    dy=V((-dx.y,dx.x))
    def height(p):
        return float(land.boden([(p.x,-p.y)])[0])
    h=height(root)
    def ground(u,v):
        # На откосе у башни сетка земли интерполирована между изломами L60.
        # Вход на ход привязан к треугольникам SM_Boden_Stadt, не к сырому DGM.
        stations=[(-4.672,.171874),(-2.25,.071332),(0,h),(2.25,-.186125),(4.509,-.349844)]
        for (a,l),(c,r) in zip(stations,stations[1:]):
            if a<=u<=c:
                return l+(r-l)*(u-a)/(c-a)-h
        return height(root+dx*u+dy*v)-h
    def local(q):
        return V(((q-root).dot(dx),(q-root).dot(dy)))
    # Стык с OstWinkel. Вторая половина разделена щёками, концевой пост открыт.
    local_points=list(map(local,points))
    start=corners(local_points)[1][1]
    line,cuts=corners(local_points[1:4]+[V((-2.25,0)),V((0,0)),V((2.25,0)),local_points[-1]],start)
    names=['MuenzBogen','MuenzPost']
    paths=[(line[:3],cuts[0],cuts[2]),(line[2:],cuts[2],cuts[-1])]
    base=frame((*root,h),math.atan2(dx.y,dx.x))
    def site(p):
        q=base@p.to_3d()
        return [round(q.x,6),round(-q.y,6)]
    def cut(p):
        q=base.to_3x3()@p.normalized().to_3d()
        return [round(q.x,6),round(-q.y,6)]
    def row(key,name,kind,**extra):
        return dict(id=key,asset=name,kind=kind,status='accepted',
                    source='art/stadtbefestigung/Tower16.blend',
                    origin=[148.,-122.,round(h,6)],street=site(V((0,-5))),
                    house_tone=.899,**extra)
    rows=[row('tower_16','Tower16','complex',replaces=['SM_turm-16'])]
    # Отдельная привязка башни в середине городской грани у земли.
    rows[0]['origin']=site(V((0,-4)))+[.164094]
    rows[0]['street']=site(V((0,-8)))
    for name,key,(path,a,b) in zip(names,['muenz_bend','muenz_post'],paths):
        rows.append(row('curtain_'+key,name,'wall',path=list(map(site,path)),
                        cuts=[cut(a),cut(b)],width=1.60,walk_height=DECK,
                        length_m=round(sum((p-q).length for p,q in zip(path,path[1:])),6)))
    return rows,dict(ground=ground,paths=paths,passages={names[0]:[],names[1]:[1,2,3]})


def joint_cover(b,site,lod):
    """Торец двухскатного верха HofRingStadt скрыт в плече парапета."""
    line=site['paths'][0][0]
    p=line[1]
    d=(line[2]-line[0]).normalized()
    x=V((-d.y,d.x))
    h=DECK+site['ground'](*p)
    def course(points,low,high,key):
        b.solid(*[[(*(p+d*u+x*v),h+z) for u,v in points] for z in (low,high)],key)
    # Косой нос не ловит идущего вплотную к полевой стенке.
    profile=[(-1.48,.39),(-.84,.086),(.84,-.195),(1.6,.392)]
    if lod:
        course(profile,-.03,.82,STONE)
        return
    course(profile,-.03,.745,STONE)
    for (a,y),(c,z) in zip(profile,profile[1:]):
        if c<=a:continue
        n=3 if c-a>1. else 1
        for i in range(n):
            t=i/n+.003
            u=(i+1)/n-.003
            l,r=a+t*(c-a),a+u*(c-a)
            course([(l,.404),(l,y+(z-y)*t-.018),(r,y+(z-y)*u-.018),(r,.404)],.742,.82,LIME)


def deck(b,lod,x0,x1,y0,y1,h):
    if lod:
        b.box((x0,x1),(y0,y1),(h-.12,h),OAK)
        return
    count=round((y1-y0)/.208)
    for i in range(count):
        y=y0+(y1-y0)*i/count
        b.box((x0,x1),(y,y+(y1-y0)/count-.003),(h-.072,h),BOARD,X)
    for x in (x0+.067,(x0+x1)*.5,x1-.067):
        b.box((x-.066,x+.066),(y0,y1),(h-.245,h-.072),OAK,Y)


def rail(b,lod,a,c,h,top):
    a,c=V(a),V(c)
    if lod<0:
        b.beam((*a,h+(top-h)/2),(*c,h+(top-h)/2),.12,top-h,STONE)
        return
    n=max(1,math.ceil((c-a).length/2.36))
    for k in range(n+1):
        p=a.lerp(c,k/n)
        b.beam((*p,h-.16),(*p,top-.10),.132,.132)
        if not lod:
            v=(c-a).normalized()
            b.rod((*p,top-.31),(*(p+V((-v.y,v.x))*.087),top-.31),.019,OAK,7)
    for z in [top-.064,top-.60]:
        b.beam((*a,z),(*c,z),.127,.127)


def stair(b,lod,side,y,h):
    start=-side*RUN
    # Две встречные ветви, 11 проступей на подъём 2,12. COL плавный.
    if lod:
        b.solid(*[[(x,t,z+off) for t,off in ((y-.52,-.145),(y+.52,-.145),(y+.52,0),(y-.52,0))]
                  for x,z in [(start,h),(-start,h+MID-DECK)]],OAK)
    if lod<0:
        return
    for v in (y-.53,y+.53):
        b.beam((start,v,h-.10),(-start,v,h+MID-DECK-.10),.102,.182)
    if not lod:
        for i in range(11):
            a=start+side*2*RUN*i/11
            z=h+(i+1)*(MID-DECK)/11
            b.box(sorted((a,a+side*(2*RUN/11+.012))),(y-.55,y+.55),(z-.075,z),BOARD,Y)
    # Поручень со стороны просвета, оставляет свободным разворот на площадке.
    b.beam((start,-2.36,h+.83),(-start,-2.36,h+MID-DECK+.83),.071,.074)
    for x,z in ((start,h),(-start,h+MID-DECK)):
        b.beam((x,-2.36,z-.13),(x,-2.36,z+.84),.09,.09)


def tower(b,lod):
    # Контур L60, глубина 3,20 м, тыл целиком на городской стороне стены.
    b.age=.69
    b.wet=.45
    b.box((-2.25,2.25),(-4.,-.8),(-1.61,.39),STONE)
    b.wet=0.
    b.box((-2.25,2.25),(-4.,-.8),(.39,DECK-.135),STONE)
    b.box((-2.25,2.25),(-4.,-.80),(DECK-.135,DECK),STONE)
    # Восточная грань поднята над парапетом самого прясла. Между
    # щёками на уровне хода проход остаётся сквозным.
    if lod:
        b.box((-2.25,2.25),(.36,.80),(6.12,10.),STONE)
    else:
        b.box((-2.25,2.25),(.36,.80),(6.12,7.50),STONE)
        b.box((-2.25,2.25),(.36,.80),(8.14,9.83),STONE)
        for l,r in [(-2.25,.84),(1.02,2.25)]:
            b.box((l,r),(.36,.80),(7.50,8.14),STONE)
        for z in (7.38,8.14):
            b.box((.659,1.19),(.324,.837),(z,z+.119),CUT)
        for i in range(7):
            b.box((-2.28+i*.65,-1.637+i*.65),(.308,.855),(9.82,10.),LIME)
    for side in (-1,1):
        b.box(sorted((side*1.945,side*2.25)),(-.80,.36),(7.13,9.83),STONE)
        if lod>=0:
            b.box(sorted((side*1.902,side*2.29)),(-.80,.33),(9.83,10.),LIME)
    for side in (-1,1):
        x=sorted((side*1.945,side*2.25))
        if lod<0 or lod==2:
            b.box(x,(-4.,-.80),(DECK,POST+.87),STONE)
        else:
            # Свет на южную площадку поворота и на нижний вход с севера.
            y,z=(-2.14,MID+1.06) if side==1 else (-1.52,DECK+1.19)
            b.box(x,(-4.,-.80),(DECK,z),STONE)
            b.box(x,(-4.,-.80),(z+.62,POST+.87),STONE)
            for a,c in [(-4,y-.09),(y+.09,-.8)]:
                b.box(x,(a,c),(z,z+.62),STONE)
            for t in (z-.127,z+.62):
                b.box(sorted((1.942*side,2.291*side)),(y-.254,y+.254),(t,t+.124),CUT)
            if not lod:
                rng=random.Random(63+side)
                for edge in (-4.,-1.11):
                    t=.28
                    for i in range(37):
                        end=min(POST+.87,t+rng.uniform(.222,.37))
                        if end-t<.046:break
                        l,r=(-4.017,-4.+rng.uniform(.30,.57)) if edge==-4 else (-.8-rng.uniform(.29,.49),-.793)
                        ashlar(b,l,r,t,end-.009,-2.278,-2.06,rng,lambda p:V((-p[1]*side,p[0],p[2])),
                               rng.uniform(.86,1.02),.62,True,LIME)
                        t=end
        if lod>=0:
            for i in range(5 if not lod else 1):
                step=3.246/(5 if not lod else 1)
                b.box(sorted((side*1.902,side*2.29)),(-4.048+step*i,-4.052+step*(i+1)),(POST+.87,10.),LIME)
        if not lod:
            # Камни сырого цоколя под прямой боковой щекой и следы стяжек.
            rubble(b,-4.,-.81,-.22,[.257,.16,.205,.188],463+side,
                   lambda p:V((side*(2.25-p[1]),p[0],p[2])),back=.08)
            for y in (-3.61,-2.36,-1.01):
                b.box(sorted((side*2.16,side*2.31)),(y-.077,y+.077),(DECK-.28,DECK-.11),OAK,X)
            for y in (-3.905,-2.4,-.79):
                b.box(sorted((side*2.15,side*2.32)),(y-.084,y+.084),(POST-.30,POST-.095),OAK,X)
    if not lod:
        rubble(b,-2.25,2.25,-.13,[.265,.164,.225,.186],437,
               lambda p:V((p[0],-4.+p[1],p[2])),back=.08)
        # Гнёзда выпущенных поперечин под входом и постом.
        for x in (-1.68,-.42,1.05,1.68):
            b.box((x-.085,x+.085),(-4.108,-3.45),(DECK-.276,DECK-.10),OAK,Y)
    # Нижний вход через ход. Подъём с возвратом в открытый люк.
    if lod<2:
        stair(b,lod,1,-1.69,DECK)
        stair(b,lod,-1,-3.10,MID)
        deck(b,lod,RUN,1.965,-3.90,-.85,MID)
        deck(b,lod,-1.965,-RUN,-3.96,-2.39,POST)
        deck(b,lod,-1.965,1.965,-2.39,.36,POST)
        rail(b,lod,(-1.92,-3.91),(1.92,-3.91),DECK,DECK+1.)
        rail(b,lod,(1.20,-3.83),(1.91,-3.83),MID,MID+.95)
        rail(b,lod,(-1.14,-2.43),(1.92,-2.43),POST,POST+.87)
    else:
        b.box((-1.956,1.956),(-4.,.36),(POST-.24,POST),OAK)
    rail(b,lod,(-2.01,-3.942),(2.01,-3.942),POST,10.)
    if lod==0:
        # Торцы выпусков ложатся на полевую стенку.
        for x in (-1.71,-.68,.56,1.72):
            b.box((x-.077,x+.077),(.21,.88),(POST-.251,POST-.082),OAK,Y)
    if lod>=0:
        for y in (-3.945,.29):
            b.box((-2.15,2.15),(y-.106,y+.106),(POST-.318,POST-.076),OAK,X)
            if lod!=2:
                for s in (-1,1):
                    b.beam((s*1.98,y,POST-1.05),(s*1.26,y,POST-.24),.146,.146)
        # Лежень в тылу над лестничным проёмом, без пола над головой.
        b.box((-RUN,1.99),(-4.04,-3.86),(POST-.076,POST),BOARD,X)
        # Стойки и короткие подкосы у поворота и у входа.
        for x in (-1.86,1.86):
            b.box((x-.085,x+.085),(-4.,-3.835),(DECK,POST-.316),OAK,Z)
        if lod!=2:
            for y in (-3.77,-.96):
                b.beam((1.94,y,MID-.84), (1.145,y,MID-.20),.133,.138)
            for y in (-3.82,-2.38):
                b.box((1.13,1.27),(y-.063,y+.063),(DECK,MID-.135),OAK,Z)
    # Южный торец хода над возвратом к замку. Низкое закрытие от падения.
    rail(b,lod,(2.27,-.82),(4.43,-.82),DECK-.18,DECK+.84)
    rail(b,lod,(4.43,-.82),(4.43,.46),DECK-.18,DECK+.84)
    if lod>=0:
        # Пять плит на открытом конце у стены замка. Следуют уклону настила.
        for i in range(5):
            b.solid(*[[(x,y,6.32-.16405-(x-2.25)*.0725+t)
                       for y,t in [(.306,-.053),(.855,-.053),(.855,.114),(.306,.081)]]
                      for x in (2.247+i*.45,2.69+i*.45)],LIME)


def worn(b,number,z):
    """Профиль камня по ширине. Вытоптанная середина, отдельно стёсанный нос."""
    rng=random.Random(741+number)
    a=number*.34
    n=14
    def profile(i):
        x=-.82+1.64*i/n
        track=math.exp(-((x+.07*math.sin(number*1.3))/.38)**2)
        wear=track*(.022+.004*math.sin(number))+.002*rng.random()
        lip=.019+wear+rng.uniform(-.004,.003)
        top=z-wear
        return [(x,a+.008,z-.204),(x,a+.338,z-.204),(x,a+.338,z-.004),
                (x,a+.131,top+.001),(x,a+.029,top-.004),
                (x,a+.004,top-lip*.54),(x,a,top-lip)]
    pts=sum([profile(i) for i in range(n+1)],[])
    size=7
    faces=[tuple(range(size-1,-1,-1)),tuple(range(n*size,(n+1)*size))]
    for j in range(n):
        for i in range(size):
            k=(i+1)%size
            faces.append((j*size+i,j*size+k,(j+1)*size+k,(j+1)*size+i))
    b.tone=.83+rng.random()*.16
    b.add(pts,faces,LIME,X)
    b.tone=None


def garden(b,lod):
    # Начало на нижней кромке. X на запад, Y вверх по лестнице к югу.
    # Края площадки: X мира 67 и 79, торец западной стенки у Z −38.
    rng=random.Random(1513)
    def wall(a,c,place):
        def at(p):
            x,y=place(p[0],p[1])
            return V((x,y,p[2]-.006*x))
        def body(l,r,lo,hi,front,back,key):
            b.solid(*[[at((x,y,h)) for x,y in [(l,front),(r,front),(r,back),(l,back)]] for h in (lo,hi)],key)
        if lod<0 or lod==2:
            body(a,c,-1.55,1.816,-.23,.23,STONE)
            return
        # Вся плоскость из того же Rubble, что цоколи домов. Выступают лишь
        # отдельные рваные края пластин. Ровная постель только у крышки.
        b.wet=.32
        body(a,c,-1.56,1.672,-.22,.22,STONE)
        b.wet=0.
        if not lod:
            chips=random.Random(277+round(43*a))
            for i in range(round((c-a)*5)):
                l=chips.uniform(a,c-.32)
                w=chips.uniform(.11,.30)
                z=chips.uniform(.02,1.51)
                h=chips.uniform(.042,.128)
                contour=[(0,.27),(.15,.06),(.79,0),(1,.42),(.76,.89),(.26,1),(.03,.72)]
                outline=[(l+u*w,z+(v+chips.uniform(-.11,.11))*h) for u,v in contour]
                b.wet=max(0.,.62-z)
                b.tone=chips.uniform(.74,.97)
                b.solid(*[[at((x+(l+w/2-x)*s,depth,t+(z+h/2-t)*s)) for x,t in outline]
                           for s,depth in [(.21,-chips.uniform(.227,.246)),(0,-.196)]],LIME)
            b.wet=0.
            b.tone=None
        count=round((c-a)/.68)
        bounds=[a]+[a+(c-a)*i/count+rng.uniform(-.104,.104) for i in range(1,count)]+[c]
        for l,r in zip(bounds,bounds[1:]):
            hi=1.81+rng.uniform(-.014,.016)
            if lod:
                body(l,r,1.663,hi,-.276,.276,LIME)
            else:
                # Обломанный угол и скошенные кромки двух постелей.
                b.tone=rng.uniform(.86,1.05)
                ashlar(b,l+.004,r-.006,1.646,hi,-.276,.272,rng,at,b.tone,.54,True,LIME)
                b.tone=None
    wall(-9.,-.998,lambda u,v:(u,1.70+v))
    wall(.998,3.225,lambda u,v:(u,1.70+v))
    wall(1.923,8.70,lambda u,v:(3.-v,u))
    # Между нижним склоном и террасой у каждого марша есть тонкая
    # вертикальная полоса рельефа. Закрыть её на всю высоту перелома.
    for s in (-1,1):
        for a,c,za,zc in [(0,1.45,.196,.884),(1.45,1.895,.884,1.788),(1.895,3.4,1.788,1.76)]:
            b.solid(*[[(s*x,u,h) for x,h in [(.808,-1.54),(1.09,-1.54),(1.09,z),(.808,z)]]
                      for u,z in [(a,za),(c,zc)]],STONE)
            if lod in (0,1):
                count=1 if lod else max(1,round((c-a)/.365))
                for i in range(count):
                    b.tone=rng.uniform(.88,1.06)
                    b.solid(*[[(s*x,a+(c-a)*f,za+(zc-za)*f+off)
                               for x,off in [(.793,-.097),(1.105,-.097),(1.105,.007),(1.087,.026),(.811,.026),(.793,.007)]]
                              for f in [(i+.009)/count,(i+.991)/count]],LIME,Y)
                b.tone=None
        if not lod:
            # Разбивка на уступах, в тени щёк.
            for j in range(4):
                z=.013+j*.167
                ashlar(b,.840,1.073,z,z+.159,.34*j,.34*j+.454,rng,
                       lambda p:V((s*p[0],p[1],p[2])),.89,.7,True,LIME)
    if lod<0:
        b.solid(*[[(x,y,h+q) for x,q in [(-.84,-.25),(.84,-.25),(.84,0),(-.84,0)]]
                  for y,h in [(-.045,.012),(3.4,1.679)]],STONE)
    elif lod==2:
        b.solid(*[[(x,y,h+q) for x,q in [(-.84,-.25),(.84,-.25),(.84,0),(-.84,0)]]
                  for y,h in [(0,.106),(3.4,1.68)]],STONE)
    else:
        for i in range(10):
            z=.165*(i+1)+.032
            b.wet=.21 if i<2 else 0.
            if lod:
                b.box((-.823,.823),(.34*i,.34*i+.339),(z-.218,z),LIME)
            else:
                worn(b,i,z)
        # Неглубокий каменный лоток к западу, без выступающего порога.
        b.wet=.32
        for i in range(12):
            l=-1.52+i*.364
            r=l+.357
            sink=.036*max(0.,abs(i-5)-3.)/3
            b.tone=rng.uniform(.72,.88)
            b.solid(*[[(x,y,h-.0065*x-sink) for y,h in [(-.312,-.097),(-.012,-.097),(-.012,.024),
                        (-.046,.029),(-.128,.011),(-.204,.011),(-.275,.033),(-.312,.027)]]
                      for x in (l,r)],LIME,X)
        # Камни по двум сторонам ложбины уходят под утрамбованную землю.
        if not lod:
            for a,c,mid in [(-1.76,2.8,-.35),(-1.40,-.784,-.01),(.782,2.72,-.01)]:
                x=a
                while c-x>.10:
                    end=min(c,x+rng.uniform(.144,.312))
                    y=mid+.003
                    top=rng.uniform(.026,.06)-max(0.,abs(x-.42)-1.21)*.065
                    high=max(-.05,top)
                    ashlar(b,x+.007,end-.002,y-rng.uniform(.054,.14),y+.061,-high,.13,rng,
                           lambda p:V((p[0],p[2],-p[1]-.0065*p[0])),
                           rng.uniform(.72,1.01),.81,True,LIME)
                    x=end
        b.tone=None


def assemble(out,rows,fn,site=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    key=rows[0]['asset']
    names=[r['asset'] for r in rows[1:]]
    for lod in range(3):
        part=Batch(key,key)
        fn(part,lod)
        part.finish()
        for i,name in enumerate(names):
            path=site['paths'][i]
            passes=site['passages'][name]
            if lod==2:
                far_wall(name,path,site['ground'],passes)
            else:
                length=rows[i+1]['length_m']
                history=(.69,[],length*.40,length*.62,.026)
                curtain(name,path[0],site['ground'],path[1],path[2],seed=1604+i,lod=lod,
                        group=name,history=history,passages=passes,bond=True)
        if site and lod<2:
            shoulder=Batch('Shoulder','MuenzBogen')
            joint_cover(shoulder,site,lod)
            shoulder.finish()
        for row in rows:
            asset=row['asset']
            level='LOD'+str(lod)
            alias={NEW:OAK,CUT:LIME,BOARD:OAK} if asset!=key or lod else {}
            if lod:alias.update({CUT:STONE,BOARD:OAK})
            if lod==2:alias.update({LIME:STONE})
            for ob in bpy.data.collections[asset].objects:
                for slot in ob.material_slots:
                    mat=slot.material.name[4:]
                    slot.material=material(alias.get(mat,mat))
            ob=combine(asset,'SM_'+asset+'_Body_'+level)
            if asset!=key:ob['length_m']=row['length_m']
            print(ob.name,len(ob.data.loop_triangles),len(set(ob.data.materials)))
            move_to(ob,level)
    col=Batch(key,'Collision')
    fn(col,-1)
    save_col(col)
    def save_wall(b):
        if b.name=='MuenzBogen':
            joint_cover(b,site,-1)
        save_col(b)
    if site:
        wall_collision(site,names,save_wall)
        origin=bpy.data.objects.new('Origin_'+key,None)
        bpy.context.scene.collection.objects.link(origin)
        origin.matrix_world=frame((0,-4.,rows[0]['origin'][2]-rows[1]['origin'][2]))
        for obj in list(bpy.context.scene.objects):
            if obj.name=='COL_'+key or obj.name.startswith('SM_'+key+'_'):
                obj.parent=origin
                obj.matrix_parent_inverse=origin.matrix_world.inverted()
    for name in [key]+names:bpy.data.collections.remove(bpy.data.collections[name])
    for name in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[name]
        col.hide_viewport=col.hide_render=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+'.blend')),compress=True)
    (out/(key.lower()+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    dest,*selected=sys.argv[sys.argv.index('--')+1:]
    out=Path(dest).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    if not selected or 'tower' in selected:
        data,site=layout()
        assemble(out,data,tower,site)
    if not selected or 'stairs' in selected:
        refs=['SM_burgstrasse-stuetzmauer_'+s for s in ('1','2')]
        refs+=[f'SM_Burgstrasse_Stufe_{i:02}' for i in range(1,11)]
        assemble(out,[dict(id='pfarrstieg',asset='Pfarrstieg',kind='complex',status='accepted',
                    source='art/stadtbefestigung/Pfarrstieg.blend',origin=[70.,-46.7,.406353],
                    street=[70.,-48.7],house_tone=.91,replaces=refs)],garden)
