"""Две дополнительные секции с точной COL. Проверка на копии собранной улицы."""
from pathlib import Path
import sys
import json
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ochsen import WORK, Model
from stadtaufbau.assemble import prepare, digest
from clearance import pose, RADIUS, STEER

project = WORK/'proj'
target = project/'assets/city'
catalog = target/'manifest.json'
old = json.loads(catalog.read_text())
floor = Model(target/'ochsengasse.glb').floor('COL_Ochsengasse')
rows = []
for key,name,p,front in [
        ('garden_arch','GardenArch',[-83.30,42],[0,1]),
        ('yard_wall','YardWall',[-121.625,32.875],[2.95,.53])]:
    rows.append(dict(id=key,asset=name,kind='gate',status='trial',scene='Hofmauern',
                     source='art/strassen/ograda/Hofmauern.blend',replaces=[],
                     origin=[*p,floor.height(p)],street=np.add(p,front).tolist()))
(HERE/'placement.json').write_text(json.dumps(dict(items=rows),indent=2)+'\n')
# Соседи на обоих концах оград. Сами ограды в паспорте остаются отдельной пробой.
art = HERE.parents[1]
neighbours = json.loads((art/'buergerhaeuser/reihe/plots.json').read_text())
rows += [r for r in neighbours if r['asset'] in ('Beam','Lodge','Rush','Flax','Vine')]
rows += [json.loads((art/'ochsenwirt/city.json').read_text())]
items = [dict(r,status='accepted') for r in rows]
extra = prepare(project,target,items,old,{})
old['items'] = [r for r in old['items'] if r['id'] not in {i['id'] for i in rows}]+extra['items']
old['files'] = {p.name:digest(p) for p in target.glob('*.glb')}
catalog.write_text(json.dumps(old))


def path(sign):
    result = []
    def add(x,z,yaw,steer=0):
        boxes,wheels = pose(np.array([x,z]),yaw,steer)
        for box in boxes[:2]:
            across = (box[3]-box[0])*.5
            width = across*(1.20/np.linalg.norm(across)-1)
            box[:] = np.array(box)+[-width,-width,width,width]
        result.append([np.array(wheels).tolist(),np.array(boxes).tolist()])

    start = 60.63 if sign==1 else 61.50
    angle = 0 if sign==1 else np.pi
    for ds in np.linspace(4,0,81):
        add(-84.4-sign*(RADIUS+ds),start,angle)
    for steer in np.linspace(0,STEER,21):
        add(-84.4-sign*RADIUS,start,angle,-sign*steer)
    for a in np.linspace(0,np.pi/2,181):
        add(-84.4-sign*RADIUS*(1-np.sin(a)),start-RADIUS*(1-np.cos(a)),
            angle-sign*a,-sign*STEER)
    for steer in np.linspace(STEER,0,21):
        add(-84.4,start-RADIUS,-np.pi*.5,-sign*steer)
    for z in np.linspace(start-RADIUS,38.85,321):
        add(-84.4,z,-np.pi*.5)
    return result


file = project/'travel.json'
travel = json.loads(file.read_text())
travel['paths'] = travel['paths'][:3]+[['garden',[-85.2,58.4],[-84.6,54],[-84.4,43],[-84.4,38.85]]]
travel['wagon'] = travel['wagon'][:3]+[path(1),path(-1)]
file.write_text(json.dumps(travel))
