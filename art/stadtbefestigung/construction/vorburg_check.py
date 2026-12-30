"""Burggassentor вместе с обеими улицами, тремя пряслами и целой переправой."""
import json
from pathlib import Path
import shutil
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import prepare, read, Model
from export_to_game import export
from roof_rays import check
from gate_plan import site

w=Path(sys.argv[1]).resolve()
assert not w.is_relative_to(ROOT)
out=w/'project'
out.mkdir(exist_ok=True)
rows=[r for r in read(HERE.parent/'placement.json') if r['asset'].startswith('Burg')]
assert rows==read(w/'east.json')
rows.extend(read(w/'vorburg.json'))
fixtures={r['source']:w/Path(r['source']).name for r in rows}
for name in ['burg','weikersheim']:
    road=read(ROOT/'art/strassen'/name/'city.json')[0]
    assert road['kind']=='street'
    rows.append(road)
for row in rows:
    # Повторный осмотр в том же стенде. Улицы и неизменённые части можно не экспортировать.
    key=row['id']
    glb=out/(key+'.glb')
    if key=='burggassentor_steg':continue
    if row['kind']=='street' and '--roads' in sys.argv:
        package=Path(sys.argv[sys.argv.index('--roads')+1])
        fixture=package/glb.name
    elif '--bridge' in sys.argv or ('--gate' in sys.argv and row['kind']=='street'):
        fixture=glb.replace(w/glb.name)
    else:continue
    row.pop('blend',None)
    row['source']=glb.name
    fixtures[glb.name]=fixture
result=prepare(ROOT/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
assert len(result['items'])==7
for key in ('gate_east','burggassentor_steg'):
    model=Model(out/(key+'.glb'))
    name=next(r['asset'] for r in rows if r['id']==key)
    for lod in range(3):
        n,hits=check(model,f'SM_{name}_LOD{lod}',.03)
        print(name,lod,'rays',n,'above roof',hits,flush=True)
        assert n>8000 and not hits,(name,lod,hits)
result['patches']={k:v for k,v in result['patches'].items() if k=='SM_Boden_Stadt'}
assert result['patches']
local,(a,b)=site('B')
# Ось до порога идёт через точку Kapuziner 210,36.46, после домика выходит на weg-so.
p,q=local([(210,36.46),(256,91.5)])
ys=np.arange(-10.,51.001,.025)
t=np.clip((ys-34.4)/(q[1]-34.4),0.,1.)
result['axis']=(np.interp(ys,[p[1],0.,a[1],b[1]],[p[0],0.,a[0],b[0]])+
                (q[0]-b[0])*t*t*(3.-2.*t)).tolist()
(out/'rows.json').write_text(json.dumps(result,indent=2))
for name in ('delivery.gd','torzwinger.gd','vorburg.gd'):
    shutil.copy(HERE/name,out)
if '--reference' in sys.argv:
    ref=next(r for r in read(ROOT/'art/buergerhaeuser/ochsengasse_13/variants.json') if r['id']=='o13_detail')
    export(ROOT/ref['source'],out/'o13.glb',
           dict(asset=ref['asset'],scene=ref['scene'],kind=ref['kind'],freeze=True,city=True,
                anchors=ref['anchors'],frame=1))
print('PASS',len(rows))
