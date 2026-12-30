"""Проверка новых секций с уже собранными соседями. Аргументы: рабочий каталог, game/assets/city выпуска."""
import sys,json
from pathlib import Path
import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import read,prepare,Model,patches
from stadtaufbau.geometry import wall_axes,section,axes,Surface,unit

w,city=[Path(s).resolve() for s in sys.argv[1:]]
assert not w.is_relative_to(root)
out=w/'city'
out.mkdir(exist_ok=True)
rows=read(w/'luecken.json')
result=prepare(root/'game',out,[dict(r,status='accepted') for r in rows],{'items':[]},
               {rows[0]['source']:w/'Luecken.blend'})
base=Model(root/'game/assets/stadt.glb')
ground=base.floor('SM_Boden_Stadt')
names={'schloss_return_0','schloss_return_1','schlosswehrgang','schlosstor','burgbruecke',
       'oberes_tor_steg','burggassentor_steg','gate_south','gate_east','curtain_oberost','curtain_oberwest',
       'curtain_burghof','curtain_burggraben','curtain_burgsued'}
old=[r for r in read(city/'manifest.json')['items'] if r['id'] in names]
assert len(old)==len(names)
for row in old:row['file']=str(city/(row['id']+'.glb'))
for row in result['items']:row['file']=str(out/(row['id']+'.glb'))
items=old+result['items']
models={r['asset']:Model(Path(r['file'])) for r in items}
by={r['asset']:r for r in items}
lines=wall_axes()
def cut(rows,folder):
    masks={key:[] for key in lines}
    spans=[]
    for r in rows:
        if r['kind']!='wall':continue
        interval,polys=section(r,models[r['asset']],ground,lines)
        spans.append((r['axis'],*interval,r))
        masks[r['axis']].extend(polys)
    folder.mkdir(exist_ok=True)
    return patches(base,folder,[],masks,spans)
before=cut([r for r in old if r['asset']!='SchlossWalk'],out/'before')
after=cut(items,out)
for r in items:
    if r['kind']=='prop':
        r.update(origin=r['points'][0][:3],front=[0,1])
data=dict(items=items,before=before,after=after,added=[r['id'] for r in result['items']])
(out/'gaps.json').write_text(json.dumps(data,indent=2))

def triangles(name,level):
    r=by[name]
    key='COL_'+name if level<0 else 'SM_'+name+'_LOD'+str(level)
    tri=np.concatenate([v[f] for v,_,f in models[name].triangles(key)]).astype(float)
    tri[:,:,[0,2]]=tri[:,:,[0,2]]@axes(r['front']).T
    return tri+np.array(r['origin'])[[0,2,1]]

for left,right in [('TauberRain','OberOst'),('OberWest','GerberRain'),('BurgSued','GrabenRain'),
                   ('HofRain','BurgHof'),('AueRain','BurgGraben')]:
    last,first=by[left],by[right]
    line=np.array(last['stations'])
    q=line[-1,:2]
    assert np.linalg.norm(q-np.array(first['stations'][0][:2]))<.001
    cutdir=unit(last['cuts'][-1])
    limit=0.
    for level in (-1,0,1):
        surfaces=[]
        for name in (left,right):
            tri=triangles(name,level)
            z=tri[:,:,1].mean(1)-line[-1,2]
            bounds=(4.33,4.8) if last['walk_height'] else (5.15,5.55)
            surfaces.append(Surface(tri[(z>bounds[0])&(z<bounds[1])] if last["walk_height"] else tri))
        for d in (-.49,-.29,.02):
            h,k=[surface.height(q+cutdir*d,.0005) for surface in surfaces]
            limit=max(limit,abs(h-k))
            assert abs(h-k)<.01,(left,right,d,h,k)
    print('Стык',left,right,round(limit*1000,3),'мм')

# Проверка контакта постели раствора с обеими сетками на нескольких высотах.
def contour(name,h,level):
    segments=[]
    for tri in triangles(name,level):
        if not tri[:,1].min()<h<tri[:,1].max():continue
        pts=[]
        for a,b in zip(tri,np.roll(tri,1,axis=0)):
            if (a[1]<h)!=(b[1]<h):pts.append((a+(b-a)*((h-a[1])/(b[1]-a[1])))[[0,2]])
        if len(pts)==2:segments.append(LineString(pts))
    return unary_union(segments)
for level in (-1,0,1):
    for h in ((2.415,3.719) if level<0 else (2.415,3.719,5.12)):
        shapes=[contour(k,h,level) for k in ('SchlossReturn1','SchlossWalk','Schlosstor','SchlossReturn0')]
        assert all(not g.is_empty for g in shapes)
        print('Schloßthor',level,h,[round(a.distance(b)*1000,2) for a,b in zip(shapes,shapes[1:])])

        for i,k in enumerate(('FugeNord','FugeSued'),1):
            joint=contour(k,h,level).convex_hull
            assert joint.intersects(shapes[i]) and joint.intersects(shapes[i+1]), (k,h,level)
