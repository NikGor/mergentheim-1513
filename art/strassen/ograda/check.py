"""Проверка двух экспортов на плане и обметания распахнутых створок."""
from pathlib import Path
import sys
import json
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ochsen import WORK, Model, CITY
from stadtaufbau.geometry import axes

target = WORK/'proj/assets/city'
floor = Model(target/'ochsengasse.glb').floor('COL_Ochsengasse')
houses = {b['id']:geo.Polygon(b['outline']) for b in CITY['buildings']}


def courses(model,asset):
    for level in range(3):
        tested = 0
        for b in model.batches(f'SM_{asset}_LOD{level}'):
            material = model.data['materials'][b['material']]['name']
            if material not in ('MAT_Rubble','MAT_Limestone'):
                continue
            data = b['attributes']
            points = model.array(data['POSITION'])
            uv = model.array(data['TEXCOORD_0'])
            ids = model.array(b['indices']).reshape(-1,3)
            normals = model.array(data['NORMAL'])[ids]
            vertical = (abs(normals[:,:,1])<.0005).all(axis=1)
            # Blender V растёт вверх. При записи GLB V превращается в 1−V.
            test = (points[:,1]+uv[:,1])[ids[vertical]]
            assert np.ptp(test,axis=1).max(initial=0)<.0001, (asset,level,material)
            tested += len(test)
        assert tested>0
        print(asset,level,'horizontal triangles',tested)


def beam_joint():
    items = json.loads((target/'manifest.json').read_text())['items']
    beam = next(r for r in items if r['asset']=='Beam')
    model = Model(target/(beam['id']+'.glb'))
    triangles = []
    for b in model.batches('SM_Beam_LOD0'):
        pts = model.array(b['attributes']['POSITION']).astype(float)
        pts[:,[0,2]] = pts[:,[0,2]]@axes(beam['front']).T+beam['origin'][:2]
        pts[:,1] += beam['origin'][2]
        triangles.extend(pts[model.array(b['indices']).reshape(-1,3)])
    # Луч к фасаду вдоль X до карниза дома по всей толщине опоры.
    tri = np.array(triangles)
    delta = tri[:,1:]-tri[:,:1]
    normal = np.cross(delta[:,0],delta[:,1])
    good = abs(normal[:,0])>1e-8
    inv = np.linalg.inv(delta[good,:,1:])
    overlap = []
    for z in np.linspace(41.401,41.999,7):
        for h in np.linspace(.735,3.50,51):
            uv = np.einsum('ij,ijk->ik',[h,z]-tri[good,0,1:],inv)
            hit = (uv.min(axis=1)>=-1e-7)&(uv.sum(axis=1)<=1.0000001)
            xs = tri[good,0,0]+(uv*delta[good,:,0]).sum(axis=1)
            overlap.append(xs[hit].max()+86.635)
    print('Beam joint samples',len(overlap),'min overlap mm',round(min(overlap)*1000,1))
    assert min(overlap)>0


beam_joint()
for row in json.loads((HERE/'placement.json').read_text())['items']:
    gate = row['id']=='garden_arch'
    model = Model(target/(row['id']+'.glb'))
    courses(model,row['asset'])
    center = np.array(row['origin'][:2])
    frame = axes(row['street']-center)
    p = model.points('COL_'+row['asset'])
    base = p[p[:,1]<2.79][:,[0,2]]@frame.T+center
    crown = max(model.array(b['attributes']['POSITION'])[:,1].max() for b in model.batches('SM_'+row['asset']+'_LOD0') if model.data['materials'][b['material']]['name'].startswith('MAT_Tile'))
    house = houses['house_-866_488' if gate else 'barn_-1194_281']
    hull = geo.MultiPoint(base).convex_hull
    assert hull.intersection(house).area>.005
    end = base[base[:,0]<-86.61] if gate else base[base[:,1]<31.32]
    assert len(end)>=2 and all(house.contains(geo.Point(x)) for x in end)
    assert hull.distance(houses['house_-729_510'])>0
    print(row['id'],'joint area',round(hull.intersection(house).area,4),'crown',round(float(crown),3))
    if not gate:
        continue
    left,right = [geo.MultiPoint(b).convex_hull for b in (base[base[:,0]<-84.4],base[base[:,0]>-84.4])]
    gap = left.distance(right)
    assert abs(gap-2.8)<.00001
    route = next(r for r in CITY['passages'] if r['id']=='ochsen_yard')
    drive = geo.LineString([(-84.4,38.85),*route['path']])
    assert min(drive.distance(wall) for wall in (left,right))>=route['width']*.5-.00001
    print('clear',round(gap,4),'spring',round(float(p[p[:,1]>2.79,1].min()),3))
    # Обе створки с запасом на накладки. Поворот от закрытого положения к открытому.
    for angle in np.linspace(0,np.pi/2,91):
        leaves = []
        for sign in (-1,1):
            pivot = np.array([-84.4+sign*1.49,41.25])
            along = np.array([-sign*np.cos(angle),-np.sin(angle)])
            normal = np.array([-along[1],along[0]])
            poly = geo.Polygon([pivot+along*u+normal*v for u,v in
                                [(0,-.085),(1.486,-.085),(1.486,.085),(0,.085)]])
            assert poly.bounds[3]<41.355 and not any(poly.intersects(h) for h in houses.values())
            assert max(floor.height(v) for v in poly.exterior.coords) < row['origin'][2]+.058
            leaves.append(poly)
        assert leaves[0].disjoint(leaves[1])
    print('swing 91 poses OK')
