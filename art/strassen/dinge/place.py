"""Дистанции от стены до центра. Городские X,Z, угол вокруг Y как в city.gd."""
from pathlib import Path
import json
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from dinge.layout import arrange
from ochsen import WORK, CITY, Model
from stadtaufbau.assemble import prepare, digest

project = WORK/'proj'
target = project/'assets/city'
catalog = target/'manifest.json'
old = json.loads(catalog.read_text())
skin = Model(target/'ochsengasse.glb').floor('SM_Ochsengasse_LOD0', True)
houses = {b['id']:b for b in CITY['buildings']}
rows = {}
views = []
prints = []
planes = {}


def put(asset, a, b, along, out, length, depth, focus, lift=0, angle=0):
    a,b = np.array(a),np.array(b)
    t = (b-a)/np.linalg.norm(b-a)
    n = np.array([-t[1],t[0]])
    p = a+t*along+n*out
    elev = min(skin.height(p+t*i*length+n*j*depth) for i in (-.41,.41) for j in (-.38,.38))
    h = elev + lift - (.012 if not lift else 0)
    if asset == "WoodVine":
        h -= .004  # Носок подставки на краю поперечного уклона.
    label = asset
    asset = {'Barrel':'BarrelNarrow','FireBarrel':'FireBarrelNarrow','Trough':'TroughShortFeet'}.get(asset,asset)
    row = rows.setdefault(asset,dict(id='ochsen_'+asset.lower(), asset=asset, kind='prop',
        source='art/strassen/dinge/Dinge.blend',
        scene='Dinge',status='trial',points=[],
        distance=28 if asset.startswith(('Guard','Bench','Dung')) else 60))
    row['points'].append(dict(at=[*p,h],angle=angle-np.degrees(np.arctan2(t[1],t[0]))))
    planes.setdefault(asset,[]).append([*a,*n])
    title = label+str(len(row['points']))
    eye = p+2*(n*.96+t*.28) if not lift else p+2*n
    if asset == 'Dung':
        eye = p+np.array([-.87,-1.800861])
    views.append([title,eye.tolist(),p.tolist(),h+focus])
    footprint = geo.Polygon([p+i*t*length+j*n*depth for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
    for key,other in prints:
        assert not footprint.intersects(other),(key,title)
    prints.append((title,footprint))
    gap = min(footprint.distance(geo.Point(*b['door']['path'][0])) for b in houses.values())
    print(title,p.round(3),round(h,3),'door',round(gap,3))
    assert gap >= 1


arrange(put, CITY)
views += [
    ['ox',[-133.8,49.57],[-126.6,47.26],1.66],
    ['row',[-106.0,54.95],[-100.7,51.81],1.38],
    ['east',[-54.36,65.72],[-60.5,66.85],1.41],
    ['gate',[-103.98,66.9],[-107.63,66.86],1.48],
    ['tools',[-84.4,51.58],[-79.57,52.24],3.54]]
(project/'planes.json').write_text(json.dumps(planes))
(project/'cameras.json').write_text(json.dumps(views))
(HERE/'placement.json').write_text(json.dumps(dict(items=list(rows.values())),indent=2)+'\n')
inn = json.loads((HERE.parents[1]/'ochsenwirt/city.json').read_text())
items = [dict(r,status='accepted') for r in [*rows.values(),inn]]
extra = prepare(project,target,items,old,{})
ids = {r['id'] for r in items}
old['items'] = [r for r in old['items'] if r['id'] not in ids and not r['id'].startswith('ochsen_')]+extra['items']
old['files'] = {p.name:digest(p) for p in target.glob('*.glb')}
catalog.write_text(json.dumps(old))
