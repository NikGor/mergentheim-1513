"""Сверка с планом, рельефом и маршрутом. Исходные данные города только читаются."""
import re
import sys
import numpy as np
from layout import ROOT, L, D, SITES, map_to_site, site_to_map

TOWN = ROOT/'art/stadtmodell'
sys.path.insert(0, str(TOWN))
from land import Land
from plan import read_plan

PLAN = read_plan()
MARKS = {p["id"]: p["subs"][0][0] for layer in PLAN.values() for p in layer if p["id"]}
GROUND = Land(TOWN/'gelaende.npz', PLAN)


def line(k, name):
    return np.array([map_to_site(k, v) for v in MARKS[name]])


def terrain(k, y, x=0):
    return GROUND.hoehe([site_to_map(k, x, s) for s in y])-SITES[k][3]


def route(k):
    """Траектория для обкатки. Маршрут в основном проекте принадлежит сборке."""
    if k=='H':
        return hadertor_bend()[0]
    return np.array([[0.,y] for y in (-18,-17,0,L,L+2.5,L+7.94,L+10.5,75.)])


def hadertor_bend(radius=14.):
    """Касательная между осью ворот и настилом по пробе воза. Локальные X,Y в метрах."""
    plan = line('H','hadertor')
    cross = plan[0]-plan[3]
    cross /= np.linalg.norm(cross)
    aim = np.array([-cross[1],cross[0]])
    center = (plan.max(0)+plan.min(0))/2
    intersection = center-aim*center[1]/aim[1]
    angle = np.arctan2(-aim[0],aim[1])
    inset = radius*np.tan(angle/2)
    start = intersection-inset*aim
    origin = start+cross*radius
    ts = np.linspace(-angle,0,101)
    bend = origin+radius*np.column_stack([-np.cos(ts),np.sin(ts)])
    points = np.vstack([center,bend,[intersection[0],D+1.5]])
    return points,angle


def cadastral_edges(first=5,last=L-6,step=.1):
    """Два максимума доли тёмных пикселей вдоль H16. Контроль разрешения, не обмер кладки."""
    from PIL import Image
    image = np.array(Image.open(ROOT/'docs/history/maps/flurkarte-altstadt.png').convert("L"))
    start = np.array(site_to_map('T', -SITES['T'][4], 0))
    dx = np.array(site_to_map('T', 1, 0)) - site_to_map('T', 0, 0)
    dy = np.array(site_to_map('T', 0, 1)) - site_to_map('T', 0, 0)
    xs = np.arange(-3, 5, step)
    along = np.outer(np.linspace(first,last,501),dy)
    grid = start + along[:, None, :] + np.outer(xs,dx)
    ix = np.floor((grid + [552.73,801.81])*2).astype(int)
    dark = np.mean(image[ix[:,:,1], ix[:,:,0]] < 128, axis=0)
    return [float(xs[np.argmax(dark*mask)]) for mask in (xs<0, xs>1)]


if __name__ == '__main__':
    for k, names in [('T',['tauberbruecke','thorhaeuslein','st-wolfgang']), ('H',['hadertor'])]:
        print(k, 'origin X,Z,height', *site_to_map(k,0,0), SITES[k][3])
        for name in names:
            v=line(k,name)
            print(name, 'x y min, max',v.min(0).round(3),v.max(0).round(3))
        print('end heights', terrain(k,[0, SITES[k][-1]]).round(3))
    print('H16 dark peaks across present bounding box (m)', np.round(cadastral_edges(),2))
    for y in range(5,55,10):
        a,b = cadastral_edges(y,y+10,.05)
        print('H16 interval, peaks, spacing (m)',y,y+10,np.round([a,b,b-a],2))
