"""Лист формы. Ось Y к мосту, начало в центре ворот на высоте дороги."""
import sys
from pathlib import Path
import math,random
import bpy
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mesh import Batch,STONE,CUT,TILE,BOARD,OAK,IRON,X,Y,Z,V,frame
from arches import locus
from gate_plan import GATES

EAVE, RIDGE = GATES["O"][3:5]
# Оси от центра стены Y=4,50. Внешний край коробки со стороны площадки замка.
HOF = (.41,1.68,4.72,6.83)
BURGHOF_MID = (HOF[0]+HOF[1])/2-4.5
BURGHOF_HALF = (HOF[1]-HOF[0])/2


def span(a,b):
    return min(a,b),max(a,b)

def courses(z,t,n,stops=()):
    """Изменяем высоты между заданными порогами, сохраняя опоры арок и дверей."""
    ends=dict([(0,z),*stops,(n,t)])
    rng=random.Random(round(1000*t)+31*n)
    heights=[z]
    for (j,a),(k,c) in zip(ends.items(),list(ends.items())[1:]):
        left=c-a
        assert .18*(k-j)<=left<=.40*(k-j)
        beds=[]
        for i in reversed(range(k-j)):
            h=rng.uniform(max(.18,left-.40*i),min(.40,left-.18*i))
            beds.append(h)
            left-=h
        rng.shuffle(beds)
        if z<0:
            # Несколько более крупных камней в цоколе на уровне дороги.
            beds=sorted(beds)
            middle=beds[2:-3]
            rng.shuffle(middle)
            beds=beds[:2]+beds[-3:]+middle
        for h in beds:heights.append(heights[-1]+h)
        heights[-1]=c
    assert min(v-u for u,v in zip(heights,heights[1:]))>=.179999
    assert max(v-u for u,v in zip(heights,heights[1:]))<=.400001
    return heights


def upper_beds():
    # Сохраняем отметки двух дверей и простенков. К торцу у замка приходит
    # коробка от 4,72 до 6,83, к помосту переднего блока — порог 6,03.
    return courses(4.75,15.60,34,[(4,6.03),(7,HOF[3]),(11,8.26),
                                  (14,9.21),(17,10.17),(27,13.33),(30,14.31)])


