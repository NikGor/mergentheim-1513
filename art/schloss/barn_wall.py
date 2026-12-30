"""Наружная плоскость амбара. Клинья, потёртая известь и заделка делят одну постель."""
import numpy as np
import shapely as sh
from schafscheune import ARCHES, GATES, CLEAR


class Face:
    def __init__(self,m,axis,offset,sign,rng):
        self.m=m
        self.axis=axis
        self.offset=offset
        self.sign=sign
        self.rng=rng

    def emit(self,shape,material,tag,lod="01",grid=None,bed=None):
        # Каждый треугольник относится ровно к одному слою. Соседние слои
        # получают общий контур разреза даже там, где известь закрывает шов.
        if grid is not None:
            shape=sh.intersection(grid,shape)
        parts=sh.get_parts(sh.constrained_delaunay_triangles(shape))
        parts=parts[sh.area(parts)>1.e-7]
        if not len(parts):
            return
        points=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]
        a,b,c=points.transpose(1,0,2)
        det=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
        reverse=det*self.sign*(1-2*self.axis)<0
        points[reverse]=points[reverse,::-1]
        vertices=np.insert(points.reshape(-1,2),self.axis,self.offset,axis=1)
        if bed is not None:
            # Грань клина утоплена в старый шов. Наружное ребро раздела
            # совпадает с кладкой. По скосу сходим на 5–12 мм вглубь.
            distance=sh.distance(sh.points(points.reshape(-1,2)),bed.boundary)
            vertices[:,self.axis]+=np.minimum(distance/.023,1.)*(.0085+.0035*np.sin(vertices[:,0]*3.7))
        self.m.add(material,vertices,np.arange(len(vertices)).reshape(-1,3).tolist(),lod,"skin/"+tag)

    def splinter(self,x,z,w,h,n):
        angles=(np.arange(n)+self.rng.uniform(-.26,.26,n))*2*np.pi/n
        radius=self.rng.uniform(.49 if n>14 else .68,1.14,n)
        a,b=np.cos(angles),np.sin(angles)
        # Камни тяготеют к постелистому прямоугольнику, известь к вытянутым островкам.
        p=.48 if n<=12 else .85
        return sh.Polygon(np.column_stack([x+w*np.sign(a)*abs(a)**p*radius,
                                           z+h*np.sign(b)*abs(b)**p*radius]))

    def plain(self,shape,render=True,fill=None):
        l,base,r,h=shape.bounds
        is_gable=self.axis==1 and self.sign<0
        # Густая сетка только в полосе брызг и на путях воды. На сухой стене
        # шаг больше метра. На среднем уровне оставляем крупную модуляцию.
        def cells(fine):
            xs=np.linspace(l,r,max(3,int((r-l)/(.34 if fine else 1.5))))
            zs=[base,-.32,-.13,.05,.22,.38,.54,.79,1.22,2.1,h] if fine else [base,.05,.63,h]
            if is_gable:
                for t in [-7.36,5.,.53]:
                    xs=np.r_[xs,t+np.array([-.27,-.11,0,.13,.26])]
                zs.extend([3.74,4.32,4.96,5.08,5.75,6.52,7.23,7.83,8.52,9.69])
            elif h>4:
                zs.extend([4.3,7.2,9.7])
            xs=np.unique(xs)
            zs=np.unique(zs)
            xx,zz=np.meshgrid(xs,zs)
            return sh.box(xx[:-1,:-1],zz[:-1,:-1],xx[1:,1:],zz[1:,1:]).ravel()
        mortar=[]
        ochre=[]
        if render:
            # Остатки под навесом, в защищённых углах и у косяков. Проёмы
            # и щели остаются открытыми, сколов поверх ставен быть не может.
            centers=[(self.rng.uniform(l,r),self.rng.uniform(.48,h-.17)) for _ in range(int((r-l)*.68))]
            if self.axis==0 and self.sign<0:
                centers.extend((t+k*(CLEAR/2+.24),z) for t in GATES for k in (-1,1) for z in (.86,2.14))
            if is_gable:
                centers.extend([(-6.86,4.72),(4.19,7.89),(-1.39,5.63),(6.74,2.58)])
            for x,z in centers:
                for j in range(4):
                    w=self.rng.uniform(.225,.66) if not j else self.rng.uniform(.051,.225)
                    mortar.append(self.splinter(x+self.rng.normal(0,.29),z+self.rng.normal(0,.185),
                                                 w,w*self.rng.uniform(.34,.83),29 if j==0 else 12))
            for _ in range(int((r-l)*2.65)):
                x=self.rng.uniform(l,r)
                z=self.rng.uniform(.21,min(h,5.6))
                ochre.append(self.splinter(x,z,self.rng.uniform(.115,.285),self.rng.uniform(.055,.122),10))
        if fill is None:
            fill=sh.Polygon()
        grid=cells(True)
        coating=sh.union_all(mortar)&shape
        stones=(sh.union_all(ochre)&shape)-coating
        rest=shape-coating-stones
        self.emit(coating,"Lime","lime","0",grid)
        self.emit(stones,"Limestone","ochre","0",grid)
        self.emit(rest-fill,"Rubble","stone","0",grid)
        self.emit(rest&fill,"Rubble","fill","0",grid)
        grid=cells(False)
        coating=coating.simplify(.072)&shape
        self.emit(coating,"Lime","lime","1",grid)
        self.emit(shape-coating-fill,"Rubble","stone","1",grid)
        self.emit((shape-coating)&fill,"Rubble","fill","1",grid)

    def gable(self,shape):
        # Разборка сохранила разную долю каждой дуги. У окон заделка
        # пересекает снятые клинья. Внутри дуги своя партия мелкого бута.
        infill=[]
        rng=self.rng
        remaining=shape
        for i,(x,z,r) in enumerate(ARCHES):
            angles=np.linspace(.15,2.98,25)
            angles[1:-1]+=rng.uniform(-.035,.035,len(angles)-2)
            inside=r+rng.uniform(-.122,.095,len(angles))
            outside=inside+rng.uniform(.245,.532,len(angles))
            def point(a,d):
                return (x+d*np.cos(a),z+d*np.sin(a))
            edge=[point(a,d) for a,d in zip(angles,inside)]
            infill.append(sh.Polygon([(x+r,.16),*edge,(x-r,.16)]))
            missing=({0,1,6,12,13,22},{1,4,5,16,19,20,23},{0,1,2,8,17,18,19,22,23})[i]
            for j,(a,b) in enumerate(zip(angles,angles[1:])):
                if j in missing:
                    continue
                a+=.004
                b-=.004
                t=(a+b)*.5
                d,e=inside[j:j+2]
                f,g=outside[j:j+2]
                poly=sh.Polygon([point(a+.012,d+.036),point(t,(d+e)*.5-.023),
                    point(b-.013,e),point(b,e+.062),point(b-.004,g-.038),
                    point(b-.019,g),point(t,(f+g)*.5+rng.uniform(-.041,.055)),
                    point(a+.013,f-.017),point(a,f-.073),point(a+.008,(f+d)*.5)])
                piece=poly&remaining
                inner=piece.buffer(-.023,join_style="mitre")
                split=sh.GeometryCollection([inner,piece-inner])
                self.emit(split,"Limestone","arch","0",bed=piece)
                self.emit(piece,"Limestone","arch","1")
                remaining-=piece
        self.plain(remaining,True,sh.union_all(infill))
