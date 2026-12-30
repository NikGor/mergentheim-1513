"""Дождь по треугольникам экспортированной коллизии на двух шагах сетки."""
import numpy as np
from ochsen import WORK, HERE, A, B, axis, Model, json
from runoff import trace
from collections import deque
from heapq import heappop, heappush


def spill(grid, road, outlet):
    """Минимальный подпор до восточного выхода по восьми соседям."""
    cols = grid.shape[1]+2
    raw = np.pad(grid,1,constant_values=np.nan).ravel()
    seen = bytearray((~np.pad(road,1)).tobytes())
    steps = (-cols-1,-cols,-cols+1,1,cols+1,cols,cols-1,-1)
    queue = []
    pool = deque()
    peak = 0.
    for j in np.flatnonzero(outlet):
        i = (int(j)+1)*cols+cols-2
        seen[i] = 1
        heappush(queue,(raw[i],i))
    while queue or pool:
        h,i = pool.popleft() if pool else heappop(queue)
        for step in steps:
            j = i+step
            if seen[j]:
                continue
            seen[j] = 1
            if raw[j] <= h:
                peak = max(peak,h-raw[j])
                pool.append((h,j))
            else:
                heappush(queue,(raw[j],j))
    assert seen.count(0)==0
    return peak


def rain(layer, sills, mm):
    step = mm/1000
    x = np.linspace(A,B,round((B-A)/step)+1)
    z = np.arange(axis(A)-7,axis(B)+7,step)
    grid = np.full((len(z),len(x)),np.nan,dtype=np.float32)
    for tri in layer.triangles:
        a,b,c = tri
        i,j = np.searchsorted(x,[min(tri[:,0])-1e-5,max(tri[:,0])+1e-5])
        k,l = np.searchsorted(z,[min(tri[:,2])-1e-5,max(tri[:,2])+1e-5])
        if i==j or k==l:
            continue
        dx,dz = x[None,i:j]-a[0],z[k:l,None]-a[2]
        u,v = b-a,c-a
        det = u[0]*v[2]-v[0]*u[2]
        w = (dx*v[2]-dz*v[0])/det
        t = (dz*u[0]-dx*u[2])/det
        inside = (w>=-1e-6)&(t>=-1e-6)&(w+t<=1.000001)
        grid[k:l,i:j][inside] = (a[1]+w*u[1]+t*v[1])[inside]
    d = z[:,None]-axis(x)
    road = np.abs(d)<2.05
    assert np.isfinite(grid[road]).all()
    head = trace(grid)
    sill = np.zeros_like(road)
    for u,v,h in sills:
        i,j = np.searchsorted(x,[u-.28,u+.28])
        k,l = np.searchsorted(z,[v-.28,v+.28])
        sill[k:l,i:j] = True
    ends = head[road]
    hits = sill.ravel()[ends].sum()
    print('D8',mm,'mm',road.sum(),'core, at door',hits,'east',sum(ends%len(x)==len(x)-1))
    assert hits==0
    peak = spill(grid,road,abs(d[:,-1]+1.82)<.18)
    print("core spill mm",peak*1000)
    assert peak<.02
    trough = np.nanmin(np.where(abs(d+1.82)<.31,grid,np.nan),axis=0)
    depth = np.maximum.accumulate(trough[::-1])[::-1]-trough
    print('gutter drop, max backwater mm',1000*(trough[0]-trough[-1]),1000*depth.max())
    assert trough[-1]<trough[0] and depth.max()<.01


if __name__=='__main__':
    row = json.loads((HERE/'ochsen.json').read_text())[0]
    floor = Model(WORK/'proj/assets/city/ochsengasse.glb').floor('COL_Ochsengasse')
    for mm in [50,25]:
        rain(floor,row['sills'],mm)
