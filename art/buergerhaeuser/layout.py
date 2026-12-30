"""Размеры до распила. Система каждого дома начинается в середине фасада."""
from dataclasses import dataclass
from math import ceil, dist, sin, pi
from pathlib import Path
from random import Random
import json

HERE = Path(__file__).resolve().parent
TOWN = HERE.parent/'haeuser'/'stadt.json'
ORDER = ('Corn','Rush','Flax','Store','Turn','Rope','Linen','Chest')
STOCK = .18


@dataclass(frozen=True)
class Opening:
    kind: str
    x: float
    width: float
    bottom: float
    top: float

    @property
    def left(self):
        return self.x-self.width/2

    @property
    def right(self):
        return self.x+self.width/2


def linspace(a,b,n):
    return [a+(b-a)*i/n for i in range(n+1)]


def read():
    data = json.loads(TOWN.read_text())
    manual = json.loads((HERE/'adjustments.json').read_text())
    rows = [h for h in data['buildings'] if h.get('sample') in ORDER]
    by_name = {h['sample']:h for h in rows}
    if len(rows)!=len(ORDER) or set(by_name)!=set(ORDER):
        raise ValueError('Нужны восемь различных проб Ochsengasse')
    if set(manual)-{h['id'] for h in rows}:
        raise ValueError('Утеряна привязка индивидуальной правки')
    return [Plan(by_name[k],manual.get(by_name[k]['id'],{})) for k in ORDER]


