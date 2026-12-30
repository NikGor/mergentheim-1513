"""Полевая сторона Mühlwehrtor по Мериану, лист 66. +Y ведёт к мосту."""
import math

from mathutils import Matrix, geometry
from mesh import V, X, Y, Z, STONE, CUT, OAK, TILE, BLACK, BOARD, frame
from arches import head, locus, THICK
from weathering import clip, grid, drip
from gate_plan import GATES

NAME,WIDTH,DEPTH,EAVE,RIDGE,BORE,MID=GATES['M']
BASE=EAVE-3.15
# Разбивка авторского тыла по прежним четырём этажам между настилом и обвязкой.
# От пола верхнего поста до верха окон 1,67 м. Ниже стрелок
# смотрит на ближний конец моста из щели с низкой посадкой.
STOREYS=(6.85,8.90,10.95,13.00,EAVE-.14)
SLITS=((MID+.08,.23,9.48,10.28),(MID+1.42,.21,9.65,10.41))
FRONT=10.64
RADIUS=1.64
SPRING=2.89


def span(a,b):
    return min(a,b),max(a,b)


def plaster_edges(b,first,normal):
    """По периметру поля известь уходит под дерево. Плоскость середины прежняя."""
    for i in range(first,len(b.faces)):
        if b.tags[i][0]!='Lime' or i in b.paints:continue
        edge=b.faces[i]
        pts=[b.pts[j] for j in edge]
        if len(edge)>4 or geometry.normal(pts).dot(normal)<.999:continue
        inward=[normal.cross(q-p) for p,q in zip(pts,pts[1:]+pts[:1])]
        if min(d.length for d in inward)<.12:continue
        for d in inward:d.normalize()
        # Сдвиг вдоль биссектрисы сохраняет постоянную ширину затирки
        # и в треугольных полях между косыми подкосами.
        center=[]
        for k,p in enumerate(pts):
            v=inward[k-1]+inward[k]
            center.append(p+v*(.029/v.dot(inward[k])))
        core=tuple(range(len(b.pts),len(b.pts)+len(edge)))
        b.pts.extend(center)
        b.faces[i]=core
        for k,p in enumerate(pts):
            p-=normal*.016
            b.faces.append((edge[k-1],edge[k],core[k],core[k-1]))
            b.tags.append(b.tags[i])
            b.pieces.append(b.pieces[i])


def limewash(b,first,porch=False):
    """Тонкая обмазка. Вода стекает с концов бруса и с кромки пристройки."""
    def sample(p):
        x,y,h=p
        u=x-MID
        z=h-.22
        foot=clip(1.-z/(.85+.22*math.sin(1.43*x)))
        def streak(x0,z0,width,fall):
            down=z0-z
            if down<0:return 0.
            drift=.038*math.sin(4*down+x0)+.017*math.sin(11*down)
            return math.exp(-((x-x0+drift)/width)**2)*clip(1-down/fall)
        if porch:
            edge=clip((abs(x)-2.65)*2.7)
            damp=clip((z-4.1)*1.5)
            water=streak(-2.39,4.92,.17,2.1)+streak(2.84,4.98,.28,2.7)
            loss=.27*edge+.23*water+.12*damp
        else:
            edge=clip((abs(u)-3.64)*1.73)
            damp=clip((z-11.52)*1.6)+clip(1.-abs(z-6.49)*2.3)*clip((3.41-abs(x))*4.)
            water=sum(streak(k,12.12,w,d) for k,w,d in
                      [(-4.83,.23,2.42),(-3.31,.16,1.02),(-.58,.22,1.65),(1.54,.18,2.04),(3.39,.27,3.8)])
            water+=streak(-.67,9.21,.19,1.37)+streak(.59,9.35,.14,1.06)
            loss=.5*edge+.12*water+.64*streak(-3.24,6.51,.25,5.9)+.44*streak(3.21,6.46,.17,4.4)
        wear=.082*math.sin(3.52*x+math.cos(z*2.35))+(.056*math.cos(z*3.23-1.6*x)+.03*math.sin(z*9.52+x*7.82))
        return clip(.039+.64*foot+.17*damp+.18*water),clip(.10+.45*foot+.38*damp+.79*water),clip(.76+wear-loss-.67*foot)

    quads=[i for i in range(first,len(b.faces)) if len(b.faces[i])==4]
    for i in range(first,len(b.faces)):
        key,grain,age=b.tags[i]
        if key!=STONE:continue
        pts=[b.pts[j] for j in b.faces[i]]
        normal=geometry.normal(pts)
        front=normal.y>.99 and min(p.y for p in pts)>(FRONT-.012 if porch else 7.999)
        side=porch and abs(normal.x)>.99 and min(abs(p.x) for p in pts)>3.
        if not (front or side):continue
        if b.lod==2:
            b.tags[i]=('Lime',grain,age)
            continue
        if not porch and max(abs(p.x) for p in pts)<2.78 and max(p.z for p in pts)<6.5:continue
        b.tags[i]=('Lime_Rubble',grain,age)
        b.paints[i]=sample
        if len(pts)!=4:continue
        width=max((p-q).xy.length for p in pts for q in pts)
        height=max(p.z for p in pts)-min(p.z for p in pts)
        if min(width,height)<.06:continue
        step=1.30 if b.lod else .315
        # Разделить также смежные грани до самой кромки, иначе длинная
        # постель интерполирует цвет от одного обнажённого угла до другого.
        grid(b,i,max(1,math.ceil(width/step)),max(1,math.ceil(height/step)),sample,'Lime_Rubble')

    close_edges(b,quads)


