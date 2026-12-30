"""Девятый город и четыре строки пробы. Внешняя папка, путь к game выпуска."""
from pathlib import Path
import json
import sys

import numpy as np
import shapely as geo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import WALL, GROUND, Model, prepare, read, patches
from stadtaufbau.geometry import axes, section, wall_axes, unit
from roof_rays import check


def scraps(folder,layout):
    """Связные области .dat, включая торцы с вырожденной проекцией."""
    groups=[]
    with (folder/(WALL+'.dat')).open('rb') as f:
        for _,n,k in layout:
            vertices=np.fromfile(f,'<f4',n*3).reshape(-1,3)
            f.seek(n*12,1)
            indices=np.fromfile(f,'<i4',k).reshape(-1,3)
            for tri in vertices[indices]:
                hull=geo.MultiPoint(tri[:,[0,2]]).convex_hull
                low=tri[:,1].min()
                for other in groups[:]:
                    if hull.distance(other[0])<.0001:
                        hull=geo.union(hull,other[0])
                        low=min(low,other[1])
                        groups.remove(other)
                groups.append((hull,low))
    return sorted(groups,key=lambda g:g[0].bounds[1])


def world(folder,row,part):
    model=Model(folder/(row['id']+'.glb'))
    name='COL_'+row['asset'] if part=='COL' else 'SM_'+row['asset']+'_'+part
    p=np.concatenate([v[ix] for v,_,ix in model.triangles(name)])
    return np.concatenate([p[:,:,[0,2]]@axes(row['front']).T,p[:,:,1:2]],axis=2)+row['origin']


def slice_at(v,height):
    """Пересечение всех треугольников горизонтальной плоскостью."""
    v=v[(v[:,:,2].min(axis=1)<=height)&(v[:,:,2].max(axis=1)>height)]
    u=np.roll(v,-1,axis=1)
    pairs=(u[:,:,2]>height)!=(v[:,:,2]>height)
    a,c=v[pairs],u[pairs]
    points=a[:,:2]+(c-a)[:,:2]*(height-a[:,2:])/(c-a)[:,2:]
    return points.reshape(-1,2,2)


def extent(v,center,direction,half,reach,height):
    # Перпендикулярные стене лучи длиной 2*reach, непрерывно по всей полосе.
    edges=(slice_at(v,height)-center)@np.column_stack([direction,[-direction[1],direction[0]]])
    segments=geo.intersection(geo.linestrings(edges),geo.box(-half,-reach,half,reach))
    bounds=geo.bounds(segments[~geo.is_empty(segments)])
    return sorted((l,r) for l,_,r,_ in bounds)


def gap(spans,half):
    last=-half
    largest=0.
    for l,r in sorted(spans):
        largest=max(largest,l-last)
        last=max(last,r)
    return max(largest,half-last)


def joint(city,gate,wall,part):
    # Между двумя щеками ворот короткий поперечный луч может целиком
    # попасть в камень. Сравнить наружные грани в осях корпуса у трёх швов.
    a=axes(gate['front'])
    origin=gate['origin']
    foot=min(wall['path'],key=lambda x:np.linalg.norm(np.array(x)-origin[:2]))
    x,y=(np.array(foot)-origin[:2])@a
    body=[world(city,r,part) for r in (gate,wall)]
    largest=0.
    for h in (1.16,3.48):
        cuts=[(slice_at(v,origin[2]+h)-origin[:2])@a for v in body]
        for offset in (-.58,0.,.58):
            levels=[]
            for edges,direction in zip(cuts,[1,-1]):
                cross=geo.LineString([(x-.42,y+offset),(x+.42,y+offset)])
                points=geo.get_coordinates(geo.intersection(geo.linestrings(edges),cross))
                levels.append((points[:,0]*np.sign(x)*direction).max())
            largest=max(largest,-sum(levels))
    return largest


