"""Два момента стройки и учебная разборка на связанных мешах."""
import bpy
import numpy as np
from mathutils import Vector

from layout import SPANS, L, AXES, HALF, BED, arc
from members import Assembly


def cofferdam():
    m=Assembly()
    m.group='Dam'
    y=AXES[2]
    # Карта второй опоры. Ограждение не остаётся на готовом мосту.
    for sign,side in [(-1,'S'),(1,'N')]:
        for j in range(34):
            a=-3.8+j*.25
            b=y+sign*2.35
            m.box(f'Fence{side}{j}','dam',a,a+.25,b-.06,b+.06,-8.60,-5.24)
        for k,z in enumerate([-6.6,-5.55]):
            b=y+sign*2.5
            m.box(f'Band{side}{k}','form',-4.1,5,b-.09,b+.09,z,z+.17)
        for j,x in enumerate(np.linspace(-3.64,4.54,6)):
            m.post(f'Stake{side}{j}','frame',x,y+sign*2.69,-8.4,-5.11,.20)
    for sign,side in [(-1,'W'),(1,'E')]:
        x=.45+sign*4.31
        for j in range(20):
            a=y-2.41+j*.241
            m.box(f'Fence{side}{j}','dam',x-.06,x+.06,a,a+.241,-8.60,-5.24)
        for k,z in enumerate([-6.6,-5.55]):
            m.box(f'Band{side}{k}','form',x-.09+sign*.15,x+.09+sign*.15,y-2.41,y+2.41,z,z+.17)
        for j,t in enumerate([-1.9,0,1.9]):
            m.post(f'Stake{side}{j}','frame',x+sign*.34,y+t,-8.4,-5.11,.20)
    return m.items


def centering():
    m=Assembly()
    m.group='Centering'
    # Нижний контур досок ступенчато повторяет интрадос третьего пролёта.
    trace=list(arc(2))
    stations=np.array(trace)
    xs=[-1.42,0,1.42]
    for j,((a,u),(b,v)) in enumerate(zip(trace,trace[1:])):
        m.prism(f'Shutter{j}','form',0,-HALF,HALF,[(a,u),(b,v),(b,v-.085),(a,u-.085)])
        for k,x in enumerate(xs):
            m.prism(f'Rib{k}_{j}','grillage',0,x-.095,x,
                    [(a,u-.085),(b,v-.085),(b,v-.36),(a,u-.36)])
    # Второй пояс перекрывает каждый торцевой шов первого, в том числе у замка.
    mid=(stations[1:]+stations[:-1])*.5
    for k,x in enumerate(xs):
        bounds=np.r_[stations[:1],mid,stations[-1:]]
        for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
            chain=[a,b] if j in (0,len(bounds)-2) else [a,stations[j],b]
            profile=[(t,z-.085) for t,z in chain]+[(t,z-.36) for t,z in chain[::-1]]
            m.prism(f'Sister{k}_{j}','grillage',0,x,x+.095,profile)
    y=L/2
    for j,d in enumerate([-3.95,-2.05,0,2.05,3.95]):
        t=y+d
        for k,x in enumerate(xs):
            m.pile(f'Jack{k}_{j}','stage',x,t,BED-1.90,-5.35,.124)
            # Два независимых клина и перекладина, которую можно опустить.
            a,b,z=t-.15,t+.15,-5.10
            m.prism(f'Wedge{k}_{j}a','wedge',0,x-.12,x+.12,
                    [(a,z),(b,z),(b,z+.045),(a,z+.145)])
            m.prism(f'Wedge{k}_{j}b','wedge',0,x-.12,x+.12,
                    [(a,z+.145),(b,z+.045),(b,z+.19),(a,z+.19)])
            a,b=t-.15,t+.15
            low,high=np.interp([a,b],stations[:,0],stations[:,1])-.36
            m.prism(f'Prop{k}_{j}','form',0,x-.095,x+.095,[(a,-4.65),(b,-4.65),(b,high),(a,low)])
        m.box(f'Cap{j}','stage',-1.75,1.75,t-.15,t+.15,-5.35,-5.10)
        m.box(f'Head{j}','stage',-1.75,1.75,t-.15,t+.15,-4.91,-4.65)
    for j,side in enumerate((-1,1)):
        m.box(f'Yoke{j}','frame',*sorted((side*.095,side*1.325)),y-.23,y+.23,-2.45,-2.23)
        for k in (-1,1):
            m.rake(f'Raker{j}_{k}','stage',0,side*1.25,.15,(y+3.95*k,-4.65),(y+.165*k,-2.45),.33)
    for j,d in enumerate((-1,1)):
        end=SPANS[2][j]
        t=y+d*3.95
        # У пяты клиновидный подхват между наклонным ребром и вынесенной насадкой.
        for k,x in enumerate(xs):
            u=t+d*.15
            pts=[(a,b-.36) for a,b in trace if d*(a-u)>0]
            pts.append((u,np.interp(u,stations[:,0],stations[:,1])-.36))
            pts.sort(reverse=d>0)
            m.prism(f'Heel{k}_{j}','frame',0,x-.095,x+.095,[*pts,(u,-4.91)])
            lo,hi=sorted([end,t+d*.15])
            bearing=(lo+hi)*.5
            m.pile(f'HeelJack{k}_{j}','stage',x,bearing,BED-1.6,-5.34,.10)
            m.box(f'HeelCap{k}_{j}','frame',x-.115,x+.115,bearing-.12,bearing+.12,-5.34,-5.15)
            m.box(f'Cantilever{k}_{j}','stage',x-.09,x+.09,lo,hi,-5.15,-4.91)
    # Отдельный рабочий помост вниз по течению.
    m.group='Scaffold'
    a,b=SPANS[2]
    for i,t in enumerate([a+.4,y,b-.4]):
        for j,x in enumerate([-3.12,-2.31]):
            m.pile(f'StagePost{i}_{j}','stage',x,t,BED-1.32,-3.74,.116)
        m.box(f'StageCap{i}','form',-3.38,-2.05,t-.11,t+.11,-3.74,-3.54)
    for j,x in enumerate([-3.12,-2.31]):
        m.box(f'StageJoist{j}','frame',x-.10,x+.10,a,b,-3.54,-3.30)
    for i in range(32):
        m.box(f'StageDeck{i}','stage',-3.31,-2.08,a+(b-a)*i/32,a+(b-a)*(i+1)/32-.01,-3.3,-3.21)
    for i,offset in enumerate((-1.58,1.58)):
        for j,x in enumerate((-3.12,-2.31)):
            m.post(f'Stool{i}_{j}','stage',x,y+offset,-3.21,-2.17,.16)
        m.box(f'StoolHead{i}','frame',-3.31,-2.08,y+offset-.09,y+offset+.09,-2.17,-2.01)
    for j in range(5):
        m.box(f'HighDeck{j}','stage',-3.30+j*.246,-3.065+j*.246,y-1.82,y+1.82,-2.01,-1.92)
    return m.items