def close_edges(b,quads):
    # Новые вершины маски лежат на длинном ребре возвращённой щеки.
    # Три почти коллинеарные точки при автотриангуляции дают нулевую UV.
    # Сохраняем общую кромку и делим бывший прямоугольник от центра.
    for i in quads:
        f=b.faces[i]
        if len(f)==4:continue
        middle=len(b.pts)
        b.pts.append(sum((b.pts[j] for j in f),V())/len(f))
        b.faces[i]=(f[-1],f[0],middle)
        for l,r in zip(f,f[1:]):
            if i in b.paints:b.paints[len(b.faces)]=b.paints[i]
            b.faces.append((l,r,middle))
            b.tags.append(b.tags[i])
            b.pieces.append(b.pieces[i])


def foregate(b,lod,back,collision=False):
    """От наружного лица башни до кромки перед началом настила."""
    b.mat=Matrix.Identity(4)
    first=len(b.faces)
    plain=collision or lod==2
    border=RADIUS if plain else RADIUS+.37
    cap=5.04
    for s in (-1,1):
        b.box(span(s*border,s*3.01),(back,FRONT),(-1.68,cap),STONE)
        if not plain:
            b.box(span(s*(RADIUS+.054),s*border),(back,FRONT-.021),(-1.,SPRING),STONE)
            from torzwinger import dressed_jamb
            start=len(b.faces)
            dressed_jamb(b,s,back+.006,FRONT+.021,RADIUS,SPRING)
            # У выбитого ребра носок камня выходит из плоскости. Каждую грань
            # скола разворачиваем по собственной нормали с тем же зерном.
            for i in range(start,len(b.faces)):
                face=b.faces[i]
                pts=[b.pts[j] for j in face]
                n=geometry.normal(pts)
                if max(abs(n.dot(v-pts[0])) for v in pts)<.0001:continue
                for j,tri in enumerate(geometry.tessellate_polygon([pts])):
                    f=tuple(face[v if isinstance(v,int) else pts.index(v)] for v in tri)
                    if j==0:
                        b.faces[i]=f
                    else:
                        b.faces.append(f)
                        b.tags.append(b.tags[i])
                        b.pieces.append(b.pieces[i])
    if plain:
        head(b,RADIUS,SPRING,cap,(back,FRONT),12 if collision else 8)
    else:
        n=14 if lod else 24
        head(b,border,SPRING,cap,(back+.009,FRONT),n)
        # Постель софита проходит за лицом клиньев и закрывает сквозные швы.
        for i in range(n):
            def arc(r,gap=0.):
                return [locus(r,SPRING,t*2/n-1) for t in (i+gap,i+1-gap)]
            if not lod:
                b.tone=.69
                b.profile(arc(RADIUS+.018)+arc(border-.018)[::-1],(back+.018,FRONT-.02),STONE)
            b.tone=b.rng.uniform(.78,1.04)
            gap=0. if lod else .012
            b.profile(arc(RADIUS,gap)+arc(border+.005,gap)[::-1],
                      (back+.004,FRONT+b.rng.uniform(.012,.036)),CUT)
        b.tone=None
    # Треугольные щёки под обрешёткой односкатной кровли.
    for s in (-1,1):
        b.mat=frame((s*3.01,0,0),s*math.pi/2)
        b.profile([(s*back,cap),(s*FRONT,cap),(s*back,6.37)],(0,1.12),STONE)
    b.mat=Matrix.Identity(4)
    if collision:return
    limewash(b,first,True)
    if lod!=2:
        for t in (back+.19,FRONT-.24):
            h=5.15+(10.96-t)*.52
            b.box((-3.05,3.05),(t-.09,t+.09),(h-.52,h-.315),OAK,X)
        # Пяты стропил лежат на мауэрлате и брусе у стены.
        for j in range(12):
            x=-3.00+j*6.00/11
            b.beam((x,back,6.464),(x,10.88,4.966),.13,.16,OAK,X)
        b.box((-3.25,3.25),(10.88,10.947),(4.923,5.057),BOARD,X)
    tile(b,[(-3.28,7.99,6.695),(3.28,7.99,6.695),(3.28,10.96,5.15),(-3.28,10.96,5.15)])
    if not lod:
        for j in range(33):
            x=-3.28+j*6.56/33
            tile(b,[(u,y,z) for u,y,z in [(x,10.91,5.179),(x+.194,10.91,5.179),
                                           (x+.185,11.013,5.126),(x+.01,11.013,5.126)]],.071)


