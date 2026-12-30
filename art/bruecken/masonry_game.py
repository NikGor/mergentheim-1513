"""Внешние части сводов, навершия, заполнение рамы и покров при трёх дальностях."""
import random
from math import ceil,cos,sin,pi
import numpy as np
from layout import (AXES, HALF, CLEAR, SP, BED, GATE, LEAF, PIVOT, HEAD, NOSE,
                    SPANS, L, deck, arc)
from members import stone,Assembly
from delivery import collision


def distant():
    m=Assembly()
    m.items=collision('T')
    for i,(a,b) in enumerate(SPANS):
        m.prism(f'Span{i}','cheek',0,-HALF,HALF,[(AXES[i],SP),*list(arc(i))[::5],
                (AXES[i+1],SP),(AXES[i+1],-.35),(AXES[i],-.35)])
        for end,y in enumerate((a,b)):
            if (i==0 and not end) or (i==4 and end):
                m.box('Abut','base',-HALF,HALF,*sorted((y,0 if not end else L)),BED,SP)
    for p in stone():
        if p.name.endswith(('Body','Nose','RefugeBase','Tail')):
            m.items.append(p)
    return m.items


def cap(m,p):
    x,y,_=p.verts.min(0)
    u,v,z=p.verts.max(0)
    rng=random.Random(p.name)
    # Отметки наружной кромки берём у исходного парапета. Сохраняем уклон каждой плиты.
    def top(t):
        return deck(t,CLEAR)+.84 if p.group.startswith('Span') else z
    p.verts[p.verts[:,2]>0,2]-=.16
    m.items.append(p)
    edges=np.linspace(y,v,max(1,round((v-y)/.72))+1)
    for j in range(1,len(edges)-1):
        edges[j]+=rng.uniform(-.1,.1)
    for j,(a,b) in enumerate(zip(edges,edges[1:])):
        # Отдельные сколы у торцов. Низ плиты остаётся на постели по всей длине.
        def section(t,end):
            l=rng.uniform(.009,.029)+end*rng.uniform(.004,.033)
            r=rng.uniform(.011,.026)+end*rng.uniform(.006,.021)
            h=top(t)-rng.uniform(.001,.008)-end*.009
            return [(q,t,w) for q,w in [(x,top(t)-.16),(x,h-l),(x+l,h),(u-r,h),
                                        (u,h-r),(u,top(t)-.16)]]
        a+=.0025
        b-=.0025
        rings=[section(t,end) for t,end in [(a,1),(a+.024,0),(b-.031,0),(b,1)]]
        skin(m,f'{p.name}{j}Coping','base',rings)


def skin(m,name,role,rings):
    """Замкнутая деталь по ряду сечений без внутренних торцов."""
    m.loft(name,role,rings[0],rings[1])
    part=m.items[-1]
    n=len(rings[0])
    part.verts=np.array(rings).reshape(-1,3)
    part.faces[1]=[i+(len(rings)-2)*n for i in part.faces[1]]
    for j in range(1,len(rings)-1):
        part.faces.extend([[i+n*j for i in face] for face in part.faces[2:2+n]])


def facing(m,p):
    # Отдельные ложки и тычки на обеих щеках входа. За швами остаётся тёмная кладка.
    x,y,z=p.verts.min(0)
    u,v,t=p.verts.max(0)
    m.box('Heart'+p.name,'gate',x+.019,u-.019,y+.024,v-.024,z,t)
    rng=random.Random(p.name)
    for j in range(10):
        a,b=z+j*.356+.004,z+(j+1)*.356-.004
        for sign in (-1,1):
            s=y if sign==-1 else v
            split=(x+u)/2+rng.uniform(-.20,.20)
            for i,(l,r) in enumerate(((x,split-.004),(split+.004,u))):
                m.box(f'{p.name}End{sign}_{j}_{i}','base',l,r,
                      *sorted((s-sign*.024,s+sign*rng.uniform(.002,.012))),a,b)
            s=x if sign==-1 else u
            knots=np.linspace(y+.024,v-.024,8+j%2)
            knots[1:-1]+=[rng.uniform(-.12,.12) for _ in knots[1:-1]]
            for i,(l,r) in enumerate(zip(knots,knots[1:])):
                m.box(f'{p.name}Flank{sign}_{j}_{i}','base',
                      *sorted((s-sign*.019,s+sign*rng.uniform(0,.006))),l+.004,r-.004,a,b)


