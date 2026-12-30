"""Hadertor на местности. Проверяем модель из сборщика и поворот дороги у настила."""
import argparse
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import Model, prepare, read
from gate_plan import site
from roof_rays import check

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('work',type=Path)
parser.add_argument('--city',type=Path,help='папка assets/city с принятыми соседями')
parser.add_argument('--blend',type=Path,help='модель с placement.json до установки')
parser.add_argument('--before',action='store_true',help='контрольная съёмка предыдущего выпуска')
args=parser.parse_args()
out=args.work.resolve()/'project'
assert not out.is_relative_to(ROOT)
out.mkdir(exist_ok=True,parents=True)
rows=[r for r in read((args.blend.parent if args.blend else HERE.parent)/'placement.json')
      if Path(r['source']).name=='Hadertor.blend']
rows.extend(r for r in read(ROOT/'art/bruecken/city.json') if r['id']=='hadertor_steg')
rows.extend(r for r in read(ROOT/'art/strassen/hader/city.json') if r['id'] in ('hadergasse','leder_ufer','hader_tor'))
fixtures={}
if args.before:
    assert args.city and not args.blend
    rows=[r for r in rows if r['id']!='hader_sperre']
for row in rows:
    if row['source' if 'source' in row else 'blend'].endswith('/Hadertor.blend') and not args.before:
        if args.blend:fixtures[row['source']]=args.blend.resolve()
    elif args.city:
        key=row['id']+'.glb'
        row.pop('blend',None)
        row['source']=key
        fixtures[key]=args.city.resolve()/key
result=prepare(ROOT/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
assert len(result['items'])==len(rows)
required={'gate_north','gate_north_keeper','tower_03','curtain_tower_03','curtain_03_west',
          'curtain_north_east','hadertor_steg','hadergasse','leder_ufer','hader_tor'}
if not args.before:required.add('hader_sperre')
assert {r['id'] for r in result['items']}==required
if not args.before:
    for asset,key in (('Hadertor','gate_north'),('Tower03','tower_03')):
        m=Model(out/(key+'.glb'))
        for i in range(3):
            n,hits=check(m,f'SM_{asset}_LOD{i}',.03)
            print(asset,i,n,'кровля',hits,flush=True)
            assert n>8000 and not hits
# Стенд показывает одиночные предметы так же, как City.point и Basis в игре.
for item in result['items']:
    if item['kind']=='prop':
        import math
        (x,z,h,angle,scale),=item['points']
        assert scale==1.
        item['origin']=[x,z,h]
        item['front']=[math.sin(math.radians(angle)),math.cos(math.radians(angle))]
result['patches']={k:v for k,v in result['patches'].items() if k=='SM_Boden_Stadt'}
assert result['patches']
# До первого бруса ось башни, затем прямая через середины обоих торцов.
_,(a,b)=site('H')
def track(t):
    return float(0. if t<7 else a[0]*(t-7)/(a[1]-7) if t<a[1]
                 else a[0]+(t-a[1])*(b[0]-a[0])/(b[1]-a[1]))
result['axis']=[track(i/40-10) for i in range(2441)]
result['axis_end']=35.
(out/'rows.json').write_text(json.dumps(result,indent=2))
(out.parent/'hader_openings.csv').write_text('''asset,alias,role,post_x,x,y,z_start,side
Hadertor,gate_north,window,1.08,.86,16.05,8,-Z
Hadertor,gate_north,window,-1.05,-.83,16.05,1,+Z
''')
(out.parent/'hader_depths.json').write_text(json.dumps({
    'asset':'Hadertor','jetty':0,'relief':{
        'post':[-.19,14.89],'upper':[-.19,16.86],
        'edge':[-.088,14.89],'core':[.38,14.89],
        'edge.upper':[-.088,16.86],'core.upper':[.38,16.86]}},indent=2))
for name in ('delivery.gd','torzwinger.gd','hader.gd'):
    shutil.copy(HERE/name,out)
print('PASS',len(rows))