def tile(b,points,thick=.09):
    k=len(b.tags)
    b.solid([V(p)-Z*thick for p in points],points,TILE)
    b.tags[k]=(BOARD,X,.63)


def cross(b,l,r,z,h,lod):
    # Непрерывный брус и две половины второго с посадкой вровень.
    def point(u,v):
        return l+(r-l)*u,z+(h-z)*v
    def piece(poly,key,grain=None):
        b.profile([point(*p) for p in poly],(-.177,-.004 if key=='Lime' else 0),key,grain)
    u=.086*math.hypot(1/(r-l),1/(h-z))
    piece([(0,0),(u,0),(1,1-u),(1,1),(1-u,1),(0,u)],OAK,V((r-l,0,h-z)))
    for flip in (False,True):
        def orient(poly):
            return [(1-x,1-y) for x,y in poly] if flip else poly
        piece(orient([(0,1-u),(.5-u,.5),(.5,.5+u),(u,1),(0,1)]),OAK,V((l-r,0,h-z)))
        piece(orient([(u,0),(1-u,0),(.5,.5-u)]),'Lime')
        piece(orient([(0,u),(.5-u,.5),(0,1-u)]),'Lime')
    if not lod:
        for a,v in [(u,.065),(1-u,.065),(u,.935),(1-u,.935),(.5,.5)]:
            x,y=point(a,v)
            b.rod((x,0,y),(x,.009,y),.018,OAK,7)


def window(b,l,r,z,h,xs,lod,base=BASE):
    # Заполнение вставлено между стойками. Стекла нет, за косяками глубина поста.
    a=base+1.54
    u=a+.78
    b.box((l,r),(-.17,0),(a-.19,a),OAK,X)
    first=len(b.faces)
    b.box((l,r),(-.16,-.004),(z,a-.19),'Lime')
    if xs and not lod and b.mat[1][1]>.99:drip(b,first,b.mat.translation.x+xs[0],a-.19,z,lod)
    if not xs:
        b.box((l,r),(-.16,-.004),(a,h),'Lime')
        return
    b.box((l,r),(-.17,0),(u,u+.13),OAK,X)
    b.box((l,r),(-.16,-.004),(u+.13,h),'Lime')
    edge=l
    for x in xs:
        if x-.29>edge+.01:
            b.box((edge,x-.29),(-.16,-.004),(a,u),'Lime')
        b.box((max(edge,x-.29),x-.18),(-.17,0),(a,u),OAK,Z)
        b.box((x+.18,x+.29),(-.17,0),(a,u),OAK,Z)
        b.box((x-.19,x+.19),(-.239,-.22),(a-.02,u+.02),BLACK)
        if not lod:
            b.box((x-.239,x+.238),(-.04,.065),(a-.077,a-.004),OAK,X)
        edge=x+.29
    b.box((edge,r),(-.16,-.004),(a,u),'Lime')