def rustic(b,l,r,z,t,depth,thick=1.02):
    """От единой тыльной постели к лицам, внутренних стенок между смежными камнями нет."""
    # Каждый ряд воспроизводится в LOD1 независимо от числа уже построенных узлов.
    rng=random.Random((round(z*1000)*1597+round(l*100))*43+round(r*100))
    rnd=rng.uniform
    # Задаём диапазон длины, затем распределяем остаток между всеми камнями.
    # Иначе последняя половина ряда снова состоит из одинаковых мерных блоков.
    width=r-l
    mean=.676 if z<2.6 else rnd(.47,.601)
    n=max(math.ceil(width/.8-1.e-6),min(math.floor(width/.25+1.e-6),round(width/mean)))
    widths=[]
    left=width
    for extra in reversed(range(n)):
        v=rnd(max(.25,left-.80*extra),min(.80,left-.25*extra))
        widths.append(v)
        left-=v
    rng.shuffle(widths)
    assert widths and all(.24999<=v<=.80001 for v in widths),(width,widths)
    # Оболочка ряда включает торцы, постели и задник. Лицо составлено из камней.
    def ring(u,v,h,k,d):
        return [(u,d,h),(u,d,k),(v,d,k),(v,d,h)]
    if thick:
        first=len(b.faces)
        b.add(ring(l,r,z,t,depth-thick)+ring(l,r,z,t,depth),
              [(3,2,1,0)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],CUT)
        if depth==4.5:
            # Камни угловой перевязки разворачиваются на щёку башни.
            # Постель уже есть на торце этого ряда. Добавляем только скол.
            for edge,sign,index in [(l,-1,first+1),(r,1,first+3)]:
                if abs(edge-sign*3.4)>.0001:continue
                if b.lod:
                    b.tags[index]=('Boss',None,b.age)
                else:
                    b.pieces[index]=(.69,b.pieces[index][1],.73,.52)
                    saved=b.mat
                    b.mat=saved@frame((edge,0,0),-sign*math.pi/2)
                    rustic(b,*span(-sign*depth,-sign*(depth-thick)),z,t,0.,0.)
                    b.mat=saved
    for length in widths:
        u=l
        l=u+length
        p=b.mat@V(((u+l)/2,depth,(z+t)/2))
        repair=(p.y<-4.4 and abs(p.x-1.42+.23*math.sin(5*z))<1.17 and 5.2<z<7.35 or
                p.x<-3.39 and abs(p.y+1.66+.16*math.cos(z*4))<.91 and 4.7<z<6.14)
        tone=rnd(.71,.81) if repair else rnd(.83,1.2)
        # Одна постель на камень. Скат входит в неё на 1 мм, без наложения граней.
        # В LOD1 на этом же лице вся стена с запечённым швом.
        # Потемнение самого шва нужно только на постели за рельефом.
        b.tone=None if b.lod else .69
        b.wet=0. if b.lod else .73
        b.soot=0. if b.lod else .52
        if thick:b.add(ring(u,l,z,t,depth),[(0,1,2,3)],'Boss' if b.lod else CUT)
        b.tone=tone
        b.soot=0.
        b.wet=.17 if z<1.19 else .09 if repair else 0.
        if b.lod:
            b.tone=None
            b.wet=0
            continue
        chip=random.Random(round((u+2*z)*10000)).uniform
        if not hasattr(b,'boss_normals'):
            b.boss_normals={}
            b.crown_uv={}
            b.boss_count=0
            b.boss_next=8
            b.boss_depths=[]
            b.ashlars=[]
        b.ashlars.append((z,t-z,length,repair))
        b.boss_count+=1
        if b.boss_count==b.boss_next:
            rise=chip(.003,.006)
            b.boss_next+=min(10,int(chip(7,11)))
        elif z<2.45:
            rise=chip(.009,.021)
        elif z>12.8:
            rise=chip(.009,.016)
        else:
            rise=chip(.006,.013) if repair else chip(.010,.026)
        b.boss_depths.append((z,rise))
        pts=[(x+chip(.003,.011)*sx,depth-.001,h+chip(.003,.009)*sz)
             for x,h,sx,sz in ((u,z,1,1),(u,t,1,-1),(l,t,-1,-1),(l,z,-1,1))]
        # Рёбра на периметре направлены по диагонали к двум соседним скатам.
        # Верхняя плоскость волнистая, по ней идёт зерно общей карты скола.
        off=len(b.pts)
        for i in range(4):
            x,y,h=pts[i]
            sx=-1 if i<2 else 1
            sz=-1 if i in (0,3) else 1
            run_x,run_z=chip(.009,.042),chip(.008,.028)
            pts.append((x-sx*run_x,depth+rise*chip(.91,.99),h-sz*run_z))
            for j,dx,dz in ((i,sx*min(.65,rise/run_x*.51),sz*min(.78,rise/run_z*.69)),
                            (4+i,sx*chip(.02,.104),sz*chip(.02,.104))):
                b.boss_normals[off+j]=(b.mat.to_3x3()@V((dx,1,dz))).normalized()
        faces=[]
        for i in range(4):
            j=(i+1)%4
            faces.extend([(i,j,4+j),(i,4+j,4+i)])
        # Общая развёртка вершины сохраняет зерно на переходе через гребень.
        pts.append((u+(l-u)*chip(.39,.61),depth+rise,z+(t-z)*chip(.44,.56)))
        b.boss_normals[off+8]=(b.mat.to_3x3()@Y).normalized()
        dx,dz=chip(0,.75),chip(0,.75)
        for i in range(4):
            tri=(4+i,4+(i+1)%4,8)
            b.crown_uv[len(b.faces)+len(faces)]=[(-pts[k][0]+dx,pts[k][2]+dz) for k in tri]
            faces.append(tri)
        b.add(pts,faces,'Boss')
        b.tone=None
        b.wet=0

def slit(b,x,z,t,depth,width):
    # Горловина у лица, расширение к площадке. Темнота за внутренней кромкой.
    a=width/2
    for s in (-1,1):
        def side(y,d):
            return [(x+s*u,y,h) for u,h in ((d,z),(d,t),(a+.29,t),(a+.29,z))]
        b.solid(side(depth+.014,a),side(depth-.17,a+.04),CUT)
        b.solid(side(depth-.17,a+.04),side(depth-.98,a+.226),'Dark')
    b.box((x-a-.29,x+a+.29),(depth-.98,depth+.019),(z-.135,z),CUT)
    # За каменной губой перемычки виден только теневой откос.
    b.box((x-a-.29,x+a+.29),(depth-.08,depth+.009),(t,t+.135),CUT)
    b.box((x-a-.29,x+a+.29),(depth-.98,depth-.08),(t,t+.135),'Dark')

    b.box((x-a-.24,x+a+.24),(depth-1.015,depth-.98),(z,t),'Dark')


