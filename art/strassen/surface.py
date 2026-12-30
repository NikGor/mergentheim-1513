"""Учебный вырез. Подготовка в проектном окружении numpy + Shapely 2.1, до Blender."""
from pathlib import Path
from collections import defaultdict
import json
import sys
import numpy as np
import shapely as geo
from layout import (ROOT, HERE, AXIS, STATIONS, MOUTH, STEP, CROSSINGS, CROSS,
                    ROAD_KIND, ZW, ZE, BANK, MARKET_KIND, MARKET_DRAINS, PALETTE,
                    road, market, at, bridge, doors)
from water import HALF, DEPTH, datum
from runoff import CACHE
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'art/stadtmodell')]
from stadtaufbau.geometry import Model

# Триангуляция задаётся в x,z. Координаты y Blender имеют обратный знак.
GAP=.18
CORE=1.14
BEVEL=.20
DRY=.46
WEST_EDGE=-18.10
EAST_EDGE=9.21
RNG=np.random.default_rng(15130719)
CODES=['',*PALETTE]


def base_model():
    """В испытуемой сборке предпочтителен свежий экспорт из серого макета."""
    source=CACHE/'proj/assets/stadt.glb'
    return Model(source if source.exists() else ROOT/'game/assets/stadt.glb')


def faces(base):
    """Обращённая к проезду грань коробки, целиком, от носка до носка."""
    for i,side,x,z,_,_ in doors():
        name=f'SM_Haus_{i:03}' if i else 'SM_berlichingen'
        p,frame=base.pose(name)
        pts=base.points(name)[:,[0,2]] @ frame.T + p[:2]
        ring=geo.MultiPoint(pts).convex_hull.simplify(.0001).exterior.coords
        a,b=min(zip(ring,ring[1:]),key=lambda v:geo.LineString(v).distance(geo.Point(x,z)))
        center=np.mean([a,b],axis=0)
        vec=np.subtract(b,a)
        length=np.linalg.norm(vec)
        assert np.linalg.norm(center-[x,z])<.3, (name,center,x,z)
        # Дворовые коробки бывают трапециевидными. Направление задаёт
        # уличное ребро. Центр пола выбирает только знак нормали.
        tangent=vec/length
        out=np.array([-tangent[1],tangent[0]])
        if out@(center-p[:2])<0:
            out=-out
        assert out@(center-p[:2])>1
        yield dict(id=i,face=[a,b],center=center.tolist(),out=out.tolist(),
                   span=float(length),floor=float(p[2]),bottom=float(p[2]+base.bounds(name)[0][1]),
                   tangent=tangent.tolist(),side=side)


def perimeter():
    # Край пологих вылетов лежит под цоколями и за торцами фрагмента.
    # Точки пересечений с каждой гранью SM_Boden_Stadt добавляются в border().
    return geo.orient_polygons(geo.Polygon([
        (-99.30,50.35),(-76,54),(-58,57.4),(-34,63.4),(-23.2,65.2),
        (-23.2,46.6),(15.5,46.6),(15.5,82.25),(-23.2,82.25),(-23.2,74.9),
        (-62,69.8),(-99.3,64.5)]))


def border(ground,shape):
    nodes=ground.tree.query(shape.boundary,predicate='intersects')
    edges=geo.intersection(geo.boundary(ground.polygons[nodes]),shape.boundary)
    pts=set(map(tuple,geo.get_coordinates(edges)))|set(shape.exterior.coords)
    coords=sorted(pts,key=lambda p: shape.boundary.project(geo.Point(p)))
    out=[]
    for p in coords:
        if not out or np.linalg.norm(np.subtract(p,out[-1][:2]))>.0002:
            out.append((*p,ground.height(p)))
    return out


