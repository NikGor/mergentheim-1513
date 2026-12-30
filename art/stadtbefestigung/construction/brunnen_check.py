"""Два аргумента — рабочая папка и assets/city выпуска с тремя домами рынка."""
from pathlib import Path
import sys,json
import numpy as np
from shapely import polygons,union_all
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root/'tools'),str(root/'art/strassen'),str(root)]
from stadtaufbau.assemble import prepare,read,Model
from clearance import pose
w,city=[Path(s).resolve() for s in sys.argv[1:]]
assert not w.is_relative_to(root)
out=w/'city'
out.mkdir(exist_ok=True)
if not (out/'marktplatz.glb').exists():
    prepare(root/'game',out,read(root/'art/strassen/markt/city.json'),{'items':[]},{})
row,=read(w/'brunnen.json')
result=prepare(root/'game',out,[dict(row,status='accepted')],{'items':[]},{row['source']:w/'Marktbrunnen.blend'})
assert result['items'][0]['replaces']==['SM_well_06']
model=Model(out/'well_06.glb')
ground=Model(out/'marktplatz.glb').floor('COL_Marktplatz')
x,z,h=row['origin']
assert abs(ground.height([x,z])-h)<.001
parts=[]
for key in ['COL_Marktbrunnen','SM_Marktbrunnen_LOD0']:
    tri=np.concatenate([v[f] for v,_,f in model.triangles(key)])
    # Низкий желоб в стороне от пути, для проверки воза учитывается и он.
    parts.append(union_all(polygons(tri[:,:,[0,2]]+[x,z])))
    print(key,np.round(tri.min((0,1)),4),np.round(tri.max((0,1)),4))
p,q=np.array([[22.,-7.36],[8.,-9.08]])
yaw=np.arctan2(*(q-p)[::-1])
path=np.linspace(p,q,int(np.ceil(np.linalg.norm(q-p)*20))+1)
boxes=[]
for a in path:
    hulls,_=pose(a,yaw,0)
    for box in hulls[:2]:
        side=(box[3]-box[0])*.5
        d=side*(1.2/np.linalg.norm(side)-1)
        box[:]=np.array(box)+[-d,-d,d,d]
    boxes.extend(hulls)
cover=union_all(polygons(boxes))
print(len(path),'положений воза, зазоры COL и LOD0',*[round(cover.distance(s),4) for s in parts])
assert all(cover.disjoint(s) for s in parts)
well=next(r for r in read(root/'art/geraete/placement.json')['items'] if r['id']=='gear_well')
assert [p['place'] for p in well['points']]==[f'well_{i:02}' for i in range(1,10) if i!=6]
items=[r for r in read(city/'manifest.json')['items'] if r['asset'] in ('Rathaus','Tuchhaus','Gewuerz','Well')]
assert len(items)==4
for r in items:r['file']=str(city/(r['id']+'.glb'))
items+=result['items']
items[-1]['file']=str(out/'well_06.glb')
(out/'well.json').write_text(json.dumps(items))