def band(b,l,r,z,t,depth,holes,key):
    start=l
    for x,h,k,width in sorted(holes):
        if z>=k or t<=h: continue
        a=x-width/2-.29
        if key==CUT: rustic(b,start,a,z,t,depth)
        else: b.box((start,a),(depth-1.02,depth),(z,t),key)
        if abs(z-h)<.0001: slit(b,x,h+.135,k-.135,depth,width)
        start=x+width/2+.29
    if key==CUT: rustic(b,start,r,z,t,depth)
    else: b.box((start,r),(depth-1.02,depth),(z,t),key)

def levels(z,t,n):
    div=[z+(t-z)*(i+.03*math.sin(1.7*i) if i not in (0,n) else i)/n for i in range(n+1)]
    div[0],div[-1]=z,t
    if n in (10,7,34,17,6,28) and (t-z)/n<.35:
        assert all(.28<=v-u<=.35 for u,v in zip(div,div[1:]))
    return div

def elevation(b,burg,sign,a):
    # Обе плоскости строятся лицом к +Y. Тыл разворачивается вместе с косяками.
    b.mat=frame((0,0,0),0 if sign==1 else math.pi)
    off=.76 if not burg and sign==1 else 0
    layers=[(1.62,2.1,4.5)] if not off else [(1.62,2.1,4.28),(2.1,2.41,4.5)]
    for inside,outside,edge in layers:
        for i in range(20):
            def strip(r): return [locus(r,2.65,t/10-1,off) for t in (i,i+1)]
            b.tone=b.rng.uniform(.75,1.08)
            b.profile(strip(inside)+strip(outside)[::-1],(3.48,edge-.012*(i%3)),CUT)
            b.tone=None
        for s in (-1,1):
            for j in range(7):
                b.box(span(s*inside,s*outside),(3.48,edge-.009*(j%3)),(-.57+j*.46,-.57+(j+1)*.46),CUT)
    arc=[locus(outside,2.65,i/10-1,off) for i in range(21)]
    if not burg:
        b.profile(arc+[(outside,5.75),(-outside,5.75)],(3.48,4.5),STONE)
        rows=levels(-.57,5.75,16)+levels(5.75,8.35,7)[1:]
        holes=[] if sign>0 else [(-1.63,rows[18],rows[21],.39)]
        for j,(z,t) in enumerate(zip(rows,rows[1:])):
            u=a-b.rng.uniform(.69,.86) if j%2 else a-b.rng.uniform(.4,.55)
            for s in (-1,1):
                b.tone=b.rng.uniform(.69,.85) if z<2.1 else b.rng.uniform(.79,.98)
                b.box(span(s*u,s*(a+b.rng.uniform(.003,.032))),(3.48,4.5+b.rng.uniform(.008,.045)),(z,t),CUT)
                b.tone=None
                if j<16: b.box(span(s*outside,s*u),(3.48,4.5),(z,t),STONE)
            if j>=16: band(b,-u,u,z,t,4.5,holes,STONE)
        for i in range(10):
            def ledge(h,d):
                l=(a-d)*(i/5-1)
                r=(a-d)*((i+1)/5-1)
                return [(l,3.48,h),(r,3.48,h),(r,4.5-d,h),(l,4.5-d,h)]
            b.solid(ledge(8.35,0),ledge(8.65,.16),CUT)
        # LABW. С поля нижний пост над подходом, верхний под карнизом.
        upper = [(1.57,9.08,10.12,.20),(-1.09,8.86,9.88,.18),
                 (.84,14.53,15.46,.36),(-1.68,14.32,15.24,.39)] if sign>0 else [(1.32,12.88,14.01,.45)]
        cuts = sorted([8.65, EAVE]+[v for hole in upper for v in hole[1:3]])
        for z,t in zip(cuts,cuts[1:]):
            band(b,-a+.16,a-.16,z,t,4.34,upper,'Lime')
    else:
        rows=courses(-.57,2.65,10)+courses(2.65,4.75,7)[1:]+upper_beds()[1:]
        # В тыльном углу на первом метре стены лежит часть коробки боковой двери.
        holes=[(-1.43,rows[31],rows[34],.20),(.56,rows[44],rows[47],.38)] if sign>0 else [(1.52,rows[24],rows[28],.47),(-.81,rows[40],rows[43],.38)]
        for j,(z,t) in enumerate(zip(rows,rows[1:])):
            if j<17:
                low=outside if j<10 else math.sqrt(max(0,outside**2-(z-2.65)**2))
                for s in (-1,1):
                    if j==16 and sign<0 and s==1:
                        rustic(b,low,a-.63,z,t,4.5)
                        rustic(b,a-.63,a,z,t,4.5,HOF[0])
                        b.box((a-.63,a),(3.48,4.5-HOF[0]),(z,HOF[2]),CUT)
                    else: rustic(b,*span(s*low,s*a),z,t,4.5)
                    if j>=10:
                        # Заполнение за кривой арки до первой целой постели.
                        chain=[(x,h) for x,h in arc if x*s>=-.001 and z<h<t]
                        top=math.sqrt(max(0,outside**2-(t-2.65)**2))
                        b.profile([(s*low,z),(s*low,t),(s*top,t)]+sorted(chain,key=lambda p:-p[1]),(3.48,4.495),CUT)
            elif sign<0 and 17<=j<24:
                rustic(b,-a,a-.63,z,t,4.5)
                rustic(b,a-.63,a,z,t,4.5,HOF[0])
            elif sign==1 and 21<=j<28:
                for s in (-1,1): rustic(b,*span(s*.61,s*a),z,t,4.5)
            else: band(b,-a,a,z,t,4.5,holes,CUT)
    b.mat=frame((0,0,0))