class Mesh:
    """Общие вершины в коллизии. Внешний вид, UV и Wear задаются по углам."""
    def __init__(self):
        self.data=defaultdict(list)
        self.counts=defaultdict(int)
        self.gravel=0
        self.h={}
        self.holes=[]

    def add(self,key,points,tag,wear=(0.,0.,0.,0.),uv=None,piece=(0.,0.)):
        p=np.asarray(points,float)
        if uv is None:
            uv=p[:,:2]
        values=np.column_stack([p,uv,np.broadcast_to(wear,(len(p),4)),np.broadcast_to(piece,(len(p),2))])
        for i in range(1,len(p)-1):
            tri=values[[0,i,i+1]]
            a,b,c=tri[:,:2]
            signed=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if signed>0:
                tri=tri[[0,2,1]]
            self.data[key].append((tri,CODES.index(tag)))
            self.counts[key]+=1

    def pair(self,points,role,key='Earth',wear=(.13,0,.03,.12),uv=None,visible=None,piece=(0.,0.)):
        self.add('COL',points,role)
        self.add(key,visible if visible is not None else points,role,wear,uv,piece)

    def bind(self,points):
        for x,z,h in points:
            key=round(x,6),round(z,6)
            if key in self.h:
                assert abs(self.h[key]-h)<.00001,(key,h,self.h[key])
            self.h[key]=h

    def reserve(self,points):
        self.bind(points)
        shape=geo.Polygon([p[:2] for p in points])
        assert shape.is_valid, shape
        self.holes.append(shape)

    def save(self,filename='street'):
        write={}
        for key,rows in self.data.items():
            tri,tags=zip(*rows)
            write[key]=np.asarray(tri,np.float32)
            write['role_'+key]=np.array(tags,np.uint8)
        np.savez_compressed(CACHE/(filename+'.npz'),**write)
        total=sum(self.counts.values())-self.counts['COL']
        print('surfaces',dict(self.counts),'triangles',total)
        assert total<=60000


def lane(m):
    rows=[]
    for x in STATIONS:
        section=road(x)
        axis=at(AXIS,x)
        coords=[axis-CORE]+[z for z,h in section[2:-2]]+[axis+CORE]
        rows.append([(x,z,at(section,z)) for z in coords])
    m.reserve(rows[0][::-1]+[r[0] for r in rows[1:-1]]+rows[-1]+[r[-1] for r in rows[-2:0:-1]])
    for p,q in zip(rows,rows[1:]):
        for i,role in enumerate(ROAD_KIND[1:-1]):
            pts=[p[i],q[i],q[i+1],p[i+1]]
            wear=[]
            for x,z,h in pts:
                d=abs(z-at(AXIS,x))
                w=.64 if abs(d-.79)<.01 else (.76 if d<.01 else .17)
                wear.append((w,0,w*.71,min(1,w+.05)))
            if role!='Gravel' or q[0][0]-p[0][0]<.35:
                m.pair(pts,role,wear=wear)
                continue
            # Врезаем гравий в поверхность. В каждой точке только один верх.
            m.add('COL',pts,role)
            x0,x1=p[0][0],q[0][0]
            t0,t1=p[i][1]-at(AXIS,x0),p[i+1][1]-at(AXIS,x0)
            side=-1 if t1<=0 else 1
            def heights(points):
                x,z=points.T
                return np.interp(x,*zip(*[(u,at(road(u),at(AXIS,u))) for u,_ in AXIS]))+.024+(
                           (z-np.interp(x,*zip(*AXIS)))*side-.16)*.02
            fragments=[]
            for x in np.linspace(x0+.12,x1-.12,max(1,round((x1-x0)*.89))):
                z=at(AXIS,x)+RNG.uniform(t0+.069,t1-.069)
                a=RNG.uniform(0.,1.4)+np.arange(4)*np.pi/2
                ring=np.column_stack([np.cos(a),np.sin(a)])*RNG.uniform(.015,.056,(4,1))+[x,z]
                fragments.append(ring)
                gravel(m,ring,heights)
                m.gravel+=1
            poly=geo.Polygon([v[:2] for v in pts],fragments)
            assert poly.is_valid
            for tri in geo.get_parts(geo.constrained_delaunay_triangles(poly)):
                xz=np.array(tri.exterior.coords[:3])
                h=heights(xz)
                for k,v in enumerate(xz):
                    if tuple(v) not in [a[:2] for a in pts]:
                        h[k]-=.001
                m.add('Earth',np.column_stack([xz,h]),role,(.13,0,.03,.12))


