"""Разбивка на местные оси из принятого плана. Читает действующий макет, не меняет его."""
from pathlib import Path
import json
import sys
import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"tools"),str(ROOT/"art/stadtmodell")]
from stadtaufbau.geometry import Model, unit

PLAN = json.loads((HERE/"plan-1513.json").read_text())
C = PLAN["contours"]
BASE = Model(ROOT/"game/assets/stadt.glb")
GROUND = BASE.floor("SM_Boden_Stadt")
WATER = -3.275
LEVEL = 2.4665
ROWS = []
GEOM = {}


def frame(key, asset, kind, replaces, at, direction, floor, **extra):
    global parts, origin, basis
    origin = np.asarray(at)
    d = unit(direction)
    basis = np.array([[-d[1],d[0]],d])
    row = dict(id=key,asset=asset,kind=kind,status="accepted",source="art/schloss/Castle.blend",
               scene="03_Game",**extra)
    if kind not in ("terrain","wall"):
        row.update(origin=[*origin,floor],replaces=["SM_"+n for n in replaces])
        if kind != "bridge":
            row.update(street=(origin-4*d).tolist())
    ROWS.append(row)
    parts = GEOM[asset] = []


def local(p):
    return (np.asarray(p)-origin)@basis.T


def add(mat, vertices, faces, lod="012", tag=""):
    parts.append([mat,np.asarray(vertices).round(7).tolist(),faces,lod,tag])


