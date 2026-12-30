"""Проверка новых строк сборщиком. Второй аргумент — каталог уже собранного города только для чтения."""
from pathlib import Path
import argparse
import json
import math
import shutil
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import prepare, read, Model
from gate_plan import axis


def check(out,rows):
    """Проверяем углы обоих лиц и смыкание ориентированных COL как у city.scatter."""
    import shapely as sh
    from zwinger_plan import survey
    data,_=survey()
    ground=Model(ROOT/"game/assets/stadt.glb").floor("SM_Boden_Stadt")
    buried=[]
    footprint=[]
    lengths=[]
    for row in rows:
        if not row['asset'].startswith('Zwinger'):
            continue
        model=Model(out/(row['id']+'.glb'))
        x,z,h,angle,scale=row['points'][0]
        c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        basis=np.array([[c,-s],[s,c]])
        start,end=model.bounds('COL_'+row['asset'])
        assert scale==1 and abs(end[2]-start[2]-.8)<.001
        shape=sh.Polygon(np.asarray([(a,b) for a,b in (
            (start[0],start[2]),(start[0],end[2]),(end[0],end[2]),(end[0],start[2]))])@basis+[x,z])
        footprint.append(shape)
        lengths.append(end[0]-start[0]-.04)
        for level in range(3):
            name='SM_'+row['asset']+'_LOD'+str(level)
            vertices=model.points(name)
            assert np.isfinite(vertices).all()
            assert np.max(vertices[:,1])>2.65
            # Низ каждой грани от одного усового среза до другого. На стыках
            # с уступами рва одного замера в точке привязки недостаточно.
            for face in (-.4,.4):
                edge=vertices[np.abs(vertices[:,2]-face)<1.e-5]
                edge=edge[np.lexsort((edge[:,1],edge[:,0]))]
                edge=edge[np.unique(edge[:,0],return_index=True)[1]]
                # У амбразур часть вершин только над подоконником.
                edge=edge[edge[:,1]<-.17]
                assert np.ptp(edge[:,0])>lengths[-1]-1.,name
                u=np.linspace(edge[0,0],edge[-1,0],math.ceil(np.ptp(edge[:,0])/.25)+1)
                floor=np.interp(u,edge[:,0],edge[:,1])+h
                land=[ground.height([a,face]@basis+[x,z]) for a in u]
                buried.extend(np.array(land)-floor)
    assert min(buried)>.15,min(buried)
    print("Замеры у подошвы",len(buried),"под землёй",min(buried),max(buried))
    assert len(footprint)==13
    assert abs(sum(lengths)-data['length'])<.001
    for a,b in zip(footprint,footprint[1:]):
        assert a.intersection(b).area>.002
    union=sh.union_all(footprint)
    line=sh.LineString(np.asarray(data['xzh'])[:,:2])
    assert union.covers(line)
    print('COL',len(footprint),'длина',sum(lengths),'смыкание',union.geom_type)


def seams(out,items):
    """Горизонтальный срез проходит выше оснований и ниже плит на всей длине."""
    import shapely as sh
    from stadtaufbau.geometry import axes
    rows={r['id']:r for r in items}
    path=['oberes_tor_steg']+[f'zwinger_{i:02d}' for i in range(1,14)]+['curtain_burgsued']

    def profile(key,level):
        row=rows[key]
        model=Model(out/(key+'.glb'))
        basis=axes(row['front']).T
        shape='COL_'+row['asset'] if level==3 else 'SM_'+row['asset']+'_LOD'+str(level)
        y=4.71-row['origin'][2]
        lines=[]
        for vertices,_,indices in model.triangles(shape):
            triangles=vertices[indices].astype(float)
            h=triangles[:,:,1]
            for tri in triangles[(h.min(axis=1)<y)&(h.max(axis=1)>y)]:
                ends=[]
                for a,b in zip(tri,np.roll(tri,1,axis=0)):
                    if (a[1]<y)!=(b[1]<y):
                        pt=a+(b-a)*((y-a[1])/(b[1]-a[1]))
                        ends.append(pt[[0,2]]@basis+row['origin'][:2])
                lines.append(sh.LineString(ends))
        assert lines,key
        return sh.union_all(lines)

    for level in range(4):
        sections=[profile(key,level) for key in path]
        gaps=[a.distance(b) for a,b in zip(sections,sections[1:])]
        assert max(gaps)<.001,(level,gaps)
        print('Стыки',level,len(gaps),'наибольшая щель, мм',max(gaps)*1000)


def stage(work,city,only):
    assert not work.is_relative_to(ROOT) and not work.is_relative_to(city)
    out=work/'project'
    out.mkdir(exist_ok=True)
    source=read(city/'manifest.json')
    old={r['id']:r for r in source['items']}
    rows=read(work/'torzwinger.json')+read(work/'zwinger.json')
    fixtures={r['source']:work/Path(r['source']).name for r in rows if r['asset']!='Bed'}
    if only:
        for r in rows:
            if r['asset'] in only:continue
            r['source']=r['id']+'.glb'
            fixtures[r['source']]=work/r['source']
            shutil.copyfile(out/r['source'],work/r['source'])
    road=read(ROOT/'art/strassen/upper.json')
    fixtures[road['blend']]=city/'oberes_deck.glb'
    rows.append(road)
    result=prepare(ROOT/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},fixtures)
    check(out,read(work/'zwinger.json'))
    result['patches']={k:v for k,v in result['patches'].items() if k=='SM_Boden_Stadt'}
    assert result['patches']
    # Добавляем соседей без редактирования общей сборки. Копии нужны только для стенда.
    keys=['gate_south','gate_east','burggassentor_steg',
          'tower_13','tower_14','tower_15']
    keys+=['curtain_'+name for name in ('oberost','oberwest','tauberrain','cross','friars',
          'bow_walk','bow_verge','press_verge','turk_walk','grabenrain','burgsued')]
    for key in keys:
        src=city/(key+'.glb')
        if not (out/src.name).exists():shutil.copyfile(src,out/src.name)
        result['items'].append(old[key])
    for row in result['items']:
        if row['kind']=='prop':
            assert len(row['points'])==1
            x,z,h,angle,scale=row['points'][0]
            assert scale==1
            row.update(origin=[x,z,h],front=[math.sin(math.radians(angle)),math.cos(math.radians(angle))])
    seams(out,result['items'])
    result['axis']=axis(np.arange(-10.,51.001,.025)).tolist()
    result['track']=read(work/'track.json')
    (out/'rows.json').write_text(json.dumps(result))
    for name in ('delivery','torzwinger','zwinger'):
        shutil.copyfile(HERE/(name+'.gd'),out/(name+'.gd'))
    print('PASS',len(rows)-1,'новых и обновлённых строк, соседей',len(keys)+1)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('city',type=Path)
    parser.add_argument('--only',nargs='+')
    args=parser.parse_args()
    stage(args.work.resolve(),args.city.resolve(),args.only)
