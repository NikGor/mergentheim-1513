"""Ячейки остова в мировых метрах (x, z, h). Ни bpy, ни экспорта."""
from collections import defaultdict
from math import ceil
import numpy as np
from layout import (road, market, STATIONS, ROWS, ZW, STEP, CROSSINGS, HOUSES,
                    ROAD_KIND, MARKET_KIND, OUTLINES, RESERVES, PATCH, BANK, LAND,
                    doors, channel, layers)
from water import ROUTES, DEPTH, profiles, datum, outlets, HALF

# Группы и высоты разнесения. Порядок снизу вверх — порядок работ.
LIFTS = {'Soil': 0., 'BeddingBed': .59, 'Bed': 1.30, 'Cheek': 2.00, 'Gravel': 2.85,
         'Bedding': 3.60, 'Rill': 4.30, 'Paving': 5.05, 'Board': 5.86}
VIEW = (.52, -1., .42)
DETAIL = 'Junction'


class Parts:
    def __init__(self):
        self.items = defaultdict(list)

    def put(self, group, role, points, base, top, stage=None, separate=False):
        """Замкнутая ячейка. Низ и верх могут быть наклонными."""
        bottom = np.broadcast_to(base, 4)
        corners = [(x,z,h) for heights in (bottom,np.broadcast_to(top, 4))
                   for (x,z),h in zip(points,heights)]
        assert all(t[2]>b[2] for b,t in zip(corners,corners[4:]))
        stage = stage or role
        slot = (group, role, stage, (len(self.items)+1 if separate else 0))
        self.items[slot].append(corners)

    def slab(self, group,role,points,surface,lo,hi):
        self.put(group, role, points, surface-lo, surface-hi, separate=group==DETAIL and role in ('Paving','Rill'))


def edges(a,b,length):
    n=max(1,ceil((b-a)/length-1e-8))
    return np.linspace(a,b,n+1)


def roadbed(parts):
    for x0,x1 in zip(STATIONS,STATIONS[1:]):
        p,q=road(x0),road(x1)
        for i,kind in enumerate(ROAD_KIND):
            a,b,c,d=p[i],q[i],q[i+1],p[i+1]
            corners=[(x0,a[0]),(x1,b[0]),(x1,c[0]),(x0,d[0])]
            h=np.array([v[1] for v in (a,b,c,d)])
            for role,lo,hi in layers(kind):
                parts.slab('Lane',role,corners,h,lo,hi)


def stone_course(parts, kind, i):
    """Отдельные камни на площадке вскрытия. Стыки без раскрытия."""
    _,_,low,high=PATCH
    rng=np.random.default_rng(1513+i)
    n=1 if kind=='Rill' else max(2,round((market(low)[i+1][0]-market(low)[i][0])/.245))
    limits=edges(low,high,.21)
    # Общие узлы соседей. Сдвиг вдоль и поперёк шва сохраняет опору на песке.
    grid=[]
    for row,z in enumerate(limits):
        ring=[]
        for j,t in enumerate(np.linspace(0,1,n+1)):
            u=t if j in (0,n) else t+rng.uniform(-.31,.31)/n
            v=z if j in (0,n) or row in (0,len(limits)-1) else z+rng.uniform(-.044,.044)
            (x,h),(x1,h1)=market(v)[i:i+2]
            ring.append((x+(x1-x)*u,v,h+(h1-h)*u))
        grid.append(ring)
    for a,b in zip(grid,grid[1:]):
        for j in range(n):
            vertices=[a[j],a[j+1],b[j+1],b[j]]
            _,lo,hi=layers(kind)[-1]
            parts.slab(DETAIL,kind,[(x,z) for x,z,_ in vertices],
                       np.array([h for x,z,h in vertices]),lo,hi)


def square(parts):
    for a,b in zip(ROWS,ROWS[1:]):
        p,q=market(a),market(b)
        for i,kind in enumerate(MARKET_KIND):
            if kind=='Channel':
                continue
            l,r,t,s=p[i],p[i+1],q[i+1],q[i]
            xmid=(l[0]+r[0])*.5
            sample=PATCH[2] <= a < PATCH[3] and PATCH[0]<xmid<PATCH[1]
            group=DETAIL if sample else 'Market'
            points=[(l[0],a),(r[0],a),(t[0],b),(s[0],b)]
            h=np.array([v[1] for v in (l,r,t,s)])
            for role,lo,hi in layers(kind):
                if sample and hi==0:
                    if a==PATCH[2]:
                        stone_course(parts,kind,i)
                    continue
                parts.slab(group,role,points,h,lo,hi)


def run_channel(parts,group,a,b,profile,deck):
    """profile(s, u) даёт x, z, h дна. s вдоль, u поперёк."""
    def piece(role, u,v, low,high, start,end, stage=None):
        path=[profile(s,t) for s,t in ((start,u),(start,v),(end,v),(end,u))]
        h=np.array([q[2] for q in path])
        parts.put(group,role,[(x,z) for x,z,_ in path],h+low,h+high,
                  stage,separate=role=='Board' or (group==DETAIL and role in ('Bed','Cheek')))
    # Отметки берём с того же сечения, что на листе 02.
    sample_z=70.25 if deck else 65
    bed=datum(sample_z)+.012-DEPTH
    for role,left,right,bot,top in channel(sample_z,ZW):
        breaks=edges(a,b,{'Bed':.5,'Cheek':.4,'Board':.2}.get(role,100))
        for start,end in zip(breaks,breaks[1:]):
            piece(role,left-ZW,right-ZW,bot-bed,top-bed,start,end,
                  'BeddingBed' if role=='Bedding' else None)


