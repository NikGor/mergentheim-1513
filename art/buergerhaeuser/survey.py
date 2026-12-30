"""Приёмка I. Измеряем тело со всеми вершинами, составляем список замечаний."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

from layout import read, HERE
from timber import assemble, box, staging, cuts
from measure import Solid, label

EPS = .00001


@dataclass
class Report:
    house: str
    members: int
    seats: int
    apertures: int
    stair_head: float
    faults: list


def audit(p,parts):
    bodies = [Solid(v) for v in parts]
    by_name = {label(s.p):s for s in bodies}
    if len(bodies)!=len(by_name):
        raise ValueError('Повторное имя заготовки')
    report = Report(p.name,len(bodies),0,0,0.,[])
    lo,hi = np.array([s.lo for s in bodies]),np.array([s.hi for s in bodies])
    def check(code,member,size):
        report.faults.append([code,member,round(float(size)*1000,1)])
    def collision(s,skip=0):
        hits = np.minimum(hi[skip:],s.hi)-np.maximum(lo[skip:],s.lo)
        for j in np.nonzero((hits>EPS).all(axis=1))[0]+skip:
            other = bodies[j]
            depth = s.penetration(other)
            if depth>EPS:
                yield label(other.p),depth
    for i,s in enumerate(bodies):
        for other,depth in collision(s,i+1):
            check('overlap',label(s.p)+' + '+other,depth)

    def seat(a,b,facing=2):
        """Совпадение опорных плоскостей и обе ширины перекрытия на пятке."""
        report.seats += 1
        left,right = by_name[a],by_name[b]
        bottom = left.lo[facing]
        top = right.hi[facing]
        flat = [i for i in range(3) if i!=facing]
        x = left.v[abs(left.v[:,facing]-bottom)<EPS][:,flat]
        y = right.v[abs(right.v[:,facing]-top)<EPS][:,flat]
        width = np.minimum(x.max(0),y.max(0))-np.maximum(x.min(0),y.min(0))
        if abs(bottom-top)>EPS:
            check('seat-gap',a+' / '+b,bottom-top)
        elif min(width)<.022:
            check('seat-width',a+' / '+b,min(width))

    for k in (0,1):
        g,deck = ('Upper/','Ties/') if k else ('Lower/','Floor/')
        if not (p.stone and not k):
            for side in ('F','B'):
                grid = p.frames[k,side]
                for i,x in enumerate(grid):
                    name = g+side+'Post'+str(i)
                    if i in (0,len(grid)-1):
                        on = g+'SideRail0_1_'+('-1' if i==0 else '1')
                    else:
                        index = 0 if k else sum(x>b for a,b in cuts(p))
                        on = g+side+'Rail0_1_'+str(index)
                    seat(name,on)
                    seat(g+side+'Rail1_0_0',name)
            for s in (-1,1):
                for i in range(1,len(p.bays)-1):
                    name = g+f'S{s}Post{i}'
                    seat(name,g+f'SideRail0_1_{s}')
                    seat(g+f'SideRail1_0_{s}',name)
        for j in p.support:
            seat(g+'King'+str(j),f'Floor/Beam{j}_0' if k else f'Footings/Pad{j}')
            seat(g+'Spine',g+'King'+str(j))
        for j,y in enumerate(p.ys):
            if not j and not k:
                continue
            for s in (-1,1):
                end = int(not k and s>0 and p.start<j<p.end)
                key = deck+f'Beam{j}_{end}'
                if k and j in (0,p.n):
                    support = g+('F' if not j else 'B')+'Rail1_1_0'
                elif not k and p.stone:
                    support = 'Lower/BPier'+str(len(p.openings[0,'B']) if s>0 else 0) if j==p.n else 'Lower/Side'+str(s)
                else:
                    support = g+f'SideRail1_1_{s}'
                seat(key,support)
                if k:
                    seat('Roof/'+f'Leg{s}_{j}',key)
        if not k:
            for i in range(len(p.frames[1,'F'])):
                item = f'Floor/Jet{2*i}'
                seat('Upper/FRail0_0_0',item)
                seat('Floor/Beam1_0',item,1)
        for m in (0,1):
            a,b = (p.loft,p.loft+1) if k else (p.start,p.end)
            seat(deck+f'Header{m}',deck+f'Beam{a}_0',1)
            seat(deck+f'Beam{b}_0',deck+f'Header{m}',1)
    for j in p.support:
        seat('Roof/Plate',f'Roof/Stool{j}')
        seat(f'Roof/Stool{j}',f'Ties/Beam{j}_0')
    for j in range(1,p.n):
        seat(f'Roof/Collar{j}','Roof/Plate')
    for j in (0,p.n):
        for s in (-1,1):
            seat(f'Gables/Post{j}_{s}',f'Ties/Beam{j}_0')
            seat(f'Roof/Collar{j}',f'Gables/Post{j}_{s}')

    def gauge(tag,x0,x1,y0,y1,z0,z1):
        report.apertures += 1
        g = Solid(box('Gauge',tag,x0,x1,y0,y1,z0,z1))
        for target,d in collision(g):
            check('blocked',tag+' / '+target,d)
    for (k,side),opening in p.openings.items():
        a = -p.jet*k if side=='F' else p.d-.33
        for i,o in opening.items():
            gauge(f'{side}{k}_{o.kind}{i}',o.left,o.right,a,a+.33,o.bottom,o.top)
    gauge('Walk',p.door.left,p.door.right,-p.jet-.05,p.d+.05,p.door.bottom+.001,2.0)
    if p.gate:
        x0,x1 = p.line
        w = p.drive['width']/2
        # Конверт всего прямого отрезка чуть шире наклонной полосы.
        gauge('Cart',min(x0,x1)-w,max(x0,x1)+w,-p.jet-.03,p.d+.03,.01,2.40)
    for name in ('Floor','Ties'):
        l,r,a,b = p.stair if name=='Floor' else p.hatch
        bottom,top = (p.first,p.upper) if name=='Floor' else (p.second,p.foot)
        report.apertures += 1
        hole = Solid(box('Gauge','Hole',l,r,a,b,bottom,top))
        for target,depth in collision(hole):
            if not target.startswith('Access/'):
                check('hatch',name+' / '+target,depth)
    head = []
    for key,item in by_name.items():
        if not key.startswith('Access/Tread'):
            continue
        overlap = np.minimum(hi[:,:2],item.hi[:2])-np.maximum(lo[:,:2],item.lo[:2])
        above = (lo[:,2]>item.hi[2]+EPS)&(overlap>EPS).all(1)
        clear = min(lo[above,2],default=p.second)-item.hi[2]
        head.append(clear)
        if clear<1.90:
            check('headroom',key,clear-1.90)
    report.stair_head = round(float(min(head)),3)
    return report


def packets(plans):
    """Побайтовый результат генератора. Имя и метаданные сеанса Blender сюда не входят."""
    return json.dumps([dict(id=p.id,seed=p.row['seed'],edits=p.edits,
                            parts=[asdict(v) for v in assemble(p)],
                            staging=[asdict(v) for v in staging(p)] if p.name=='Store' else [])
                       for p in plans],ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()


def known(reports):
    expected = json.loads((HERE/'findings.json').read_text())
    actual = {r.house:r.faults for r in reports if r.faults}
    if expected!=actual:
        raise ValueError('Изменились замечания первой приёмки. Проверь каждую пару заново.')


def describe(reports):
    for r in reports:
        print(r.house,r.members,'опор',r.seats,'проёмов',r.apertures,'над лестницей',r.stair_head,'замечаний',len(r.faults))
        for issue in r.faults:
            print(' ',*issue)
    print('Всего',*[sum(getattr(r,k) for r in reports) for k in ('members','seats','apertures')])
    print('Остались замечания',sum(len(r.faults) for r in reports))


if __name__=='__main__':
    plans = read()
    reports = [audit(p,list(assemble(p))) for p in plans]
    describe(reports)
    if len(sys.argv)>1:
        target = Path(sys.argv[1])
        target.mkdir(exist_ok=True)
        packet = packets(plans)
        print('SHA256',sha256(packet).hexdigest())
        (target/'geometry.json').write_bytes(packet)
        (target/'trial.json').write_text(json.dumps([p.row_for_city() for p in plans],indent=2)+'\n')
        (target/'report.json').write_text(json.dumps([asdict(r) for r in reports],indent=2)+'\n')
        known(reports)