def tower(b,burg,walks=None):
    a=3.4 if burg else 3.3
    side=1 if burg else -1
    if not hasattr(b,"lod"): b.lod=0
    for s in (-1,1):
        elevation(b,burg,s,a)
        b.box(span(s*2.08,s*2.38),(-3.48,3.48),(-.57,4.69),STONE)
        # Створки, проход и полоса подхода неизменны.
        for i in range(9 if walks is None else 0):
            y=1.69+i*.19
            b.box(span(s*1.84,s*1.97),(y,y+.188),(.22,3.12),BOARD,Z)
        for z in (() if walks else (.52,2.5)):
            b.box(span(s*1.78,s*1.84),(1.72,3.4),(z,z+.11),OAK)
        b.mat=frame((0,0,0),-s*math.pi/2)
        def panel(l,r,z,t):
            if burg: band(b,l,r,z,t,a,ports,CUT)
            else: b.box((l,r),(a-.87,a),(z,t),STONE)
        u,h=walks.get(s,(-1.43,4.69)) if walks else (-1.43,4.69)
        end=15.6 if burg else 8.35
        hof=burg and s<0 and walks and s in walks
        top=HOF[3] if hof else h+2
        half=BURGHOF_HALF if hof else .54
        split=courses if burg else levels
        rows=split(-.57,h,round((h+.57)/.315))+split(h,top,7 if hof else 6)[1:]
        high=split(top,end,round((end-top)/.315))
        ports=[] if not burg else [(1.31,high[6],high[9],.21),
                                    (-.65,high[19],high[22],.38),(.74,high[19],high[22],.26)]
        rows+=high[1:]
        for z,t in zip(rows,rows[1:]):
            if h<=z<top and (walks is None or s in walks):
                l,r=span(-(u+half)*s,-(u-half)*s)
                if l>-3.48: panel(-3.48,l,z,t)
                panel(r,3.48,z,t)
            else: panel(-3.48,3.48,z,t)
        if not burg:
            b.solid(*[[(u,v,h) for u,v in [(-3.48,2.36),(3.48,2.36),(3.48,y),(-3.48,y)]]
                      for h,y in [(8.35,a),(8.65,a-.16)]],CUT)
            port=[(1.13*s,12.18,13.19,.20)]
            for low,high in [(8.65,12.18),(12.18,13.19),(13.19,EAVE)]:
                band(b,-3.48,3.48,low,high,a-.16,port,'Lime')
        b.mat=frame((0,0,0))
        if walks: continue
        b.box(span(s*a,s*48),(-.65,.65),(-3,5.5),STONE)
        b.box(span(s*a,s*48),(-2.2,-.65),(4.51,4.69),BOARD)
        for i in range(16):
            x=s*(a+.28+i*2.83)
            b.beam((x,-.54,3.27),(x,-1.97,4.55),.18,.19)
            b.box((x-.09,x+.09),(-2.1,-1.92),(4.69,6.42),OAK)
        b.box(span(s*a,s*48),(-2.12,-1.96),(5.45,5.56),OAK)
        b.solid(*[[(x,y,z) for y,z in [(-2.43,6.19),(.95,5.42),(.95,5.57),(-2.43,6.34)]] for x in span(s*a,s*48)],TILE)
    # Передняя площадка над сводом, лестница со двора на ход.
    if not walks: b.box((-2.38,2.38),(-3.48,3.48),(4.99,5.75),STONE)
    if walks:
        cap(b,burg)
        return
    for i in range(21):
        y=-8.55+i*.302
        b.box(span(side*(a+.1),side*(a+1.23)),(y,y+.31),(-.53+i*.237,-.05+i*.237),OAK)
    for i in range(5):
        y=-8.42+i*1.49
        z=-.08+i*1.173
        b.box(span(side*(a+1.11),side*(a+1.23)),(y,y+.11),(z-.25,z+1),OAK)
    b.beam((side*(a+1.17),-8.51,.85),(side*(a+1.17),-2.36,5.72),.115,.115)
    for u in (a+.16,a+1.16):
        b.beam((side*u,-8.6,-.46),(side*u,-2.14,4.61),.18,.24)
    b.box(span(side*a,side*(a+1.3)),(-2.25,-2.18),(4.48,4.69),BOARD)
    if burg:
        b.box((-4.03,-2.91),(-6.96,-4.47),(-1,5.25),STONE)
        b.box((-4.12,-2.82),(-7,-4.46),(5.25,5.4),TILE)
    cap(b,burg)