def seams(city,old):
    line=wall_axes()[WALL]
    walls=[r for r in old['items'] if r.get('axis')==WALL]
    gates=[r for r in old['items'] if r['kind']=='gate']
    groups=scraps(city,old['patches'][WALL])
    for shape,low in groups:
        if shape.area>1:continue
        station=line.project(shape.centroid)
        center=np.array(line.interpolate(station).coords[0])
        forward=unit(np.array(line.interpolate(station+.05).coords[0])-line.interpolate(station-.05).coords[0])
        near=[r for r in walls if shape.distance(geo.LineString(r['path']))<1.01]
        if len(near)==1:
            gate=min((r for r in gates if r['id'] in ('gate_north','gate_south','gate_west')),
                     key=lambda r:geo.Point(r['origin'][:2]).distance(shape))
            assert geo.Point(gate['origin'][:2]).distance(shape)<6
            center=min(near[0]['path'],key=lambda x:np.linalg.norm(np.array(x)-center))
        else:
            assert len(near)==2
            center=min((a for a in near[0]['path'] for b in near[1]['path']
                        if np.linalg.norm(np.array(a)-b)<.001),key=lambda p:geo.Point(p).distance(shape))
        values=[]
        for part in ('COL','LOD0','LOD1','LOD2'):
            if len(near)==1:
                values.append(joint(city,gate,near[0],part))
                continue
            tris=np.concatenate([world(city,row,part) for row in near])
            values.append(max(gap(extent(tris,center,forward,.54,1.3,low+h),.54)
                              for h in (1.66,3.98)))
        assert max(values)<.00001,(center,values)
        if len(near)==1:near.append(gate)
        print('Срез',np.round(center,4),'площадь',round(shape.area,8),'зазоры мм',
              np.round(np.array(values)*1000,3),' '.join(r['asset'] for r in near))


def castle_contacts(out,city,old,res):
    """Три горизонтальных сечения двух стыков для коллизии и трёх уровней."""
    pairs=[('curtain_muenz_post','schloss_return_1',(148.28125,-117.5)),
           ('curtain_muenz_bend','schloss_ring_stadt',(146.710526,-148))]
    for new_id,old_id,position in pairs:
        area=geo.Point(position).buffer(1.05)
        for part in ('COL','LOD0','LOD1','LOD2'):
            sides=[world(folder,next(r for r in data['items'] if r['id']==name),part)
                   for folder,data,name in ((out,res,new_id),(city,old,old_id))]
            for h in (1.01,3.8,4.27):
                a,b=[geo.intersection(geo.union_all(geo.linestrings(slice_at(v,h))),area)
                     for v in sides]
                assert a.intersects(b),(new_id,part,h)
        print(new_id,old_id,'12 сечений без разрыва')


def count_new(work,game):
    city=game/'assets/city'
    old=read(city/'manifest.json')
    out=work/'city'
    out.mkdir(exist_ok=True)
    inputs=[dict(r,status='accepted') for key in ('tower16','pfarrstieg')
            for r in read(work/(key+'.json'))]
    fixtures={r['source']:work/Path(r['source']).name for r in inputs}
    res=prepare(game,out,inputs,{'items':[]},fixtures)
    base=Model(game/'assets/stadt.glb')
    ground=base.floor(GROUND)
    lines=wall_axes()
    spans=[]
    masks={WALL:[]}
    for r in sorted(old['items']+res['items'],key=lambda item:item['id']):
        if r['kind'] in ('tower','gate'):
            footprint=np.array([[-.5,0],[.5,0],[.5,-1],[-.5,-1]])*[r['width'],r['depth']]
            shape=geo.Polygon(footprint@axes(r['front']).T+r['origin'][:2])
            masks[WALL].append(np.array(geo.orient_polygons(shape).exterior.coords[:-1]))
        if r['kind']!='wall' or r.get('axis')!=WALL:continue
        folder=out if r in res['items'] else city
        model=Model(folder/(r['id']+'.glb'))
        interval,polys=section(r,model,ground,lines)
        spans.append((WALL,*interval,r))
        masks[WALL].extend(polys)
        if folder==out:
            for i in range(3):
                n,bad=check(model,'SM_'+r['asset']+'_LOD'+str(i),.035)
                assert n and not bad,(r['asset'],i,bad)
                print(r['asset'],i,n,bad)
    castle_contacts(out,city,old,res)
    res['patches']=patches(base,out,[],masks,spans)
    (out/'rows.json').write_text(json.dumps(res))
    rest=scraps(out,res['patches'][WALL])
    print('Остатки после сборки',len(rest),sum(s.area for s,_ in rest))
    for shape,h in rest:
        if 144<shape.bounds[0]<151:print('Новый торец',shape.bounds)
    assert all(s.area<.05 for s,_ in rest)


if __name__=='__main__':
    work,game=[Path(s).resolve() for s in sys.argv[1:3]]
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(game)
    if '--seams' in sys.argv:
        seams(game/'assets/city',read(game/'assets/city/manifest.json'))
    else:
        count_new(work,game)