def wing(m,f):
    """Пол коробки — её origin, низ сетки коробки заглублён в землю."""
    c=np.array(f['center'])
    out=np.array(f['out'])
    u=np.array(f['tangent'])
    h=f['floor']
    def strip(tangent):
        return [(*(c+u*tangent+out*d),h-dh) for d,dh in
                [(-.42,0),(0,0),(BEVEL,STEP),(DRY,STEP+.004)]]
    left,right=strip(-.61),strip(.61)
    m.reserve(left+right[::-1])
    for i,role in enumerate(['Sill','Sill','Approach']):
        pts=[left[i],right[i],right[i+1],left[i+1]]
        # Две плоскости скоса, под ними одна непрерывная грань COL.
        if i==1:
            m.add('COL',pts,role)
            mid=np.mean([np.array(pts[:2]),np.array(pts[2:][::-1])],0)
            mid[:,2]+=.004
            for top in [[*pts[:2],*mid[::-1]],[*mid,*pts[2:]]]:
                m.add('Limestone',top,role,(.16,0,.075,.27))
        else:
            m.pair(pts,role,'Earth' if i==2 else 'Limestone',
                   (.46,0,.22,.46) if i==2 else (.29,0,.045,.36))
    # Край фартука заходит за цоколь на 0,25 м. До углов выводим плавный уклон.
    for sign,edge in ((-1,left),(1,right)):
        side=sign*(f['span']/2)
        pts=[(*(c+u*side+out*d),h-dh) for d,dh in
             [(-.25,0),(0,.012),(.27,.025)]]
        a,b,d,g=edge
        m.reserve([a,b,d,g,*pts[::-1]])
        for poly in [[a,b,pts[1],pts[0]],[d,g,pts[2]]]:
            m.pair(poly,'Approach',wear=(.08,0,.09,.16))
        # У наклонных фасадов даже микрометровая T-стыковка после float32
        # даёт внутренний контур. Делим и соседнюю грань по точке скоса.
        m.add('COL',[b,d,pts[2],pts[1]],'Approach')
        k=mid[0 if sign<0 else 1]
        for poly in [[b,k,pts[1]],[k,d,pts[2],pts[1]]]:
            m.add('Earth',poly,'Approach',(.08,0,.09,.16))


def rows():
    return sorted({51.,80.,65.,74.6,58.,55.,60.5,62.25,66.1,67.25,72.5,73.25,78.25,
                   *(float(a) for spans in CROSSINGS.values() for ends in spans for a in ends),
                   *(float(v) for spans in CROSSINGS.values() for a,b in spans for v in (a+.15,b-.15)),
                   *(z for z,h in road(MOUTH))})


def bank_height(z):
    return datum(z)+.012


def deck_height(axis,x,z,a,b):
    # Две четверти уклона к берегам и небольшой порожек на нижнем торце.
    side=max(0,1-abs(x-axis)/BANK)
    return bank_height(z)+side*(.018+.018*max(0,1-min(z-a,b-z)/.15))


def panel(m,axis,a,b):
    count=round((b-a)/.2)
    rng=np.random.default_rng(int(a*1000+axis))
    joints=np.linspace(a,b,count+1)
    joints[1:-1]+=rng.uniform(-.021,.021,count-1)
    for i,(start,end) in enumerate(zip(joints,joints[1:])):
        whole=[start]+([a+.15] if i==0 else [b-.15] if i==count-1 else [])+[end]
        old=(i+int(axis))%11!=0
        tone=(rng.uniform(.74,1.05) if old else .79,2+rng.random())
        off=rng.uniform(-.002,.002)
        age=rng.uniform(.31,.79) if old else .38
        wear=.18+(.32 if abs(abs(.5*(start+end)-70.25)-.79)<.20 else 0)
        bevel=rng.uniform(.009,.018)
        for x,y in [(axis-BANK,axis),(axis,axis+BANK)]:
            for z,t in zip(whole,whole[1:]):
                pts=[(u,v,deck_height(axis,u,v,a,b)) for u,v in [(x,z),(y,z),(y,t),(x,t)]]
                m.add('COL',pts,'Board')
                offset=.611*i
                # Четыре пологие кромки. Плаха лежит на камне по обоим концам.
                vcuts=[z]+([z+bevel] if z==start else [])+([t-bevel] if t==end else [])+[t]
                for z1,z2 in zip(vcuts,vcuts[1:]):
                    pts=[(u,v,deck_height(axis,u,v,a,b)+(-.009 if v in (start,end) else off))
                         for u,v in [(x,z1),(y,z1),(y,z2),(x,z2)]]
                    m.add('Oak_Old' if old else 'Oak_Fresh',pts,'Board',
                          (wear,0,.23,age),
                          [(u+offset,v+offset) for u,v,h in pts],tone)


