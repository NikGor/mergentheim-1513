"""Пробы запада с продолжениями. Внешняя папка, game/assets/city принятой сборки, [--south | --north | --east]."""
import json,sys
from collections import Counter
from pathlib import Path
import numpy as np
from shapely.geometry import MultiPoint,LineString
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tools'))
from stadtaufbau.assemble import read,prepare,Model,write_patch,patches
from stadtaufbau.geometry import axes, Surface, unit, wall_axes, section
w,city=[Path(s).resolve() for s in sys.argv[1:3]]
east="--east" in sys.argv[3:]
north=east or "--north" in sys.argv[3:]
south=north or "--south" in sys.argv[3:]
assert not w.is_relative_to(root)
out=w/'city'
out.mkdir(exist_ok=True)
src=root/'art/stadtbefestigung'
rows=[]
fixtures={}
keys=['tower08','tower10','tower07','tower18','tower06','west_lime']
if south:keys.extend(['tower19','tower11','tower12','tower13'])
if north:keys.extend(['tower05','tower04','tower17','kreuzrain'])
if east:keys.extend(['tower14','tower15','tower02','tower01'])
for key in keys:
    for row in read(src/(key+'.json')):
        glb=w/'glb'/(row['id']+'.glb')
        # Ускоренный повтор на ранее экспортированных игровых GLB в пустом стенде.
        if glb.is_file() and glb.stat().st_mtime_ns>=(root/row['source']).stat().st_mtime_ns:
            row['source']=str(Path(row['source']).with_name(row['id']+'.blend'))
            fixtures[row['source']]=glb
        rows.append(dict(row,status='accepted'))
result=prepare(root/'game',out,rows,{'items':[]},fixtures)
base=Model(root/'game/assets/stadt.glb')
ground=base.floor('SM_Boden_Stadt')
seen={r['id'] for r in rows}
walls={r['asset']:r for r in read(city/'manifest.json')['items']
       if r['kind']=='wall' and r['id'] not in seen and r['axis']=='SM_Stadtmauer'}
for r in walls.values():r['file']=str(city/(r['id']+'.glb'))
for r in result['items']:
    r['file']=str(out/(r['id']+'.glb'))
    if r['kind']=='wall':walls[r['asset']]=r
lines=wall_axes()
masks={k:[] for k in lines}
spans=[]
for row in walls.values():
    interval,polys=section(row,Model(Path(row['file'])),ground,lines)
    spans.append((row['axis'],*interval,row))
    masks[row['axis']].extend(polys)
result['patches']=patches(base,out,[],masks,spans)
result['patches']['SM_Boden_Stadt']=write_patch(out/'SM_Boden_Stadt.dat',base.triangles('SM_Boden_Stadt'))
routes=[['WestNord','SchottenNord','HangSued','HangNord','Sieben','Wacht','FlussEck'],
        ['ZehnBogen','ZehnNord','SanzenSued','SanzenNord','WestSued']]
if south:
    routes[1][:0]=['OberWest','GerberRain','KalkGang','PostZwolf','ErkerGang','SuedEcke','WestKnie']
    routes.append(['KlosterGang','OberOst'])
if north:
    routes[0].extend(['Ried','Ufer','Fischer','Weiden','Rain','Winkel','NordSteg','CurtainTower'])
    routes[2][:0]=['Prediger','KreuzRain']
if east:
    routes[2][:0]=['BurgSued','GrabenRain','Tuerkengang','Kelterrain','Armrain','Armgang']
    routes.append(['CurtainEast','Hobach','AuBogen','Muenze','OstWinkel'])
for path in routes:
    for asset in path:
        if walls[asset]['id'] not in seen:result['items'].append(walls[asset])
if north:
    old=next(r for r in read(city/'manifest.json')['items'] if r['id']=='tower_03')
    result['items'].append(dict(old,file=str(city/'tower_03.glb')))
result['routes']=routes
lanes=read(root/'art/stadtmodell/lanes.json')['streets']
result['lane']=[[x,ground.height([x,z]),z] for x,z in lanes['14']]
if south:
    result['patches']['SM_Klostermauer']=write_patch(out/'SM_Klostermauer.dat',base.triangles('SM_Klostermauer'))
    tower=next(r for r in result['items'] if r['asset']=='Tower13')
    bypass=np.array([[x,1.8] for x in range(-10,11)])@axes(tower['front']).T+np.array(tower['origin'][:2])
    result['bypass']=[[x,ground.height([x,z]),z] for x,z in bypass]
result['added']=sorted(seen)
(out/'rows.json').write_text(json.dumps(result,indent=2))
for path in routes:
    for left,right in zip(path,path[1:]):
        last,first=walls[left],walls[right]
        line=np.array(last['stations'])
        q=line[-1,:2]
        assert np.linalg.norm(q-np.array(first['stations'][0][:2]))<.001
        cut=unit(last['cuts'][-1])
        limit=0.
        for prefix,suffix in [('COL_',''),('SM_','_LOD0'),('SM_','_LOD1')]:
            sets=[]
            for row in (last,first):
                m=Model(Path(row['file']))
                tri=np.concatenate([v[f] for v,_,f in m.triangles(prefix+row['asset']+suffix)]).astype(float)
                tri[:,:,[0,2]]=tri[:,:,[0,2]]@axes(row['front']).T
                tri+=np.array(row['origin'])[[0,2,1]]
                z=tri[:,:,1].mean(1)-line[-1,2]
                normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                flat=np.abs(normals[:,1])>.9*np.linalg.norm(normals,axis=1)
                sets.append(Surface(tri[(z>4.33)&(z<4.8)&flat]))
            for d in (-.6,-.29,.02):
                h,k=[surface.height(q+cut*d,.0004) for surface in sets]
                limit=max(limit,abs(h-k))
                assert abs(h-k)<.01,(left,right,d,h,k)
        print('Стык',left,right,round(limit*1000,3),'мм')
