"""Июльский рынок и работа у дверей. На входе assets игры и новый путь ведомости."""
import json
from math import radians, sin, cos
from pathlib import Path
import sys
import numpy as np
from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'art/stadtmodell')]
from stadtaufbau.geometry import Model, axes

# Габарит в плане с выступами навеса, ручками и шестом. Начало модели у оси стола.
SITES = [
    ('DyeStand', 'cloth_merchant', 'marktplatz', -6.3, -15.6, 88, 2.58, 1.29, 0, .22),
    ('FishBoard', 'town_hall', 'marktplatz', 14.42, -14.5, -85, 2.92, 1.03, 0, .09),
    ('BreadBoard', 'town_hall', 'marktplatz', 19.3, -15.6, -91, 2.2, .84, 0, 0),
    ('Kram', 'spicer', 'marktplatz', -6.56, 13.18, 90, 2.54, 1.24, 0, .11),
    ('FleshFrame', 'butcher', 'hadergasse', 23.37, -37.4, -90.48, 1.78, .8, 0, 0),
    ('ShoeCase', 'saddler', 'hadergasse', 26, -62.96, -99.639, 1.4, .5, 0, 0),
    ('HornAnvil', 'smithy', 'rammelgasse', 81.18, 35.83, -57.114, .86, .44, 0, 0),
    ('CooperCask', 'cooper', 'ochsengasse', -108.5, 58.45, 171.192, .93, .88, 0, .045),
    ('Shears', 'tailor', 'burgstrasse', 71.62, -3.23, -172.073, 1.74, .74, 0, 0),
    ('OvenCart', 'baker', 'hadergasse', -24.4, -156.2, 90, 2.38, 1.43, .331, -.03),
    ('Peel', 'baker', 'hadergasse', -28.328, -152.69, 90, .38, .28, .045, .025),
    ('NetBale', 'cloth_merchant', 'marktplatz', -16.84, -13.02, 96.155, 1.38, .92, 0, 0),
    ('BarrelCart', 'carter_yard', '', 13.6, -210.1, 0, 3.04, 1.76, .455, .035),
]


def sites(assets):
    city = assets / 'city'
    items = {i['id']: i for i in json.loads((city/'manifest.json').read_text())['items']}
    plan = json.loads((ROOT/'art/haeuser/stadt.json').read_text())
    places = {i['id']: i for i in plan['places']}
    paths = plan['passages'] + list(plan['drives'].values())
    paths += [b['door'] for b in plan['buildings'] if b.get('door')]
    paths += [w['approach'] for w in plan['wells'] if w.get('approach')]
    clear = [LineString(p['path']).buffer(p['width']/2) for p in paths if len(p['path'])>1]
    clear += [Point(w['at']).buffer(w['radius']) for w in plan['wells']]
    # Две колеи площади из art/strassen/markt/platz.py и подход к Marktbrunnen.
    z = np.arange(-30, 70, .1)
    main = np.interp(z, [-30,-14,0,13,39,69], [6,4,.3,-1,-.6,.45])+.15*np.sin(.43*z)
    side = -10.52+.28*np.sin(.22*z)+.045*z-1.14*np.exp(-((z+11)/10)**2)
    clear += [LineString(np.column_stack((x,z))).buffer(1.2) for x in (main,side)]
    clear += [Point(12,-6).buffer(2)]
    floors, rows = {}, []
    for name, owner, street, x, z, angle, width, depth, dx, dz in SITES:
        place = 'place.' + owner
        base = np.array([x,z])
        a = radians(angle)
        rot = axes([sin(a),cos(a)])
        box = Polygon([base + rot @ [dx+u*width/2,dz+v*depth/2]
                       for u,v in ((1,1),(1,-1),(-1,-1),(-1,1))])
        gap = min(box.distance(p) for p in clear)
        assert place in places and gap > 0, (name,gap)
        clear.append(box)
        if not street:
            assert any(y['id'] in places[place]['yards'] and
                       Polygon(y['polygon'][0],y['polygon'][1:]).contains(box) for y in plan['yards'])
            floor = Model(assets/'stadt.glb').floor('SM_Boden_Stadt')
        else:
            if street not in floors:
                floors[street] = Model(city/(street+'.glb')).floor('COL_'+items[street]['asset'],True)
            floor = floors[street]
        h = floor.height(base)
        if name=='OvenCart':
            h = min(floor.height(base+rot@[-.258,v]) for v in (-.573,.573))
        if name=='BarrelCart':
            h = min(floor.height(base+rot@[u,v]) for u in (-.564,.564) for v in (-.728,.728))
        print(name, round(h,3), 'просвет', round(gap,3))
        point = dict(at=[x,z,round(h,5)], angle=angle, scale=1., place=place)
        rows.append(dict(id='gear_'+name.lower(), asset=name, kind='prop', scene='Handwerk',
                         source='art/geraete/Handwerk.blend', status='later' if name in ('ShoeCase','HornAnvil','OvenCart') else 'trial',
                         distance=60, points=[point]))
    return rows


if __name__ == '__main__':
    source, dest = map(Path, sys.argv[1:])
    rows = sites(source)
    for state, path in [('trial',dest), ('later',dest.with_name(dest.stem+'_later.json'))]:
        with path.open('x') as out:
            out.write('{"items": [\n  ' + ',\n  '.join(json.dumps(r) for r in rows if r['status']==state) + '\n]}\n')
