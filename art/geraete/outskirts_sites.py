"""Привязки за стеной. Передать исходный stadt.glb и путь новой ведомости."""
from math import atan2, degrees
from pathlib import Path
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'art/stadtmodell')]
from stadtaufbau.geometry import Model
from plan import read_plan
from shapely.geometry import LineString


def sites(path):
    model = Model(path)
    ground = model.floor('SM_Boden_Stadt')
    meadow = model.floor('SM_Wiesen')
    rows = []

    def spot(p, angle=0, floor=meadow):
        return dict(at=[*np.round(p, 5), round(floor.height(p), 5)], angle=round(angle, 5), scale=1.)

    def road(start, end, distance):
        axis = np.subtract(end, start)
        axis /= np.linalg.norm(axis)
        return spot(start + distance * axis, degrees(atan2(-axis[0], -axis[1])), ground)

    def row(name, points, radius):
        rows.append(dict(id='gear_'+name.lower(), asset=name, kind='prop', scene='Outskirts',
                         source='art/geraete/Outskirts.blend', status='trial', distance=radius, points=points))

    # Первый прямой участок L30 за каждым настилом.
    row('TollBeam', [road((-257.489352, 18.574669), (-276, 33), 3.4),
                     road((54.453, -252.35), (68, -281), 8)], 130)
    # Поверхность луга на 25 мм выше основы. Здесь важен контакт с тканью.
    row('Bleach', [spot((14., -637.))], 80)
    cart, mark = np.array([37., -683.]), np.array([-17., -683.])
    ray = LineString([mark, mark + 100*(mark-cart)])
    gap = min(ray.distance(LineString(points)) for road in read_plan()['L30']
              for points, _ in road['subs'] if len(points)>1)
    assert gap > 10, gap
    print('L30, м от продолжения оси до дороги', round(gap, 3))
    row('ShootCart', [spot(cart, 90)], 115)
    row('Mark', [spot(mark, 90)], 115)
    # Вход за спиной стрелков. У мишени ограда непрерывна.
    fence = [spot((x,z)) for z in (-689.,-677.) for x in range(-23,40,3)]
    fence += [spot((x,z),-90) for x in (-23.,40.) for z in range(-689,-677,3)
              if not (x == 40 and z == -683)]
    row('Rails', fence, 95)
    return rows


if __name__ == '__main__':
    source, dest = map(Path, sys.argv[1:])
    rows = sites(source)
    with dest.open('x') as out:
        out.write('{"items": [\n  ' + ',\n  '.join(json.dumps(row) for row in rows) + '\n]}\n')