def stream(m,axis):
    """Один ходовой слой. На переезде вместо дна в COL попадает только верх досок."""
    spans=CROSSINGS[axis]
    for a,b in spans:
        panel(m,axis,a,b)
    knots=sorted(set(rows()+[x for seg in spans for x in seg]))
    rng=np.random.default_rng(int(320+axis*20))
    for z,t in zip(knots,knots[1:]):
        if bridge(axis,(z+t)/2):
            continue
        bed=[(axis+u,v,bank_height(v)-DEPTH) for u,v in [(-HALF,z),(HALF,z),(HALF,t),(-HALF,t)]]
        m.pair(bed,'Bed','Limestone',(.61,0,.96,.78))
        water=[(x,v,h+.144) for x,v,h in bed]
        m.add('Water',water,'Bed',uv=[(80-v,x-axis) for x,v,h in water])
        for sign in (-1,1):
            x=axis+sign*HALF
            y=axis+sign*BANK
            forward=(z,t) if sign>0 else (t,z)
            m.add('COL',[(x,z,bank_height(z)),(x,t,bank_height(t)),
                         (y,t,bank_height(t)),(y,z,bank_height(z))],'Cheek')
            wall=[(x,v,bank_height(v)+dh) for dh,seq in [(-DEPTH,forward),(0,forward[::-1])] for v in seq]
            m.add('COL',wall,'Cheek')
            # Разная длина лицевого камня, грань притуплена, нижний край сырой.
            n=max(1,round((t-z)/.54))
            cuts=np.linspace(z,t,n+1)
            if n>1:
                cuts[1:-1]+=rng.uniform(-.075,.075,n-1)
            for s,e in zip(cuts,cuts[1:]):
                tone=(rng.uniform(.73,1.16),2.)
                chip=rng.uniform(.013,.035)
                angle=rng.uniform(-.006,.005)
                r=e-s
                for l,h,j,k in [(s,s+r*.055,-.005,angle),(s+r*.055,e-r*.046,angle,angle),(e-r*.046,e,angle,-.005)]:
                    for xo,xi,ho,hi in [(y,x+sign*chip,0,0),(x+sign*chip,x,0,-.013)]:
                        pts=[(u,v,bank_height(v)+d+o) for u,v,d,o in [(xo,l,ho,j),(xi,l,hi,j),(xi,h,hi,k),(xo,h,ho,k)]]
                        m.add('Limestone',pts,'Cheek',(.29,0,.36,.48),piece=tone)
                    ends=[(l,j),(h,k)]
                    seq=ends if sign>0 else ends[::-1]
                    pts=[(x,v,bank_height(v)-.153) for v,_ in seq]
                    pts+=[(x,v,bank_height(v)-.013+d) for v,d in seq[::-1]]
                    m.add('Limestone',pts,'Cheek',[(.44,0,wet,.81) for wet in (.95,.95,.37,.37)],
                          [(v,h) for x,v,h in pts],tone)
                seq=(s,e) if sign>0 else (e,s)
                pts=[(x,v,bank_height(v)+dh) for dh,pair in [(-DEPTH,seq),(-.153,seq[::-1])] for v in pair]
                m.add('Limestone',pts,'Cheek',(.58,0,.98,.85),[(v,h) for x,v,h in pts],tone)
    # Вертикальная коллизия поперёк открытого конца канала и торцов досок.
    for v in [51.,80.,*(z for pair in spans for z in pair)]:
        is_start=v==51 or any(v==b for a,b in spans)
        for a,b in [(-HALF,0),(0,HALF)]:
            seq=(a,b) if is_start else (b,a)
            deck=next(((s,t) for s,t in spans if s==v or t==v),None)
            pts=[(axis+u,v,bank_height(v)-DEPTH) for u in seq]
            pts+=[(axis+u,v,deck_height(axis,axis+u,v,*deck) if deck else bank_height(v)) for u in seq[::-1]]
            m.add('COL',pts,'Cheek')
            # Торец доски. Виден просвет между настилом и дном.
            if deck:
                pts[:2]=[(axis+u,v,bank_height(v)-.10) for u in seq]
            m.add('Oak_Old' if deck else 'Limestone',pts,'Board' if deck else 'Cheek',
                  (.26,0,.65,.4),[(x,h) for x,v,h in pts])
    # Дно и вода продолжаются под настилами только в видимом слое.
    for s,t in spans:
        for dy,key in [(-DEPTH,'Limestone'),(-DEPTH+.144,'Water')]:
            pts=[(axis+u,v,bank_height(v)+dy) for u,v in [(-HALF,s),(HALF,s),(HALF,t),(-HALF,t)]]
            m.add(key,pts,'Bed',(.1,0,.9,.4),[(80-v,u-axis) for u,v,h in pts])
        for sign in (-1,1):
            x=axis+sign*HALF
            seq=(s,t) if sign>0 else (t,s)
            pts=[(x,v,bank_height(v)+dh) for dh,r in [(-DEPTH,seq),(-.10,seq[::-1])] for v in r]
            m.add('Limestone',pts,'Cheek',(.14,0,.84,.65),[(v,h) for x,v,h in pts])