# Три ряда контрольных точек над ходом. Отсутствие одного ската
# у угла или пролёт без крыши проявляются даже при целом настиле.
if south:
    southern=('SuedEcke','WestKnie','ErkerGang','PostZwolf','KalkGang','KlosterGang')
    if north:southern+=('Ried','Ufer','Fischer','Weiden','Rain','Winkel','NordSteg','Prediger','KreuzRain')
    if east:southern+=('Tuerkengang','Kelterrain','Armrain','Armgang','Hobach','AuBogen','Muenze','OstWinkel')
    for lod in (0,1,2):
        all_tri=[]
        for r in result['items']:
            if r['asset'] not in (*southern,'Tower14','Tower15','Tower02','Tower01','Tower05','Tower04','Tower17','Tower19','Tower11','Tower12','Tower13'):continue
            model=Model(Path(r['file']))
            tri=np.concatenate([v[f] for v,_,f in model.triangles('SM_'+r['asset']+'_LOD'+str(lod))]).astype(float)
            tri[:,:,[0,2]]=tri[:,:,[0,2]]@axes(r['front']).T
            tri+=np.array(r['origin'])[[0,2,1]]
            all_tri.append(tri)
        roof=Surface(np.concatenate(all_tri))
        count=0
        for key in southern:
            stations=np.array(walls[key]['stations'])
            for i,(l,r) in enumerate(zip(stations,stations[1:])):
                dx,dz=unit(r[:2]-l[:2])
                pts=np.linspace(l,r,int(np.linalg.norm(r-l)*10)+1)
                for d in [-.55,-.29,.06]:
                    hits=[]
                    for x,z,h in pts[1:-1]:
                        q=[x+dz*d,z-dx*d]
                        top=roof.height(q)
                        if top-h<7.01:hits.append(q)
                        count+=1
                    assert not hits,(key,i,d,lod,len(hits),hits[:1])
        print('Над ходом LOD',lod,count)
houses=[]
for name in base.nodes:
    if name.startswith('SM_Haus_'):
        pos,rot=base.pose(name)
        houses.append(MultiPoint(base.points(name)[:,[0,2]]@rot.T+pos[:2]).convex_hull)
for r in result['items']:
    if r['kind']!='complex':continue
    model=Model(Path(r['file']))
    v=model.points('SM_'+r['asset']+'_LOD0')
    poly=MultiPoint(v[v[:,1]<2.][:,[0,2]]@axes(r['front']).T+np.array(r['origin'])[:2]).convex_hull
    gap=min(poly.distance(h) for h in houses)
    print(r['asset'],'верх',round(v[:,1].max(),3),'до дома',round(gap,3),'до улицы',round(min(poly.distance(LineString(p)) for p in lanes.values() if len(p)>1),3))
    assert gap>(3.5 if r["asset"] in ("Tower04","Tower05","Tower17","Tower14","Tower15","Tower02","Tower01") else 0)
    if r['asset']=='Tower13':
        from shapely import polygons,union_all
        wall=union_all([g for v,_,f in base.triangles('SM_Klostermauer') for g in polygons(v[f][:,:,[0,2]]) if g.area>1e-8])
        clearance=poly.distance(wall)
        print('До ограды у основания',round(clearance,3))
        assert clearance>1.75
        for name in base.nodes:
            if name.startswith('SM_dominikanerkloster'):
                pos,rot=base.pose(name)
                dist=poly.distance(MultiPoint(base.points(name)[:,[0,2]]@rot.T+pos[:2]).convex_hull)
                print(name,round(dist,3))
                assert dist>3.5

# Для двух выпусков с общей высотой сохраняется полное равенство тыла.
# При переходе на лист 66 совмещаем уровни фахверка по отметкам обвязок.
from muehl_rear import compare
compare(Model(city/'gate_west.glb'),Model(out/'gate_west.glb'))
if north:
    old=[r for k in ('placement','west','sanzen','schotten','luecken') for r in read(src/(k+'.json'))]
    omit={'tower_08','gate_west','curtain_schotten_north','curtain_tauberrain'}
    combined=[r for r in old if r['id'] not in omit]+[r for k in keys for r in read(src/(k+'.json'))]
    assert len({r['id'] for r in combined})==len(combined)
    assert len({r['asset'] for r in combined})==len(combined)
    refs=[k for r in combined for k in r.get('replaces',[])]
    assert len(set(refs))==len(refs) and set(refs)<=base.nodes.keys()
    assert all((root/r['source']).is_file() for r in combined)
    print('Укрепления',Counter(r['status'] for r in combined),'замен',len(refs))
    roots=[]
    drifts=0
    for key in ('Ried','Ufer','Fischer','Weiden','Rain','Winkel','NordSteg'):
        wall=walls[key]
        model=Model(Path(wall['file']))
        group='SM_'+key+'_LOD0'
        for part in model.batches(group):
            mat=model.data['materials'][part['material']]['name']
            if mat=='MAT_Earth':
                drifts+=model.array(part['indices']).size//30
            if mat!='MAT_Foliage':continue
            verts=model.array(part['attributes']['POSITION'])
            uv=model.array(part['attributes']['TEXCOORD_0'])
            assert np.all((uv*4).astype(int)==[3,1])
            foot=verts[uv[:,1]>.375]
            xy=foot[:,[0,2]]@axes(wall['front']).T+np.array(wall['origin'][:2])
            roots.extend(foot[:,1]+wall['origin'][2]-[ground.height(p) for p in xy])
    print('Наносы',drifts,'осока',len(roots)//4,'низ, м',min(roots),max(roots))
    assert -.13<min(roots)<=max(roots)<0
