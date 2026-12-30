"""Проверка положения на фактической серой подложке. Уровень пола задаёт коробка."""
from pathlib import Path
import sys
import json
import numpy as np
from shapely.geometry import Polygon, LineString
from layout import HERE, TOWN, read

ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from stadtaufbau.assemble import resolve, facade, accepted
from stadtaufbau.geometry import Model, axes


def measure():
    base = Model(ROOT/'game/assets/stadt.glb')
    floor = base.floor('SM_Boden_Stadt')
    other = {r['id']:Polygon(r['outline']) for r in json.loads(TOWN.read_text())['buildings']}
    plans = read()
    trial = [p.row_for_city() for p in plans]
    if list(accepted(trial)):
        raise ValueError('Остов попадает в город до приёмки')
    owners = {}
    buildings = {}
    for p,row in zip(plans,trial):
        _,names,anchors = resolve(row,base,owners)
        assert not anchors
        origin,n = facade(base,names[0],row['street'],dict(width=p.w,depth=p.d))
        def xy(x,y):
            return origin[:2]+axes(n)@[x,-y]
        def extent(eave,lip,back):
            return Polygon([xy(x,y) for x,y in [(-p.h-eave,-lip),(p.h+eave,-lip),
                                                (p.h+eave,p.d+back),(-p.h-eave,p.d+back)]])
        box = extent(0,0,0)
        threshold = []
        for y in (-.045,p.d+.045):
            z = 0 if p.wicket else p.door.bottom
            threshold.append([round(1000*(origin[2]+z-floor.height(xy(x,y))),1)
                              for x in np.linspace(p.door.left,p.door.right,17)])
        axis,gate_levels = None,[]
        if p.gate:
            # Кратчайшее расстояние от исходного пути воза до обеих щёк.
            path = LineString(p.drive['path'])
            axis = round(1000*min(path.distance(LineString([xy(x,y),xy(x,v)]))-p.drive['width']/2
                                  for x in (p.gate.left,p.gate.right)
                                  for y,v in ((0,.315),(p.d-.315,p.d))),1)
            for y in (-.045,p.d+.045):
                screen = [round(float(1000*(origin[2]-floor.height(xy(x,y)))),1)
                          for x in np.linspace(p.gate.left,p.gate.right,17)]
                gate_levels.append([min(screen),max(screen)])
        shift = float(np.linalg.norm(origin[:2]-p.row['door']['path'][0]))
        buildings[p.id] = dict(box=box,roof=extent(.215,p.jet+.23,.22),
            side=[LineString([xy(s*p.h,0),xy(s*p.h,p.d)]) for s in (-1,1)],
            stats=dict(name=p.name,datum_m=round(float(origin[2]),4),door_mm=round(1000*shift,1),
                       outline_mm=round(1000*box.hausdorff_distance(other[p.id]),1),
                       drive_mm=axis,gate_levels_mm=gate_levels,thresholds_mm=[[float(min(v)),float(max(v))] for v in threshold]))
    for k,item in buildings.items():
        stats = item['stats']
        obstacles = [buildings[key]['box'] if key in buildings else shape for key,shape in other.items() if key!=k]
        stats['gap_mm'] = [round(1000*min(o.distance(line) for o in obstacles),1) for line in item['side']]
        stats['conflicts'] = {other['stats']['name']:round(area,4) for key,other in buildings.items()
                              if k!=key and (area:=item['roof'].intersection(other['roof']).area)>.0001}
    return [v['stats'] for v in buildings.values()]


if __name__=='__main__':
    data = measure()
    for row in data:
        print(row)
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