def streams(parts):
    for axis,spans in CROSSINGS.items():
        cuts=[51,80]+[z for pair in spans for z in pair]
        if axis==ZW:
            cuts.extend(PATCH[2:])
        cuts=sorted(cuts)
        for a,b in zip(cuts,cuts[1:]):
            deck=any(lo<=a and b<=hi for lo,hi in spans)
            detail=axis==ZW and PATCH[2]<=a and b<=PATCH[3]
            run_channel(parts, DETAIL if detail else ('West' if axis==ZW else 'East'),
                        a,b,lambda z,u:(axis+u,z,datum(z)+.012-DEPTH),deck)


def sills(parts,facades):
    """Фрагменты у стен по серому макету. Сплошной фартук — в 04_Game."""
    for f in facades:
        c,u,n=map(np.asarray,(f['center'],f['tangent'],f['out']))
        h=f['floor']
        group=f"House{f['id']:03}" if f['id'] else 'Berlichingen'
        edges=[(-.25,0),(0,0),(.10,.012),(.20,STEP)]
        for (a,l),(b,r) in zip(edges,edges[1:]):
            pts=[tuple(c+t*n+side*u) for t,side in ((a,-.61),(a,.61),(b,.61),(b,-.61))]
            level=h-np.array([l,l,r,r])
            parts.put(group,'Soil',pts,level-.60,level-.10)
            parts.put(group,'Sill',pts,level-.10,level)


def gates(parts):
    """Каждый слой разрезан на повороте. Участок после башни под насыпью."""
    for name,p,q,h,g,n,m in outlets(LAND):
        length=np.linalg.norm(np.subtract(q,p))
        # Одинаковые диагонали у сопряжённых слоёв на косом повороте.
        upper=name=='UpperGate'
        width=.60 if upper and p[1]==197 else BANK
        cuts=edges(0,length,.2)
        for start,end in zip(cuts,cuts[1:]):
            for j,(u,v) in enumerate([(-width,-HALF),(-HALF,HALF),(HALF,width)]):
                pts=[]
                level=[]
                extra=[]
                top=[]
                for s,t in ((start,u),(start,v),(end,v),(end,u)):
                    f=s/length
                    point=(p+t*n)*(1-f)+(q+t*m)*f
                    pts.append(tuple(point))
                    level.append(h+(g-h)*f)
                    extra.append(.111274*(1-f) if upper and p[1]==197 else 0.)
                    # Покрытие ворот до начала самостоятельного съезда моста.
                    if not upper and p[0]!=44.056:
                        top.append(float(LAND.boden([point])[0]))
                bottom=np.array(level)
                lip=bottom+.26+extra
                for role,a,b,stage in [('Soil',-.452,-.155,None),('Bedding',-.155,-.095,'BeddingBed'),
                                       ('Bed',-.095,0,None)]:
                    parts.put(name,role,pts,bottom+a,bottom+b,stage)
                if j!=1:
                    parts.put(name,'Cheek',pts,bottom,lip)
                parts.put(name,'Board',pts,lip,lip+.10,'DeckFree' if j==1 else 'DeckSeat')
                # Прямые торцы последующих тел закрыты насыпью города.
                if top and (p[0]!=45 or end<=4.6):
                    parts.put(name,'Earth',pts,lip+.10,np.maximum(lip+.11,top))


def junctions(parts):
    """Поворотные торцы ворот и два резерва пересечений."""
    gates(parts)
    surveyed=profiles(LAND)
    runs=[]
    for branch,z,span,name in RESERVES:
        runs.append((ROUTES.index(branch),z,span,name.split('gasse')[0].replace('ü','ue')))
    for index,z,span,name in runs:
        pts=np.array(ROUTES[index],float)
        h=surveyed[index]
        # Ориентируем местный фрагмент по хорде с центром на ломаной.
        j=np.searchsorted(-pts[:,1], -z)
        def interp(A):
            return np.interp(z,pts[::-1,1],A[::-1])
        center=np.array([interp(pts[:,0]),z])
        tangent=pts[min(j+1,len(pts)-1)]-pts[j-1] if pts[j,1]==z else pts[j]-pts[j-1]
        tangent/=np.linalg.norm(tangent)
        normal=np.array([-tangent[1],tangent[0]])
        def profile(s,u):
            pos=center+s*tangent+u*normal
            bed=np.interp(z+s*tangent[1],pts[::-1,1],h[::-1])
            return (*pos,bed)
        zones=[(-span/2-.65,-span/2,False),(-span/2,span/2,True)]
        zones.append((span/2,span/2+.65,False))
        for a,b,deck in zones:
            run_channel(parts,name,a,b,profile,deck)
            for sign in (-1,1):
                cell=[profile(s,sign*u) for s,u in ((a,BANK),(a,1.95),(b,1.95),(b,BANK))]
                heights=np.array([p[2] for p in cell])+DEPTH-.012
                for role,lo,hi in layers('Earth' if name=='Badsteg' else 'Paving'):
                    parts.slab(name,role,[(x,z) for x,z,_ in cell],heights,lo,hi)


def street(facades=()):
    parts=Parts()
    roadbed(parts)
    square(parts)
    streams(parts)
    sills(parts,facades)
    return parts
