"""Один чертёж для листов, Blender и контроля. Все размеры конструкций C."""
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = 'Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 · DGM1, ALKIS, Flurkarte, bearbeitet. H15/H16.'
sys.path.insert(0, str(ROOT))
from art.stadtmodell.plan import read_plan
from art.stadtmodell.land import Land
from water import HALF, CHEEK, BOARD, DEPTH, WEST, EAST, datum

PLAN = read_plan()
LAND = Land(ROOT / 'art/stadtmodell/gelaende.npz', PLAN)
OUTLINES = {a['id']: a['subs'][0][0] for group in PLAN.values() for a in group if a['id']}
HOUSES = {i: a['subs'][0][0] for i, a in
          enumerate((a for a in PLAN['L50'] if len(a['subs']) > 1), 1)}
# Контрольный ход в ширину x. У одного угла с обратным ходом x срезаем зубец.
n = OUTLINES['block-13']
NORTH = n[n.index((-96.5, 52.3)): n.index((-21.1, 68.1)) + 1]
NORTH = [p for p in NORTH if p != (-51.5, 62.3)]
SOUTH = [(-107.3, 60.4), (-22.9, 72.4), (-21.1, 72.4)]
START, END, MOUTH = -95, -35, -21.1
AXIS = [(START, 57.65), (-80, 60.35), (-60, 63.95), (-35, 68.05), (MOUTH, 70.25)]
# Сглаживание только по отобранным точкам, без изменения городского DGM.
INVERT = list(zip([x for x, _ in AXIS], LAND.boden(AXIS) - [.155, .152, .145, .122, .089]))
STATIONS = sorted(set([x for x, _ in NORTH + SOUTH + AXIS if START <= x <= MOUTH]
                      + list(range(-95, -22, 5))))
ZW, ZE = -16., 7.6
BANK = HALF + CHEEK
CUT_A, CUT_B = -65., 68.75
CART = (68.25, 72.25)
CROSSINGS = {ZW: [(51.70, 52.9), CART], ZE: [(52.0, 53.2), (61.7, 62.9), CART]}
# За пределами фрагмента — резерв вдоль оси (центр z, длина по оси).
RESERVES = [(WEST, -33., 4., 'Mühlwehrgasse'), (EAST, -5., 4., 'Burggasse'),
            (WEST, 161., 1.20, 'Badsteg')]
PATCH = (-18.10, -14.32, 67.65, 69.65)
MARKET_DRAINS = [-17.5, -1.85, 9.05]
CROSS = (-4., 57.)
PALETTE = dict(Soil='#84634c', Gravel='#bf8d54', Bedding='#e5c785', Bed='#457a83',
               Cheek='#6f9fa2', Paving='#a5a199', Earth='#c8a980', Rill='#405674',
               Board='#b65d36', Sill='#73394b', Track='#a47b5b', Approach='#d9bc95')


def at(nodes, u):
    return float(np.interp(u, *zip(*nodes)))


def road(x):
    """Сечение по z при x. Ширина дана в проекции, уклон к лотку."""
    n, s = at(NORTH, x), at(SOUTH, x)
    c, low = at(AXIS, x), at(INVERT, x)
    offsets = [(n-c, 0), (n-c+.90, 0), (-.93, 0), (-.79, -.002),
               (-.65, 0), (-.16, 0), (0, -.024), (.16, 0), (.65, 0),
               (.79, -.002), (.93, 0), (s-c-.90, 0), (s-c, 0)]
    assert np.min(np.diff([t for t, _ in offsets])) > 0
    return [(c+t, low+.024+max(abs(t)-.16, 0)*.02+d) for t,d in offsets]


ROAD_KIND = ['Earth', 'Gravel', 'Track', 'Track', 'Gravel', 'Rill']
ROAD_KIND += ROAD_KIND[::-1]


