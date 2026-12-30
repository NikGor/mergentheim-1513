"""Четыре переправы. Общие врубки, своя разбивка пролётов и подходы по месту."""
from math import sin
import numpy as np
from layout import SITES, BRIDGES, ramp

SIDES = ((-1,'W'),(1,'E'))


def plank_edges(k):
    spec=BRIDGES[k]
    # Разложить вытесанные из разных стволов плахи при постоянном шве.
    w=np.array([1+.055*sin(i*1.7+ord(k))+.034*sin(i*.82) for i in range(spec.count)])
    return np.r_[0,np.cumsum(w)*spec.length/w.sum()]


def girders(k):
    w=BRIDGES[k].half
    if k=='O':
        return [-w+.16,-1.34,-.77,.77,1.34,w-.16]
    return np.linspace(-w+.16,w-.16,5)


def bridge_frame(m,k):
    spec=BRIDGES[k]
    w=spec.half
    # Две самостоятельные половины пропускают жёлоб поперёк насадки у южных ворот.
    cuts=[(-w-.2,-.60),(.60,w+.2)] if k=='O' else [(-w-.2,w+.2)]
    for i,y in enumerate(spec.bents):
        m.group=f'Bent{i}'
        p=f'B{i}_'
        for j,(a,b) in enumerate(cuts):
            suffix=str(j) if k=='O' else ''
            m.box(p+'Cap'+suffix,'grillage',a,b,y-.2,y+.2,-.80,-.49)
            if i in (0,len(spec.bents)-1):
                m.box(p+'Bank'+suffix,'base',a,b,y-.31,y+.31,-2.14,-.80)
        if i in (0,len(spec.bents)-1):
            continue
        for sign,side in SIDES:
            # Стойка с плоской гранью под косую связь, ниже воды заострена.
            x=sign*1.36
            m.post(p+'Post'+side,'pile',x,y,-4.55,-.80,.32)
            if k=='O':
                m.post(p+'Inner'+side,'pile',sign*.82,y,-4.55,-.80,.27)
            # У первого устоя на севере освободить косой выпуск в ров.
            compact=(k=='H' and i==1 and sign<0)
            toe=2.025 if compact else w+.65
            m.rake(p+'Shore'+side,'grillage',1,y,.22,(sign*toe,-4.05),
                   (sign*1.79,-.80),.24)
    m.group='Braces'
    for sign,side in SIDES:
        for i,(a,b) in enumerate(zip(spec.bents[1:-2],spec.bents[2:-1])):
            for j in range(2):
                start,end=(a+.16,b-.16) if not j else (b-.16,a+.16)
                x=sign*(1.28+.16*j)
                # Оба торца имеют полную постель 140 × 240 мм.
                m.prism(f'Brace{side}{2*i+j}','frame',0,x-.07,x+.07,
                        [(start,-2.76),(end,-1.18),(end,-.94),(start,-2.52)])
                # Видимые заплечики шпонок на стойке перед каждым концом.
                for h,y in [(-2.64,start),(-1.06,end)]:
                    t=y+(.15 if y==a+.16 else -.15)
                    top=h-.12+1.58*(t-y)/(end-start)
                    m.prism(f'Key{side}{i}{j}_{int(abs(h))}','grillage',0,x-.07,x+.07,
                            [(y,h-.29),(t,h-.29),(t,top),(y,h-.12)])
    m.group='Stringers'
    grid=[0,*spec.bents[1:-1],spec.length]
    for j,x in enumerate(girders(k)):
        for i,(a,b) in enumerate(zip(grid,grid[1:])):
            m.box(f'Girder{j}_{i}','frame',x-.145,x+.145,a,b,-.49,-.10)