def loft(m, p, q, lod="012", tag=""):
    n = len(p)
    faces = [list(range(n)), list(range(n,2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append([i,j,j+n,i+n])
    add(m,[*p,*q],faces,lod,tag)


def prism(m,p,z,h,lod="012",axis=2,tag=""):
    def layer(t):
        return np.insert(np.asarray(p,float),axis,t,axis=1)
    loft(m,layer(z),layer(h),lod,tag)


def box(m,x,y,z,X,Y,Z,lod="012",tag=""):
    assert X>x and Y>y and Z>z,(m,x,y,z,X,Y,Z)
    prism(m,[(x,y),(X,y),(X,Y),(x,Y)],z,Z,lod,tag=tag)


def beam(mat,a,b,w,h,lod="01",chamfer=0,tag=""):
    a,b = np.array(a),np.array(b)
    d = (b-a)/np.linalg.norm(b-a)
    u = np.cross(d,[0,0,1] if abs(d[2])<.98 else [0,1,0])
    u /= np.linalg.norm(u)
    v = np.cross(d,u)
    ring = []
    for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        p = i*w*.5*u+j*h*.5*v
        if chamfer:
            ring.extend([p-j*chamfer*v,p-i*chamfer*u])
        else:
            ring.append(p)
    loft(mat,a+ring,b+ring,lod,tag)


def triangles(geometry):
    for tri in sh.get_parts(sh.constrained_delaunay_triangles(geometry)):
        if tri.area>1e-8:
            yield np.array(tri.exterior.coords[:3])


def hip(p,z,ridge,height,join,lip=.30,gap=None):
    """Явные линии конька, свес с толщиной. Треугольники скатов без дыр в изломах."""
    loop = sh.Polygon(p).buffer(lip,join_style="mitre")
    assert loop.is_valid and loop.geom_type=="Polygon"
    d = np.array(ridge)
    rise = [*height] if isinstance(height,list) else [height]*len(d)
    top = {tuple(x):z+h for x,h in zip(d,rise)}
    boundary = np.array(loop.exterior.coords[:-1])
    covered=[]
    # Задаём контур и конёк, соединяем их общим поясом. Место каждого ребра задано по плану.
    ids = [join[np.linalg.norm(np.array(p)-q,axis=1).argmin()] for q in boundary]
    assert len(ids)==len(boundary)
    for i,a in enumerate(boundary):
        j=(i+1)%len(ids)
        b=boundary[j]
        section = [(a[0],a[1],z),(b[0],b[1],z)]
        for k in range(ids[j],ids[i]+(1 if ids[i]>=ids[j] else -1),1 if ids[i]>=ids[j] else -1):
            section.append((*d[k],top[tuple(d[k])]))
        # При более чем двух коньковых точках выводим веером от края.
        for k in range(1,len(section)-1):
            tri = np.array([section[0],section[k],section[k+1]])
            if abs(sh.Polygon(tri[:,:2]).area)<1e-6:
                continue
            piece=sh.Polygon(tri[:,:2])
            covered.append(piece)
            if gap is not None and piece.intersects(gap):
                eq=np.linalg.solve(np.column_stack([tri[:,:2],np.ones(3)]),tri[:,2])
                for q in triangles(piece-gap):
                    top3=np.column_stack([q,q@eq[:2]+eq[2]])
                    loft("Tile",top3-[0,0,.19],top3,"012","slope")
            else:
                loft("Tile",tri-[0,0,.19],tri,"012","slope")
        edge=sh.LineString([a,b])
        for run in sh.get_parts(edge-gap if gap is not None else edge):
            l,r=run.coords
            beam("Oak_Old",[*l,z-.22],[*r,z-.22],.14,.18,"01")
            beam("Tile",[*l,z],[*r,z],.17,.105,"01",.025)
    assert abs(sum(t.area for t in covered)-loop.area)<.001
    assert (loop-sh.union_all(covered)).area<.001
    for i in range(len(d)-1):
        beam("Tile",[*d[i],z+rise[i]],[*d[i+1],z+rise[i+1]],.33,.27,"01",.075)
    for a,j in zip(boundary,ids):
        beam("Tile",[*a,z],[*d[j],z+rise[j]],.195,.145,"01",.044)


def moat():
    """Берега. Внешний край точно проходит по каждой грани исходного рельефа."""
    shore=sh.Polygon(C["burggraben"]["outline"])
    a,b=np.array(C["burgbruecke"]["axis"])
    apron=sh.LineString([a-unit(b-a)*9,b+unit(b-a)*14]).buffer(6.6,cap_style="flat")
    # До внутренней грани внешних оград и под всё ядро. Серые дороги сборщик
    # срезает по этой же границе. Места для будущих ворот и стен не сдвигаются.
    outer=sh.Polygon(C["schlossmauer"]["path"]+C["schlossmauer-ost-sued"]["path"]+
                     C["schlossmauer-stadt"]["path"][::-1]+
                     [[188,-23],[175.875,-78.675],[171.55,-86.25]]+
                     C["schlossmauer-nordwest"]["path"][::-1])
    plaza=sh.Polygon([[143.5,-81],[154,-88],[165,-67],[154,-55],[143,-61]])
    cut=sh.union_all([outer,shore.buffer(1.38,join_style="mitre"),apron,plaza])
    assert cut.is_valid and cut.geom_type=="Polygon"
    # Обе сетки встречаются на одних и тех же пересечениях с треугольниками макета.
    line=cut.exterior
    edge=sh.union_all([line,*[GROUND.polygons[i].boundary for i in GROUND.tree.query(line,predicate="intersects")]])
    dist=sorted({line.project(sh.Point(q)) for q in sh.get_coordinates(edge) if line.distance(sh.Point(q))<1e-7})
    contour=[]
    for t in dist:
        q=line.interpolate(t)
        if not contour or sh.Point(contour[-1]).distance(q)>.0001:
            contour.append(list(q.coords[0]))
    if np.linalg.norm(np.subtract(contour[0],contour[-1]))<.0001:
        contour.pop()
    contour.append(contour[0])
    cut=sh.Polygon(contour)
    assert cut.is_valid
    frame("burggraben","SchlossCourt","terrain",[],[0,0],[0,-1],0,outline=contour,
          probes=[[171,-32],[221,0],[156,-90]],sills=[[*a,.76],[*b,.76]])
    # Независимые полосы до дна. Вершины общих рёбер совпадают после округления до float32.
    rng=np.random.default_rng(433)
    def inset(dist,amount,step):
        g=shore.buffer(-dist,join_style="mitre")
        loops=[]
        for part in sh.get_parts(g):
            points=[]
            for P,Q in zip(part.exterior.coords,part.exterior.coords[1:]):
                delta=np.subtract(Q,P)
                n=max(1,int(np.linalg.norm(delta)/step))
                normal=unit([-delta[1],delta[0]])
                for i in range(n):
                    offset=0 if not i else rng.uniform(-amount,amount)
                    points.append(P+delta*(i/n)+normal*offset)
            loops.append(sh.Polygon(points))
        return sh.union_all(loops).buffer(0)
    # Путь воды после спада виден на узкой ступени под осыпью.
    inset(.36,.195,1.31)  # Сохранить последовательность прежнего обмера уреза.
    flood=inset(.96,.108,.83)
    water=inset(1.26,.094,1.08)
    rim=inset(.21,.092,.66)
    folds=[(inset(d,noise,.32 if fraction==.81 else .64),fraction) for d,noise,fraction in
           [(.398,.061,.16),(.575,.042,.46),(.755,.042,.81)]]
    bottom=shore.buffer(-1.82,join_style="mitre")
    assert shore.covers(rim) and rim.covers(flood) and flood.covers(water) and water.covers(bottom)
    creases=[rim,*[ring for ring,t in folds],flood]
    assert all(outer.covers(inner) for outer,inner in zip(creases,creases[1:]))
    # Соседние обрезанные треугольники исходного GLB иногда расходятся на
    # одну единицу float32. У всех площадок одна сетка привязки в 0,1 мм.
    snapped={}
    def weld(p):
        key=tuple(np.rint(p*10000).astype(int))
        if key in snapped:
            return snapped[key]
        for x in range(-1,2):
            for y in range(-1,2):
                near=(key[0]+x,key[1]+y)
                if near in snapped:
                    return snapped[near]
        snapped[key]=p
        return p
    def layer(poly,material,fn,lod,tag="bank"):
        v=[]
        faces=[]
        for tri in triangles(poly):
            q=np.array([weld(p) for p in tri],dtype="f")
            if sh.Polygon(q).area<1e-7:
                continue
            faces.append([len(v),len(v)+1,len(v)+2])
            v.extend([[x,-y,fn(x,y)] for x,y in q.astype(float)])
        if v:
            add(material,v,faces,lod,tag)
    axis=sh.LineString([a-unit(b-a)*7,b+unit(b-a)*13])
    from functools import lru_cache
    west_front=sh.LineString(C["west"]["outline"][:2])
    def grade(x,y):
        # На полке под крылом исходная схема рва проваливается до старой воды.
        # Отмостка шириной 1,9 м, ниже неё плавный спуск к бровке, к концам сход на нет.
        q=sh.Point(x,y)
        d=west_front.distance(q)
        old=GROUND.height([x,y])
        if old>=LEVEL-.01 or d>=5.65 or x>192.5 or y>4.5:
            return old
        k=np.clip((5.65-d)/1.77,0.,1.)*np.clip((4.5-y)/2.,0.,1.)
        return old*(1-k)+k*(LEVEL-.82*max(d-1.90,0.))
    from barn_ground import Apron
    apron=Apron(sys.modules[__name__])
    from court_tracks import Court
    traffic=Court(sys.modules[__name__],apron)
    @lru_cache(None)
    def bank(x,y):
        q=sh.Point(x,y)
        if cut.boundary.distance(q)<.00003:
            return GROUND.height([x,y])
        if water.boundary.distance(q)<.00004:
            return WATER
        if bottom.boundary.distance(q)<.00004:
            return WATER-1.08
        if flood.boundary.distance(q)<.00004:
            return WATER+.40+.068*np.cos(1.8*x+1.5*y)
        for ring,fraction in [(rim,0.),*folds]:
            if ring.boundary.distance(q)<.00004:
                n=sh.line_interpolate_point(shore.exterior,shore.exterior.project(q))
                edge=grade(*n.coords[0])-.18+.117*np.sin(.95*x-.33*y)+.087*np.cos(1.33*y)
                toe=WATER+.39+.068*np.cos(1.8*x+1.5*y)
                if fraction==.81:
                    # Бровка осыпи идёт по общей кромке двух материалов.
                    # Отдельные языки вымытой земли доходят до середины склона.
                    slip=.65*np.sin(.58*x-.84*y)+.48*np.cos(1.03*x+.45*y)+.34*np.cos(1.43*x-1.66*y)
                    fraction=.927-.032*np.cos(2.45*x-2.37*y)-.19*np.clip(slip,0.,1.21)
                return (1-fraction)*edge+fraction*toe
        h=.76 if axis.distance(q)<3.15 else grade(x,y)
        if 292<x<321 and -157<y<-102:
            h=apron.height(q,h)
        return traffic.height(q,h)
    # Сохраняем рисунок высот и уклоны макета при смене покрытия.
    bank_nodes=set(shore.exterior.coords)
    def patch(poly,m,tag="bank"):
        cells=GROUND.tree.query(poly,predicate="intersects")
        cells=sh.intersection(GROUND.polygons[cells],poly)
        coords=sh.get_coordinates(cells)
        bank_nodes.update(map(tuple,coords[sh.distance(sh.points(coords),shore.boundary)<1e-7]))
        layer(sh.GeometryCollection([p for p in sh.get_parts(cells)
                                     if p.geom_type=="Polygon" and p.area>1e-6]),m,bank,"03",tag)
    paving=sh.LineString([b-unit(b-a)*.15,b+unit(b-a)*12.2]).buffer(2.16,cap_style="flat")
    inner=sh.Polygon(C["innerer-schlosshof"]["outline"])
    # Грунтовая дорога повторяет рабочий маршрут воза, включая изгиб перед ядром.
    roads=[]
    for group in PLAN["routes"]["segments"].values():
        for curve in group:
            pts=np.array(curve)
            if len(pts)==4:
                pts=np.array([np.array([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3])@pts
                              for t in np.linspace(0,1,18)])
            roads.append(sh.LineString(pts).buffer(2.34,quad_segs=3))
    # Узкая тропа над водой с двумя съездами. После прохода к арке двор вытоптан шире.
    path=sh.LineString([(151,-77),(155,-80),(151.66,-95),(148.99,-108)])
    dry=cut-shore
    stone=(paving.union(inner.buffer(-1.15,join_style="mitre"))).intersection(dry)
    bare=sh.union_all(roads+[path.buffer(.56),traffic.bare,
                             sh.Point(153,-71).buffer(7.5,quad_segs=6),inner,
                             sh.Polygon(C["schloss"]["outline"]).buffer(1.9)])
    track=shore.buffer(1.25,join_style="mitre")-shore.buffer(.48,join_style="mitre")
    earth=((bare|track|apron.wear)&dry)-stone
    patch(stone,"Cobble")
    traffic.cut(earth,apron,patch)
    patch(dry-stone-earth,"Grass")
    # Разделить верх откоса в тех же местах, что и грунт. Иначе после float32
    # на ребре возникает Т-стык с другим значением высоты посередине.
    shore=sh.Polygon(sorted(bank_nodes,key=lambda q:shore.exterior.project(sh.Point(q))))
    assert shore.is_valid
    # Земляной откос. Полоса вымытого камня ниже отметки половодья.
    # Профиль осыпи сгущён по высоте. У всех полос общие рёбра и развёртка по урезу.
    layer(shore-rim,"Grass",bank,"03")
    for outer,inner in zip(creases,creases[1:]):
        layer(outer-inner,"Earth" if inner is flood else "Grass",bank,"03","scarp")
    layer(flood-water,"Rubble",bank,"03","scarp")
    layer(water-bottom,"Rubble",bank,"03")
    layer(bottom,"Earth",bank,"03")
    layer(water,"Water",lambda x,y:WATER,"0")
    # Осыпь и осока растут на разных отметках. Нижние кромки пучков уходят в ил.
    for loop in sh.get_parts(water.boundary):
        for P,Q in zip(loop.coords,loop.coords[1:]):
            middle=np.add(P,Q)*.5
            if middle[0]>218 or axis.distance(sh.Point(middle))<2.69:
                continue
            # Неровные островки тины от берега в стоячую воду. Пересекаем с
            # проекцией воды, чтобы не положить их за кромку или в глубине откоса.
            if rng.random()<.45:
                delta=unit(np.subtract(Q,P))
                normal=np.array([-delta[1],delta[0]])
                if not water.contains(sh.Point(middle+normal*.05)):
                    normal=-normal
                length=rng.uniform(.25,1.45)
                width=rng.uniform(.11,.49)
                shape=sh.Polygon([middle+length*np.cos(t)*delta+
                                  width*(.55+rng.uniform(.45,1.15)*np.sin(t))*normal
                                  for t in np.arange(11)*2*np.pi/11])
                for tri in triangles(shape.buffer(0)&water):
                    add("Foliage",[[x,-y,WATER+.018+.006*np.sin(x+y)] for x,y in tri],
                        [[0,1,2]],"0",f"algae/{middle[0]}/{-middle[1]}/{length}/{width}/{delta[0]}/{-delta[1]}")
            if rng.random()<.17:
                for _ in range(rng.integers(1,5)):
                    centre=(middle+rng.uniform(-.45,.45,2))*[1,-1]
                    h=rng.uniform(.073,.33)
                    ring=rng.uniform(.13,.59)*np.array([.89,.78,.92,.62,.86,.81])
                    theta=np.arange(6)*np.pi/3+rng.uniform(0,3)
                    p=ring[:,None]*np.column_stack([np.cos(theta),np.sin(theta)])
                    low=np.column_stack([centre+p,np.full(6,WATER-.55)])
                    high=np.column_stack([centre+p*.52,WATER+h+rng.uniform(-.086,.092,6)])
                    loft("Limestone",low,high,"0","scree")
            if rng.random()>.43:
                continue
            for _ in range(rng.integers(3,8)):
                root=(middle+rng.uniform(-.27,.27,2))*[1,-1]
                for number,angle in enumerate(rng.uniform(0,2*np.pi,5)):
                    u=np.array([np.cos(angle),np.sin(angle)])
                    across=np.array([-u[1],u[0]])*rng.uniform(.014,.028)
                    r=root+u*.104
                    end=r+u*rng.uniform(.08,.38)
                    height=rng.uniform(.36,1.04)
                    if number>=3:
                        continue
                    # Карточки осоки двусторонние в общей библиотеке. MAT_Grass
                    # входит в ходовую поверхность и давал ложные границы в воде.
                    foot=np.r_[r,WATER-.092]
                    tip=np.r_[end,WATER+height]
                    side=np.r_[across*4.,0.]
                    add("Foliage",[foot-side,foot+side,tip+side,tip-side],
                        [[0,1,2,3]],"0","plant/7")
    # Берём точки прямо на треугольниках поверхности. Камни уходят в грунт
    # нижней частью, длинная ось лежит вдоль склона. У подошвы больше осыпей.
    rock_rng=np.random.default_rng(945)
    count=0
    for _,v,faces,_,tag in parts.copy():
        if tag!="scarp":
            continue
        tris=np.array(v)[faces]
        for tri in tris:
            x,y,z=tri.mean(axis=0)
            if x>206 or axis.distance(sh.Point(x,-y))<3.12:
                continue
            weight=.55+.45*np.cos(.87*x+1.24*y)
            chance=(.041 if z<WATER+1.24 else .007)*weight
            if rock_rng.random()>chance:
                continue
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            n/=np.linalg.norm(n)
            if n[2]<0:
                n=-n
            across=np.cross(n,[0,0,1.])
            across/=np.linalg.norm(across)
            along=np.cross(n,across)
            for _ in range(rock_rng.integers(3,10)):
                q=rock_rng.dirichlet([.87,1.23,.77])@tri
                w=rock_rng.uniform(.072,.265)
                u=across*w
                r=along*w*rock_rng.uniform(.54,1.11)
                shell=[q+u,q+.18*u+r,q-.84*u,q-.69*r,
                       q+.44*w*n+.06*r,q-.65*w*n]
                add("Rubble",shell,[[i,(i+1)%4,4] for i in range(4)]+[[(i+1)%4,i,5] for i in range(4)],"0","scree")
                count+=1
    print("Камни в откосе",count)
    # Куртины по поверхности всего склона. Лопух растёт розеткой, высокая
    # крапива предпочитает влажные ложбины. Трава не закрывает обнажённую осыпь.
    leaves=np.random.default_rng(746)
    bunches=[]
    for mat,v,ff,_,tag in parts:
        if tag!="scarp" or mat!="Grass":
            continue
        for tri in np.array(v)[ff]:
            x,y,z=tri.mean(axis=0)
            if x>212 or axis.distance(sh.Point(x,-y))<3.12:
                continue
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            area=np.linalg.norm(n)*.5
            n*=np.sign(n[2])/(area*2)
            patch=.5+.24*np.sin(1.38*x+.94*y)+.26*np.cos(1.58*y-.72*z)
            for _ in range(leaves.poisson(area*(7.92+3.91*patch))):
                root=leaves.dirichlet([1,1,1])@tri
                bunches.append((root,n,patch))
    leaves.shuffle(bunches)
    counts=[0,0,0]
    # Часть щётки перенесена с густого откоса к тропе у лестницы.
    for root,n,patch in bunches[:6620]:
        phi=np.arctan2(n[1],n[0])+leaves.uniform(-.24,.24)
        def tuft(cell,angle,height,radius,lean):
            out=np.array([np.cos(angle),np.sin(angle),0])
            r=np.array([-out[1],out[0],0])*radius
            foot=root-.092*n-[0,0,.146]
            top=root+n*height*.22+out*height*lean+[0,0,height]
            add("Foliage",[foot-r,foot+r,top+r,top-r],[[0,1,2,3]],"0","plant/"+str(cell))
        h=leaves.uniform(.69,1.04)*(.87+.34*patch)
        tuft(leaves.choice([12,12,12,12,12,12,12,13,7,7]),phi,h,h*leaves.uniform(.60,1.10),.16)
        counts[0]+=1
        if root[2]>-1.1 or patch<.76 or leaves.random()>.24 or sum(counts[1:])>=112:
            continue
        kind=1 if root[2]<-1.6 or leaves.random()<.54 else 2
        counts[kind]+=1
        for k in (-1,1):
            tuft(15 if kind==1 else 8,phi+k*.79,h*(1.46 if kind==1 else .94),
                 h*(.42 if kind==1 else .36),.29 if kind==1 else .67)
    print("Куртины травы, крапивы и лопуха",counts)
    # Не оставлять голой прямую полосу на контакте с вымытой землёй.
    # Куртины на кромке, пропуски возле крупных осыпей и моста.
    margin=[]
    for loop in sh.get_parts(folds[-1][0].boundary):
        for x,y in loop.coords[:-1]:
            if x>206 or axis.distance(sh.Point(x,y))<3.12:
                continue
            z=bank(x,y)
            if z>WATER+1.36 or leaves.random()>.61+.30*np.sin(x-.64*y):
                continue
            t=shore.exterior.project(sh.Point(x,y))
            u=unit(np.subtract(shore.exterior.interpolate(t+.25).coords[0],
                               shore.exterior.interpolate(max(0,t-.25)).coords[0]))*[1,-1]
            n=np.array([-u[1],u[0]])
            if not shore.contains(sh.Point((np.array([x,-y])+2*n)*[1,-1])):
                n=-n
            margin.append((np.array([x,-y,z]),u,n))
    leaves.shuffle(margin)
    for base,u,n in margin[:790]:
        for _ in range(2):
            h=leaves.uniform(.22,.64)
            edge=np.r_[(u+n*leaves.uniform(-.44,.44))*h*.81,0]
            foot=base+np.r_[u*leaves.uniform(-.15,.15)-.05*n,-.09]
            tip=foot+np.r_[n*leaves.uniform(.19,.42),h]
            add("Foliage",[foot-edge,foot+edge,tip+edge,tip-edge],[[0,1,2,3]],"0",
                "plant/"+str(leaves.choice([7,12,12,13])))
    print("Куртины по кромке осыпи",min(790,len(margin)))
    traffic.finish(sys.modules[__name__],earth)
    print("Край",len(contour)-1,"вырез",round(cut.area,2),"вода",round(water.area,2))

OAK="Oak_Old"
STONE="Limestone"
IRON="Iron"


def bridge():
    a,b=np.array(C["burgbruecke"]["axis"])
    length=np.linalg.norm(b-a)
    frame("burgbruecke","Burgbruecke","bridge",
          ["Burgbruecke","Rampe_Burgbruecke_A","Rampe_Burgbruecke_B"],a,b-a,.775,end=[*b,.775])
    # Сваи — насадка — пять прогонов — поперечная доска.
    stations=[.19,length/3,2*length/3,length-.19]
    for i,y in enumerate(stations):
        if i in (0,3):
            box("Rubble",-2.48,y-.19,-5.7,2.48,y+.19,-.45,"012")
            box("Ashlar",-2.50,y-.19,-.72,2.50,y+.19,-.45,"01")
        else:
            for x in [-2.,-.68,.68,2.]:
                beam(OAK,[x,y,-5.95],[x,y,-.8],.37,.37,"012",.039)
                for side in (-1,1):
                    beam(OAK,[x,y+side*.13,-2.14],[x,y+side*1.49,-.50],.19,.23,"01",.012)
                    beam(IRON,[x-.22,y,-1.98],[x+.22,y,-1.98],.049,.049,"0",.012)
            beam(OAK,[-2.63,y,-.625],[2.63,y,-.625],.39,.35,"012",.03)
    for i in range(3):
        for x in [-2.,-1.,0.,1.,2.]:
            start=stations[i] if i else 0
            end=stations[i+1] if i!=2 else length
            beam(OAK,[x,start,-.28],[x,end,-.28],.29,.34,"01",.016)
    box("Board",-2.4,0,-.44,2.4,length,0,"2")
    box("Board",-2.4,0,-.11,2.4,length,0,"3")
    rng=np.random.default_rng(413)
    edges=np.linspace(0,length,46)
    edges[1:-1]+=rng.uniform(-.026,.026,44)
    for j,(y,Y) in enumerate(zip(edges,edges[1:])):
        z=rng.uniform(-.004,.003)
        x=2.4-rng.uniform(0,.021) if j not in (0,44) else 2.4
        beam("Board" if j!=15 else "Oak_Fresh",[-x,(y+Y)/2,(z-.11)/2],[x,(y+Y)/2,(z-.11)/2],
             Y-y-.004,z+.11,"01",rng.uniform(.005,.012))
        for u in (-2,-1,1,2):
            v=(y+Y)/2+rng.uniform(-.04,.04)
            beam(IRON,[u,v,z-.008],[u,v,z+.005],.031,.031,"0",.009)
    for side in [-1,1]:
        x=2.24*side
        box(OAK,x-.099,0,0,x+.099,length,1.10,"3")
        for y in np.linspace(.19,length-.19,7):
            beam(OAK,[x,y,-.39],[x,y,1.20],.19,.19,"012",.018)
            for h in [.18,.57,1.04]:
                beam(IRON,[x-side*.134,y,h],[x+side*.123,y,h],.041,.041,"0",.01)
            beam(OAK,[x,y,1.20],[x,y,1.246],.148,.148,"0",.024)
        for h,w,d in [(.10,.18,.16),(.56,.10,.118),(1.05,.17,.157)]:
            beam(OAK,[x-side*.026,0,h],[x-side*.026,length,h],w,d,"012",.016)
        for y in stations[1:3]:
            beam(OAK,[side*2.52,y,-.45],[x,y,.69],.114,.114,"01",.013)
    # Переход на берег. Укладка с разбежкой и слегка обитыми углами.
    for side in (-1,1):
        for y in (.22,length-.22):
            for j in range(7):
                x=side*2.355
                beam(STONE,[x,y-.22,-.638-j*.39],[x,y+.22,-.638-j*.39],.414,.387,"0",.024)
        for y in np.linspace(.19,length-.19,7):
            x=side*2.24
            for z in (.018,1.094):
                beam(IRON,[x,y,z],[x,y,z+.083],.205,.205,"0",.022)
    # Наносы на съезде и трава вне колеи. Вода имеет собственную сетку без COL.
    for k in (-1,1):
        for j in range(54):
            x=k*rng.uniform(2.51,5.72)
            y=rng.uniform(-1.18,-.07)
            p=origin+np.array([x,y])@basis
            h=GROUND.height(p)-.775
            d=rng.uniform(.09,.31)
            if j%2==0:
                add("Sign",[[x-d,y,h-.05],[x+d,y,h-.05],[x+d,y,h+d*1.65],[x-d,y,h+d*1.65]],
                    [[0,1,2,3]],"0","11")
            else:
                beam(STONE,[x,y,h-.035],[x,y,h+.033],d*.61,d*.53,"0",.018)
    # На сырой стороне укрепление основания короткими рядами полевого камня.
    for y in (0,length-.55):
        box("Rubble",-2.58,y,-5.7,2.58,y+.55,-.89,"01")
    for sign in (-1,1):
        for level in range(8):
            y=(.53+.019*level) if sign<0 else length-(.53+.019*level)
            for i in range(10):
                x=-2.62+i*.525+.106*(level%2)
                h=-1.11-level*.46
                beam(STONE,[x,y,h],[x+.515,y,h],.38,.464,"0",.034)
    # Торцы опираются на 19 см, стыки лежат по середине насадок.
    assert min(stations[0],length-stations[-1],.39/2)>.18
    print("Контакты прогонов",3*5*2,"минимум",min(stations[0],length-stations[-1],.39/2))


def arch(r,spring,rise,n=20):
    # Две дуги окружностей. Центры на одном горизонте, вершина на оси.
    shift=(rise**2-r**2)/(2*r)
    t=np.linspace(0,np.arccos(shift/(r+shift)),n//2+1)
    right=np.array([(r+shift)*np.cos(t)-shift,spring+(r+shift)*np.sin(t)]).T
    return np.vstack([right,right[-2::-1]*[-1,1]])


def band(m,profile,y,Y,lod="01"):
    prism(m,profile,y,Y,lod,axis=1)


def arch_stones(centre,front,depth,r,spring,rise,w,lod="01",count=20):
    a=arch(r,spring,rise,count)
    b=arch(r+w,spring,rise+w,count)
    for j in range(count):
        u,v=a[j:j+2]+[centre,0]
        p,q=b[j:j+2]+[centre,0]
        band(STONE,[u+.009*(v-u),v+.009*(u-v),q+.009*(p-q),p+.009*(q-p)],
             front-(.042 if j in (count//2-1,count//2) else .006*(j%3)),depth,lod)


def window(x,y,z,w=1.05,h=1.45,sign=1,shutters=False):
    """Профилированный откос и средник. Коробка стены начинается за стеклом."""
    def part(m,l,s,b,r,t,H,lod="01"):
        y0,y1=sorted((y+sign*s,y+sign*t))
        box(m,x+l,y0,z+b,x+r,y1,z+H,lod)
    w*=.5
    part("Dark",-w,-.006,0,w,.04,h,"012")
    part("Glass",-w+.043,-.021,.04,w-.043,-.008,h-.044,"01")
    for k in (-1,1):
        a,b=sorted([k*w,k*(w+.15)])
        part(STONE,a,-.32,-.02,b,.025,h+.05)
        part(STONE,a+.028,-.354,0,b-.028,-.314,h,"0")
    part(STONE,-w-.19,-.34,h,w+.19,.03,h+.17)
    part(STONE,-w-.225,-.415,-.16,w+.225,.03,0)
    part(STONE,-w-.19,-.376,-.225,w+.19,-.11,-.16,"0")
    if w>.36:
        part(STONE,-.052,-.27,0,.052,-.017,h)
        part(OAK,-w,-.121,h*.67,w,-.03,h*.67+.059,"0")
    for i in [-.5,.5]:
        part(IRON,w*i-.014,-.142,.02,w*i+.014,-.122,h,"0")
    if shutters:
        for k in [-1,1]:
            for i in range(4):
                a,b=sorted([k*(w+.19+w*i/4),k*(w+.19+w*(i+1)/4)])
                part("Board",a+.002,-.419,0,b-.002,-.368,h,"0")
            for j in (.21,h-.21):
                a,b=sorted([k*(w+.12),k*(w*2+.15)])
                part(IRON,a,-.435,j,b,-.416,j+.057,"0")


def slit(x,y,z,w,h,sign=1):
    """Щель с тёмным откосом, без выступающей рамы."""
    start,end=sorted([y+sign*.233,y+sign*.286])
    box("Dark",x-w/2,start,z,x+w/2,end,z+h,"01")
    start,end=sorted([y+sign*.001,y+sign*.232])
    for u in (x-w/2,x+w/2-.032):
        box(STONE,u,start,z,u+.032,end,z+h,"0")
    for v in (z,z+h-.042):
        box(STONE,x-w/2,start,v,x+w/2,end,v+.042,"0")


def openings(left,right,y,z,Z,holes,m="Lime",sign=1,tag="",remove=None):
    """Наружная четверть режется вокруг каждого окна до задней плоскости."""
    plane=sh.box(left,z,right,Z)
    if remove is not None:
        plane=plane-remove
    for x,b,w,h in holes:
        plane=plane-sh.box(x-w/2,b,x+w/2,b+h)
    # Общее поле побелки. Отдельные тела треугольников дают лоскуты разного возраста.
    ids={}
    faces=[]
    def index(p):
        return ids.setdefault(tuple(p),len(ids))
    for tri in triangles(plane):
        faces.append([index(p) for p in tri])
    n=len(ids)
    faces += [[i+n for i in face] for face in faces]
    for loop in [plane.exterior,*plane.interiors]:
        for a,b in zip(loop.coords,loop.coords[1:]):
            i,j=index(a),index(b)
            faces.append([i,j,j+n,i+n])
    assert n==len(ids)
    add(m,[[x,t,h] for t in [y,y+sign*.273] for x,h in ids],faces,"01",tag)


def arms():
    """Щит в нише. Прямые мазки креста обрезаются по краю щита."""
    stone=sh.Polygon([(1010,217),(1051,212),(1192,213),(1280,211),(1450,213),
                      (1488,218),(1485,468),(1474,537),(1452,614),(1419,673),
                      (1377,729),(1332,779),(1247,841),(1185,797),(1133,752),
                      (1088,696),(1046,626),(1023,564),(1011,476)])
    cross=(sh.box(1201,200,1295,845)|sh.box(997,381,1500,476))&stone
    # Выборка под щит со скошенным верхом и низом от дождя. Постель уходит под края ниши.
    box(STONE,1.146,.087,5.973,2.294,.274,7.448,"01")
    for low,high in [(5.974,6.052),(7.358,7.447)]:
        prism(STONE,[(.033,low),(.087,low+.023),(.087,high),(.033,high+.014)],
              1.146,2.294,"01",axis=0)
    for mat,outline,front in [("Lime",stone,.028),("Dark",cross,.019)]:
        for tri in triangles(outline):
            face=(tri-[1248,526])*[.002,-.002]+[1.72,6.703]
            prism(mat,face,front,.088 if mat=="Lime" else .029,"01",axis=1,tag="shield")


def watch():
    # Просвет между консолями x -1.03…+.43, y -.84…0 над последними досками.
    for x in (-1.20,.60):
        prism(STONE,[(0,5.08),(-.28,5.08),(-.28,5.26),(-.68,5.46),
                     (-.68,5.55),(-1.118,5.72),(-1.118,5.88),(0,5.88)],
              x-.17,x+.17,"012",axis=0,tag="corbel")
        box("Rubble",x-.17,-.846,5.88,x+.17,0,8.29)
    openings(-1.37,.77,-1.119,5.88,8.29,[(-.30,6.83,.18,.71)],"Rubble")
    slit(-.30,-1.119,6.83,.18,.71)
    box("Rubble",-1.37,-1.119,5.88,.77,-.846,8.29,"2")
    box(STONE,-1.385,-1.13,5.785,.785,-.848,5.938,"01")
    prism(STONE,[(-1.235,8.166),(0,8.296),(0,8.485),(-1.235,8.355)],-1.465,.865,"012",axis=0)
    arms()


def swing():
    # Проверка каждого угла по вершинам полотна, петель и крепежа. Ось у косяка.
    gap=np.full(3,np.inf)
    for side,tag in [(-1,"left"),(1,"right")]:
        leaf=np.vstack([v for m,v,f,l,t in parts if t==tag and "0" in l])
        u=leaf[:,0]*side-1.922
        v=leaf[:,1]-1.02
        assert leaf[:,2].max()<3.36
        for t in np.linspace(0,np.pi/2,361):
            x=1.922+u*np.cos(t)-v*np.sin(t)
            y=1.02+u*np.sin(t)+v*np.cos(t)
            gap=np.minimum(gap,[x.min(),2.046-x.max(),y.min()-.88])
    print("По 361 позе, запас до оси, боковой грани и первого ребра, мм",gap*1000)
    assert min(gap)>0


def gate():
    a,b=np.array(C["schlosstor"]["axis"])
    length=np.linalg.norm(b-a)
    frame("schlosstor","Schlosstor","gate",["schlosstor"],a,b-a,.76,
          anchors=["ANCHOR_place__order_gate"])
    r=1.8
    # Размер ворот задаёт план. Портал и две световые щели по полевой стороне Jakobstor.
    # Архивольт выложен в проёме на всю толщину до внутренней камеры.
    crown=arch(2.12,2.86,2.12,28)
    vault=arch(2.12,3.37,2.12)
    eaves=14.18
    for side in (-1,1):
        l,h=sorted([side*r,side*4.35])
        box("Rubble",l,0,-5.8,h,length,5.83,"3")
        l,h=sorted([side*2.12,side*4.35])
        box("Rubble",l,0,-5.8,h,length,5.83)
        for y,sg in [(0,1),(length,-1)]:
            l,h=sorted([side*r,side*2.12])
            lo,hi=sorted([y,y+sg*.67])
            box(STONE,l,lo,-5.8,h,hi,.006)
            box(STONE,l,lo,.006,h,hi,2.86,"2")
            cuts=[.006,.47,.86,1.21,1.67,1.98,2.41,2.74,2.86]
            for j,(A,B) in enumerate(zip(cuts,cuts[1:])):
                box(STONE,l,lo,A,h,hi,B-.004,"01")
            box(STONE,l-.063,lo-.042,2.74,h+.068,hi+.042,2.86,"01")
            x=side*2.19
            beam(STONE,[x,y-sg*.157,.005],[x,y-sg*.157,.58],.43,.44,"0",.071)
            beam(STONE,[x,y-sg*.157,.57],[x,y-sg*.157,.71],.35,.372,"0",.087)
    for y,sg in [(0,1),(length,-1)]:
        band("Rubble",[*crown,(-2.12,5.83),(2.12,5.83)],y,y+sg*.67)
        ring=arch(r,2.86,r,28)
        for j in range(28):
            u,v=ring[j:j+2]
            p,q=crown[j:j+2]
            # Швы неодинаковой ширины, на фасаде нет выступающего замка.
            k=.012+.005*np.sin(3.21*j)
            band(STONE,[u+k*(v-u),v+k*(u-v),q+k*(p-q),p+k*(q-p)],y,y+sg*.67)
        # Северная лестница, верхний поворот у южной стены. Гнёзда старых лесов.
        lights=[(1.42,10.91,.44,.48)] if sg>0 else [(-2.52,6.91,.58,.81),(.95,10.75,.53,.88)]
        sockets=[(-3.17,9.43,.152,.162),(-.96,9.47,.15,.14),(3.25,9.45,.132,.148),
                 (-2.94,12.67,.161,.13)] if sg>0 else [(2.86,8.79,.154,.16),(-1.04,8.83,.152,.15)]
        recess=[(-.3,5.98,.93,2.04),(1.72,5.975,1.146,1.47)] if sg>0 else []
        openings(-4.35,4.35,y,5.83,eaves,lights+sockets+recess,"Rubble",sg)
        for x,z,w,h in lights+recess[:1]:
            slit(x,y,z,w,h,sg)
        for x,z,w,h in sockets:
            fill=z>12
            lo,hi=sorted([y+sg*(.023 if fill else .232),y+sg*.275])
            box(STONE if fill else "Dark",x-w/2,lo,z,x+w/2,hi,z+h,"01")
    watch()
    band("Rubble",[*vault,(-2.12,5.83),(2.12,5.83)],.67,length-.67)
    for i,y in enumerate([.69,3.63,6.60,length-.91]):
        arch_stones(0,y,y+.19,2.055,3.36,2.057,.154,"01",16)
        for side in (-1,1):
            x=side*2.106
            box("Ashlar",x-.06,y,0,x+.06,y+.191,3.36,"01")
    box("Rubble",-4.35,.273,5.83,4.35,length-.273,eaves,"01")
    box("Rubble",-4.35,0,5.83,4.35,length,eaves,"2")
    box("Rubble",-4.35,0,4.44,4.35,length,eaves,"3")
    # Обе створки уже раскрыты в глубокой нише за порталом.
    for side in (-1,1):
        x=1.922*side
        tag="left" if side<0 else "right"
        for j in range(10):
            y=1.02+.191*(j+.5)
            beam(OAK,[x,y,.046],[x,y,3.14],.133,.187,"01",.009,tag)
        box(OAK,x-.021,1.03,.049,x+.021,2.921,3.139,"01",tag)
        box(OAK,x-.066,1.02,.046,x+.066,2.93,3.14,"2",tag)
        for h in [.36,1.56,2.829]:
            beam(IRON,[x-side*.079,.98,h],[x-side*.079,2.86,h],.028,.137,"01",.009,tag)
            beam(IRON,[x,1.02,h-.145],[x,1.02,h+.145],.169,.169,"01",.039,tag)
            beam(IRON,[x,1.02,h],[side*2.20,1.02,h],.11,.095,"0",.017)
            for j in range(7):
                y=1.17+.249*j
                beam(IRON,[x-side*.084,y,h],[x-side*.119,y,h],.065,.065,"0",.019,tag)
        beam(OAK,[x+side*.083,1.14,.20],[x+side*.083,2.83,2.97],.06,.153,"01",.009,tag)
    swing()
    # Малая вальма без пояса и без решётки.
    for y in np.linspace(.29,length-.29,15):
        beam(OAK,[-4.49,y,eaves],[4.49,y,eaves],.19,.19,"01")
    mid=length*.5
    hip([[-4.35,0],[4.35,0],[4.35,length],[-4.35,length]],eaves+.24,
        [(-1.12,mid),(1.12,mid)],6.27,[0,1,1,0],.225)
    box(OAK,-4.47,-.15,eaves-.11,4.47,length+.15,eaves+.125)


def guardhouse():
    """Пост у дворовой щеки. Оси ворот, затем перенос в систему северной стены."""
    start=len(parts)
    box("Rubble",-7.54,7.33,-1,-4.35,10.36,2.72,"0123")
    prism("Rubble",[(7.33,2.72),(7.33,3.54),(10.36,2.72)],-7.54,-4.35,"012",axis=0)
    prism("Tile",[(7.14,3.59),(10.61,2.65),(10.61,2.82),(7.14,3.76)],-7.73,-4.35,"012",axis=0)
    for j in range(7):
        x=-7.535+j*.51
        beam(OAK,[x,7.16,3.503],[x,10.58,2.577],.129,.158,"01")
    box(STONE,-5.95,10.36,-.23,-4.77,10.77,.075,"01")
    for x in [-5.89,-4.83]:
        box(STONE,x-.081,10.36,.075,x+.081,10.53,2.105,"01")
    box(STONE,-6.03,10.36,2.096,-4.69,10.535,2.283,"01")
    for x in np.linspace(-5.81,-5.06,6):
        box("Board",x,10.361,.09,x+.147,10.41,2.089,"01")
    for z in [.41,1.72]:
        beam(IRON,[-5.83,10.424,z],[-5.17,10.424,z],.029,.073,"0")
    # Снятый засов днём лежит на крюках под навесом вдоль стены хода.
    for x in [-11.1,-8.6]:
        box(IRON,x-.036,5.75,.46,x+.036,5.99,.524,"0")
        box(IRON,x-.036,5.94,.509,x+.036,5.99,.68,"0")
    beam(OAK,[-11.97,5.851,.59],[-7.85,5.851,.59],.149,.141,"01",.012)
    # 27 подъёмов от фактического грунта до верха 5,46 м. Пандус только в физике.
    a,b=np.array(C["schlosstor"]["axis"])
    v=unit(b-a)
    xy=np.array([[-v[1],v[0]],v])
    first,last=-13.92,-8.16
    tread=(last-first)/27
    base=GROUND.height(a+[first,6.47]@xy)-.76
    top=4.70
    pitch=(top-base)/27
    band("Dark",[(first,base-.24),(first,base),(last,top),(last,top-.24)],5.93,7.01,"23")
    for j in range(27):
        h=base+pitch*(j+1)
        x=first+j*tread
        box(OAK,x,5.91,h-.086,x+tread+.02,7.02,h,"01")
    for y in [6.,6.918]:
        beam(OAK,[first,y,base-.142],[last,y,top-.142],.139,.25,"01",.014)
    for x in [last+.11,-7.23]:
        for y in [5.92,6.92]:
            beam(OAK,[x,y,-.28],[x,y,top-.118],.17,.17,"01",.014)
        box(OAK,x-.084,5.73,top-.275,x+.084,7,top-.103,"01")
    box(OAK,last,5.70,top-.109,-7.08,7.02,top,"0123")
    for j in [1,6,12,18,24,27]:
        x=first+tread*j
        h=base+pitch*j
        box(OAK,x-.046,6.936,h-.19,x+.046,7.048,h+1.008,"01")
    beam(OAK,[first+tread,6.982,base+pitch+1],[last,6.982,top+1],.12,.116,"013")
    box(OAK,last,6.93,top+.941,-7.084,7.052,top+1.058,"013")
    box(OAK,-7.19,5.776,top,-7.08,7.02,top+1.034,"013")
    for x in (-7.16,-8.11):
        box(OAK,x-.054,6.938,top,x+.054,7.02,top+1,"01")
    # Подкосы крайних стоек площадки.
    for y in (5.91,6.93):
        beam(OAK,[-8.05,y,3.35],[-7.24,y,4.464],.116,.141,"01",.012)
    # Боковая дверь с хода закрыта. Внутренность башни пока не собирается.
    for j in range(6):
        y=4.922+.132*j
        box("Board",-4.39,y,4.72,-4.35,y+.13,6.73,"01")
    for z in [5.07,6.45]:
        box(IRON,-4.413,4.92,z,-4.39,5.57,z+.064,"0")
    for y in [4.858,5.79]:
        box(STONE,-4.44,y-.063,4.70,-4.35,y+.063,6.73,"01")
    box(STONE,-4.44,4.77,6.73,-4.35,5.86,6.93,"01")
    for record in parts[start:]:
        coords=np.array(record[1])
        coords[:,:2]=local(a+coords[:,:2]@xy)
        record[1]=coords.tolist()


def flanks():
    # Два малых примыкания не входят в перечень вырезаемых городом осей.
    # Замещаем точно по именам целые опорные объёмы без выреза соседних стен.
    for index,key in enumerate(["schlossmauer-tor","schlossmauer-nordwest"]):
        path=np.array(C[key]["path"])
        start=(path[0]+path[1])/2
        u=unit(path[1]-path[0])
        normal=np.array([-u[1],u[0]])
        frame("schloss_return_"+str(index),"SchlossReturn"+str(index),"complex",
              [key],start-normal*.60,normal,.76)
        p=local(path)
        v=unit(p[2]-p[1])
        # По местной оси X идём влево. Оба поперечника должны смотреть в +Y.
        n=np.array([v[1],-v[0]])
        m=unit(np.array([0,1])+n)
        cuts=[np.array([0,1]),m/(m@n),n]
        if index==0:
            # Щека ворот и внутренний излом замыкаются разными срезами.
            cuts[0]=unit(local(C["schlosstor"]["axis"])[1]-local(C["schlosstor"]["axis"])[0])
            cuts[0]=cuts[0]/cuts[0][1]
        else:
            d=unit(np.diff(local(C["schlosswehrgang"]["path"]),axis=0)[0])
            end=np.array([-d[1],d[0]])
            cuts[2]=end/(end@n)
        for i in range(2):
            a,b=p[i:i+2]
            l,r=cuts[i:i+2]
            def outline(width):
                return [a-l*width,b-r*width,b+r*width,a+l*width]
            section=sh.Polygon(outline(.60))
            assert section.is_valid and section.area>0
            axis=sh.LineString(local(C["schlosstor"]["axis"]))
            assert section.distance(axis)>3.96
            prism("Rubble",outline(.60),-5.73,4.25,"0123")
            prism("Ashlar",outline(.68),4.25,4.44,"012")
            count=round(np.linalg.norm(b-a)/.68)
            top=np.array(outline(.68))
            for j in range(count):
                u=(j+.008)/count
                v=(j+.992)/count
                A,B,D,E=top
                prism(STONE,[A+(B-A)*u,A+(B-A)*v,E+(D-E)*v,E+(D-E)*u],4.416,4.55,"0")

        if index==1:
            guardhouse()
        # На длинном откосе местный ноль ниже порога. Сохраняем отметку верха.
        base=GROUND.height(origin)
        ROWS[-1]["origin"][2]=base
        for mat,coords,faces,lods,tag in parts:
            for vtx in coords:
                vtx[2]+=.76-base


def walk():
    a,b=np.array(C["schlosswehrgang"]["path"])
    d=unit(b-a)
    length=np.linalg.norm(b-a)
    normal=np.array([-d[1],d[0]])
    frame("schlosswehrgang","SchlossWalk","wall",[],[0,0],[0,-1],0,
          path=[a.tolist(),b.tolist()],cuts=[normal.tolist(),normal.tolist()],
          length_m=length,width=1.2,walk_height=4.72)
    def xy(x,y):
        return local(a+x*d+y*normal)
    def rect(m,x,y,z,X,Y,Z,lod):
        prism(m,[xy(x,y),xy(X,y),xy(X,Y),xy(x,Y)],z,Z,lod)
    rect("Rubble",0,-.6,-4.95,length,.6,5.46,"0123")
    rect("Rubble",0,.295,5.46,length,.6,6.53,"0123")
    for j in range(16):
        rect("Ashlar",j*length/16+.004,.287,6.53,(j+1)*length/16-.004,.63,6.65,"01")
    for left,right in [(0,6.51),(7.68,length)]:
        rect("Rubble",left,-.6,5.46,right,-.508,6.46,"3")
        for x in np.linspace(left+.066,right-.066,round((right-left)/1.44)+1):
            rect(OAK,x-.065,-.60,5.45,x+.065,-.505,6.46,"01")
        rect(OAK,left,-.60,6.4,right,-.505,6.53,"01")


def west():
    p=np.array(C["west"]["outline"])
    u=unit(p[1]-p[0])
    d=np.array([u[1],-u[0]])
    frame("schloss","SchlossWest","complex",["schloss_1"],(p[0]+p[1])/2,d,LEVEL,house_tone=.26)
    p=local(p)
    from west import build
    build(sys.modules[__name__],p,local(C["blaeserturm"]["center"])[0])
    # Нижний объём совпадает с пятном ALKIS внутри западного крыла.
    p=np.array(C["blaeserturm"]["outline"])
    frame("blaeserturm","Blaeserturm","tower",["schloss_Turm"],(p[2]+p[3])/2,d,LEVEL)
    box("Rubble",-3.7,0,-7.5,3.7,7,23.24,"3")
    box("Rubble",-3.7,0,-7.5,3.7,7,10.95)
    box("Lime",-3.7,-.112,10.87,3.7,.009,11.36)
    # Фото Kernschloss 0001. На верхнем участке белёной грани видна узкая кромка.
    # Поле обмазки и камни делят плоскость. Нижней лестницы камней на фотографии нет.
    box("Lime",-3.7,.273,10.95,3.7,7,23.24,"01")
    box("Lime",-3.7,0,10.95,3.7,7,23.24,"2")
    slots=[(0,12.42,.235,1.46),(0,15.99,.23,1.32),(0,19.34,.27,1.22),(0,21.82,.52,.71)]
    openings(-3.31,3.31,0,10.95,23.24,slots)
    for x,z,w,h in slots:
        slit(x,0,z,w,h)
    for k in (-1,1):
        heights=np.array([.395+.103*np.sin(j*2.736)+.039*np.cos(j*2.35) for j in range(31)])
        edges=np.r_[10.95,10.95+np.cumsum(heights)*(23.24-10.95)/heights.sum()]
        for j,(lo,hi) in enumerate(zip(edges,edges[1:])):
            width=.247+.101*np.sin(2.12*j+k)
            left,right=sorted([k*3.7,k*(3.7-width)])
            inner,outer=sorted([k*3.31,k*(3.7-width)])
            box(STONE,left,0,lo,right,.273,hi,"01")
            box("Lime",inner,0,lo,outer,.273,hi,"01")
        for z in [16.82,20.72]:
            x=k*3.701
            box("Dark",x-.003,3.325,z,x+.003,3.67,z+1.23,"01")
        window(k*1.64,7.002,20.61,.54,.91,-1)
    box(OAK,-3.84,-.14,23.17,3.84,7.14,23.39,"01")
    hip([[-3.7,0],[3.7,0],[3.7,7],[-3.7,7]],23.45,[(0,3.5)],7.05,[0]*4,.285)
    beam(IRON,[0,3.5,30.36],[0,3.5,31.29],.095,.095,"01")
    beam(IRON,[0,3.5,30.56],[0,3.5,30.77],.23,.23,"01",.065)


def masses(folder):
    for i,k in enumerate(C["schloss"]["parts"],1):
        if k=="west":
            continue
        p=np.array(C[k]["outline"])
        ref=f"schloss_{i}" if k!="schlosskapelle" else "schlosskapelle_1"
        j={"schlosskapelle":4,"northeast":2,"north":1,"palas":0,"southeast":1}[k]
        a,b=p[j:j+2]
        u=unit(b-a)
        d=np.array([-u[1],u[0]])
        if not sh.Polygon(p).contains(sh.Point((a+b)/2+d*.12)):
            d=-d
        frame(k,"Schloss"+("Chapel" if k=="schlosskapelle" else k.title()),"complex",[ref],(a+b)/2,d,LEVEL)
        q=local(p)
        if k in ("north","northeast","palas"):
            from core_wall import build
            build(sys.modules[__name__],k,q)
            continue
        from chapel import build as chapel
        chapel(sys.modules[__name__],k,q)
    # Приставная лестница выходит за квадрат опорного ствола. Категория
    # комплекса оставляет на месте точку привязки и разрешает общий COL.
    from bergfried import build as keep
    x,z=C["bergfried"]["center"]
    frame("bergfried","SchlossKeep","complex",["bergfried"],[x,z+4.5],[0,-1],LEVEL,
          oak_finish="silver_grey",house_tone=.29)
    keep(sys.modules[__name__])
    from services import build as service, approaches
    from schafscheune import build as granary
    site=sys.modules[__name__]
    approaches()
    service(site,1,folder)
    granary(site)
    service(site,3,folder)
    from northwest import build as northwest
    northwest(site)
    from bastei import build as bastion
    from wehrsteg import build as gallery
    bastion(site)
    gallery(site)
    from feldtor import build as east
    east(site)
    from hofmauer import build as ring
    ring(site)
    known={r['id']:r['status'] for r in json.loads((HERE/"city.json").read_text())['items']}
    for row in ROWS:
        if row["id"] in ("schloss_bastei","schloss_wehrsteg"):
            row["status"]=known.get(row["id"],"trial")


if __name__=="__main__":
    folder=Path(sys.argv[1])
    moat()
    bridge()
    gate()
    walk()
    flanks()
    west()
    masses(folder)
    from castle_age import roofing
    roofing(ROWS,GEOM,folder)
    # Повторные экземпляры выгона живут в мастерской утвари.
    known=json.loads((HERE/"city.json").read_text())["items"]
    ROWS.extend(r for r in known if r["kind"]=="prop")
    order={r["id"]:i for i,r in enumerate(known)}
    ROWS.sort(key=lambda r:order.get(r["id"],len(order)))
    for row in ROWS:
        for name in row.get("replaces",[]):
            assert name in BASE.nodes,name
    (folder/"city.json").write_text(json.dumps({"items":ROWS},indent=2)+"\n")
    (folder/"geometry.json").write_text(json.dumps(GEOM,separators=(",",":")))