class Plan:
    def __init__(self,row,edits):
        if (row['kind'],row['front'],row['floors'],row['door']['edge'])!=('house','gable',2,0):
            raise ValueError(row['id']+' вне первой группы')
        if row['roof'] not in ('tile','shingle') or row['form'] not in ('gable','half_hip'):
            raise ValueError('Не выбрана стропильная схема')
        if row['sign'] is not None or row['base'] not in ('timber','stone'):
            raise ValueError('Изменились условия опыта')
        if set(edits)-{'wicket','work_side'}:
            raise ValueError('Неизвестная ручная правка')
        self.row,self.edits = row,edits
        self.id,self.name = row['id'],row['sample']
        self.w,self.d = row['width'],row['depth']
        self.h = self.w*.5
        a,b = row['outline'][:2]
        self.origin = [(x+y)/2 for x,y in zip(a,b)]
        self.u = [(y-x)/dist(a,b) for x,y in zip(a,b)]
        self.v = [self.u[1],-self.u[0]]
        ridge = list(map(self.local,row['ridge']))
        if abs(ridge[1][0]-ridge[0][0])>.025*self.d or abs(ridge[1][1]-ridge[0][1]-self.d)>.12:
            raise ValueError('В паспорте другой конёк')
        self.stone = row['base']=='stone'
        self.hip = row['form']=='half_hip'
        self.old = row['age']>=43
        self.wealth = row['means']
        self.wicket = bool(edits.get('wicket'))
        self.work = edits.get('work_side',-1 if row['seed']%3 else 1)
        if self.work not in (-1,1):
            raise ValueError('Нужна сторона мастерской')
        rng = Random(row['seed'])
        self.sole = (.195 if self.stone else .159) + .008*self.wealth
        self.jet = round((.252 if self.old else .136)+rng.uniform(-.042,.042),3)
        self.pitch = round(rng.uniform(1.19,1.37) - (.09 if row['roof']=='shingle' else 0.),3)
        self.sag = round(.0011*row['age']*rng.uniform(.61,.95),4)
        self.settle = round(min(.044,.00062*row['age']),4)
        self.drive = row['drive']
        self.gate = None
        self.line = []
        self.door = Opening('Door',self.local(row['door']['path'][0])[0],row['door']['width'],
                            .046 if row['repair']=='threshold' else .035,2.025+.042*self.wealth)
        if self.drive:
            # Оцениваем ось подъезда в плоскостях стен. Ширину сохраняем по
            # всей глубине дома, а не только на середине переднего порога.
            (x,y),(q,v) = map(self.local,self.drive['path'])
            self.line = [x+(q-x)*(k-y)/(v-y) for k in (0,self.d)]
            lo,hi = min(self.line)-self.drive['width']/2-.025,max(self.line)+self.drive['width']/2+.025
            if self.wicket:
                hi = max(hi,self.door.right+.115)
            elif hi+STOCK>self.door.left:
                raise ValueError('Столкнулись косяки ворот и двери')
            elif hi+2*STOCK>self.door.left:
                # На месте двух пересекающихся косяков одна общая стойка.
                hi = self.door.left-STOCK
            self.gate = Opening('Gate',(lo+hi)/2,hi-lo,.0,2.49)
        elif self.wicket:
            raise ValueError('Калитке нужны ворота')
        # Отметки верхней грани стены, пола и затяжек. Большее сечение
        # у нагруженного зернового двора. Усадка приложена к высоте стоек.
        self.beam = .255 if self.drive or self.w>8.6 else .225
        self.first = round((3.065 if self.drive else 2.532+.085*self.wealth+.053*self.stone)
                           +rng.uniform(-.046,.046)-self.settle,3)
        self.upper = self.first+self.beam
        self.second = self.upper+round(2.42+.069*self.wealth+rng.uniform(-.05,.11)-self.settle,3)
        self.foot = self.second+.22
        self.run = self.h-.032
        self.rise = self.run*self.pitch
        self.ridge = self.foot+self.rise
        self.collar = self.foot+min(2.41,.56*self.rise)
        self.rim = self.collar+.34
        self.spine = round(self.gate.right+.20 if self.wicket else .665+.018*self.wealth,3)
        self.n = round((self.d+self.jet-STOCK)/(.762 if self.old else .686))
        self.ys = linspace(-self.jet+.09,self.d-.09,self.n)
        self.loft = int(.59*self.n)
        k = self.loft
        self.ys[k:k+2] = [(self.ys[k]+self.ys[k+1])/2+d for d in (-.475,.475)]
        self.support = (round(.32*self.n),round(.72*self.n))
        self.bays = sorted({0,self.n,*self.support,*[round(j*self.n/6) for j in (1,3,5)]})
        self.start,self.end = 3,3+ceil((2.92+.19)*self.n/(self.d+self.jet-STOCK))
        self.stair = (self.h-1.566,self.h-.612,self.ys[self.start]+.09,self.ys[self.end]-.09)
        self.hatch = (-1.368,-.505,self.ys[k]+.09,self.ys[k+1]-.09)
        self.frames = {}
        self.openings = {}
        self.set_out(rng)

    def local(self,point):
        return tuple(sum((p-q)*v for p,q,v in zip(point,self.origin,d)) for d in (self.u,self.v))

    def world(self,x,y):
        return tuple(p+x*u+y*v for p,u,v in zip(self.origin,self.u,self.v))

    def roof_slope(self,i):
        return (self.rise-self.sag*sin(pi*i/self.n))/self.run

    def set_out(self,rng):
        # Оси косяков закреплены путём со двора. Остальные пролёты делят
        # свободную ширину. Отдельная случайная последовательность для жилья.
        drive = ([self.gate] if self.gate else [])+([] if self.wicket else [self.door])
        for k in (0,1):
            start,end = -self.h+.09,self.h-.09
            reserved = drive if not k else []
            def bays(a,b):
                count = max(1,round((b-a)/(rng.uniform(1.49,1.82) if self.old else rng.uniform(1.23,1.58))))
                steps = linspace(a,b,count)
                for j in range(1,count):
                    steps[j] += rng.uniform(-.118,.118)
                return steps
            grid = [start]
            for opening in reserved:
                if opening.left-.09-grid[-1]>1.e-6:
                    grid += bays(grid[-1],opening.left-.09)[1:]
                grid.append(opening.right+.09)
            grid += bays(grid[-1],end)[1:]
            if min(b-a for a,b in zip(grid,grid[1:]))<.185:
                raise ValueError((self.name,'недостаточно места между стойками',grid))
            for side in ('F','B'):
                self.frames[k,side] = grid
                by_bay = {}
                for opening in reserved:
                    i = next(i for i,x in enumerate(grid) if abs(x+.09-opening.left)<1.e-6)
                    by_bay[i] = opening
                candidates = [i for i in range(1,len(grid)-2) if i not in by_bay and grid[i+1]-grid[i]>.784]
                if not candidates or self.stone and not k:
                    candidates += [i for i in (0,len(grid)-2) if i not in by_bay and grid[i+1]-grid[i]>1.23]
                working = self.work if side=='F' else -self.work
                candidates.sort(key=lambda i:(int(grid[i]*working<0),-(grid[i+1]-grid[i]),i))
                count = 1+int(self.wealth>0 and (k or side=='F'))+int(k and self.wealth>1 and side=='F')
                for i in candidates[:count]:
                    # У большой лавки ниже подоконник, у кухни выше и уже.
                    shop = not k and side=='F' and self.row['trade'] in ('turner','spinner','joiner')
                    base = self.upper if k else 0
                    sill = base+(.845 if shop else .974 if side=='F' else 1.195)
                    top = base+(1.953 if k else 2.086)+rng.uniform(-.045,.049)
                    width = grid[i+1]-grid[i]-.18
                    if self.stone and not k:
                        width = min(width-.34,1.38 if shop else .815+.119*self.wealth)
                    by_bay[i] = Opening('Shop' if shop else 'Window',(grid[i]+grid[i+1])/2,
                                        width,sill,round(top,3))
                self.openings[k,side] = by_bay

    def row_for_city(self):
        return dict(id=self.id,asset='Frame'+self.name,scene=self.name,kind='house',
                    source='art/buergerhaeuser/Ochsengasse.blend',status='trial',
                    passport='art/haeuser/stadt.json',passport_id=self.id,
                    plot=self.row['plot'],street=self.row['street'],freeze=True)


if __name__=='__main__':
    for p in read():
        print(p.name,[round(t,3) for t in (p.first,p.upper,p.foot,p.ridge,p.jet,p.sag)],p.support,
              p.start,p.end,'grid',*[list(map(lambda x:round(x,3),p.frames[k,'F'])) for k in range(2)])