def square(m):
    lines=[]
    for z in rows():
        points=[(x,z,h) for x,h in market(z)[1:-1]]
        for x in (ZW,ZE):
            for j,(u,v,h) in enumerate(points):
                if abs(abs(x-u)-BANK)<.001:
                    points[j]=(u,v,bank_height(z))
        lines.append(points)
    boundary=lines[0]+[r[-1] for r in lines[1:-1]]+lines[-1][::-1]+[r[0] for r in lines[-2:0:-1]]
    m.reserve(boundary)
    for p,q in zip(lines,lines[1:]):
        for i,role in enumerate(MARKET_KIND[1:-1]):
            if role=='Channel':
                continue
            pts=[p[i],p[i+1],q[i+1],q[i]]
            if role=='Rill':
                m.pair(pts,role,'Earth',(.56,0,.33,.49))
            elif role=='Paving':
                m.add('COL',pts,role)
            else:
                m.pair(pts,role)
    for x in (ZW,ZE):
        stream(m,x)



def alley_mouths(m,homes,ground):
    """Между цоколями отводим дождь из глубины просвета к проезду."""
    available=perimeter().difference(geo.union_all(m.holes))
    for side in ('N','S'):
        group=sorted((f for f in homes if f['side']==side),key=lambda f:f['center'][0])
        for a,b in zip(group,group[1:]):
            p,q=np.array(max(a['face'])),np.array(min(b['face']))
            center=(p+q)*.5
            v=np.add(a['out'],b['out'])
            v/=np.linalg.norm(v)
            u=np.array([-v[1],v[0]])
            rear=geo.LineString([center,center-5*v]).intersection(perimeter().boundary)
            assert rear.geom_type=='Point' and not rear.is_empty
            back=np.array(rear.coords[0])+.14*v
            front=center+.30*v
            h=ground.height(rear.coords[0])-.004
            end=min(a['floor']-.029,b['floor']-.029,h-.014)
            # У косых дворов просвет сужается. Оставить не меньше половины
            # ширины под боковой уклон между серединой ложка и стенами.
            width=min(.17,.18*np.linalg.norm(p-q))
            strip=[(*(pos+offset*width*u),level) for pos,level,offset in
                   [(back,h,1),(back,h,-1),(front,end,-1),(front,end,1)]]
            if not available.contains(geo.Polygon([r[:2] for r in strip])):
                continue
            m.reserve(strip)
            m.pair(strip,'Approach',wear=(.42,0,.39,.33))


def aprons(m,outline):
    m.bind(outline)
    outer=geo.Polygon([p[:2] for p in outline])
    occupied=geo.union_all(m.holes)
    assert abs(occupied.area-sum(q.area for q in m.holes))<1e-5, 'перекрытие фартуков'
    assert outer.covers(occupied), occupied.difference(outer)
    for poly in geo.get_parts(geo.constrained_delaunay_triangles(outer.difference(occupied))):
        points=[(x,z,m.h[round(x,6),round(z,6)]) for x,z in poly.exterior.coords[:3]]
        if poly.area>1e-8:
            values=[]
            for x,z,h in points:
                d=abs(z-at(AXIS,x))
                dirt=.27+.16*np.sin(1.8*x+1.3*z)+.27*min(1,max(0,(d-1.6)*.66))
                values.append((dirt,0,.69*dirt,dirt*.77))
            m.pair(points,'Approach',wear=values)


