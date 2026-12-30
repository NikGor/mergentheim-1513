"""Проверка двора через настоящий сборщик. На диск пишется только отдельный стенд."""
import json
from pathlib import Path
import sys
import shutil
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import prepare, read, Model
from export_to_game import export
from gate_plan import axis
from roof_rays import check

w=Path(sys.argv[1]).resolve()
assert not w.is_relative_to(ROOT)
out=w/'project'
out.mkdir(exist_ok=True)
rows=[r for r in read(HERE.parent/'placement.json') if r['asset'] in ('OberesTor','OberOst','OberWest')]
assert rows==read(w/'pair.json')
rows.extend(read(w/'torzwinger.json'))
road=read(ROOT/'art/strassen/upper.json')
rows.append(road)
fixtures={r['source']:w/Path(r['source']).name for r in rows if 'source' in r}
if '--yard' in sys.argv:
    for r in rows:
        if r['id']=='oberes_tor_steg':continue
        glb=out/(r['id']+'.glb')
        # Один .blend содержит три ассета. Для повтора с готовыми GLB нужны разные ключи.
        r.pop('blend',None)
        r['source']=glb.name
        fixtures[r['source']]=w/glb.name
        shutil.copy(glb,w/glb.name)
result=prepare(ROOT/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
assert len(result['items'])==5
for key in ('gate_south','oberes_tor_steg'):
    model=Model(out/(key+'.glb'))
    name=next(r['asset'] for r in rows if r['id']==key)
    for lod in range(3):
        n,hits=check(model,f'SM_{name}_LOD{lod}',.03)
        print(name,lod,'rays',n,'above roof',hits,flush=True)
        assert n>8000 and not hits,(name,lod,hits)
# Белая дорога, подсыпки макета и подземные ленты не нужны над вырезом.
result['patches']={k:v for k,v in result['patches'].items() if k=='SM_Boden_Stadt'}
assert result['patches']
# Геометрия траектории одна для рисунка, обмера и Godot.
result['axis']=axis(np.arange(-10.,51.001,.025)).tolist()
(out/'rows.json').write_text(json.dumps(result,indent=2))
for name in ('delivery.gd','torzwinger.gd'):
    shutil.copy(HERE/name,out)
if '--reference' in sys.argv:
    ref=next(r for r in read(ROOT/'art/buergerhaeuser/ochsengasse_13/variants.json') if r['id']=='o13_detail')
    export(ROOT/ref['source'],out/'o13.glb',
           dict(asset=ref['asset'],scene=ref['scene'],kind=ref['kind'],freeze=True,city=True,
                anchors=ref['anchors'],frame=1))
print('PASS',len(rows))
