"""Размеры деталей после сборки. Выпуклые призмы остова проверяем по разделяющим осям."""
import numpy as np
from frame import Y, D, X, HATCH, STAIR_OPEN, LADDER, EAVE, frame


def label(p):
    return p.group+'/'+p.name


class Solid:
    def __init__(self, part):
        self.p = part
        self.v = np.asarray(part.points)
        self.lo = self.v.min(0)
        self.hi = self.v.max(0)
        edges = set()
        self.normals = []
        for f in part.faces:
            edge = self.v[f[1]]-self.v[f[0]]
            for a,b in zip(f,f[1:]+f[:1]):
                edges.add((min(a,b),max(a,b)))
            self.normals.append(np.cross(edge,self.v[f[2]]-self.v[f[0]]))
        self.edges = np.array([self.v[b]-self.v[a] for a,b in edges])

    def penetration(self,other):
        # Для выпуклых деталей достаточно нормалей и попарных векторных произведений рёбер.
        crosses = np.cross(self.edges[:,None,:],other.edges[None,:,:]).reshape(-1,3)
        vec = np.vstack([self.normals,other.normals,crosses])
        lengths = np.linalg.norm(vec,axis=1)
        good = lengths>1.e-8
        axis = vec[good]/lengths[good,None]
        a,b = self.v @ axis.T,other.v @ axis.T
        return float(np.minimum(a.max(0)-b.min(0),b.max(0)-a.min(0)).min())


def survey(parts,verbose=False):
    items = [Solid(p) for p in parts]
    lo = np.array([s.lo for s in items])
    hi = np.array([s.hi for s in items])
    index = {label(s.p):s for s in items}
    assert len(items)==len(index), 'Повтор разметки'
    problems = []
    eps = .00001
    def expect(cond,msg):
        if not cond:
            problems.append(msg)
    for i,s in enumerate(items):
        possible = np.where((np.minimum(hi[i+1:],s.hi)-np.maximum(lo[i+1:],s.lo)>eps).all(axis=1))[0]+i+1
        for j in possible:
            distance = s.penetration(items[j])
            expect(distance<eps, f'{label(s.p)} x {label(items[j].p)} {distance*1000:.2f} mm')

    count = 0
    def support(name,target):
        nonlocal count
        a,b = index[name],index[target]
        shift = a.lo[2]-b.hi[2]
        foot = a.v[a.v[:,2]<=a.lo[2]+eps,:2]
        seat = b.v[b.v[:,2]>=b.hi[2]-eps,:2]
        overlap = np.minimum(foot.max(0),seat.max(0))-np.maximum(foot.min(0),seat.min(0))
        expect(abs(shift)<eps and min(overlap)>.024, f'{name} / {target} зазор {shift:.4f}, опора {overlap}')
        count += 1

    for level,group,deck in [(0,'02_Hall','03_Floor'),(1,'04_Rooms','05_Ties')]:
        for side in ('F','B'):
            for j in range(len(X)):
                base = (f'LongRail0_1_{X[j]}' if j in (0,5) else side+'Rail0_1_'+str(int(not level and j>=4)))
                support(group+'/'+side+'Post'+str(j),group+'/'+base)
        for j in [5,11]:
            support(group+'/King'+str(j), ('01_Base/Pier'+str(j)) if not level else '03_Floor/Beam'+str(j)+'_0')
            support(group+'/Spine',group+'/King'+str(j))
        for s in (-1,1):
            for j in [3,5,7,9,11,13,15]:
                support(group+f'/S{s}Post{j}',group+f'/LongRail0_1_{s*3.52}')
            for j in range(int(not level),len(Y)):
                end = int(not level and s==1 and STAIR_OPEN[2]<Y[j]<STAIR_OPEN[3])
                support(deck+f'/Beam{j}_{end}',group+f'/LongRail1_1_{s*3.52}')
    for j in range(len(Y)):
        for s in (-1,1):
            support(f'07_Roof/Leg{s}_{j}',f'05_Ties/Beam{j}_0')
        support(f'07_Roof/Collar{j}','07_Roof/RidgePlate')
    for j in (5,11):
        support('07_Roof/Stool'+str(j),f'05_Ties/Beam{j}_0')
        support('07_Roof/RidgePlate','07_Roof/Stool'+str(j))
    for j in range(2):
        support(f'07_Roof/Cripple{j}',f'07_Roof/HatchRail{j}')
        support('07_Roof/RidgePlate',f'07_Roof/Cripple{j}')
    for group,opening,left,right in [('Cellar',HATCH,5,7),('03_Floor',STAIR_OPEN,5,9),('05_Ties',LADDER,8,9)]:
        for x in (opening[0]-.08,opening[1]+.08):
            p = index[group+'/Trimmer'+str(x)]
            for j,axis,offset in [(left,p.lo[1],.09),(right,p.hi[1],-.09)]:
                joist = index[group+f'/Beam{j}_0']
                expect(abs(axis-Y[j]-offset)<eps and joist.lo[0]<p.lo[0] and joist.hi[0]>p.hi[0],
                       f'{group} Обрамление {axis}, зазор {axis-Y[j]-offset:.3f}')
    heads = []
    for j in range(15):
        step = index['Access/Step'+str(j)]
        overhead = [o.lo[2] for o in items if o.lo[2]>step.hi[2]+eps and
                    (np.minimum(step.hi[:2],o.hi[:2])-np.maximum(step.lo[:2],o.lo[:2])>eps).all()]
        head = min(overhead,default=5.78)-step.hi[2]
        heads.append(head)
        expect(head>=1.88,f'Над ступенью {j} {head:.3f}')
    # Непрерывное тело на пути груза. Прямоугольник 0,86 м с запасом на руки.
    for a,b in [((.73,.27,.12),(1.59,11.59,2.01)), ((-1.37,3.54,.12),(1.59,4.40,2.01))]:
        from frame import box
        load = Solid(box('Test','Barrel',a[0],b[0],a[1],b[1],a[2],b[2]))
        for o in items:
            if (np.minimum(o.hi,b)-np.maximum(o.lo,a)>eps).all():
                expect(o.penetration(load)<eps,'Путь: '+label(o.p))
    for name in ('Cellar/East','Cellar/Seat'):
        for j in range(1,11):
            idx = int(j==6 and name.endswith('East'))
            support(f'Cellar/Beam{j}_{idx}',name)
    for name in ['03_Floor/Beam'+str(i)+'_0' for i in range(1,len(Y)-1)]:
        support(name,'02_Hall/Spine')
    support('03_Floor/Beam17_0','02_Hall/BRail1_1_0')
    for i in range(11):
        base = f'LongRail1_1_{X[i//2]}' if i in (0,10) else 'FRail1_1_0'
        support('03_Floor/Outrigger'+str(i),'02_Hall/'+base)
    print('Над ступенями, минимум',round(float(min(heads)),4))
    print(f'Остов: тел {len(items)}, посадок {count}, ошибок {len(problems)}')
    if verbose:
        print(*problems,sep='\n')
    return problems


if __name__=='__main__':
    raise SystemExit(bool(survey(list(frame(True)),True)))
