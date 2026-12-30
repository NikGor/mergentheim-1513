"""Детали остова. Одна геометрия для сечений и обеих поз в Blender."""
from dataclasses import dataclass
from math import cos, sin, pi
import numpy as np
from layout import (L, AXES, PIER, END, SP, SPANS, BED, SOLE, NOSE,
                    PIVOT, LEAF, CHAPEL_EDGE, GATE_Z, EXIT_Z, GATE_FALL,
                    TAIL, HALF, CLEAR, GATE, N, RING, arc, deck, ledge, ramp, pile_rows)

COLORS = {
    'iron':'46413c', 'pile':'91603f', 'grillage':'cb9251', 'base':'637884', 'pier':'92acaf',
    'cutwater':'54848d', 'vault':'d99161', 'key':'ac492c', 'arch':'e9b288',
    'fill':'d4c398', 'cheek':'b9ccca', 'road':'e1cf9b', 'parapet':'709298',
    'drain':'248aab', 'gate':'96aaa9', 'frame':'a46d44', 'deck':'e3b875',
    'rail':'714b36', 'form':'539983', 'stage':'7cb59a', 'wedge':'b04a31',
    'dam':'528d86', 'approach':'baa887',
}


@dataclass
class Part:
    name: str
    role: str
    group: str
    verts: np.ndarray
    faces: list

    def section(self, axis, at):
        """Пересечение граней плоскостью вдали от вершины. Для простых призм один контур."""
        pts = self.verts
        d = pts[:,axis]-at
        if d.min() >= 0 or d.max() <= 0:
            return []
        links, xy = {}, {}
        for face in self.faces:
            hits = []
            for i,j in zip(face, face[1:]+face[:1]):
                if (d[i]<0) == (d[j]<0):
                    continue
                edge = tuple(sorted((i,j)))
                hits.append(edge)
                w = pts[i] + d[i]/(d[i]-d[j])*(pts[j]-pts[i])
                xy[edge] = (w[1-axis], w[2])
            if len(hits) == 2:
                a,b = hits
                links.setdefault(a,[]).append(b)
                links.setdefault(b,[]).append(a)
            elif hits:
                raise ValueError(f'сложное сечение {self.name}, смените плоскость')
        out = []
        while links:
            key = next(iter(links))
            ring = []
            while key in links:
                ring.append(xy[key])
                x,y = links.pop(key)
                key = x if x in links else y
            out.append(ring)
        return out


class Assembly:
    def __init__(self):
        self.items = []
        self.group = ''

    def loft(self, name, role, start, end):
        n = len(start)
        faces = [list(range(n)), list(range(n,2*n))]
        faces.extend([i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n))
        self.items.append(Part(name, role, self.group, np.array([*start,*end],float), faces))

    def prism(self, name, role, axis, a, b, points):
        def loop(t):
            return [(*p[:axis],t,*p[axis:]) for p in points]
        self.loft(name,role,loop(a),loop(b))

    def box(self,name,role,x0,x1,y0,y1,z0,z1):
        assert x0<x1 and y0<y1 and z0<z1, name
        self.prism(name,role,2,z0,z1,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)])

    def post(self,name,role,x,y,bottom,top,w):
        self.box(name,role,x-w/2,x+w/2,y-w/2,y+w/2,bottom,top)

    def pile(self,name,role,x,y,bottom,top,r):
        ring = [(x+r*cos(a*pi/4),y+r*sin(a*pi/4)) for a in range(8)]
        self.prism(name,role,2,bottom+.32,top,ring)
        self.loft(name+'_Toe',role,[(x+(u-x)*.18,y+(v-y)*.18,bottom) for u,v in ring],
                  [(u,v,bottom+.32) for u,v in ring])

    def rake(self,name,role,axis,at,w,start,end,thick):
        a,b=start
        c,d=end
        # Наклонный брус с горизонтальными торцами между уровнями опирания.
        self.prism(name,role,axis,at-w/2,at+w/2,
                   [(a-thick/2,b),(a+thick/2,b),(c+thick/2,d),(c-thick/2,d)])


