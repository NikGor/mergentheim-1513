"""Лист 17. Оси из чертежей ворот, башни, госпиталя и монастыря."""
from pathlib import Path
import json
import sys
import numpy as np
from shapely.geometry import Polygon, LineString
from handwerk_sites import ROOT, Model, axes
from stadtaufbau.geometry import unit
from routes import GATES, corridor, roads
from access import sweep
from plan import read_plan
import shapely as sh

NEW={'GuardTable':(2.85,1.42),'WatchRack':(3.60,.91),
     'SpitalKettle':(2.60,1.19),'KitchenHearth':(2.23,1.1)}

# U, V, поворот от местного фасада, масштаб, подъём.
SITES={
    'OberesTor':[('GuardTable',-8.03,21.77,90,1,0),('Trough',6.47,18.79,-90,1,0)],
    'SchlossBastei':[('WatchRack',0,7.86,0,1,0),('FireBarrel',-2.398,7.433,0,.81,0)],
    'Burggassentor':[('GuardTable',3.301,32.918,90,.93,0),
                     ('Bench',3.024,30.699,90,.93,0),('Lamp',3.024,30.318,90,1,0)],
    'Spital':[('SpitalKettle',23.057,-12.534,90,1,0),('Bench',20.284,-14.591,0,1,0)],
    'Dominikaner':[('KitchenHearth',9.69,-24.647,0,1,0)],
}


def read(file):
    doc=json.loads((ROOT/'art'/file).read_text())
    return doc if isinstance(doc,list) else doc['items']


def frame(r):
    o=np.array(r['origin'])
    front=unit(o[:2]-r['end'][:2]) if 'end' in r else unit(r['street']-o[:2])
    return o,axes(front)


def local(name,u,v):
    if name=='Spital':
        u,v=u-24.66,v+7.94
    if name=='Dominikaner':
        u,v=-v,u
    return np.array([u,-v])


def placement(assets,bridge):
    rows={r['asset']:r for f in ('spital/city.json','dominikaner/city.json','schloss/city.json',
          'stadtbefestigung/placement.json','stadtbefestigung/torzwinger.json') for r in read(f)}
    library={r['asset']:r for r in read('geraete/placement.json')}
    ground=Model(assets/'stadt.glb').floor('SM_Boden_Stadt')
    deck=Model(bridge).floor('COL_Torzwinger')
    start,orient=frame(rows['Torzwinger'])
    plan=read_plan()
    by={e['id']:e for layer in plan.values() for e in layer if e['id']}
    gates=[sweep(corridor(k,by),True)[1] for k in GATES]
    lanes=[sweep(path)[1] for path in roads(plan).values()]
    traffic=sh.union_all([sh.union_all(parts) for parts in gates+lanes])
    result={}
    for name,group in SITES.items():
        o,R=frame(rows[name])
        def at(u,v):
            return o[:2]+R@local(name,u,v)
        keep=[traffic]
        if name=='SchlossBastei':
            # По оси прохода листа 62. Ширина 1,20 м, границы 5,763 и 6,963.
            keep=[LineString([at(x,6.363) for x in (-7,7)]).buffer(.6)]
        if name=='Spital':
            keep.append(LineString([at(*uv) for uv in [(12,-9.19),(24.66,-9.6),(28.1,-10.52),(32.5,-11.15)]]).buffer(.6))
        if name=='Dominikaner':
            keep.append(LineString([at(-13,-23.84),at(6,-20.4),at(17.95,-20.4)]).buffer(.6))
        for key,u,v,turn,scale,lift in group:
            pos=at(u,v)
            angle=np.degrees(np.arctan2(R[0,1],R[1,1]))+turn
            a=np.radians(angle)
            M=axes([np.sin(a),np.cos(a)])
            if key in NEW:
                w,d=NEW[key]
                source='art/geraete/Courts.blend'
                scene='Courts'
            else:
                r=library[key]
                source,scene=r['source'],r['scene']
                lo,hi=Model(assets/'city'/(r['id']+'.glb')).bounds('SM_'+key+'_LOD0')
                w,_,d=hi-lo
            box=Polygon([pos+M@[i*w*scale/2,j*d*scale/2] for i,j in ((1,1),(1,-1),(-1,-1),(-1,1))])
            if key!='Lamp':
                gap=min(p.distance(box) for p in keep)
                print(name,key,'запас',round(gap,3))
                assert gap>0,(key,pos)
                keep.append(box)
            if name=='OberesTor':
                # Обе подкладки корыта должны касаться наклонного настила.
                feet=(-.597,.597) if key=='Trough' else (0.,)
                h=start[2]+min(deck.height(orient.T@(pos+M@[x,0]-start[:2])) for x in feet)
            elif name=='SchlossBastei':
                h=rows['SchlossWehrsteg']['origin'][2]
            else:
                h=ground.height(pos)
            if key=='Bench':
                h=min(ground.height(pos+M@[x*scale,0]) for x in (-.638,.638))
                seat=h+.47*scale
            if key=='Lamp':
                h=seat

            row=result.setdefault(key,dict(id='yards_'+key.lower(),asset=key,kind='prop',scene=scene,
                source=source,status='trial',distance=40,points=[]))
            row['points'].append(dict(at=[*pos.round(6),round(h+lift,6)],angle=round(angle,6),scale=scale))
    return list(result.values())


if __name__=='__main__':
    items=placement(*map(Path,sys.argv[1:3]))
    Path(sys.argv[3]).write_text('{"items": [\n  '+',\n  '.join(json.dumps(r) for r in items)+'\n]}\n')