def gate(m,lod):
    for p in stone():
        if p.group!='Gate':
            continue
        if not lod and p.name.startswith('Jamb'):
            facing(m,p)
        elif not lod and p.name.startswith('Leaf'):
            side=p.name[-1]
            sign=1 if side=='E' else -1
            x=sign*PIVOT
            for j in range(8):
                m.box(f'Leaf{side}{j}','board',x-.038,x+.038,GATE+.12+j*LEAF/8+.002,
                      GATE+.12+(j+1)*LEAF/8-.002,-.12,3.13)
            for j,h in enumerate((.21,2.50)):
                m.box(f'Strap{side}{j}','iron',*sorted([x-sign*.038,x-sign*.05]),
                      GATE+.12,GATE+1.50,h+.018,h+.112)
                for i in range(8):
                    y=GATE+.12+(i+.50)*LEAF/8
                    # По заклёпке на доску. Под шляпкой остаётся полоса толщиной 12 мм.
                    def head(r,d):
                        return [(x-sign*d,y+r*cos(t*pi/4),h+.065+r*sin(t*pi/4)) for t in range(8)]
                    skin(m,f'Strap{side}{j}Head{i}','iron',
                         [head(.020,.05),head(.017,.062),head(.008,HEAD)])
        elif lod<2 or not p.name.startswith(('Tie','Rafter','Hinge','Ridge')):
            m.items.append(p)
    for j,y in enumerate((GATE-.04,GATE+5.44)):
        m.prism(f'Gable{j}','board',1,y,y+.04,[(-2.61,3.89),(2.61,3.89),(0,6.53)])
        if not lod:
            for i in range(-9,10):
                x=i*.265
                h=6.49-(abs(x)+.13)
                m.box(f'Clad{j}_{i}','board',x-.129,x+.129,y-.024 if not j else y+.04,
                      y if not j else y+.064,3.89,h)
    rng=random.Random(1379)
    for s in (-1,1):
        m.prism('Shade','tile',1,GATE-.5,GATE+5.94,
                [(0,6.64),(s*3.06,3.54),(s*3.06,3.63),(0,6.73)])
        if lod==2:
            continue
        for j in range(21):
            x=3.085-j*.144
            steps=1 if lod else 33
            edges=np.linspace(GATE-.515,GATE+5.955,steps+1)
            if steps>1 and j%2:
                edges=np.r_[edges[0],(edges[:-1]+edges[1:])/2,edges[-1]]
            for i,(a,b) in enumerate(zip(edges,edges[1:])):
                a+=.002
                b-=.002
                l=x+rng.uniform(-.009,.009)
                profile=[(l-.19,a),(l-.19,b),(l-.035,b),(l,b-.033),(l,a+.033),(l-.035,a)]
                m.prism(f'Tile{s}_{j}_{i}','tile',2,.0,.028,profile)
                v=m.items[-1].verts
                v[:,2]+=6.742-v[:,0]*(3.1/3.06)+.26*(v[:,0]-x+.19)+rng.uniform(0,.009)
                v[:,0]*=s
    if not lod:
        for i,x in enumerate((-1.69,1.69)):
            for j,h in enumerate((3.286,3.506)):
                m.prism(f'Bolt{i}_{j}','frame',1,GATE-.046,GATE,
                        [(x+.037*cos(t*pi/4),h+.037*sin(t*pi/4)) for t in range(8)])
        for i in range(-9,10):
            x=.265*i
            m.prism(f'Clinch{i}','iron',1,GATE-.071,GATE-.064,
                    [(x+.014*cos(t*pi/3),3.955+.014*sin(t*pi/3)) for t in range(6)])
    for j in range(1 if lod else 18):
        d=6.49/(1 if lod else 18)
        a=GATE-.53+j*d
        m.prism(f'Crest{j}','tile',1,a,a+d-.002,
                [(.188*cos(t*pi/8),6.70+.17*sin(t*pi/8)) for t in range(9)])


def lane(m,p):
    # Слегка блуждающая колея. На стыке сохраняем и общий профиль, и фазу обеих дорожек.
    start,end=p.verts[:,1].min(),p.verts[:,1].max()
    def profile(y):
        t=(y-start)/(end-start)
        q=(1-t)*p.verts[:5]+t*p.verts[5:]
        a,b,c=q[4,2],q[3,2],q[2,2]
        bottom=q[0,2]
        shape=[(-CLEAR,y,bottom),(CLEAR,y,bottom)]
        wander=.031*sin(y*.84)+.014*sin(y*1.83)
        for u in [CLEAR,1.27,1.06,.92,.79,.69,.56,0,-.56,-.69,-.79,-.92,-1.06,-1.27,-CLEAR]:
            x=u+wander if .5<abs(u)<1.1 else u
            depth=(.009+.002*cos(y*1.67+u))*max(0,1-abs(abs(u)-.79)/.2)
            depth*=max(0,min(1,(y+17)/1.4,(GATE-y)/1.5))
            shape.append((x,y,np.interp(x,[-CLEAR,0,CLEAR],[a,b,c])-depth))
        return shape
    skin(m,p.name,p.role,[profile(y) for y in np.linspace(start,end,1+ceil((end-start)/.91))])


def exterior(k,lod):
    m=Assembly()
    if k=='G':
        gate(m,lod)
        return m.items
    if lod==2:
        return distant()
    if not lod:
        rng=random.Random(1513)
        for i in range(460):
            side=rng.choice((-1,1))
            x=side*rng.uniform(1.09,1.397)
            y=rng.uniform(.09,L-.09)
            z=deck(y,x)
            radius=rng.uniform(.008,.028)
            ring=[(x+radius*cos(a),y+.65*radius*sin(a)) for a in (0,1.2,2.4,4.,5.1)]
            m.loft(f'Grit{i}','base',[(u,v,z-.006) for u,v in ring],
                   [(x+(u-x)*.47,y+(v-y)*.57,z+radius*rng.uniform(.21,.60)) for u,v in ring])
    for p in stone():
        if p.group=='Gate' or p.role in ('fill','pile','grillage') or p.name.startswith('Pad'):
            continue
        if not lod and ('_Track' in p.name or p.name.startswith('Ramp')):
            lane(m,p)
        elif not lod and (p.role=='parapet' or 'Lintel' in p.name):
            cap(m,p)
        elif not lod and p.name.endswith(('Nose','Body')):
            z,t=p.verts[:,2].min(),p.verts[:,2].max()
            n=ceil((t-z)/.36)
            for i in range(n):
                poly=p.verts[:len(p.verts)//2,:2].copy()
                middle=poly.mean(0)
                poly=middle+(poly-middle)*(1-.002*(i%3))
                mark='Patch' if p.name in ('P2_Nose','P3_Nose') and i in (3,4) else ''
                m.prism(f'{p.name}{mark}{i}',p.role,2,z+i*(t-z)/n,z+(i+1)*(t-z)/n,poly)
        else:
            m.items.append(p)
    return m.items