def rail(m,k):
    spec=BRIDGES[k]
    w=spec.half
    m.group='Rails'
    posts=sorted([*spec.bents,*[(a+b)/2 for a,b in zip(spec.bents,spec.bents[1:])]])
    for s,side in SIDES:
        x=s*(w+.09)
        for j,y in enumerate(posts):
            if j%2:
                # Полка под промежуточную стойку, вплотную к наружной грани прогона.
                m.box(f'Corbel{side}{j}','frame',*sorted([s*(w-.015),s*(w+.17)]),
                      y-.12,y+.12,-.49,-.29)
            bottom=-.29 if j%2 else -.49
            m.post(f'RailPost{side}{j}','rail',x,y,bottom,.94,.14)
            # Головки поперечных нагелей. Стержень внутри дерева не дублируем.
            for u,z in enumerate([bottom+.048,-.149,.865]):
                m.box(f'Peg{side}{j}_{u}','frame',*sorted([s*(w+.16),s*(w+.18)]),
                      y-.016,y+.016,z-.016,z+.016)
        # Встречная рубка в полдерева. Длина накладки равна ширине стойки.
        for j,(a,b) in enumerate(zip(spec.bents,spec.bents[1:])):
            m.box(f'Hand{side}{j}','grillage',x-.07,x+.07,
                  a+(.07 if j else -.115),b-(.07 if j+2<len(spec.bents) else -.115),.94,1.08)
            if j:
                for n,h in enumerate([.94,1.01]):
                    m.box(f'Lap{side}{j}_{n}','rail',x-.07,x+.07,a-.07,a+.07,h,h+.07)
        for j,(a,b) in enumerate(zip(posts,posts[1:])):
            m.box(f'Knee{side}{j}','rail',x-.045,x+.045,a+.07,b-.07,.42,.53)


def approach(m,k,north):
    spec=BRIDGES[k]
    w=spec.half
    side='N' if north else 'S'
    a,b,z,t=ramp(k,north)
    m.group='Banks'
    low=-.62
    _,u,v=spec.far if north else spec.near
    grade=(v-u)/(2*w)
    def h(x,y):
        if north:
            return z if y==a else t+x*grade
        if y==b:
            return 0
        # У верхней кромки крышки фаска доски уходит на 6 мм вниз.
        # Подобрать край засыпки в полосе до поперечной отметки улиц.
        if k=='O' and x==-.60:
            return z+x*grade-.003
        return z+x*grade
    def add(name,role,x0,x1,extra=0,bottom=low):
        def section(y):
            return [(x0,y,bottom),(x1,y,bottom),(x1,y,h(x1,y)+extra),(x0,y,h(x0,y)+extra)]
        m.loft(name,role,section(a),section(b))
    if k=='O':
        bounds=[(-w,-.60),(.60,w)] if north else [(-w,-.635),(.60,w),(-.635,-.60)]
        for j,(x0,x1) in enumerate(bounds):
            add('Ramp'+side+str(j),'approach',x0,x1)
        if north:
            add('RampN','approach',-.60,.60,bottom=-.10)
    else:
        add('Ramp'+side,'approach',-w,w)
    for j,x in enumerate([-w-.17,w]):
        add(f'Wing{side}{j}','frame',x,x+.17,.16)


def assemble(m,k,level=0):
    spec=BRIDGES[k]
    w=spec.half
    bridge_frame(m,k)
    rail(m,k)
    m.group='Boards'
    grid=plank_edges(k)
    if level<2:
        for j,(a,b) in enumerate(zip(grid,grid[1:])):
            a+=.004 if j else 0
            b-=.004 if j+1<spec.count else 0
            m.box(f'Board{j:02}','deck',-w,w,a,b,-.10,0)
            if level==0:
                for side in (-1,1):
                    x=side*(w-.16)
                    y=(a+b)/2+side*.019*sin(j)
                    r=.016
                    m.box(f'Nail{j:02}_{side}','iron',x-r,x+r,y-r,y+r,0,.005)
    else:
        m.box('Deck','deck',-w,w,0,spec.length,-.10,0)
    # Один и тот же уклон у всех постелей и прогонов. Стойки вертикальны.
    for p in m.items:
        p.verts[:,2]+=p.verts[:,1]*(spec.rise/spec.length)
    for end in (False,True):
        approach(m,k,end)
    if level==2:
        return [p for p in m.items if not p.name.startswith(
            ('Brace','Key','Peg','Knee','Lap','Corbel','B1_Inner','B2_Inner'))]
    return [p for p in m.items if not (level and p.name.startswith(('Peg','Key')))]