def share(sc,src,label,moves):
    """Сместить ссылку. Все размеры, сетки и метки остаются от сцены в сборе."""
    col=bpy.data.collections.new('COL_'+label)
    sc.collection.children.link(col)
    for name,obj in src.items():
        delta=moves(name,obj)
        if delta is None:
            continue
        copy=obj.copy()
        copy.name=f'SM_{label}_{name}'
        copy.location+=Vector(delta)
        copy['delta']=list(delta)
        copy['original']=obj.name
        col.objects.link(copy)


def split_stone(n,o):
    role=o['role']
    if o['unit'] in ('Pier2','Pier3'):
        if role=='pile':
            return (0,0,-3.65)
        if role=='grillage':
            return (0,0,-2.08 if 'Sill' in n else -1.32)
        if role=='base':
            return (0,0,-.55)
        if role=='cutwater':
            return (1.18 if 'Tail' not in n else -1.18,0,.60)
        if role=='pier':
            return (0,0,.60)
        return (.92,0,13.50 if role=='parapet' else 11.02)
    if o['unit']=='Span3':
        if role in ('key','arch','vault'):
            v={'E':1.35,'W':-1.35,'Web':0}[n.split('_')[1][:-2]]
            return (v,0,4.85 if role=='key' else 3.30)
        if role in ('cheek','fill') and 'Haunch' in n:
            return (2.40 if n.endswith('E') else (-2.4 if n.endswith('W') else 0),0,8.48)
        if role=='base':
            return (0,0,1.35)
        if role in ('drain','cheek'):
            return (1.50 if o.location.x>0 else -1.50,0,12.34)
        return (0,0,13.5 if role=='parapet' else 11.02)
    return None


def split_wood(n,o):
    if o['unit']=='Banks':
        return (0,0,0)
    if o['unit'].startswith('Bent') or o['unit']=='Braces':
        return (0,0,.85 if 'Cap' in n else 0)
    if o['unit']=='Stringers':
        return ((int(n[6])-2)*.13,0,2.63)
    if o['unit']=='Boards':
        return (0,0,4.55+(1.13 if n.startswith(('Board25','Board26','Nail25','Nail26')) else 0))
    return (.47 if o.location.x>0 else -.47,0,7.65 if 'Hand' in n else 6.05)


def split_gate(n,o):
    if o['unit']!='Gate':
        return None
    h=0
    if n.startswith(('Jamb','Seat','Shoulder')):
        h=1
    elif n.startswith(('Plate','Header')):
        h=2.23
    elif n.startswith('Tie'):
        h=3.68
    elif n.startswith('Rafter'):
        h=5.28
    elif n.startswith('Ridge'):
        h=6.4
    elif n.startswith(('Leaf','Hinge')):
        return (0,-2.6,.76)
    return (0,0,h)


def study_scenes(src,setup,viewport,camera):
    t=src['T']
    sc,dam=setup('03_Water','D',cofferdam())
    share(sc,t,'Footing',lambda n,o:(0,0,0) if n.startswith('P2_') and o['role'] in ('pile','grillage') else None)
    camera(sc,(1,-1.7,1.6))
    sc,frame=setup('04_Falsework','F',centering())
    def work(n,o):
        if o['unit'] in ('Pier2','Pier3') and o['role'] not in ('road','parapet'):
            return (0,0,0)
        if o['unit']=='Span3' and o['role'] in ('vault','arch','base'):
            return (0,0,0)
    share(sc,t,'Setting',work)
    camera(sc,(-1,.50,.40))
    for name,key,move,angle in (
            ('05_Exploded','T',split_stone,(1,-.60,.55)),
            ('06_Deck','H',split_wood,(1,-.54,.53)),
            ('07_Portal','T',split_gate,(.72,-1,.49))):
        sc=bpy.data.scenes.new(name)
        viewport(sc)
        share(sc,src[key],name[3:],move)
        camera(sc,angle)