def distant_frame(b,a,posts,z,h,base=BASE,eave=EAVE,depth=.22):
    """Дальний ярус. Четыре поля и обвязка делят одну грань замкнутого объёма."""
    i=len(b.faces)+1
    b.profile([(-a,base),(-a,eave),(a,eave),(a,base)],(-depth,0),OAK,X)
    lb,lt,rt,rb=b.faces[i]
    cuts=[x for p,q in zip(posts,posts[1:]) for x in (p+.09,q-.09)]
    def line(height):
        indexes=list(range(len(b.pts),len(b.pts)+len(cuts)))
        b.pts.extend(b.mat@V((x,0,height)) for x in cuts)
        return indexes
    low,high=line(z),line(h)
    b.faces[i]=(lb,lt,high[0],low[0])

    def add(face,plaster=False):
        b.faces.append(face)
        b.tags.append(('Lime',None,b.age) if plaster else b.tags[i])
        b.pieces.append((0.,b.rng.random(),0.,0.) if plaster else b.pieces[i])
    add((low[-1],high[-1],rt,rb))
    for j in range(len(cuts)-1):
        add((low[j],high[j],high[j+1],low[j+1]),j%2==0)
        add((lb,low[j],low[j+1]))
        add((lt,high[j+1],high[j]))
    add((lb,low[-1],rb))
    add((lt,rt,high[-1]))


def station(b,lod,mid):
    """Над полевыми бойницами два поста с парными окнами. Возврат на боковые стены."""
    z,h=BASE+.22,EAVE-.22
    front=DEPTH+.14
    end=front-.22
    for side in (0,-1,1):
        b.mat=frame((mid+side*4.4,(THICK+end)/2 if side else front,0),-side*math.pi/2)
        a=(end-THICK)/2 if side else 4.4
        posts=(-a+.1,-.58*a,.18,.51*a,a-.1)
        if lod==2:
            z,h=BASE+.17,EAVE-.17
            distant_frame(b,a,posts,z,h)
            if side:continue
            b.box((posts[1]+.09,posts[3]-.09),(-.01,.012),(BASE+1.35,BASE+1.52),OAK,X)
            for k in (0,3):
                l,r=posts[k:k+2]
                for i,(p,q) in enumerate([(l,r),(r,l)]):
                    w=math.copysign(.09,q-p)
                    b.profile([(p+w,z),(p+3*w,z),(q-w,h),(q-3*w,h)],
                              (-.017,.005+i*.006),OAK,V((q-p,0,h-z)))
            for x in (-1.79,-1.23,.81,1.36):
                b.box((x-.18,x+.18),(-.02,.012),(BASE+1.54,BASE+2.32),OAK,Z)
            continue
        first=len(b.faces)
        b.box((-a,a),(-.22,0),(BASE,z),OAK,X)
        b.box((-a,a),(-.22,0),(h,EAVE),OAK,X)
        for x in posts:
            b.box((x-.10,x+.10),(-.22,0),(z,h),OAK,Z)
        for i,(p,q) in enumerate(zip(posts,posts[1:])):
            l,r=p+.1,q-.1
            if i in (0,3):
                cross(b,l,r,z,h,lod)
            else:
                xs=((-1.79,-1.23) if i==1 else (.81,1.36)) if not side else ((-.85,) if i==1 else ())
                window(b,l,r,z,h,xs,lod)
        plaster_edges(b,first,b.mat.to_3x3()@Y)
    b.mat=Matrix.Identity(4)
    if lod==2:
        b.tone,b.wet,b.soot=.69,1.,1.
        for x,w,z,h in SLITS:
            b.box((x-w/2,x+w/2),(DEPTH-.02,DEPTH+.012),(z,h),STONE)
        b.tone,b.wet,b.soot=None,0.,0.


