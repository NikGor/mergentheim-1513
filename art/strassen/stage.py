"""Штатная сборка, только в изолированной копии. Строка каталога остаётся trial."""
import json
import os
import numpy as np
from surface import CACHE, HERE, ROOT, faces
from clearance import corner, straight, wagon, pond_lane, POND_WAY
from layout import CROSSINGS, AXIS, at
from stadtaufbau.assemble import prepare, Model, digest
from water import WETTE, WETTE_H, WETTE_FLOOR


def packed_poses(poses):
    # По четыре пятна колёс и три прямоугольника. В Godot считаются касания,
    # в плане отдельно проверяется непрерывная огибающая.
    return [[np.round(w,6).tolist(),np.round(boxes,6).tolist()] for boxes,w in poses]


def main():
    project=CACHE/'proj'
    target=project/'assets/city'
    assert (project/'assets/stadt.glb').is_file(), 'Начните с run.sh init'
    row=json.loads((HERE/'placement.json').read_text())
    assert row['scene']=='04_Game' and row['status']=='trial'
    pond=json.loads((HERE/'wette.json').read_text())
    upper=json.loads((HERE/'upper.json').read_text())
    trial=[row,pond,upper]
    if os.environ.get('ROAD_BRIDGE')=='1':
        bridges=json.loads((ROOT/'art/bruecken/city.json').read_text())
        trial.append(next(r for r in bridges if r['asset']=='ObererSteg'))
    if os.environ.get('ROAD_GARDEN')=='1':
        rows=json.loads((ROOT/'art/gruen/city.json').read_text())['items']
        water=[r for r in rows if r['asset'] in ('WettePool','WetteEdge')]
        assert len(water)==2 and not any(r['collision'] for r in water)
        trial+=water
    # Повторно брать только проверенные GLB с той же исходной сценой, кодом
    # экспортёра и палитрой. Как в основной сборке, подготовка сверяет хеши.
    catalog=target/'manifest.json'
    old=json.loads(catalog.read_text()) if catalog.exists() else {'items':[]}
    old.setdefault('files',{})
    manifest=prepare(project,target,[dict(r,status='accepted') for r in trial],old,{})
    manifest['files']={f.name:digest(f) for f in target.glob('*.glb')}
    catalog.write_text(json.dumps(manifest))
    for item in manifest['items']:
        print('assembly',item)
    lid=Model(target/(upper['id']+'.glb'))
    check_upper(lid,Model(project/'assets/stadt.glb'))
    if any(item['asset']=='ObererSteg' for item in manifest['items']):
        check_ramp(lid,Model(target/'oberes_tor_steg.glb'))
    basin=Model(target/(pond['id']+'.glb'))
    for layer in ('COL_wette','SM_wette_LOD0'):
        shore=basin.floor(layer)
        mismatch=max(abs(shore.height(p)-WETTE_H) for a,b in zip(WETTE,WETTE[1:]+WETTE[:1])
                     for p in np.linspace(a,b,101))
        assert mismatch<.01 and abs(shore.height([-21.,148.])-WETTE_FLOOR)<.01
        print(layer,'707 rim probes, max mm',round(mismatch*1000,4))
    signs=next(p for p in basin.batches('SM_wette_LOD0')
               if basin.data['materials'][p['material']]['name']=='MAT_Sign')
    stamps=basin.array(signs['attributes']['TEXCOORD_0'])
    assert stamps.min()>=.75781 and stamps.max()<=.99219  # GLB переворачивает второй компонент.
    travel(project,target,row,manifest)


def check_upper(lid,base):
    from upper import WIDTH, DEPTH, loc, deck
    ground=base.floor('SM_Boden_Stadt')
    sites=[(loc(x,y),deck(y)) for x in np.linspace(-WIDTH,WIDTH,9) for y in np.linspace(-DEPTH,0,156)]
    before=[ground.height(p)-h for p,h in sites]
    print('Upper old ground protrusion mm',round(max(before)*1000,3))
    for k in ('COL_upperdeck','SM_upperdeck_LOD0'):
        plane=lid.floor(k,True)
        gap=[abs(plane.height(p,.00001)-h) for p,h in sites]
        assert max(gap)<.01
        print(k,len(sites),'deviation mm',round(max(gap)*1000,3))
        # Полоса под жёлобом мельниц по оси моста. Торец в нуле проверен выше.
        head=min(2.348726+.0015485*y-.08-plane.height(loc(x,y),.00001)
                 for x in [-.376,0.,.376] for y in np.linspace(.002,2.60,130))
        print('Upper grain to channel mm',round(head*1000,3))
        assert head>0


