"""Примерка к серому макету и проверка предлагаемого пути. Ничего не публикует."""
import json
from pathlib import Path
import sys

from shapely.geometry import LineString, MultiPoint, Point, Polygon
from exterior import proxy
from frame import DOOR, D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from stadtaufbau.assemble import Model, accepted, facade, read, resolve
from stadtaufbau.geometry import axes


def main():
    row = read(HERE / 'city.json')
    model = Model(HERE / 'Ochsenwirt.glb')
    spec = json.loads(model.nodes['COL_Ochsenwirt']['extras']['plot'])
    assert [spec['x'],spec['z']]==row['plot'] and [spec['sx'],spec['sz']]==row['street']
    if row['status']=='trial':
        assert not list(accepted([row]))
    base = Model(ROOT / 'game/assets/stadt.glb')
    _,names,required = resolve(row,base,{})
    assert required == ['ANCHOR_place__tavern_ox']
    anchor = next(n for n in model.data['nodes'] if n['name']==required[0])
    start,front = facade(base,names[0],row['street'],spec)
    orient = axes(front)
    print('Порог X, Z, h',start,'фасад',front)

    def city(x,y):
        return tuple(map(float,start[:2]+orient @ [x,-y]))

    x = sum(DOOR)*.5
    gate = city(x,0)
    yard_gate = city(x,D)
    ax,ah,az = anchor['translation']
    print('Якорь X, Z, h',*city(ax,-az),start[2]+ah)
    print('Улица, двор',gate,yard_gate)
    assert abs(ax-x)<1.e-5
    slope = base.floor('SM_Boden_Stadt')
    for label,y in [('Улица',-.11),('Двор',D+.11)]:
        gaps = [start[2]+ah-slope.height(city(DOOR[0]+j*(DOOR[1]-DOOR[0])/16,y))
                for j in range(17)]
        print(label,'перепад у порога, мм',round(min(gaps)*1000,1),round(max(gaps)*1000,1))
        assert min(gaps)>0 and max(gaps)<=.09
    layout = read(ROOT / 'art/haeuser/stadt.json')
    place = next(p for p in layout['places'] if p['id']=='place.tavern_ox')
    yard = next(y for y in layout['yards'] if y['id']==place['yards'][0])
    ground = Polygon(yard['polygon'][0],yard['polygon'][1:])
    route = LineString([city(x,D+.50),city(x,12.88),city(.40,13.3),city(0,14.4),
                        yard['exits'][0]['path'][0]])
    wood = next(p for p in proxy() if p.name=='Wood')
    stack = MultiPoint([city(a,b) for a,b,_ in wood.points]).convex_hull
    strip = route.buffer(.43)
    # От косяков до начала полосы относятся к проходу дома, сверяем отдельно.
    neck = LineString([yard_gate,route.coords[0]]).buffer(.43,cap_style='flat')
    assert ground.covers(stack) and ground.covers(strip)
    assert ground.buffer(.06).covers(neck)  # расхождение SVG и габарита серой коробки
    assert stack.disjoint(strip) and stack.disjoint(neck)
    print('Проход',list(route.coords),'запас до границы',strip.distance(ground.boundary))
    for item in yard['fixtures']:
        p = Point(item['at'])
        old = min(route.distance(p)-.43,stack.distance(p))-item['radius']
        print(item['type'],'зазор по исходной расстановке',round(old,3))
        if item['type']=='firewood':
            continue  # уже в доме
        if item['type']=='work_tavern':
            p = Point(city(-2.94,13.96))
            print('Предложенная площадка',list(p.coords))
        disc = p.buffer(item['radius'])
        assert ground.covers(disc) and all(disc.disjoint(g) for g in (strip,neck,stack))
    print('PASS yard')


if __name__=='__main__':
    main()
