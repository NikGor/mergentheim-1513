"""Сверка с планом и рельефом. Необязательный аргумент — архив DOM1 (см. README)."""

from math import cos, radians, sin
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
CITY = ROOT / 'art/stadtmodell'
sys.path[:0] = [str(ROOT / 'tools'), str(CITY)]
from geo import ORIGIN_E, ORIGIN_N
from land import Land
from plan import read_plan

# U от западной стены к хору, V поперёк, положительное направление примерно на север.
WEST = (-32.85, -68.35)
ANGLE = 5.5
C, S = cos(radians(ANGLE)), sin(radians(ANGLE))


def town(u, v):
    return WEST[0] + C*u - S*v, WEST[1] - S*u - C*v


def local(x, z):
    a, b = x-WEST[0], WEST[1]-z
    return C*a + S*b, C*b - S*a


def outline(plan):
    p = next(p for p in plan['L70'] if p['id'] == 'st-johannes')
    return [local(x, z) for x, z in p['subs'][0][0]]


def surface(path):
    from io import BytesIO
    from zipfile import ZipFile
    from PIL import Image
    # LGL-BW, DOM1, две смежные плитки от 22.02.2021. Читаем только окрестность.
    with ZipFile(path) as src:
        chunks = []
        for e, left, right in ((555, 940, 1000), (556, 0, 25)):
            name = next(n for n in src.namelist() if n.endswith(f'dom1_32_{e}_5482_1_bw_2021.tif'))
            with Image.open(BytesIO(src.read(name))) as im:
                chunks.append(np.array(im.crop((left, 587, right, 659))))
    r, t = np.mgrid[587:659, 940:1025]
    u, v = local(t+555000.5-ORIGIN_E, ORIGIN_N-(5482999.5-r))
    h = np.hstack(chunks) - 205.5
    # Интервал — только внутренние участки скатов. Не используем смешанные пиксели на контуре.
    for a,b,y1,y2 in [(1.5,29.8,-4.5,-.6), (1.5,29.8,.6,4.4),
                      (1.5,29.8,5.8,9.8), (1.5,29.8,-9.8,-5.9),
                      (32,44,1,4.6), (39,45,-4.8,-1), (1,8,-14,-11), (24,30,-13,-11)]:
        m = (u>a) & (u<b) & (v>y1) & (v<y2)
        slope, offset = np.polyfit(v[m],h[m],1)
        err = np.std(h[m]-slope*v[m]-offset)
        print(f'U {a}:{b}, V {y1}:{y2} ({m.sum()}), H = {offset:.2f} {slope:+.3f} V, σ {err:.2f}')
    m = (u>30) & (u<40) & (h>34)
    print('Башня сегодня, медиана U,V и максимум H', np.median(u[m]), np.median(v[m]), h[m].max())
    m = (u>27) & (u<36) & (abs(v)<1)
    print('Стык крыш U,H', sorted(zip(u[m].round(1).tolist(), h[m].round(1).tolist())))


if __name__ == '__main__':
    plan = read_plan()
    land = Land(CITY / 'gelaende.npz', plan)
    print('ALKIS U,V', ' '.join(f'{u:.1f},{v:.1f}' for u,v in outline(plan)))
    for u,v in [(0,0), (0,10.3), (0,-10.3), (6.5,10.3), (12,-10.3), (27,-10.3),
                (34.5,-7.65), (43,5.5), (49.5,0), (30,10.3), (15,0), (22,0)]:
        p = town(u,v)
        print(f'U,V {u},{v}   X,Z {p[0]:.2f},{p[1]:.2f}   NHN {land.boden([p])[0]+land.null:.2f}')
    if len(sys.argv)>1:
        surface(sys.argv[1])
