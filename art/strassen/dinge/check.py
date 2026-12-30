"""Проверка уже выгруженных сеток и свободного прохода со двора «Вола»."""
from pathlib import Path
import sys
import json
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ochsen import WORK, Model, sample, CITY

target = WORK/'proj/assets/city'
manifest = json.loads((target/'manifest.json').read_text())
skin = Model(target/'ochsengasse.glb').floor('SM_Ochsengasse_LOD0', True)
route = geo.LineString([(-124.705,35.390),(-124.612,34.899),(-124.515,34.388),
                        (-125.184,33.834),(-125.372,32.678),(-125.152,17.359)])
cellar = json.loads((HERE.parents[1]/'buergerhaeuser/relief/Cellar.json').read_text())
doors = geo.MultiPoint([b['door']['path'][0] for b in CITY['buildings']] + [
    cellar["door"]["path"][0],(-124.705,35.390),(-126.915,47.042),(-110.482,59.889),(-107.742,66.891)])
paths = [*CITY['passages'],*CITY['drives'].values(),*(e for y in CITY['yards'] for e in y['exits'])]
lanes = [(geo.LineString(e['path']),e['width']*.5) for e in paths if len(e.get('path',[]))>1]
planes = json.loads((WORK/'proj/planes.json').read_text())
total = np.zeros(3,dtype=int)
count = 0
for row in manifest['items']:
    if not row['id'].startswith('ochsen_'):
        continue
    glb = Model(target/(row['id']+'.glb'))
    keys = ['SM_'+row['asset']+'_LOD'+str(i) for i in range(3)]
    sizes = [sum(len(f) for _,_,f in glb.triangles(k)) for k in keys]
    assert sizes[0] <= 1500 and sizes[2] <= sizes[0]/2
    if row['asset']=='TroughShortFeet':
        # Сшивка по координатам после разделения GLB по материалам и UV.
        # У сплошной колоды и ног каждое ребро должно принадлежать двум граням.
        solids = []
        for batch in glb.batches(keys[0]):
            if glb.data['materials'][batch['material']]['name'] != 'MAT_Water':
                p = glb.array(batch['attributes']['POSITION'])
                solids.append(p[glb.array(batch['indices']).reshape(-1,3)])
        _,indices = np.unique(np.concatenate(solids).reshape(-1,3),axis=0,return_inverse=True)
        triangles = indices.reshape(-1,3)
        edges = np.sort(triangles[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1)
        _,multiplicity = np.unique(edges,axis=0,return_counts=True)
        print('Trough edges',len(multiplicity),'unpaired',np.sum(multiplicity!=2))
        assert np.all(multiplicity==2)
    v = glb.points(keys[0])
    for (x,z,h,yaw,scale),plane in zip(row["points"],planes[row["asset"]],strict=True):
        count += 1
        total += sizes
        a = np.radians(yaw)
        c,s = np.cos(a),np.sin(a)
        xy = v[:,[0,2]] @ [[c,-s],[s,c]] + [x,z]
        area = geo.MultiPoint(xy).convex_hull
        assert area.distance(route) > .43 and area.distance(doors) >= 1
        clear = min(area.distance(path)-radius for path,radius in lanes)
        print('passage margin',round(clear,3))
        reach = (xy-plane[:2]) @ plane[2:]
        assert reach.max() <= .6, (row['asset'],reach.max())
        delta = v[:,1]+h-sample(skin,xy)
        low = v[:,1] < v[:,1].min()+.001
        print(row['asset'],sizes,'door',round(area.distance(doors),3),
              'reach', round(reach.max(),3), 'bottom mm',np.round(np.percentile(delta[low],[0,100])*1000,1))
        if row['asset'].startswith('Guard'):
            top = delta.max()
            print('Guard above visible ground, mm',round(top*1000,1))
            assert .55 <= top <= .65
        if row['asset']=='FireRack':
            assert delta.min()>2.20
        else:
            assert clear > 0 and delta[low].max() < 0
assert count == 13
print('TOTAL',total)
