"""Лист формы № 8. Без записи в план, только контуры и ось улицы."""
from pathlib import Path
import json
import sys
from shapely.geometry import LineString, MultiPoint, Point, Polygon

root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root/'art/stadtmodell'),str(root/'tools')]
from plan import read_plan
from stadtaufbau.geometry import Model


def check():
    model=Model(root/'game/assets/stadt.glb')
    floor=model.floor('SM_Boden_Stadt')
    center=Point(model.pose('SM_turm-8')[0][:2])
    plan=read_plan()
    rows=json.loads((root/'art/stadtmodell/lanes.json').read_text())['streets']
    lane=LineString(rows['14'])
    walls=next(e['subs'][0][0] for e in plan['L60'] if e['id']=='stadtmauer')
    assert abs(LineString(walls).distance(center)-2.8)<.001
    outlines=[Polygon(e['subs'][0][0]) for e in plan['L50']]
    nearest=min(h.distance(center) for h in outlines)-2
    houses=[]
    for name in model.nodes:
        if not name.startswith('SM_Haus_'):
            continue
        pos,rot=model.pose(name)
        if center.distance(Point(pos[:2]))<45:
            houses.append(MultiPoint(model.points(name)[:,[0,2]]@rot.T+pos[:2]).convex_hull)
    gap=min(h.distance(center) for h in houses)-2
    print('L50 / GLB',nearest,gap)
    assert min(nearest,gap)>=3.5
    margins=(lane.distance(center)-2,min(lane.distance(h) for h in houses),
             lane.distance(LineString(walls))-.8)
    print('От оси 14 до башни, дома, стены',margins)
    assert min(margins)>1.75
    for street in ['14','15']:
        point=LineString(rows[street]).intersection(center.buffer(25,256).boundary)
        print(street,point,floor.height([point.x,point.y])+1.65)
    return center,lane,houses,walls


if __name__=='__main__':
    check()
