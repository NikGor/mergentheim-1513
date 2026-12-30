"""Лист 92. Проба D44 в метрах X,Z плана, вывод в stdout, без записи в город.

Запускать в окружении макета (numpy, shapely 2). --city дополнительно проверяет
проекции рёбер COL из готовой сборки и вынос вершин видимого LOD0.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.ops import substring

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'art/stadtmodell'))
from land import Land
from plan import read_plan

# Проектные величины C. Отступ по нормали от оси L60, полутолщина, длина
# вдоль последнего звена за изломом у прясла BurgSued.
OFFSET, HALF, EAST = 6.70, .40, 3.20
# H01, лист 9. Пять пар обмера в grundriss.md, раздел D44.
INSIDE = [(440.3, 626.7), (480.6, 617.2), (540, 597), (594.8, 557.7), (663.3, 496.1)]
OUTSIDE = [(442.9, 641.2), (484.7, 631.1), (545.3, 611.6), (602.9, 566.9), (671.8, 505.7)]
CONTROL = [(35.4, 184), (67.4, 175.8), (113, 156), (156.7, 126.1), (212.1, 77.2)]


# Внешний тёмный штрих H01. До первого и после последнего участка у дорог
# связь не читается. Дополнительные точки выбраны на поворотах штриха.
TRACE = [(423, 646), OUTSIDE[0], OUTSIDE[1], (529, 620), OUTSIDE[2], (568, 601),
         OUTSIDE[3], (636, 538), OUTSIDE[4], (689, 495)]


def register():
    """Подобие с поворотом без зеркала, м/пиксель. Только для сопоставления."""
    u = np.array(INSIDE) @ [1, 1j]
    v = np.array(CONTROL) @ [1, 1j]
    return np.linalg.lstsq(np.c_[u, np.ones(len(u))], v, rcond=None)[0]


def gate(name):
    rows = json.loads((ROOT / 'art/stadtbefestigung/placement.json').read_text())
    row = next(item for item in rows if item['id'] == name)
    origin = np.array(row['origin'][:2])
    y = origin - row['street']
    y /= np.linalg.norm(y)
    return origin, np.array([[-y[1], y[0]], y])


def survey():
    plan = read_plan()
    land = Land(ROOT / 'art/stadtmodell/gelaende.npz', plan)
    by_id = {e['id']: e for layer in plan.values() for e in layer if e['id']}

    def line(key):
        return sh.LineString(by_id[key]['subs'][0][0])

    wall = line('stadtmauer')
    start, end = [wall.project(sh.Point(xz)) for xz in ((-10, 190.5), (230, 61.5))]
    wall = substring(wall, start, end)
    radius = by_id['stadtmauer']['sw'] / 2
    gate_o, frame_o = gate('gate_south')
    gate_b, frame_b = gate('gate_east')
    cheek = sh.LineString(gate_o + np.array([[-10, 2.269], [-10, 27.7]]) @ frame_o)
    front = sh.LineString(gate_b + np.array([[3.9, 9.], [3.9, 13.5]]) @ frame_b)
    wicket = gate_o + [-9.55, 5.80] @ frame_o
    last = np.diff(np.asarray(wall.coords[-2:]), axis=0)[0]
    tangent = last / np.linalg.norm(last)
    normal = np.array([-tangent[1], tangent[0]])
    base = wall.coords[-2] + EAST * tangent
    stop = base + OFFSET * normal
    axis = wall.offset_curve(OFFSET, join_style='mitre')
    west = axis.project(axis.intersection(cheek))
    straight = substring(axis, west, axis.project(axis.intersection(front)))
    run = substring(axis, west, axis.project(sh.Point(stop)))
    turn = sh.LineString([*run.coords, base + radius * normal])
    # Срезать наклонный западный торец ровно по щеке двора.
    skin = substring(axis, west - .50, axis.project(sh.Point(stop)))
    outline = sh.LineString([*skin.coords, turn.coords[-1]]).buffer(
        HALF, cap_style='flat', join_style='mitre').difference(sh.Polygon(line('oberes-tor-hof-ost')))
    ditches = ['stadtgraben', 'graben-schloss']

    def banks(shape):
        return {k: shape.distance(line(k)) - by_id[k]['sw'] / 2 for k in ditches}

    def heights(points):
        return np.c_[points, land.hoehe(np.asarray(points))]

    used = substring(wall, wall.project(wall.intersection(cheek)), wall.project(sh.Point(base)))
    sections = []
    for key in ('turm-13', 'turm-14', 'turm-15'):
        center = sh.Polygon(line(key)).centroid
        foot = wall.interpolate(wall.project(center))
        outer = run.interpolate(run.project(foot))
        unit = (np.array(outer.coords[0]) - foot.coords[0]) / OFFSET
        ray = sh.LineString([foot.coords[0], foot.coords[0] + 20*unit])
        ditch = line('stadtgraben')
        centerline = ray.project(ray.intersection(ditch))
        bank = ray.intersection(ditch.buffer(by_id['stadtgraben']['sw']/2))
        lip = foot.distance(bank)
        section = foot.coords[0] + np.array([radius, OFFSET, lip, centerline])[:, None] * unit
        sections.append(dict(id=key, station=run.project(outer), xzh=heights(section),
                             strip=lip-radius,
                             free=sh.Polygon(line(key)).distance(run) - HALF))

    # Профиль по оси продольной части и контроль на двух гранях.
    xy = sh.get_coordinates(sh.line_interpolate_point(run, np.linspace(0, run.length, 1101)))
    ground = land.hoehe(xy)
    edges = sh.segmentize(outline.exterior, .25)
    samples = sh.get_coordinates(edges)
    scale, shift = register()
    error = np.abs(scale * (np.array(INSIDE) @ [1, 1j]) + shift - np.array(CONTROL) @ [1, 1j])
    widths = abs(scale) * np.linalg.norm(np.subtract(OUTSIDE, INSIDE), axis=1)
    trace = scale * (np.array(TRACE) @ [1, 1j]) + shift
    result = dict(h01=dict(scale=abs(scale), residual=error, widths=widths,
                           trace=np.c_[trace.real, trace.imag]),
                  xzh=heights(turn.coords), length=turn.length, run=run.length,
                  wicket=heights([wicket])[0], local_o=(run.coords[0] - gate_o) @ frame_o.T,
                  free=run.distance(wall)-radius-HALF, sections=sections,
                  reserve=banks(outline), strip={k: v-radius for k, v in banks(used).items()},
                  straight_reserve=banks(straight.buffer(HALF, cap_style='flat', join_style='mitre')),
                  straight_strip=min(banks(wall).values())-radius, zero=land.null,
                  longitudinal=[ground.min(), ground.max()],
                  excavation=np.max(np.abs(land.boden(samples)-land.hoehe(samples))),
                  distances={k: outline.distance(sh.Polygon(line(k))) for k in (
                      'brunnengaerten', 'gaerten-sued', 'gaerten-ost', 'oberes-tor-steg',
                      'burggassentor-steg', 'burggraben')})
    for key in ('weg-so', 'weg-sued', 'stadtbach-feed'):
        result['distances'][key] = outline.distance(line(key)) - by_id[key]['sw']/2
    return result, run


def check_city(city, run):
    sys.path.insert(0, str(ROOT / 'tools'))
    from stadtaufbau.assemble import Model

    items = json.loads((city / 'manifest.json').read_text())['items']
    keys = ['tower_13', 'tower_14', 'tower_15'] + ['curtain_' + name for name in (
        'oberost', 'tauberrain', 'cross', 'friars', 'bow_walk', 'bow_verge', 'press_verge',
        'turk_walk', 'grabenrain', 'burgsued')]
    rows = {r['id']: r for r in items}
    checks = {}
    for key in keys:
        model = Model(city / (key + '.glb'))
        fx, fz = rows[key]['front']
        checks[key] = {}
        for tag in ('COL', 'LOD0'):
            distances = []
            for name in model.nodes:
                if not (name.startswith('COL_') if tag == 'COL' else name.endswith('_LOD0')):
                    continue
                for verts, _, faces in model.triangles(name):
                    xz = verts[:, [0, 2]] @ [[fz, -fx], [fx, fz]] + rows[key]['origin'][:2]
                    if tag == 'COL':
                        shape = sh.linestrings(xz[faces[:, [0, 1, 2, 0]]])
                    else:
                        shape = sh.multipoints(xz)
                    distances.append(np.min(sh.distance(shape, run)))
            checks[key][tag] = min(distances) - HALF
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city', type=Path, help='Каталог готовых моделей с manifest.json')
    args = parser.parse_args()
    data, long_axis = survey()
    if args.city:
        data['projection'] = check_city(args.city, long_axis)
    print(json.dumps(data, default=lambda a: a.tolist(), indent=2))