def build():
    CACHE.mkdir(parents=True,exist_ok=True)
    base=base_model()
    ground=base.floor('SM_Boden_Stadt')
    outline=border(ground,perimeter())
    homes=list(faces(base))
    m=Mesh()
    lane(m)
    square(m)
    for f in homes:
        wing(m,f)
    alley_mouths(m,homes,ground)
    aprons(m,outline)
    finish(m)
    m.save()
    entry=dict(id='ochsengasse_markt',asset='strassen',blend='art/strassen/strassen.blend',
               kind='street',status='trial',scene='04_Game',
               cut=[list(p) for p in perimeter().exterior.coords],
               sills=[[*f['center'],f['floor']] for f in homes],
               probes=[[-65,at(AXIS,-65)],[ZW,70.25],[ZE,70.25],[ZW,65],[ZE,66],[-17.5,55]])
    (HERE/'placement.json').write_text(json.dumps(entry,indent=2)+'\n')
    (CACHE/'facades.json').write_text(json.dumps(homes))
    from pond import shore
    shore(Mesh(),ground,border)
    from upper import insert
    insert(Mesh(),ground,border)
    print('cut',perimeter().area,'perimeter',perimeter().length,'edge nodes',len(outline))


def gravel(m,ring,height):
    """Мелочь на грунтовом ходу. Обвод совпадает с краем гнезда."""
    center=ring.mean(axis=0)
    upper=center+(ring-center)*.62
    group=np.concatenate([ring,upper])
    h=height(group)
    h[:4]-=.001
    h[4:]+=RNG.uniform(.002,.008,4)
    pts=np.column_stack([group,h])
    tone=(RNG.uniform(.7,1.08),2.)
    uv=group+RNG.uniform(-2,2,2)
    m.add('Limestone',pts[4:],'Gravel',(.33,0,.24,.46),uv[4:],tone)
    for i in range(4):
        ids=[i-1 if i else 3,i,i+4,i+3 if i else 7]
        m.add('Limestone',pts[ids],'Gravel',(.58,0,.24,.69),uv[ids],tone)


def rough_stone(m,ring,height,later,old):
    """Излом ребра, сколы у торцов и песок между короткими сторонами."""
    n=len(ring)
    center=ring.mean(axis=0)
    angle=RNG.uniform(0.,2*np.pi)
    rot=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
    uv_offset=RNG.uniform(-2,2,2)
    top=.008 if later else (.0025 if old else RNG.uniform(.0045,.008))
    age=RNG.uniform(.03,.11) if later else RNG.uniform(.31,.82)
    dirt=RNG.uniform(.5,.79) if old else RNG.uniform(.135,.48)
    wet=.53 if old else RNG.uniform(.07,.38)
    # Откусить два угла каждого ребра на разную глубину. Основание
    # остаётся на общей линии. Полученная верхняя грань выпукла.
    edge=np.roll(ring,-1,axis=0)-ring
    cuts=RNG.uniform(.04,.31,(n,2))
    if n>=5 and RNG.random()<.54:
        i=RNG.integers(n)
        cuts[i,0]=RNG.uniform(.32,.54)
    radius=RNG.uniform(.81,.939)
    crown=np.stack([ring+edge*cuts[:,0,None],ring+edge*(1-cuts[:,1,None])],axis=1).reshape(-1,2)
    group=np.concatenate([ring,center+(crown-center)*radius])
    h=height(group)
    h[:n]-=.004
    h[n:]+=top+RNG.uniform(-.0022,.0014,2*n)
    pts=np.column_stack([group,h])
    uv=group@rot+uv_offset
    wear=np.clip(np.array([dirt,0.,wet,age])+np.zeros((3*n,4)),0,1)
    wear[:n]=[.88,.03,.52,.94]
    piece=(float(np.clip(1.19-.38*age-.17*dirt+RNG.uniform(-.14,.11),.69,1.23)),2.)
    m.add('Limestone',pts[n:],'Paving',wear[n:],uv[n:],piece)
    for i in range(n):
        j=(i+1)%n
        a=n+i*2
        ids=[i,j,a+1,a]
        m.add('Limestone',pts[ids],'Paving',wear[ids],uv[ids],piece)
        ids=[j,n+j*2,a+1]
        if cuts[i,1]+cuts[j,0]>.34:
            m.add('Earth',pts[ids],'Paving',(.42,0,.33,.32))
        else:
            m.add('Limestone',pts[ids],'Paving',wear[ids],uv[ids],piece)


