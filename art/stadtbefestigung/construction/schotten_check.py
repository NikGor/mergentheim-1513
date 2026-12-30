"""Сборка копии с реальным соседним пряслом Mühlwehrtor и рельефом."""
import sys,json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import read,prepare,Model,write_patch
w=Path(sys.argv[1]).resolve()
assert not w.is_relative_to(root)
out=w/'city'
out.mkdir(exist_ok=True)
rows=read(w/'schotten.json')
rows.extend(r for r in read(root/'art/stadtbefestigung/west.json') if r['id']=='curtain_west_north')
result=prepare(root/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},
               {rows[0]['source']:w/'Schottenthurm.blend'})
assert len(result['items'])==3
base=Model(root/'game/assets/stadt.glb')
ground=base.floor('SM_Boden_Stadt')
result['patches']['SM_Boden_Stadt']=write_patch(out/'SM_Boden_Stadt.dat',base.triangles('SM_Boden_Stadt'))
lanes=read(root/'art/stadtmodell/lanes.json')['streets']
# Привязка улицы под ходом и обоих глаз из листа формы.
result['lane']=[[x,ground.height([x,z]),z] for x,z in lanes["14"] if -46<z<-3]
result['views']=[[x,ground.height([x,z])+1.65,z] for x,z in [(-220.465223,-45.215504),(-222.608579,2.043377)]]
(out/'rows.json').write_text(json.dumps(result,indent=2))
print('PASS',len(rows))

# Положение торцов, опора под центром и двумя краями капсулы в каждом стыке.
from stadtaufbau.geometry import axes, Surface, unit
walls={r['asset']:r for r in result['items'] if r['kind']=='wall'}
for left,right in [("WestNord","SchottenNord")]:
    last,first=walls[left],walls[right]
    line=np.array(last['stations'])
    q=line[-1,:2]
    assert np.linalg.norm(q-np.array(first['stations'][0][:2]))<.001
    cut=unit(last['cuts'][-1])
    limit=0.
    for prefix,suffix in [('COL_',''),('SM_','_LOD0'),('SM_','_LOD1')]:
        sets=[]
        for row in (last,first):
            m=Model(out/(row['id']+'.glb'))
            tri=np.concatenate([v[f] for v,_,f in m.triangles(prefix+row['asset']+suffix)]).astype(float)
            tri[:,:,[0,2]]=tri[:,:,[0,2]]@axes(row['front']).T
            tri+=np.array(row['origin'])[[0,2,1]]
            z=tri[:,:,1].mean(1)-line[-1,2]
            sets.append(Surface(tri[(z>4.33)&(z<4.8)]))
        for d in (-.6,-.29,.02):
            # Каждый из двух настилов доходит до общей плоскости.
            h,k=[surface.height(q+cut*d,.0004) for surface in sets]
            limit=max(limit,abs(h-k))
            assert abs(h-k)<.01,(left,right,d,h,k)
    print('Стык',left,right,round(limit*1000,3),'мм')

# Вместо сохранённой серой башни проверяем реальные границы после сдвига.
from shapely.geometry import LineString, MultiPoint, Point
from eight_check import check
center,lane,houses,axis=check()
row=next(r for r in result['items'] if r['asset']=='Tower08')
tower=Model(out/'tower_08.glb')
xyz=tower.points('SM_Tower08_LOD0')
def polygon(v):
    return MultiPoint(v[:,[0,2]]@axes(row['front']).T+np.array(row['origin'])[:2]).convex_hull
foot=polygon(xyz[xyz[:,1]<2.])
col=polygon(tower.points('COL_Tower08'))
pos=Point(np.array(row['origin'])[:2]-2*np.array(row['front']))
wall=LineString(axis)
print('Сдвиг, центр до оси, зазор до внешнего лица стены',center.distance(pos),wall.distance(pos),2.6+xyz[:,2].min()+2.)
assert abs(center.distance(pos)-1.)<.001 and abs(wall.distance(pos)-1.8)<.001
assert abs(xyz[:,1].max()-14)<.001
assert xyz[:,2].min()>-4.60
for p in (foot,col):
    gap=min(p.distance(h) for h in houses)
    print('До дома, до улицы',gap,p.distance(lane))
    assert gap>=3.5 and p.distance(lane)>1.75