def check_ramp(lid,bridge):
    """Проверяем боковые стыки, обе колеи на входе и переход на мост."""
    from upper import WIDTH, DEPTH, TOP, loc, PLANKS
    for kind in ['COL','SM']:
        suffix='_LOD0' if kind=='SM' else ''
        side=bridge.floor(kind+'_ObererSteg'+suffix)
        road=lid.floor(kind+'_upperdeck'+suffix)
        stations=np.unique(np.r_[np.linspace(-DEPTH,-.001,156),np.linspace(-DEPTH,0.,PLANKS+1)[:-1]])
        seam=[road.height(loc(x,y),1e-5)-TOP-side.height([x,-y],.0001)
              for x in (-WIDTH,WIDTH) for y in stations]
        jumps=[]
        for x in (-.79,.79):
            # Обе пары колёс выходят с города на крылья моста.
            h=road.height(loc(x,-DEPTH-.001),1.e-5)
            jumps.append(abs(TOP+side.height([x,DEPTH-.001])-h))
        print(kind,'upper side seam mm',np.round([min(seam)*1000,max(seam)*1000],3),
              'upper wheel discontinuity mm',np.round(np.array(jumps)*1000,3))
        assert max(map(abs,seam))<.020 and max(jumps)<.002


def travel(project,target,row,manifest):
    city=Model(project/'assets/stadt.glb')
    s=Model(target/(row['id']+'.glb'))
    tags={s.data['materials'][p['material']]['name']:p['attributes'] for p in s.batches('SM_strassen_LOD0')}
    for name in ['MAT_Limestone','MAT_Oak_Old','MAT_Oak_Fresh']:
        assert 'TEXCOORD_1' in tags[name], name
    print('Piece verified',list(tags))
    floor=s.floor('COL_strassen')
    skin=s.floor('SM_strassen_LOD0',walkable_only=True)
    physical=[]
    display=[]
    base=[]
    homes=list(faces(city))
    for f in homes:
        a,b=f['face']
        for p in np.linspace(a,b,151):
            for d,mesh in [(physical,floor),(display,skin)]:
                d.append(mesh.height(p)-f['floor'])
            base.append(physical[-1]+f['floor']-f['bottom'])
    print('foundation',len(base),'overlap min',min(base),'max',max(base),
          'sill-to-face',min(physical),max(physical),'skin',min(display),max(display))
    assert min(base)>0 and max(abs(np.asarray(physical)))<.09
    assert np.max(np.abs(np.subtract(physical,display)))<.01
    paths=[['pond_lane',*POND_WAY],['shore',[-27.,148.20],[-24.94,148.20]]]
    if any(item['asset']=='ObererSteg' for item in manifest['items']):
        from upper import loc
        for x in (-.79,0,.79):
            paths.append(['upper_'+str(x),loc(x,-3.),loc(x,3.8)])
        paths.append(['upper_across',loc(-1.32,-1.37),loc(1.32,-1.37)])
    for f in homes:
        c,u=np.array(f['center']),np.array(f['out'])
        paths.append([f"door{f['id']}",(c+1.12*u).tolist(),(c-.29*u).tolist()])
    for axis,spans in CROSSINGS.items():
        for a,b in spans:
            z=(a+b)/2
            paths.append([f'cross{axis}_{z}',[axis-1.10,z],[axis+1.10,z]])
    paths.extend([['seam_west',[-100.,57.5],[-94.,57.5]],['seam_north',[-5.,45.],[-5.,52.]],
                  ['seam_south',[1.,79.],[1.,84.]]])
    lane=[[x,at(AXIS,x)] for x in [-94,-80,-60,-35,-21.1,10.]]
    paths.append(['road',*lane])
    for sign in (-1,1):
        paths.append(['kerb_'+str(sign),*[[x,z+sign*1.41] for x,z in lane]])
    poses=[straight(raw=True),corner(-17,raw=True),corner(-17,1,raw=True),pond_lane(raw=True)]
    q=dict(paths=paths,facades=homes,wagon=[packed_poses(p) for p in poses],
           radius=[wagon.REAR_R,wagon.FRONT_R],probes=[p for item in manifest['items'] for p in item.get('probes',[])])
    (project/'travel.json').write_text(json.dumps(q,separators=(',',':')))


if __name__=='__main__':
    main()