def cap(b,burg):
    if burg:
        # Лист 66. Конёк поперёк проезда, каменные щипцы и выпуски под свесом.
        eave,ridge=GATES['B'][3:5]
        b.mat=frame((0,0,0),math.pi/2)
        b.profile([(-4.5,eave),(4.5,eave),(0,ridge-.19)],(-3.4,3.4),STONE)
        for s in (-1,1):
            b.profile([(0,ridge-.19),(4.77*s,eave-.36),(4.77*s,eave-.19),
                       (0,ridge-.02)],(-3.69,3.69),TILE)
            if b.lod<2:
                for x in (-3.54,3.54):
                    b.beam((0,x,ridge-.31),(4.68*s,x,eave-.37),.14,.16)
                b.box(span(4.5*s,4.63*s),(-3.58,3.58),(eave-.33,eave-.18),OAK)
            if b.lod==0:
                for i in range(-5,6):
                    x=i*.611
                    b.beam((4.38*s,x,eave+.025),(4.68*s,x,eave-.340),.134,.14)
        b.rod((0,-3.73,ridge-.08),(0,3.73,ridge-.08),.08,TILE)
        b.mat=frame((0,0,0))
    else:
        # Два ската. Конёк по X, щипцы опираются на боковые стены.
        b.mat = frame((0,0,0),math.pi/2)
        b.profile([(-4.34,EAVE),(4.34,EAVE),(0,RIDGE-.19)],(-3.14,3.14),'Lime')
        for side in (-1,1):
            b.profile([(0,RIDGE-.19),(4.56*side,EAVE-.39),(4.56*side,EAVE-.22),
                       (0,RIDGE-.02)],(-3.39,3.39),TILE)
            if b.lod<2:
                for x in (-3.22,3.22):
                    b.beam((0,x,RIDGE-.29),(side*4.48,x,EAVE-.41),.13,.14)
                b.box(span(4.29*side,4.41*side),(-3.31,3.31),(EAVE-.32,EAVE-.19),OAK)
        b.rod((0,-3.43,RIDGE-.08),(0,3.43,RIDGE-.08),.08,TILE)
        b.mat = frame((0,0,0))


