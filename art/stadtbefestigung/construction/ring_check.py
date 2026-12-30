"""Листы 95–96. Метры плана X, Z, h, калибровка в пикселях полных сканов.

Первый аргумент — внешняя папка с шестью blend из ring_revision.
Второй — каталог assets/city восьмого выпуска, только чтение.
"""
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import Model, prepare, read
from stadtaufbau.geometry import axes
from roof_rays import check

# Поза предыдущей сверки и допустимый сдвиг. Для L дальность ограничена
# видимостью южного Zwinger. Порядок чисел X, Z, h, азимут, вниз, фокус.
VIEWS={
    'M': ([-1363,700,313,62.54,11.81,9597],[175,116,43,3,2,1140],[1884,1500],
          {'22':[1222,1609],'J':[1621,1120],'B':[2286,1110],'D':[2775,1320]},.35,27),
    'L': ([145,655,115,-11,9,4250],[68,24,16,6,3,620],[1920,1140],
          {'21':[1274,1386],'J':[1652,580],'B':[2955,619],'19':[120,1345]},.22,59)
}


def project(pose,points):
    x,z,h,az,el,f=pose
    a,b=np.radians([az,el])
    u,t,y=(points-[x,z,h]).T
    right=u*np.cos(a)+t*np.sin(a)
    along=u*np.sin(a)-t*np.cos(a)
    depth=along*np.cos(b)-y*np.sin(b)
    return np.column_stack((right,-y*np.cos(b)-along*np.sin(b)))*f/depth[:,None]


def fit(points):
    views={}
    for tag,(prior,spread,center,refs,weight,penalty) in VIEWS.items():
        anchors=np.array([points[n]['xyz'] for n in refs])
        def error(delta):
            pose=prior+delta*spread
            residual=project(pose,anchors)+center-list(refs.values())
            return np.r_[(residual*[1,weight]).ravel(),delta*penalty]
        # Гаусс — Ньютон, параметры в единицах допуска. Шаг уменьшаем
        # при росте невязки. Одна и та же проекция для всех силуэтов.
        delta=np.zeros(6)
        for _ in range(50):
            y=error(delta)
            jac=np.column_stack([(error(delta+d)-error(delta-d))/2.e-5 for d in np.eye(6)*1.e-5])
            step=np.linalg.lstsq(jac,-y,rcond=None)[0]
            while np.linalg.norm(step)>1.e-9 and np.linalg.norm(error(delta+step))>np.linalg.norm(y):
                step*=.5
            delta+=step
            if np.linalg.norm(step)<1.e-8:
                break
        pose=prior+delta*spread
        xy=project(pose,np.array([p['xyz'] for p in points.values()]))+center
        diff=project(pose,anchors)+center-list(refs.values())
        print(tag,pose.round(4),'СКО x,y',np.sqrt(np.mean(diff**2,axis=0)).round(2))
        views[tag]=dict(cam=pose.tolist(),center=center,refs=refs,xy=dict(zip(points,xy.tolist())))
    return views


def survey(city):
    rows={r['id']:r for r in read(city/'manifest.json')['items']}
    keys={str(i):f'tower_{i:02d}' for i in range(1,20) if i!=16}
    keys.update({'20':'gate_north','21':'gate_south','22':'gate_west','23':'gate_east',
                 'J':'johannes-turm','D':'dominikaner','B':'blaeserturm'})
    points={}
    for n,key in keys.items():
        row=rows[key]
        model=Model(city/(key+'.glb'))
        v=model.points('SM_'+row['asset']+'_LOD0')
        top=v[v[:,1]>=max(v[:,1])-.002].mean(0)
        xyz=np.r_[top[[0,2]]@axes(row['front']).T,top[1]]+row['origin']
        points[n]=dict(id=key,asset=row['asset'],xyz=xyz.tolist(),front=row['front'],
                       origin=row['origin'],peak=float(top[1]))
    return points


def collision(model,key):
    return np.concatenate([v[f] for v,_,f in model.triangles('COL_'+key)])


def verify(work,city):
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(city)
    out=work/'city'
    out.mkdir(exist_ok=True)
    records=[read(HERE.parent/f'tower{n:02}.json')[0] for n in (2,6,7,17,19)]
    records.extend(read(HERE.parent/'sanzen.json'))
    sources={r['source']:work/Path(r['source']).name for r in records}
    items=prepare(ROOT/'game',out,records,{'items':[]},sources)['items']
    assert len(items)==8
    for row in items:
        key=row['asset']
        file=row['id']+'.glb'
        new,old=Model(out/file),Model(city/file)
        assert np.array_equal(collision(old,key),collision(new,key)),key
        for level in range(3):
            part=f'SM_{key}_LOD{level}'
            count,hits=check(new,part,.035 if row['kind']=='wall' else .02)
            assert count>0 and not hits,(part,hits)
            print(part,round(new.points(part)[:,1].max(),3),count)
    points=survey(city)
    (work/'pts.json').write_text(json.dumps(points))
    views=fit(points)
    (work/'views.json').write_text(json.dumps(views,indent=2))
    # На панораме виден дальний уровень шести изменённых башен.
    # Положение камеры сохраняем по опорам исходного выпуска.
    for record in records:
        if record['kind']=='wall':
            continue
        row=points[str(int(record['id'].split('_')[-1]))]
        model=Model(out/(row['id']+'.glb'))
        v=model.points('SM_'+row['asset']+'_LOD2')
        top=v[v[:,1]>=max(v[:,1])-.002].mean(0)
        row['xyz']=(np.r_[top[[0,2]]@axes(row['front']).T,top[1]]+row['origin']).tolist()
    xyz=np.array([p['xyz'] for p in points.values()])
    for view in views.values():
        xy=project(view['cam'],xyz)+view['center']
        view['xy']=dict(zip(points,xy.tolist()))
    (work/'marks.json').write_text(json.dumps(views,indent=2))
    print('PASS ring exports')


if __name__=='__main__':
    verify(*[Path(s).resolve() for s in sys.argv[1:3]])