def market(z):
    """Сечение по x при z. Веер переулка переходит в западный грязный лоток."""
    start = MOUTH + max(68.1-z, 0) * 4.6/35.8
    finish = at([(38,15), (66.1,11.2), (72.5,11.5), (91.6,8.2)], z)
    h = datum(z)
    west = at(road(MOUTH), z) if 68.1 <= z <= 72.4 else h+.015
    # Веер к лотку без гребня перед выпуском.
    outlet = h-.068
    lift = .021*max(0.,min(1.,(8-abs(z-70.25))/5))
    return [(start, west), (-18.10, outlet),
            (-17.66, h-.093+lift), (-17.5, h-.117+lift), (-17.34, h-.093+lift),
            (ZW-BANK, h), (ZW+BANK, h), (-14.32, h-.006),
            (-2.03, h-.072), (-1.85, h-.097), (-1.67, h-.072),
            (ZE-BANK, h), (ZE+BANK, h), (8.89, h-.043), (9.05, h-.067),
            (9.21, h-.043), (finish, h+.036)]


MARKET_KIND = ['Earth', 'Paving', 'Rill', 'Rill', 'Paving', 'Channel',
               'Paving', 'Paving', 'Rill', 'Rill', 'Paving', 'Channel',
               'Earth', 'Rill', 'Rill', 'Earth']
ROWS = sorted(set([51, 62.25, 66.1, 67.25, 68.1, 72.4, 72.5, 73.25, 78.25, 80, PATCH[2], PATCH[3]]
                  + [z for z,_ in road(MOUTH)]
                  + [z for pairs in CROSSINGS.values() for lo,hi in pairs
                     for z in np.linspace(lo, hi, round((hi-lo)/.20)+1)]))
ROWS = sorted(set(round(q, 7) for q in ROWS))


def bridge(axis, z):
    return any(lo <= z <= hi for lo,hi in CROSSINGS[axis])


def doors():
    """Условный порог шириной 1 м, середина обращённой к дороге стены."""
    for side, numbers in [('N', [252,253,254,255,0,256]), ('S', range(293,301)),
                          ('W', [257]), ('E', [157,158])]:
        for i in numbers:
            house = HOUSES[i] if i else OUTLINES['berlichingen']
            if side == 'N':
                a, b = house[:2] if i else (house[-1], house[0])
            elif side == 'S':
                a, b = house[:2]
            elif side == 'W':
                a, b = house[:2]
            else:
                a, b = house[:2] if i == 157 else (house[-1], house[0])
            x, z = np.mean([a,b], axis=0)
            loc = x if side in 'NS' else z
            idx = 0 if side in 'NW' else -1
            q = road(loc) if side in 'NS' else market(loc)
            edge, h = q[idx]
            yield (i, side, float(x), float(z), edge, h)

# Толщины слоёв в метрах. Soil — низ условного выреза, а не новая насыпь.
TOP, SAND, FILL, SLAB, CUT, STEP = .14, .06, .16, .095, .80, .032


def layers(kind):
    if kind in ('Paving','Rill'):
        return [('Soil', CUT, TOP+SAND+FILL), ('Gravel', TOP+SAND+FILL, TOP+SAND),
                ('Bedding', TOP+SAND, TOP), (kind, TOP, 0)]
    return [('Soil', CUT, .20), ('Gravel', .20, .07), (kind, .07, 0)]


def channel(z, x):
    """Внешние грани и отметки разреза лотка, прорезь для съёмного настила."""
    rim = datum(z)+.012
    invert = rim-DEPTH
    top = rim-BOARD if bridge(x, z) else rim
    items = [('Soil', x-BANK, x+BANK, datum(z)-CUT, invert-SLAB-SAND),
             ('Bedding', x-BANK, x+BANK, invert-SLAB-SAND, invert-SLAB),
             ('Bed', x-BANK, x+BANK, invert-SLAB, invert),
             ('Cheek', x-BANK, x-HALF, invert, top),
             ('Cheek', x+HALF, x+BANK, invert, top)]
    if bridge(x, z):
        items.append(('Board', x-BANK, x+BANK, top, rim))
    return items

# Согласованные с банями центры дверей x, z, пол, ширина. Фартук на STEP ниже.
BATHS = {
    'obere-badstube': ((.044798,-.998996), [(-16.720012,161.006275,1.400,1.36),
                                             (-17.262068,173.094127,1.650,1.04)]),
    'untere-badstube': ((-.037357,-.999302), [(-37.527154,-104.001361,-.575,1.06),
                                               (-37.720290,-109.167752,-.575,.94)])
}
