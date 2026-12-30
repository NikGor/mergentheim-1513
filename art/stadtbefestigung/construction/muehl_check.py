"""Проверка Mühlwehrtor на месте с существующими пряслами, улицей и мостом."""
import argparse
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import Model, prepare, read
from roof_rays import check
from muehl_rear import compare

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('work',type=Path)
parser.add_argument('--city',type=Path,help='готовые GLB соседей из assets/city')
parser.add_argument('--blend',type=Path,help='проверка варианта до установки')
args=parser.parse_args()
out=args.work.resolve()/'project'
assert not out.is_relative_to(ROOT)
out.mkdir(exist_ok=True,parents=True)
rows=read((args.blend.parent if args.blend else HERE.parent)/'west_lime.json')
rows.extend(r for r in read(HERE.parent/'west.json') if r['id']!='gate_west')
rows.extend(r for r in read(ROOT/'art/bruecken/city.json') if r['id']=='muehlwehrtor_steg')
rows.extend(read(ROOT/'art/strassen/muehlwehr/city.json'))
fixtures={}
for row in rows:
    if row['id'] in ('gate_west','gate_west_foregate'):
        if args.blend:
            fixtures[row['source']]=args.blend.resolve()
    elif args.city:
        key=row['id']+'.glb'
        row.pop('blend',None)
        row['source']=key
        fixtures[key]=args.city.resolve()/key
result=prepare(ROOT/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
assert len(result['items'])==len(rows)
required={'gate_west','gate_west_foregate','gate_west_keeper',
          'curtain_west_south','curtain_west_north','muehlwehrtor_steg'}
assert required<={r['id'] for r in result['items']}
if args.city:
    compare(Model(args.city/'gate_west.glb'),Model(out/'gate_west.glb'))
for key,asset in [('gate_west','Muehlwehrtor'),('gate_west_foregate','Muehlvorbau')]:
    model=Model(out/(key+'.glb'))
    for lod in range(3):
        n,hits=check(model,f'SM_{asset}_LOD{lod}',.03)
        print(asset,lod,'rays',n,'above roof',hits,flush=True)
        assert n>8000 and not hits
result['patches']={k:v for k,v in result['patches'].items() if k=='SM_Boden_Stadt'}
assert result['patches']
# Западный порог сдвинут относительно оси симметрии кладки на 80 см к северу.
result['axis']=[.8]*2441
# После 45 м продление оси уходит с ровного берега на откос. До 40 м
# обе части воза целиком на дороге даже при развороте направления проверки.
result['axis_end']=40.
(out/'rows.json').write_text(json.dumps(result,indent=2))
# Пары лучей accept.py. У наблюдателя со стороны поля (-Z) ось X обратна.
(out.parent/'west_openings.csv').write_text("""asset,alias,role,post_x,x,y,z_start,side
Muehlwehrtor,gate_west,window,1.56,1.79,14.3,9,-Z
Muehlwehrtor,gate_west,window,1.00,1.23,14.3,9,-Z
Muehlwehrtor,gate_west,window,-.58,-.81,14.3,9,-Z
Muehlwehrtor,gate_west,window,-1.13,-1.36,14.3,9,-Z
Muehlwehrtor,gate_west,window,-.68,-.32,17.74,7.46,-Z
""")
(out.parent/'west_depths.json').write_text(json.dumps({
    'asset':'Muehlwehrtor','jetty':0,'relief':{
        'post':[-1.34,7.41],'upper':[-1.34,9.43],
        'edge':[-1.248,7.41],'core':[-.91,7.41],
        'edge.upper':[-1.248,9.43],'core.upper':[-.91,9.43]}},indent=2))
for name in ('delivery.gd','torzwinger.gd','muehl.gd'):
    shutil.copy(HERE/name,out)
print('PASS',len(rows))
