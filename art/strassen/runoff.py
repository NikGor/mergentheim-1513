"""Сток по сохранённому остову. Два шага сетки, спуск D8 без заполнения ям."""
from pathlib import Path
import numpy as np
from math import hypot

CACHE=Path.home()/'.cache/hohenlohe1380/work/strassen'


def load(mm):
    with np.load(CACHE/f'grid_{mm}.npz') as data:
        xs,zs,h,g,role,codes=[data[k] for k in ('xs','zs','h','g','role','codes')]
    return xs,zs,h,g,role,dict(zip(codes,range(len(codes))))


def trace(h):
    rows,cols=h.shape
    head=np.arange(h.size,dtype=np.int32).reshape(h.shape)
    best=np.zeros_like(h)
    for dz,dx in [(0,1),(-1,0),(0,-1),(1,0),(-1,1),(1,1),(1,-1),(-1,-1)]:
        other=np.roll(h,(-dz,-dx),axis=(0,1))
        if dz:
            other[-1 if dz==1 else 0,:]=np.nan
        if dx:
            other[:,-1 if dx==1 else 0]=np.nan
        slope=(h-other)/hypot(dx,dz)
        mask=slope>best+1e-6
        best[mask]=slope[mask]
        head[mask]=np.flatnonzero(mask)+(dz*cols+dx)
    head=head.ravel()
    for _ in range(25):
        jump=head[head]
        if np.array_equal(head,jump):
            return head.reshape(h.shape)
        head=jump
    raise AssertionError('цикл в графе стока')


def stats(mm,verbose=False):
    x,z,h,g,role,ids=load(mm)
    step=mm/1000
    valid=role>0
    clean=(role==ids['Bed'])|(role==ids['Cheek'])
    # Зафиксировать первое попадание на открытое дно ручья.
    # Щека не считается дном и исследуется отдельно.
    draining=h.copy()
    bed=role==ids['Bed']
    draining[bed]=-5.
    targets=trace(draining)
    r,c=np.divmod(targets,len(x))
    end=role.ravel()[targets]
    outlets=(r==0)&(end==ids['Rill'])
    observed=valid&~clean
    threshold=end==ids['Sill']
    house=(end==ids['Approach'])|threshold
    contamination=end==ids['Bed']
    bank=end==ids['Cheek']
    stuck=~(outlets|contamination|bank|house)
    print(f'D8 {mm} mm, valid {valid.sum()}, rain {observed.sum()}, clean {clean.sum()}, area {valid.sum()*step**2:.3f}')
    for name,source in [('all',observed),('without boards',observed&(role!=ids['Board'])),
                        ('lane',observed&(x[None,:]<-21.1)),('boards',role==ids['Board']),
                        ('sills',role==ids['Sill']),('from rills',role==ids['Rill'])]:
        if not verbose and name not in ('all','boards'):
            continue
        print(name,int(source.sum()),'to rills, beds, cheeks, doors, stuck',*[int((source&m).sum()) for m in (outlets,contamination,bank,house,stuck)])
    for name,mask in [('out',outlets),('standing',stuck),('to channel',contamination),
                      ('near door',house),('on cheek',bank)]:
        hits=targets[observed&mask]
        if not len(hits):
            continue
        nodes,count=np.unique(hits,return_counts=True)
        print(name,len(nodes),'sinks',end=' ')
        for k in np.argsort(count)[::-1][:(7 if verbose else 3)]:
            j,i=divmod(nodes[k],len(x))
            print(f'({x[i]:.3f},{z[j]:.3f},{h[j,i]:.4f})={count[k]}',end=' ')
        print()
    # Отклонения от земли. Сомнительные внутренние поверхности означают луч на стыке.
    print('exposed internal', {k:int((role==ids[k]).sum()) for k in ('Soil','Bedding')})
    delta=h-g
    rim=valid.copy()
    rim[1:-1,1:-1]=valid[1:-1,1:-1]&~(valid[2:,1:-1]&valid[:-2,1:-1]&valid[1:-1,2:]&valid[1:-1,:-2])
    for name,m in [('surface',observed),('rim',rim),('rim excl open bed and doors',rim&observed&(role!=ids['Sill'])),
                   ('bed',bed)]:
        v=np.where(m,delta,np.nan)
        print(name,'samples, ground above>1cm, below>1cm',int(m.sum()),int((v<-.01).sum()),int((v>.01).sum()),end=' ')
        for func in (np.nanargmin,np.nanargmax):
            j,i=divmod(func(v),len(x))
            print(f'{v[j,i]:+.4f} at ({x[i]:.3f},{z[j]:.3f})',end=' ')
        print()
    street=observed&~np.isin(role,[ids[k] for k in ('Sill','Approach','Board')])
    apron=role==ids['Approach']
    print('street to door, apron, bed',*[int((street&(end==ids[k])).sum()) for k in ('Sill','Approach','Bed')])
    print('apron to itself',int((apron&(end==ids['Approach'])).sum()),'of',int(apron.sum()))
    print('to ruts',int((street&(end==ids['Track'])).sum()))
    assert not np.any(street&(house|contamination))
    # Предельная оценка. D8 перепрыгивает с последней ячейки настила на дно
    # даже против уклона доски. Для каждой такой ячейки проверяем уклон
    # соседней пары к кромке и длину пути до грязного лотка поперёк настила.
    plank=role==ids['Board']
    abrupt=plank&contamination
    near=np.zeros_like(bed)
    for dz in (-1,1):
        for dx in (-1,0,1):
            near|=np.roll(bed,(dz,dx),axis=(0,1))
    print('deck raw to bed, further than one cell',int(abrupt.sum()),int((abrupt&~near).sum()))
    # Поперечные линии с обоих гребней на обоих берегах. Измеряем по COL
    # отдельно от D8, без переноса воды прыжком через свободный край.
    for axis in (-16.,7.6):
        lines=np.flatnonzero(plank[:,np.argmin(abs(x-axis))])
        for sign in (-1,1):
            d=(x-axis)*sign
            ids_x=np.flatnonzero((d>0)&(d<.48+step))
            if sign<0:
                ids_x=ids_x[::-1]
            run=h[np.ix_(lines,ids_x)]
            side_out=np.diff(run,axis=1)
            assert np.max(side_out)<0
            print('deck to bank',axis,sign,'lines',len(lines),'min drop mm',round(float((run[:,0]-run[:,-1]).min())*1000,2))
    assert not np.any(observed&~(outlets|contamination|bank|house|stuck))
    return observed,outlets,contamination,bank,house,stuck


