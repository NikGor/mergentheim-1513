"""Экспорт двух ворот с реальными соседями во внешний проверочный проект."""
import sys,json
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import prepare, read
w=Path(sys.argv[1]).resolve()
assert not w.is_relative_to(root)
out=w/'city'
out.mkdir(exist_ok=True)
rows=read(w/'pair.json')
assert all(r in read(root/'art/stadtbefestigung/placement.json') for r in rows)
fixtures={r['source']:w/Path(r['source']).name for r in rows}
rows+=[r for r in read(root/'art/bruecken/city.json') if r['asset'] in ('ObererSteg','Burggassensteg')]
road=read(root/'art/strassen/upper.json')
rows.append(road)
distance='--distance' in sys.argv
if distance:
    rows=[r for r in rows if r.get('source','').endswith('Burggassentor.blend')
          or r['asset']=='Burggassensteg']
result=prepare(root/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
assert len(result['items'])==(5 if distance else 10)

# Действительные обрезки серой стены и земли вместе с четырьмя подходами.
from stadtaufbau.assemble import Model,write_patch
base=Model(root/'game/assets/stadt.glb')
if distance:
    result['patches']['SM_Boden_Stadt']=write_patch(out/'SM_Boden_Stadt.dat',base.triangles('SM_Boden_Stadt'))
for i in (('08',) if distance else ('06','08')):
    for side in 'AB':
        name='SM_Rampe_Steg_'+i+'_'+side
        result['patches'][name]=write_patch(out/(name+'.dat'),base.triangles(name))
from plan import read_plan
road=next(e['subs'][0][0] for e in read_plan()['L30'] if e['id']=='weg-so')
views=[]
floors=[base.floor(k) for k in ('SM_Boden_Stadt','SM_Boden_Nah')]
for dist in (60,120,250):
    for l,r in zip(road,road[1:]):
        if np.linalg.norm(np.subtract(r,road[0]))<dist: continue
        a=np.subtract(l,road[0])
        b=np.subtract(r,l)
        t=max(np.roots([b@b,2*a@b,a@a-dist**2]))
        assert 0<=t<=1
        pt=l+b*t
        for floor in floors:
            try: h=floor.height(pt)
            except ValueError: continue
            views.append([float(pt[0]),h+1.65,float(pt[1])])
            break
        break
assert len(views)==3
result['road']=views
(out/'rows.json').write_text(json.dumps(result,indent=2))
# UV разрывает буфер вершин по швам. На одном горбе все копии вершины
# должны иметь одну нормаль. Лента из Ashlar сохраняет отдельное ребро.
gate=Model(out/'gate_east.glb')
boss,=[p for p in gate.batches('SM_Burggassentor_LOD0')
       if gate.data['materials'][p['material']]['name']=='MAT_Boss']
pos,norm=[gate.array(boss['attributes'][key]) for key in ('POSITION','NORMAL')]
_,first,idx=np.unique(pos,axis=0,return_index=True,return_inverse=True)
delta=np.linalg.norm(norm-norm[first][idx.ravel()],axis=1)
assert np.allclose(np.linalg.norm(norm,axis=1),1.,atol=.0001)
assert delta.max()<.002, 'Потеряны общие нормали скатов'
assert (np.max(abs(norm),axis=1)<.999).any(), 'Нет наклона скатов'
print('Boss',len(first),'вершин, расхождение нормалей',delta.max())
for level in (1,2):
    field,=[p for p in gate.batches('SM_Burggassentor_LOD'+str(level))
            if gate.data['materials'][p['material']]['name']=='MAT_Rustica']
    xyz,uv,normals=[gate.array(field['attributes'][k]) for k in ('POSITION','TEXCOORD_0','NORMAL')]
    x,h,z=xyz.T
    nx,_,nz=normals.T
    expected=np.select([nz<-.999,nx<-.999,nz>.999,nx>.999],
                       [3.4-x,15.8+z,19.2+x,22.6-z],default=np.inf)
    # Экспорт glTF разворачивает вторую ось относительно 1.
    error=max(abs(uv[:,0]-expected).max(),abs(uv[:,1]-(16.6-h)).max())
    assert error<.0001, (level,error)
    print('Rustica',level,'смещение в метрах',error)
print('PASS',len(rows))
