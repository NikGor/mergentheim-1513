"""Проверка игровых GLB сверху. Аргументы как у westzug_check после его запуска."""
from pathlib import Path
import sys
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import Model,read

def project(v,floor,step,origin):
    """Барицентрическая высота пересечения каждого вертикального луча."""
    xy=(v[:,[0,2]]-origin)/step
    (a,c),(b,d)=xy[1:]-xy[0]
    det=a*d-b*c
    if abs(det)<1.e-7:return
    i,j=np.ceil(xy.min(0)).astype(int)
    k,l=np.floor(xy.max(0)).astype(int)+1
    i,j=max(0,i),max(0,j)
    k,l=min(floor.shape[0],k),min(floor.shape[1],l)
    if i>=k or j>=l:return
    x=np.arange(i,k)[:,None]-xy[0,0]
    z=np.arange(j,l)-xy[0,1]
    u=(x*d-z*b)/det
    t=(z*a-x*c)/det
    h=v[0,1]+(v[1,1]-v[0,1])*u+(v[2,1]-v[0,1])*t
    patch=floor[i:k,j:l]
    np.maximum(patch,h,out=patch,where=(u>=0)&(t>=0)&(t+u<=1))

def check(model,name,step,*,tile_base=None):
    batches={}
    for part, (v,_,f) in zip(model.batches(name),model.triangles(name)):
        mat=model.data['materials'][part['material']]['name']
        batches.setdefault(mat,[]).append(v[f])
    if 'MAT_Tile' not in batches:return 0,{}
    tile=np.concatenate(batches.pop('MAT_Tile')).astype(float)
    if tile_base is not None:
        # Низкие отдельные стопы и бой у печи сделаны из той же черепицы.
        goods=tile[:,:,1].max(1)<tile_base
        if goods.any():batches['MAT_Tile stock']=[tile[goods]]
        tile=tile[~goods]
        if not len(tile):return 0,{}
    low=tile[:,:,1].min()
    xy=tile[:,:,[0,2]].reshape(-1,2)
    origin=xy.min(0)-step*.61
    size=np.ceil((xy.max(0)-origin)/step).astype(int)+1
    roof=np.full(size,-np.inf)
    for tri in tile:project(tri,roof,step,origin)
    hits={}
    for mat,groups in batches.items():
        others=np.concatenate(groups).astype(float)
        others=others[others[:,:,1].max(1)>low]
        if not len(others):continue
        layer=np.full(size,-np.inf)
        for tri in others:
            # Детали у свеса могут выступать за прямоугольник карты.
            project(tri,layer,step,origin)
        bad=np.isfinite(roof)&(layer>roof+.0005)
        if bad.any():
            q=np.argwhere(bad)
            delta=layer[bad]-roof[bad]
            tip=origin+step*q[delta.argmax()]
            hits[mat]=(len(q),round(float(delta.max()),4),tip.round(3).tolist())
    return int(np.isfinite(roof).sum()),hits

if __name__=='__main__':
    w,city=map(Path,sys.argv[1:3])
    items={r['id']:dict(r,file=str(city/(r['id']+'.glb'))) for r in read(city/'manifest.json')['items']}
    items.update({r['id']:r for r in read(w/'city/rows.json')['items']})
    for key,row in sorted(items.items()):
        if not key.startswith(('tower_','curtain_')):continue
        model=Model(Path(row['file']))
        for lod in range(3):
            name='SM_'+row['asset']+'_LOD'+str(lod)
            count,bad=check(model,name,.02 if key.startswith('tower') else .035)
            print(name,count,bad,flush=True)