def exposed_aprons(mm):
    """Исключить пятна коробок как сплошную преграду и источник дождя."""
    import json
    import shapely as geo
    x,z,h,_,role,ids=load(mm)
    outlines=json.loads((CACHE/'houses.json').read_text())
    houses=geo.union_all([geo.Polygon(q['outline']) for q in outlines])
    geo.prepare(houses)
    exposed=~geo.contains_xy(houses,x[None,:],z[:,None])
    apron=exposed&(role==ids['Approach'])
    h[~exposed]=np.nan
    h[role==ids['Bed']]=-5.
    dest=role.ravel()[trace(h)]
    print('open apron',int(apron.sum()),'to rills, beds, sills, apron',
          *[int((apron&(dest==ids[k])).sum()) for k in ('Rill','Bed','Sill','Approach')])
    assert not np.any(apron&np.isin(dest,[ids['Bed'],ids['Sill']]))
    return exposed


def pond_depth(mm, exposed=None):
    """Минимальный подпор до одного из трёх лотков. Русла и настил отделены."""
    from heapq import heappush,heappop
    from collections import deque
    x,z,h,_,role,ids=load(mm)
    mask=(role>0)&~np.isin(role,[ids[k] for k in ('Bed','Board','Cheek','Sill')])
    if exposed is not None:
        mask&=exposed
    cols=len(x)+2
    delta=(-1,1,-cols,cols,cols+1,cols-1,-cols-1,-cols+1)
    raw=np.pad(h,1,constant_values=np.nan).ravel()
    height=raw.copy()
    visited=bytearray((~np.pad(mask,1)).tobytes())
    frontier=[]
    basin=deque()
    for col in np.flatnonzero(role[0]==ids['Rill']):
        i=cols+int(col)+1
        visited[i]=1
        heappush(frontier,(height[i],i))
    while frontier or basin:
        rim,p=basin.popleft() if basin else heappop(frontier)
        for offset in delta:
            n=p+offset
            if visited[n]:
                continue
            visited[n]=1
            if height[n]<=rim:
                height[n]=rim
                basin.append((rim,n))
            else:
                heappush(frontier,(height[n],n))
    depth=(height-raw).reshape(len(z)+2,-1)[1:-1,1:-1]
    unreachable=visited.count(0)
    print(f'spill {mm} mm, exposed {exposed is not None}, unreachable {unreachable}')
    assert unreachable==0
    for name,m in [('road core',mask&(role!=ids['Approach'])),('lane',mask&(x[None,:]<-21.1)),('mouth',mask&(x[None,:]>=-21.1)&(x[None,:]<-17.5)),
                   ('other',mask&(x[None,:]>=-17.5)),('approach',mask&(role==ids['Approach']))]:
        y=np.where(m,depth,np.nan)
        j,i=divmod(np.nanargmax(y),len(x))
        print(name,'peak mm',round(float(y[j,i])*1000,3),f'at {x[i]:.3f},{z[j]:.3f}',
              'area > 1/2/5/10mm',*[round(float((y>level/1000).sum())*(mm/1000)**2,4) for level in (1,2,5,10)])
    return depth


if __name__=='__main__':
    for step in (50,25):
        stats(step,True)
        pond_depth(step)
        pond_depth(step,exposed_aprons(step))