def cobbles(m,left,right,plane):
    """Мелкий булыжник внутри рынка. Сохраняем крупные провалы, колеи и их влажность."""
    columns=np.linspace(left,right,1+round((right-left)/.94))
    def section(z):
        d=min(abs(z-a) for a in (69.46,71.04))
        dirty=.5*np.exp(-d*d/.058)
        return [(x,z,h,dirty) for x,h in zip(columns,plane(np.column_stack([columns,np.full_like(columns,z)])))]
    stations=sorted(set([*np.linspace(51,80,40),69.15,69.46,69.70,70.82,71.04,71.27]))
    lines=[section(z) for z in stations]
    for s,t in zip(lines,lines[1:]):
        for a,b,c,d in zip(s,s[1:],t[1:],t):
            corners=np.array([a,b,c,d])
            # В середине поля небольшая просадка. У примыкания остаток нулевой.
            x,z,h,dirt=corners.T
            decay=np.sin(np.pi*(x-left)/(right-left))*np.sin(np.pi*(z-51)/29)
            h+=decay*(.004*np.cos(1.4*x+z*2)-.009*dirt)
            w=np.clip(dirt+.055+.10*(1+np.cos(.84*x+1.6*z))+.19*(1-decay),0,.86)
            m.add('Cobble',corners[:,:3],'Paving',np.column_stack([w,w*0,w*.5,.17+.68*w]))


def finish(m):
    """Крупные вставки у ручьёв, общий булыжник в полях площади."""
    section=market(60.)
    xs=np.array([p[0] for p in section])
    counts=np.zeros(4,int)
    areas=[]
    for i in (1,4,6,7,10):
        left,right=xs[i:i+2]
        def plane(points):
            x,z=points.T
            h=datum(z)
            t=(x-left)/(right-left)
            start=h+(section[i][1]-datum(60.))
            end=h+(section[i+1][1]-datum(60.))
            if i==1:
                start=h-.068
                end=h-.093+.021*np.clip((8-np.abs(z-70.25))/5,0,1)
            if i==4:
                start=h-.093+.021*np.clip((8-np.abs(z-70.25))/5,0,1)
            if i in (4,10):
                end=h+.012
            if i==6:
                start=h+.012
            return start+(end-start)*t
        if i in (7,10):
            cobbles(m,left,right,plane)
            continue
        bounds=geo.box(left,51,right,80)
        scene=[]
        grid=np.linspace(left,right,max(1,round((right-left)/.26))+1)
        for a,b in zip(grid,grid[1:]):
            z=51+RNG.uniform(.03,.25)
            while z<80:
                scene.append((a+(b-a)*RNG.uniform(.04,.96),z))
                z+=RNG.uniform(.133,.41)
        cells=geo.voronoi_polygons(geo.MultiPoint(scene),extend_to=bounds)
        tiles=geo.intersection(geo.get_parts(cells),bounds)
        for poly in tiles:
            ring=np.asarray(poly.exterior.coords[:-1])
            x,z=ring.mean(axis=0)
            later=((x+14.82)**2+(.53*(z-69.6))**2<.073 or
                   (x+16.9)**2+(z-61.9)**2<.10 or RNG.random()<.026)
            old=not later and (abs(abs(z-70.25)-.79)<.20 or RNG.random()<.09)
            counts[:3]+=[1,old,later]
            areas.append(poly.area)
            rough_stone(m,ring,plane,later,old)
    counts[-1]=m.gravel
    print('stones, settled, fresh, gravel',counts,'area P10/50/90',np.percentile(areas,[10,50,90]))


if __name__=='__main__':
    build()
