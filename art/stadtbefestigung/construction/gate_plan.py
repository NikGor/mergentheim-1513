"""Координаты в метрах от городского порога. +Y в поле, у Oberes Tor +X на запад."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
# Ключ, ширина, глубина, карниз, конёк, полупроезд, смещение центра от проезда.
GATES = {
    'O': ('OberesTor', 6.6, 9., 17.15, 22.2, 1.62, 0.),
    'B': ('Burggassentor', 6.8, 9., 15.6, 21.6, 1.62, 0.),
    'M': ('Muehlwehrtor', 8.5, 8., 15.5, 20.8, 1.55, -.8),
    'H': ('Hadertor', 6.4, 7., 17.4, 22.6, 1.55, 0.),
}
SHIFT = 2.85
OUTER = (24.9, 28.9)
RADIUS = 1.86


def site(key):
    name, width, depth, _, _, _, mid = GATES[key]
    file = 'west.json' if key == 'M' else 'placement.json'
    row = next(r for r in json.loads((HERE.parent / file).read_text()) if r['asset'] == name)
    bridge = next(r for r in json.loads((ART / 'bruecken/city.json').read_text())
                  if r['id'] == row['replaces'][0][3:].replace('-', '_') + '_steg')
    origin = np.array(row['origin'])
    y = origin[:2] - row['street']
    y /= np.linalg.norm(y)
    axes = np.array([[-y[1], y[0]], y])

    def local(points):
        return (np.asarray(points) - origin[:2]) @ axes.T

    # Порог M в размещении дан по центру ствола, а в чертеже по оси дороги.
    ends = local([bridge[k][:2] for k in ('origin', 'end')])
    ends[:, 0] += mid
    assert abs(ends[0, 0]) < .03 and depth < ends[0, 1] < ends[1, 1]
    heights = np.array([bridge[k][2] for k in ('origin', 'end')]) - origin[2]
    return local, np.column_stack((ends, heights))


def axis(y):
    """Два плавных поворота между прямыми порогами, затем возврат на L30."""
    def ease(a, b):
        t = np.clip((y-a)/(b-a), 0., 1.)
        return t*t*(3-2*t)
    return SHIFT * ease(10., 24.5) - (SHIFT+2.4) * ease(29., 43.)


def check():
    sys.path.insert(0, str(ART / 'stadtmodell'))
    from plan import read_plan
    plan = {r['id']: r['subs'][0][0] for rows in read_plan().values() for r in rows if r['id']}
    for key, (name, width, depth, _, _, _, mid) in GATES.items():
        local, ends = site(key)
        corners = local(plan['oberes-tor' if key == 'O' else name.lower()])
        assert np.allclose(np.sort(corners, axis=0), np.sort(
            [(x,y) for x in (-width/2,width/2) for y in (0.,depth)], axis=0), atol=.001)
        print(name, 'мост от порога', ends.round(3).tolist())
    local, ends = site('O')
    for key in ('gaerten-sued', 'brunnengaerten', 'dominikaner-bezirk', 'stadtbach-feed'):
        p = local(plan[key])
        print(key, 'граница', p[np.linalg.norm(p-[0, 27], axis=1).argmin()].round(2))
    # Разделяющие оси для прямоугольника двора с домиками и трёх соседей.
    assert min(local(plan['gaerten-sued'])[:, 1]) > OUTER[1]
    assert max(local(plan['brunnengaerten'])[:, 0]) < -10
    assert max(local(plan['dominikaner-bezirk'])[:, 1]) < 4.5
    assert np.linalg.norm(local(plan['stadtbach-inlet'])[0]-ends[0, :2]) < .001
    # Жёсткий кузов и упряжка соединены в одной точке. Проверяем сразу оба
    # направления и всю ширину, в том числе углы при пересечении плоскости арки.
    fence = local(plan['gaerten-sued-zaun'])
    assert np.all(np.diff(fence[:, 1]) > 0)
    road = local(plan['weg-sued'])
    turn = road[road[:, 1] < 43.01]
    assert np.max(abs(axis(turn[:, 1]) - turn[:, 0])) < .001
    for sign in (-1, 1):
        gap = np.inf
        margin = np.inf
        garden = -np.inf
        old = np.inf
        joint = np.arange(-4., 47., .025)
        for length, half in ((-sign*3.6, 1.2), (sign*3.4, .94)):
            lo, hi = np.full_like(joint, 0.), np.full_like(joint, length)
            for _ in range(22):
                d = (lo+hi)/2
                dx = axis(joint+d)-axis(joint)
                mask = np.hypot(d, dx) < abs(length)
                lo, hi = np.where(mask, d, lo), np.where(mask, hi, d)
            for t in np.linspace(0, 1, 81):
                for edge in (-half, half):
                    x = axis(joint)+t*dx+edge*d/abs(length)
                    y = joint+t*d-edge*dx/abs(length)
                    for a,b,c,r in [(0,9,0,1.62), (*OUTER,SHIFT,RADIUS)]:
                        inside = (a <= y) & (y <= b)
                        gap = min(gap, np.min(r-abs(x[inside]-c)))
                    deck = (ends[0,1] < y) & (y < ends[1,1])
                    prev = np.interp(y[deck], ends[:,1], ends[:,0])
                    old = min(old, np.min(2.1-abs(x[deck]-prev)))
                    margin = min(margin, np.min(2.2-abs(x[deck]-axis(y[deck]))))
                    outside = (y >= fence[0,1]) & (y <= fence[-1,1])
                    garden = max(garden, np.max(x[outside] - np.interp(y[outside], fence[:,1], fence[:,0])))
        print('Направление',sign,'запас арка / новый настил / старый / до ограды',
              np.round([gap, margin, old, -garden-.09], 3))
        assert gap > .1 and margin > .3 and old < 0 and -garden-.09 >= .5


if __name__ == '__main__':
    check()