def pier(m,i,y):
    m.group=f'Pier{i}'
    p=f'P{i}_'
    h=PIER/2
    for j,x in enumerate(pile_rows()):
        m.box(f'{p}Sill{j}','grillage',x-.15,x+.15,y-1.42,y+1.42,SOLE-.52,SOLE-.24)
        for k,t in enumerate((-.99,0,.99)):
            m.pile(f'{p}Pile{j}{k}','pile',x,y+t,SOLE-3.1,SOLE-.52,.13)
    # Отдельная стойка под выносом острия и семь поперечин.
    m.pile(p+'Forepile','pile',3.3,y,SOLE-3.1,SOLE-.24,.13)
    for k in range(-3,4):
        t=k*.39
        m.box(f'{p}Tie{k+3}','grillage',-2.85,3.8-.39*abs(k),y+t-.135,y+t+.135,SOLE-.24,SOLE)
    back=[(-HALF-TAIL*cos(t*pi/14),y+h*sin(t*pi/14)) for t in range(-7,8)]
    front=[(HALF,y+h),(HALF+NOSE,y),(HALF,y-h)]
    footprint = [*back,*front]
    m.prism(p+'Foot','base',2,SOLE,BED+.12,footprint)
    m.box(p+'Body','pier',-HALF,HALF,y-h,y+h,BED+.12,SP)
    m.prism(p+'Tail','cutwater',2,BED+.12,SP+.66,back)
    m.prism(p+'Nose','cutwater',2,BED+.12,SP+.98,front)
    # Поперечный шов между верхом носа и щекой. Отдельная выносная площадка на двух быках.
    if ledge(i):
        m.box(p+'RefugeBase','cutwater',HALF,HALF+.85,y-.74,y+.74,SP+.98,-.23)
    else:
        for j in range(3):
            s = 1-(j+1)*.23
            tip = [(HALF+(x-HALF)*s,y+(t-y)*s) for x,t in front]
            m.prism(f'{p}Coping{j}','cutwater',2,SP+.98+j*.22,SP+.98+(j+1)*.22,tip)


def barrel(m,i):
    m.group=f'Span{i+1}'
    p=f'S{i+1}_'
    inner,outer = list(arc(i)),list(arc(i,RING))
    for j in range(N):
        # Два лицевых пояса и отдельный сектор забутованного свода.
        profile = [inner[j], inner[j+1], outer[j+1], outer[j]]
        for k,x0,x1 in [('W',-HALF,-HALF+.55), ('Web',-HALF+.55,HALF-.55), ('E',HALF-.55,HALF)]:
            role = 'key' if j==N//2 else ('arch' if k=='Web' else 'vault')
            m.prism(f'{p}{k}{j:02}',role,0,x0,x1,profile)
    for j in (0,-1):
        a,b=inner[j],outer[j]
        m.prism(p+('Near' if j==0 else 'Far')+'Skewback','base',0,-HALF,HALF,[a,b,(b[0],SP)])
    # Сплошной низ набора между пазухой свода и выравнивающим слоем.
    y0,y1=AXES[i:i+2]
    base=[(y0,SP),(outer[0][0],SP),*outer,(outer[-1][0],SP),(y1,SP),(y1,-.23),(y0,-.23)]
    for k,x0,x1 in [('W',-HALF,-CLEAR),('Core',-CLEAR,CLEAR),('E',CLEAR,HALF)]:
        m.prism(p+'Haunch'+k,'fill' if k=='Core' else 'cheek',0,x0,x1,base)


def surface(m,i):
    m.group=f'Span{i+1}'
    p=f'S{i+1}_'
    a,b=AXES[i:i+2]
    hole=(a+b)/2
    stops = [a,L/2,b] if a<L/2<b else [a,b]
    for k,(u,v) in enumerate(zip(stops,stops[1:])):
        def top(y):
            return [(-CLEAR,y,-.23),(CLEAR,y,-.23),(CLEAR,y,deck(y,CLEAR)),
                    (0,y,deck(y)),(-CLEAR,y,deck(y,CLEAR))]
        m.loft(f'{p}Track{k}','road',top(u),top(v))
    for side,sign in [('W',-1),('E',1)]:
        x0,x1=sorted((sign*CLEAR,sign*HALF))
        v0=a+(.74 if sign>0 and ledge(i) else 0)
        v1=b-(.74 if sign>0 and ledge(i+1) else 0)
        z = deck(hole,CLEAR)
        for num,(u,v) in enumerate([(v0,hole-.35),(hole+.35,v1)]):
            m.prism(f'{p}Wall{side}{num}','parapet',0,x0,x1,
                    [(u,-.23),(v,-.23),(v,deck(v,CLEAR)+.84),(u,deck(u,CLEAR)+.84)])
        for j,s in enumerate((-1,1)):
            m.box(f'{p}Seat{side}{j}','base',x0,x1,*sorted([hole+s*.35,hole+s*.15]),-.23,z+.21)
        m.prism(p+'Lintel'+side,'base',0,x0,x1,[(hole-.35,z+.21),(hole+.35,z+.21),
                (hole+.35,deck(hole+.35,CLEAR)+.84),(hole-.35,deck(hole-.35,CLEAR)+.84)])
        m.box(p+'Bed'+side,'cheek',x0,x1,hole-.15,hole+.15,-.23,z-.14)
        # Одно корыто с открытым верхом, дно уходит за щеку.
        m.prism(p+'Spout'+side,'drain',1,hole-.15,hole+.15,
                [(sign*CLEAR,z-.14),(sign*(HALF+.30),z-.14),
                 (sign*(HALF+.30),z-.055),(sign*CLEAR,z-.01)])
        for k,u in enumerate([hole-.15,hole+.10]):
            m.prism(f'{p}Lip{side}{k}','drain',1,u,u+.05,
                    [(sign*CLEAR,z-.01),(sign*(HALF+.30),z-.055),
                     (sign*(HALF+.30),z+.025),(sign*CLEAR,z+.07)])


