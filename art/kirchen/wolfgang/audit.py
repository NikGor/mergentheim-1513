"""Проверка треугольников двух GLB в пробной копии прогулки. Аргумент — путь к game."""
from pathlib import Path
import math
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
from stadtaufbau.assemble import Model, GROUND, axes, read


def trace(m, name, origin, ray):
    """Положительные пересечения луча, без отсечения изнанки."""
    hits = []
    for part,(v,_,ix) in zip(m.batches(name),m.triangles(name)):
        a,b,c = v[ix].astype(float).transpose(1,0,2)
        u,t = b-a,c-a
        p = np.cross(ray,t)
        d = np.einsum('ij,ij->i',u,p)
        active = abs(d)>1e-10
        d[~active] = 1.
        s = origin-a
        q = np.cross(s,u)
        x = np.einsum('ij,ij->i',s,p)/d
        y = q@ray/d
        z = np.einsum('ij,ij->i',t,q)/d
        mask = active & (x>=-1e-6) & (y>=-1e-6) & (x+y<=1.000001) & (z>=0)
        mat = m.data['materials'][part['material']]['name'] if 'material' in part else ''
        hits.extend((round(float(depth),5),mat) for depth in z[mask])
    return sorted(set(hits))


def main(game):
    folder = game/'assets/city'
    chapel = Model(folder/'st-wolfgang.glb')
    bridge = Model(folder/'herrensteg.glb')
    for m,key in ((chapel,'Wolfgang'),(bridge,'Herrensteg')):
        for i,(limit,slots) in enumerate(((60000,12),(12000,8),(1200,4))):
            name = 'SM_%s_LOD%d'%(key,i)
            count = sum(len(f) for _,_,f in m.triangles(name))
            assert count<=limit and len(m.batches(name))<=slots
            for part in m.batches(name):
                assert set(('TANGENT','COLOR_0','TEXCOORD_0','TEXCOORD_1'))<=set(part['attributes'])
    name = 'SM_Wolfgang_LOD0'
    def look(u,v,h,du,dv):
        return trace(chapel,name,[-v,h,-u],[-dv,0,-du])
    for sign in (-1,1):
        for x,w in ((7.08,3.75),(11.58,2.44)):
            hits = look(x+.293,sign*(w+1),3.18,0,-sign)
            assert any(k=='MAT_Glass' and abs(d-1.32)<.005 for d,k in hits)
            assert hits[0][0]>1.20
    assert (1.32,'MAT_Glass') in look(15.90,.224,3.24,-1,0)
    assert look(-1,.494,1.12,1,0)[0]==(1.345,'MAT_Oak_Old')
    # Круглый свет, насквозь открытая звонница между стойкой и колоколом.
    assert (1.237,'MAT_Glass') in look(-1,.178,4.87,1,0)
    assert not look(-1,.304,11.948,1,0)
    assert look(-1,.051,11.71,1,0)[0][1]=='MAT_Iron'
    # Под карнизом по обе стороны есть стена. Измерить высоту центра и грани.
    for v in [-3.675,3.675]:
        hits = trace(chapel,name,[-v,12,-4.23],[0,-1,0])
        assert hits[0][1]=='MAT_Tile' and (6.15,'MAT_Lime') in hits
        assert hits[0][0]<6.15
    assert abs(chapel.bounds(name)[1][1]-14.427)<.005
    plan = read(folder/'manifest.json')
    row = next(r for r in plan['items'] if r['id']=='herrensteg')
    origin = np.array(row['origin'])
    length = math.dist(origin[:2],row['end'][:2])
    ground = Model(game/'assets/stadt.glb').floor(GROUND)
    frame = axes(row['front'])
    seam = 0.
    for key in ('SM_Herrensteg_LOD0','SM_Herrensteg_LOD1','SM_Herrensteg_LOD2','COL_Herrensteg'):
        top = bridge.floor(key,True)
        for t in (2.35,-length-2.35):
            for x in np.linspace(-3.149,3.149,65):
                seam = max(seam,abs(top.height([x,t])+origin[2]-ground.height(origin[:2]+frame@[x,t])))
    assert seam<.02, seam
    # В каждой раме под четырьмя стойками есть дно, над ними насадка и прогоны.
    key = 'SM_Herrensteg_LOD0'
    for y in (length/3,2*length/3):
        for x in (-1.82,-.62,.62,1.82):
            depth = ground.height(origin[:2]+frame@[x,-y])-origin[2]
            assert depth> -4.42
            hits = trace(bridge,key,[x,1,-y],[0,-1,0])
            assert (5.42,'MAT_Oak_Old') in hits
            assert sum(k=='MAT_Oak_Old' for d,k in hits if d<2.)>=3
    assert not trace(bridge,'COL_Herrensteg',[0,-2,-length/2],[1,0,0])
    assert not trace(bridge,'COL_Herrensteg',[0,-2,-length/2],[-1,0,0])
    print('PASS 6 LOD, 5 окон, дверь, колокол, карнизы, 8 опор. Шов %.2f мм'%(1000*seam))


if __name__=='__main__':
    main(Path(sys.argv[1]))