def roof(b,lod,mid):
    """Конёк поперёк проезда. Короткие скаты срезают верхушки боковых щипцов."""
    b.mat=frame((mid,4,0))
    a,d,r=4.68,4.44,2.52
    rise=RIDGE-EAVE
    cut=2.28
    shoulder=RIDGE-cut
    short=d*cut/rise
    for s in (-1,1):
        field=[(-a,s*d,EAVE),(a,s*d,EAVE),(a,s*short,shoulder),
               (r,0,RIDGE),(-r,0,RIDGE),(-a,s*short,shoulder)]
        tile(b,field)
        tile(b,[(s*a,-short,shoulder),(s*a,short,shoulder),(s*r,0,RIDGE)])
        # Замкнутый щипец за выступающей кромкой черепицы.
        b.mat=frame((mid+s*4.38,4.,0),s*math.pi/2)
        # Рёбра щипца заходят под черепицу на 2 см по всей длине ската.
        foot=d-.07*d/rise
        # Два малых поля по сторонам бабки и треугольные пазухи
        # между парой подкосов и боковыми стойками.
        for sign in (-1,1):
            top=shoulder-.07
            b.profile([(sign*foot,EAVE),(sign*short,EAVE),(sign*short,top)],(0,.16),'Lime')
            b.box(span(0,sign*short),(0,.16),(EAVE,top),'Lime')
        b.mat=frame((mid,4,0))
        b.box((-a,a),span(s*d,s*(d-.092)),(EAVE-.244,EAVE-.039),BOARD,X)
        if lod==2:continue
        for sign in (-1,1):
            b.rod((sign*a,s*short,shoulder),(sign*r,0,RIDGE),.08,TILE,7)
            b.beam((sign*(a-.06),s*d,EAVE-.17),(sign*(a-.06),s*short,shoulder-.17),.09,.16,OAK,X)
            b.beam((s*4.39,sign*(d-.18),EAVE+.01),(s*4.39,sign*short,shoulder-.20),.113,.158,OAK,X)
            b.box(span(s*4.4,s*4.23),span(sign*short,sign*(short-.16)),(EAVE,shoulder-.26),OAK,Z)
        b.box(span(s*4.4,s*4.23),(-short,short),(shoulder-.26,shoulder-.103),OAK,Y)
        b.box(span(s*4.4,s*4.23),(-.088,.088),(EAVE,shoulder-.26),OAK,Z)
        for i in range(15):
            x=-4.31+i*8.62/14
            y=max(0.,(abs(x)-r)/(a-r))*short
            b.beam((x,s*(d-.08),EAVE-.112),(x,s*y,RIDGE-rise*y/d-.21),.12,.148,OAK,X)
        if not lod:
            for j in range(46):
                x=-a+j*2*a/46
                tile(b,[(x,s*(d-.036),EAVE+.044),(x+.199,s*(d-.036),EAVE+.044),
                        (x+.185,s*(d+.048),EAVE-.05),(x+.015,s*(d+.048),EAVE-.05)],.07)
    # Завершить заднее примыкание полевой обвязки к каменным щекам.
    b.box((-4.39,4.39),(-4.24,-3.22),(EAVE-.14,EAVE),OAK,X)
    if lod!=2:
        b.rod((-r,0,RIDGE),(r,0,RIDGE),.085,TILE,8)
        b.box((-r,r),(-.096,.096),(RIDGE-.39,RIDGE-.19),OAK,X)
        for s in (-1,1):
            b.box(span(s*r,s*(r-.16)),(-.08,.08),(EAVE-.1,RIDGE-.39),OAK,Z)
        for j in range(15):
            x=-4.31+j*8.62/14
            b.box((x-.068,x+.068),(-4.31,4.31),(EAVE-.23,EAVE-.06),OAK,Y)
    b.mat=frame((mid+.32,6.95,0))
    if lod==2:
        b.profile([(-.55,16.91),(.55,16.91),(.55,17.92),(0,18.55),(-.55,17.92)],
                  (-1.48,0),'Lime',Z)
        b.box((-.29,.29),(.001,.013),(17.45,17.98),OAK,Z)
    else:
        # Подоконник выше черепицы у внутреннего края откоса.
        # Щёки доходят до основного ската, середина остаётся открытой.
        b.box((-.55,.55),(-1.48,0),(16.91,17.35),'Lime')
        b.profile([(-.55,17.975),(.55,17.975),(0,18.55)],(-1.48,0),'Lime')
        b.box((-.29,.29),(-.123,-.10),(17.44,17.985),BLACK)
        b.box((-.55,.55),(-.134,.087),(17.35,17.45),OAK,X)
        b.box((-.55,.55),(-.134,.054),(17.975,18.06),OAK,X)
    for s in (-1,1):
        tile(b,[(0,.16,18.8),(s*.68,.16,18.01),(s*.68,-1.15,18.01),(0,-1.83,18.8)])
        if lod==2:continue
        b.box(span(s*.45,s*.55),(-1.48,0),(17.35,17.975),'Lime')
        b.box(span(s*.29,s*.45),(-.135,.024),(17.45,17.975),OAK,Z)
        b.profile([(s*.54,18.06),(s*.40,18.06),(0,18.52),(0,18.68)],
                  (-.09,.046),OAK,V((-s*.54,0,.62)))
    if lod!=2:
        b.rod((0,.14,18.8),(0,-1.83,18.8),.065,TILE,7)
    b.mat=Matrix.Identity(4)