def refuge(m,i,y):
    m.group=f'Pier{i}'
    z=deck(y,CLEAR)
    p=f'P{i}_'
    m.box(p+'Layby','road',CLEAR,CLEAR+.85,y-.34,y+.34,-.23,z)
    m.box(p+'Breast','parapet',CLEAR+.85,HALF+.85,y-.74,y+.74,-.23,z+.84)
    for j,d in enumerate([-.74,.34]):
        m.box(p+f'Return{j}','parapet',CLEAR,CLEAR+.85,y+d,y+d+.4,-.23,z+.84)


def gate(m):
    m.group='Gate'
    # Высота от дороги на дальнем берегу. Простая поперечная рама, две открытые створки.
    for sign,side in [(-1,'W'),(1,'E')]:
        x0,x1=sorted((sign*1.55,sign*2.72))
        m.box('Foot'+side,'base',x0,x1,GATE,GATE+5.44,-2.14,-.38)
        m.box('Jamb'+side,'gate',x0,x1,GATE,GATE+5.44,-.38,3.18)
        m.box('Seat'+side,'gate',x0,x1,GATE+.32,GATE+5.44,3.18,3.38)
        m.box('Shoulder'+side,'gate',*sorted([sign*1.83,sign*2.72]),GATE,GATE+.32,3.18,3.38)
        m.box('Plate'+side,'frame',sign*2.15-.15,sign*2.15+.15,GATE,GATE+5.44,3.38,3.64)
        x=sign*PIVOT
        m.box('Leaf'+side,'frame',x-.038,x+.038,GATE+.12,GATE+.12+LEAF,-.12,3.13)
        for j,h in enumerate([.21,2.50]):
            m.box(f'Hinge{side}{j}','iron',*sorted((sign*(PIVOT+.038),sign*1.55)),
                  GATE+.067,GATE+.19,h,h+.14)
    for j in range(5):
        y=GATE+.15+j*1.285
        m.box(f'Tie{j}','frame',-2.76,2.76,y-.12,y+.12,3.64,3.89)
        for sign,side in [(-1,'W'),(1,'E')]:
            m.rake(f'Rafter{side}{j}','frame',1,y,.16,(sign*2.52,3.89),(sign*.12,6.42),.24)
    m.box('Ridge','frame',-.14,.14,GATE,GATE+5.44,6.42,6.61)
    m.prism('Threshold','road',0,-1.55,1.55,[(GATE,-.44),(GATE+5.44,-.44),
            (GATE+5.44,EXIT_Z),(GATE,GATE_Z)])
    threshold=m.items[-1].verts
    top=threshold[:,2]>-.3
    threshold[top,2]+=GATE_FALL*threshold[top,0]
    m.box('Header','frame',-1.83,1.83,GATE,GATE+.32,3.18,3.64)


def link(m):
    """Замкнуть щель у северного угла, оставив подход к западному порталу с юга."""
    m.group='Banks'
    a,b=68.04,68.53
    (u,v),(x,y)=CHAPEL_EDGE
    def edge(t):
        return u+(x-u)*(t-v)/(y-v)
    m.prism('ChapelLink','gate',2,-1.84,2.62,[(2.72,a),(edge(a),a),(edge(b),b),(2.72,b)])


def approaches(m,k):
    assert k=='T'
    m.group='Banks'
    for north,side in [(False,'S'),(True,'N')]:
        a,b,z,t=ramp(k,north)
        def surface_at(x,y):
            ratio=(y-a)/(b-a)
            u,v=(deck(L,x),t+GATE_FALL*x) if north else (z-x*.0098,deck(0,x))
            return u+(v-u)*ratio
        def end(y):
            return [(-CLEAR,y,-2.6),(CLEAR,y,-2.6),(CLEAR,y,surface_at(CLEAR,y)),
                    (0,y,surface_at(0,y)),(-CLEAR,y,surface_at(-CLEAR,y))]
        m.loft('Ramp'+side,'approach',end(a),end(b))
        # 32 см у внешнего торца оставляем без бортика. Отсюда вода уходит на обочину.
        first,last=(a,b-.32) if north else (a+.32,b)
        for j,s in enumerate((-1,1)):
            h=lambda y:surface_at(s*CLEAR,y)+.16
            m.prism(f'Wing{side}{j}','cheek',0,*sorted([s*CLEAR,s*HALF]),
                    [(first,-2.6),(last,-2.6),(last,h(last)),(first,h(first))])


def stone():
    m=Assembly()
    m.group='Banks'
    for j,y in enumerate([0,L-END]):
        m.box(f'Pad{j}','base',-HALF-.24,HALF+.24,y-.18,y+END+.18,-7.55,-6.8)
        m.box(f'Abutment{j}','pier',-HALF,HALF,y,y+END,-6.8,SP)
    for i,y in enumerate(AXES[1:-1],1):
        pier(m,i,y)
        if ledge(i):
            refuge(m,i,y)
    for i in range(5):
        barrel(m,i)
        surface(m,i)
    approaches(m,'T')
    link(m)
    gate(m)
    return m.items


def wood(k='H', level=0):
    from timber import assemble
    return assemble(Assembly(),k,level)
