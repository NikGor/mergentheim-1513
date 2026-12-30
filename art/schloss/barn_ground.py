"""Двор у зернохранилища. Одна сетка земли и физики вплоть до камней порога."""
import numpy as np
import shapely as sh
from shapely.ops import substring
from schafscheune import GATES, HALF, LENGTH, RECESS, placement, approaches


class Apron:
    def __init__(self,m):
        self.origin,self.u,self.v=placement(m)
        self.floor=m.GROUND.height(self.origin)
        self.threshold=-HALF+RECESS-.41
        self.rng=np.random.default_rng(1496)
        # Топчут у стены, поворот воза расширяет каждую полосу к выезду.
        corners=[(-HALF,0),(HALF,0),(HALF,LENGTH),(-HALF,LENGTH)]
        contour=[]
        for a,b in zip(corners,corners[1:]+corners[:1]):
            side=np.subtract(b,a)
            n=int(np.linalg.norm(side)/.66)
            outward=m.unit([side[1],-side[0]])
            for i in range(n):
                width=.76+.12*np.sin(.57*i)+.105*np.cos(.96*i)+self.rng.uniform(-.17,.17)
                contour.append(self.spot(*(a+side*i/n+width*outward)))
        worn=[sh.Polygon(contour).buffer(.07,quad_segs=1)]
        traces=[]
        for t in GATES:
            # Прямая у щёк, далее дуга по оси согласованной ветви.
            a=np.array([-HALF-8,t-7])
            b=a+[0,4]
            c=np.array([-HALF-6,t])
            d=np.array([-HALF-2,t])
            q=np.linspace(0,1,12)[:,None]
            path=(1-q)**3*a+3*(1-q)**2*q*b+3*(1-q)*q*q*c+q**3*d
            path=np.vstack([path,[-HALF-.82,t+.023],[self.threshold-.24,t]])
            normals=np.gradient(path,axis=0)[:,::-1]*[-1,1]
            normals/=np.linalg.norm(normals,axis=1)[:,None]
            for k in (-1,1):
                line=path+k*(.74+self.rng.uniform(-.028,.028,(len(path),1)))*normals
                traces.append(sh.LineString([self.spot(*p) for p in line]))
            edges=[]
            for k in (-1,1):
                width=np.linspace(.44,2.44,len(path))+self.rng.uniform(-.31,.28,len(path))
                edges.extend(self.spot(*p) for p in (path+k*width[:,None]*normals)[::k])
            worn.append(sh.Polygon(edges).buffer(.12,quad_segs=1))
        # Две согласованные ветви начинаются на полевой дороге. Пятна
        # примыкания к широкому двору объединяем до разреза общей земли.
        for line in approaches(m)[3:]:
            path=substring(line,0,line.length-6.1)
            worn.append(path.simplify(.135).buffer(1.69,quad_segs=2))
        # На длинном прямом следе отсыпка местами вышла на дернину,
        # местами дернина отвоевала край. Меняем сам стык двух материалов.
        rim=np.random.default_rng(1484)
        def fringe(ring):
            edge=[]
            for a,b in zip(ring.coords,ring.coords[1:]):
                span=np.subtract(b,a)
                length=np.linalg.norm(span)
                normal=np.array([-span[1],span[0]])/length
                edge.append(a)
                for j in range(1,int(length/.91)+1):
                    q=a+span*j/(int(length/.91)+1)
                    x,y=(q-self.origin)@np.column_stack([self.u,self.v])
                    if -HALF-14<x<-HALF-.34 and -5<y<LENGTH-6:
                        edge.append(q+normal*rim.uniform(-.305,.31))
            return edge
        worn=sh.union_all(worn).simplify(.224)
        self.worn=sh.Polygon(fringe(worn.exterior),[fringe(r) for r in worn.interiors]).buffer(0)
        # Края и дно у каждой колеи общие для обеих сторон разреза.
        lanes=sh.union_all(traces)
        self.lips=lanes.buffer(.161,quad_segs=1).simplify(.019)
        self.ruts=lanes.buffer(.064,quad_segs=1).simplify(.019)
        self.worn|=self.lips
        self.pads=sh.union_all([sh.Polygon([self.spot(x,t+y)
            for x,y in [(self.threshold,-1.69),(self.threshold,1.69),(-8.4,1.69),(-8.4,-1.69)]]) for t in GATES])
        assert self.lips.disjoint(self.pads)
        self.wear=sh.union_all([self.worn,self.pads])

    def spot(self,x,y):
        return self.origin+self.u*x+self.v*y

    def height(self,point,h):
        # Подъём к заднему въезду и округлое дно продавленной колеи.
        delta=np.array(point.coords[0])-self.origin
        x,y=delta@self.u,delta@self.v
        d=min(abs(y-t) for t in GATES)
        rise=np.clip((x-self.threshold+3.1)/3.1,0.,1.)*np.clip((2.9-d)/1.2,0.,1.)
        depth=.021*np.clip(1.-self.ruts.distance(point)/.095,0.,1.)*np.clip(self.threshold-x,0.,1.)
        return h+(self.floor-h)*rise-depth

    def divide(self,ground,patch):
        assert (self.wear-ground).area<1e-6,(self.wear-ground).area
        self.wear&=ground
        patch(ground-self.wear,"Earth")
        patch(self.wear-self.pads-self.lips,"Earth","forecourt")
        patch(self.pads,"Earth","forecourt")
        patch(self.lips-self.ruts,"Earth","rut_edge")
        patch(self.ruts,"Earth","rut")

    def sweepings(self,m):
        # Соломины лежат на уже разбитых треугольниках, включая уклоны у второй створки.
        triangles=np.concatenate([np.array(v)[f] for mat,v,f,_,tag in m.GEOM["SchlossCourt"]
                                  if tag in ("forecourt","rut","rut_edge") or (mat=="Grass" and tag=="bank")])
        xy=triangles[:,:,:2]*[1,-1]
        local=(xy-self.origin)@np.column_stack([self.u,self.v])
        tree=sh.STRtree(sh.polygons(local))
        def surface(q):
            ids=tree.query(sh.Point(q),predicate="intersects")
            if not len(ids):
                return None
            i=ids[0]
            a,b,c=local[i]
            w,v=np.linalg.solve(np.array([b-a,c-a]).T,q-a)
            return np.r_[q,triangles[i,:,2]@np.array([1-w-v,w,v])-self.floor]
        rng=self.rng
        verts=[]
        faces=[]
        for t in GATES:
            for j in range(21):
                center=np.array([-HALF-rng.uniform(-.86,1.27),t+rng.uniform(-1.45,1.45)])
                if j<12:
                    center=[-HALF-rng.uniform(.09,.68),t+(-1 if j%2 else 1)*rng.uniform(1.64,3.8)]
                angle=rng.uniform(-1,1)
                for _ in range(rng.integers(10,32)):
                    p=center+rng.normal(0,[.147,.216])
                    a=angle+rng.normal(0,.71)
                    u=np.array([np.cos(a),np.sin(a)])
                    offset=u*rng.uniform(.033,.183)
                    s,e=surface(p),surface(p+offset)
                    if s is None or e is None or (p[0]>-HALF and abs(p[1]-t)>1.5):
                        continue
                    w=np.array([-u[1],u[0],0])*rng.uniform(.0018,.0051)
                    s[2]+=.002
                    e[2]+=.003
                    mid=(s+e)*.5+[0,0,rng.uniform(.002,.016)]
                    i=len(verts)
                    verts.extend([s-w,s+w,mid+w,mid-w,e-w*.5,e+w*.5])
                    faces.extend([[i,i+3,i+2,i+1],[i+3,i+4,i+5,i+2]])
        m.add("Straw",verts,faces,"0","skin/straw")
        # Мелкий камень у подрезанной кромки, в том числе у торца под арками.
        for j in range(165):
            if j<120:
                k=1 if j%2 else -1
                t=GATES[j//60]
                p=[-HALF-rng.uniform(.06,1.08),t+k*(1.59+rng.exponential(.72))]
            else:
                p=[rng.uniform(-HALF,HALF),-rng.uniform(.09,.66)]
            root=surface(p)
            if root is None:
                continue
            d=rng.uniform(.017,.068)
            points=[[d,0,0],[.25*d,d*.69,0],[-d,0,0],[-.65*d,-.82*d,0],[0,0,.62*d],[0,0,-.45*d]]
            m.add("Limestone",root+points,[[i,(i+1)%4,4] for i in range(4)]+
                  [[(i+1)%4,i,5] for i in range(4)],"0","grit")

        # Дернина выбита клочьями. Низкие веера травы выступают за
        # сам срез земли, редкие длинные стебли растут из тех же пятен.
        fringe=np.random.default_rng(1502)
        leaves=[]
        fans=[]
        for ring in sh.get_parts(self.worn.boundary):
            for d in np.arange(0.,ring.length,.375):
                xy=np.array(ring.interpolate(d).coords[0])
                q=(xy-self.origin)@np.column_stack([self.u,self.v])
                if not (-HALF-13<q[0]<-HALF-.34 and -4<q[1]<LENGTH-6):
                    continue
                chance=.31+.23*np.sin(q[0]*2.3+q[1])+.15*np.sin(4.3*q[1]-q[0])
                if fringe.random()>chance:
                    continue
                for _ in range(fringe.integers(1,4)):
                    p=q+fringe.normal(0,.162,2)
                    foot=surface(p)
                    if foot is None or self.lips.distance(sh.Point(self.spot(*p)))<.24:
                        continue
                    h=fringe.uniform(.044,.17)
                    for i in range(5):
                        a=fringe.uniform(0,2*np.pi)
                        u=np.array([np.cos(a),np.sin(a),0])
                        side=np.array([-u[1],u[0],0])*fringe.uniform(.009,.034)
                        root=foot+u*fringe.uniform(.0,.076)-[0,0,.006]
                        tip=root+u*fringe.uniform(.045,.174)+[0,0,h*fringe.uniform(.32,1.)]
                        leaves.extend([root+side,root-side,tip])
                    if fringe.random()<.36:
                        a=fringe.uniform(0,np.pi)
                        side=np.array([np.cos(a),np.sin(a),0])*h*.17
                        root=foot-[0,0,h*.26]
                        head=root+np.array([.048,.021,h*1.36])
                        fans.append([root-side,root+side,head+side,head-side])
        # Бюджет листа 44. Сохраняем 60 высоких вееров по всей кромке.
        # Тогда добавление колеи не меняет последовательность оттенков на самом здании.
        for i in np.linspace(0,len(fans)-1,min(len(fans),60),dtype=int):
            m.add("Foliage",fans[i],[[0,1,2,3]],"0","plant/7")
        m.add("Grass",leaves,np.arange(len(leaves)).reshape(-1,3).tolist(),"0","skin/tuft")