def terrain(b,burg):
    end=7.4 if burg else 6.53
    top=.309074 if burg else .448074
    far=25.4 if burg else 22.23
    def land(x,a,c,z,h,key):
        b.solid(*[[(x[0],a,z+t),(x[1],a,z+t),(x[1],c,h+t),(x[0],c,h+t)] for t in (-.22,0)],key)
    # Снаружи продолжение L30, в городе точки routes.py. Короткий прямой участок под воз.
    start=V((231,60)) if burg else V((-10,190.5))
    axis=V((6,6.7) if burg else (-.8,9)).normalized()
    def local(q):
        p=V(q)-start
        return V((p.dot(V((-axis.y,axis.x))),p.dot(axis)))
    street=[(155,-10),(182,14),(202,33)] if burg else [(-7,60),(-9.25,110),(-9.25,165)]
    road=[(256,91.5),(283,75),(302,64),(334,46)] if burg else [(-11,229),(-12.5,250),(-15,271),(-17,296)]
    def pavement(points):
        # Продлить единый шов покрытия на первом и последнем поперечнике поворота.
        last=None
        for j,(p,h) in enumerate(points):
            u=(p-points[j-1][0]).normalized() if j else (points[1][0]-p).normalized()
            v=(points[j+1][0]-p).normalized() if j+1<len(points) else u
            n=V((u.y+v.y,-u.x-v.x)).normalized()
            e=n*2.4/max(.65,n.dot(V((u.y,-u.x))))
            a,c=p-e,p+e
            edge=[(*a,h),(*c,h)]
            if last:
                quad=last+edge[::-1]
                b.solid([(x,y,z-.18) for x,y,z in quad],quad,'Earth')
            last=edge
    high=top+(.585 if burg else .79)
    lip=.12 if burg else .25
    pavement([(local(p),-.41) for p in street]+[(V((0,-12.52)),-.41),(V((0,-6)),-.28),
        (V((0,4.94)),lip),(V((0,end)),top)])
    pavement([(V((0,far)),high)]+[(local(p),high) for p in road])
    for a,c,z,h in [(-150,-12.52,-.41,-.41),(-12.52,-6,-.41,-.28),(-6,4.94,-.28,lip),
                    (4.94,end,lip,top),(far,150,high,high)]:
        land((-135,135),a,c,z-.033,h-.033,'Grass')
    land((-100,100),end,far,-3.2,-3.2,'Grass')
    if not burg:
        for j in range(8):
            y=4.94+j*(end-4.94)/8
            k=.25+(top-.25)*j/8
            land((-.60,.60),y,y+.197,k+.022,k+.046,BOARD)
        land((-.55,.55),end,far,-.023,.767,BOARD)
        for s in (-1,1):
            land(span(s*.46,s*.55),end,far,.18,.97,BOARD)
        for j in range(6):
            y=end+.48+j*2.86
            t=(y-end)*.79/(far-end)-.243
            for s in (-1,1): b.beam((s*1.03,y,-3.23),(s*.4,y,t-.08),.14,.17)
            b.box((-.79,.79),(y-.08,y+.08),(t-.16,t),OAK)

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(Path(__file__).resolve().parents[3])
    for burg,key in enumerate(('O','B')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        b=Batch(key,'Form')
        tower(b,burg)
        tree=BVHTree.FromPolygons(b.pts,b.faces)
        # Сплошной габарит через створы от 8 м перед ними до 8 м за ними.
        pts=[(x,y,z) for x in (-1.2,1.2) for y in (-12.52,12.52) for z in (-.42,3.62)]
        faces=[[0,1,3,2],[4,5,7,6],[0,2,6,4],[1,3,7,5],[0,1,5,4],[2,3,7,6]]
        assert not tree.overlap(BVHTree.FromPolygons(pts,faces))
        assert not any(all(abs(b.pts[j].x)<1.2 and abs(b.pts[j].y)<12.52 and -.42<b.pts[j].z<3.62 for j in f) for f in b.faces)
        print(key,'PASS 2.40 x 25.04',flush=True)
        tris=sum(len(f)-2 for f in b.faces)
        assert tris<=60000
        print("GATE",key,len(b.pts),tris)
        terrain(b,burg)
        b.finish()
        bpy.ops.export_scene.gltf(filepath=str(out/(key+'.glb')),export_format='GLB',export_vertex_color='ACTIVE')
