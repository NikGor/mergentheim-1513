"""Проверка экспортированного слоя и подготовка натурной пробы Godot."""
import os
from ochsen import A, B, HERE, WORK, DRIVE, Model, axis, np, json
from stadtaufbau.assemble import prepare, digest
from clearance import pose, RADIUS, STEER, direction, normal


def pack(v,yaw,steer=0):
    boxes,wheels = pose(v,yaw,steer)
    for box in boxes[:2]:
        d = (box[3]-box[0])/2
        extra = d*(1.2/np.linalg.norm(d)-1)
        box[:] = np.array(box)+[-extra,-extra,extra,extra]
    return [np.array(wheels).tolist(),np.array(boxes).tolist()]


def turn(a,b,offset):
    forward = (b-a)/np.linalg.norm(b-a)
    end = a+forward*offset
    center = end+RADIUS*normal(forward)
    yaw = np.arctan2(*forward[::-1])
    start = yaw-np.pi/2
    p = center-RADIUS*normal(direction(start))
    result = route([p-4*direction(start),p])
    result.extend(pack(p,start,t) for t in np.linspace(0,STEER,21))
    result.extend(pack(center-RADIUS*normal(direction(t)),t,STEER)
                  for t in np.linspace(start,yaw,181))
    result.extend(pack(end,yaw,t) for t in np.linspace(STEER,0,21))
    return result+route([end,b])


def route(track):
    result = []
    for p,q in zip(track,track[1:]):
        yaw = np.arctan2(*(q-p)[::-1])
        for v in np.linspace(p,q,int(np.linalg.norm(q-p)*20),endpoint=False):
            result.append(pack(v,yaw))
    return result


project = WORK/'proj'
target = project/'assets/city'
row,details = json.loads((HERE/'ochsen.json').read_text())
items = [row,details]
if os.getenv('COOPER'):
    variants = json.loads((HERE.parent/'buergerhaeuser/ochsengasse_13/variants.json').read_text())
    items.append(next(r for r in variants if r['id']=='o13_detail'))
catalog = target/'manifest.json'
old = json.loads(catalog.read_text()) if catalog.exists() else {'items':[]}
old.setdefault('files',{})
manifest = prepare(project,target,[dict(r,status='accepted') for r in items],old,{})
manifest['files'] = {p.name:digest(p) for p in target.glob('*.glb')}
(target/'manifest.json').write_text(json.dumps(manifest))
item = manifest['items'][0]
print('edge mm',1000*item['edge_error'])
s = Model(target/'ochsengasse.glb')
floor = s.floor('COL_Ochsengasse')
print('sills mm',np.round([1000*(h-floor.height([x,z])) for x,z,h in row['sills']],2))
xs = np.linspace(A+.5,B-.5,B-A)
street = np.c_[xs,axis(xs)]
a,b = np.array(DRIVE['path'])
drive = np.array([a-(b-a)*.12,b])
# У детального дома закрытый объём. Ставим центр капсулы перед воротами.
side = np.array(DRIVE["side"])
if os.getenv("COOPER"):
    side[-1] += .36*direction(np.arctan2(*(side[-2]-side[-1])[::-1]))
travel = dict(facades=[],probes=item['probes'],
              paths=[['street',*street.tolist()],['129',*drive.tolist()],['side',*side.tolist()]],
              wagon=[route(street),route(drive),turn(a,b,0.)])
(project/'travel.json').write_text(json.dumps(travel))


def steps(folder,slope):
    """Проверка двух каменных ступеней на реальной модели O13_Detail."""
    from art.buergerhaeuser.ochsengasse_13.landing import top, axes
    model = Model(folder/'o13_detail.glb')
    house = next(r for r in manifest['items'] if r['id']=='o13_detail')
    start = np.array(house['origin'])
    def plan(x,y):
        return start[:2]+axes(np.array(house['front'])) @ [x,-y]
    p = next(p for p in model.batches('SM_Ochsengasse45_LOD0')
             if model.data['materials'][p['material']]['name']=='MAT_Rubble')
    tri = model.array(p['attributes']['POSITION'])[model.array(p['indices']).reshape(-1,3)]
    gaps = []
    for x in np.linspace(1.09,2.14,17):
        low = top(x,-.37,tri)
        high = top(x,-.11,tri)
        gaps.append((low+start[2]-slope.height(plan(x,-.62)),high-low))
    print('O13 steps mm',np.min(gaps,0)*1000,np.max(gaps,0)*1000)
    assert np.max(gaps)<=.09 and np.min(gaps)>0
    for node in model.data['nodes']:
        if node['name'] in house['anchors']:
            x,z,y = node['translation']
            up = z+start[2]-slope.height(plan(x,-y))
            print(node['name'],up*1000)
            assert 0<up<=.09


if os.getenv('COOPER'):
    steps(target,floor)


def relief(model):
    """Глубина пробега на GLB, одна проекция зеркала на землю."""
    import shapely as geo
    from finish import drift
    from ochsen import sample

    key = 'SM_Ochsengasse_LOD0'
    layer = model.floor(key,True)
    xs = np.arange(A+1,B-1,.10)
    for sign in (-1,1):
        center = axis(xs)+drift(xs)+sign*.79
        lo,mid,hi = [sample(layer,np.c_[xs,center+v]) for v in [-.14,0,.14]]
        depth = ((lo+hi)*.5-mid)*1000
        print(len(xs),'rut mm',np.percentile(depth,[0,50,100]))
        if B-A>100:
            assert depth.min()>=30 and depth.max()<=60
    water = next(p for p in model.batches(key)
                 if model.data['materials'][p['material']]['name']=='MAT_Water')
    xy = model.array(water['attributes']['POSITION'])[:,[0,2]]
    faces = geo.polygons(xy[model.array(water['indices']).reshape(-1,3)])
    cover = geo.union_all(faces)
    assert cover.geom_type=='Polygon' and not cover.interiors
    assert abs(geo.area(faces).sum()-cover.area)<1e-6


relief(s)
