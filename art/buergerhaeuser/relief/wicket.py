"""D39. Вход в глухую щель. Владелец заборки тот же, что у дома в паспорте."""

from functools import lru_cache
import sys
import numpy as np
from shapely import LineString, Polygon
from section import ROOT, Plane, OAK, BOARD, IRON, STONE

# Слева и справа при взгляде из дома. Номер соседа, отступ от более
# глубокого угла, высота, наполнение. Входы во двор здесь через дом.
SITES = {
    "Lathebed": (300, .55, 1.98, "rail"),
    "Traces": (301, .55, 1.46, "rail"),
    "Oats": (302, .55, 1.59, "rail"),
    "Spindleturn": (303, .55, 1.72, "rail"),
    "Pageboy": (304, .55, 1.85, "rail"),
    "Damson": (305, .55, 1.98, "rail"),
    "Roofboard": (306, .55, 1.46, "rail"),
    "Pelt": (307, .55, 1.59, "rail"),
    "Sole": (308, .55, 1.72, "rail"),
    "Finecloth": (317, .55, 1.59, "rail"),
    "Shoulder": (318, .55, 1.72, "rail"),
    "Dado": (320, .55, 1.98, "rail"),
    "Reedvine": (321, .55, 1.46, "rail"),
    "Crabapple": (323, .55, 1.72, "rail"),
    "Drawknife": (324, .55, 1.85, "rail"),
    "Shingler": (325, .55, 1.98, "rail"),
    "Taproom": (326, .55, 1.46, "rail"),
    "Atticroom": (327, .55, 1.59, "rail"),
    "Whey": (160, .55, 1.59, "rail"),
    "Sawhorse": (211, .55, 1.46, "rail"),
    "Oatbag": (212, .55, 1.59, "rail"),
    "Slipper": (214, .55, 1.85, "rail"),
    "Apricot": (215, .55, 1.98, "rail"),
    "Parlour": (216, .55, 1.46, "rail"),
    "Beanpole": (217, .55, 1.59, "rail"),
    "Ringturn": (219, .55, 1.46, "rail"),
    "Loaf": (275, .55, 1.59, "rail"),
    "Vinetie": (275, .55, 1.98, "rail"),
    "Winnow": (247, 0.33, 1.47, "rail"),
    "Bonnet": (248, 0.33, 1.68, "rail"),
    "Cinch": (249, 0.33, 1.90, "rail"),
    "Blanketer": (250, 0.33, 1.47, "rail"),
    "Vint": (235, 0.33, 1.68, "rail"),
    "Vinecord": (236, 0.52, 1.90, "rail"),
    "Napery": (237, 0.52, 1.47, "rail"),
    "Celery": (237, 0.52, 1.68, "rail"),
    "Darnneedle": (241, 0.33, 1.90, "rail"),
    "Sledge": (242, 0.33, 1.47, "rail"),
    "Broccoli": (244, 0.78, 1.68, "rail"),
    "Straightedge": (245, 0.78, 1.90, "rail"),
    "Windfall": (246, 0.52, 1.47, "rail"),
    "Mortise": (295, .52, 1.66, "rail"),
    "Trivet": (278, 0.33, 1.90, "rail"),
    "Hireling": (279, 0.59, 1.47, "rail"),
    "Bannock": (280, 0.59, 1.68, "rail"),
    "Osier": (281, 0.33, 1.90, "rail"),
    "Pottage": (283, 0.59, 1.47, "rail"),
    "Hodman": (284, 0.59, 1.68, "rail"),
    "Muslin": (285, 0.59, 1.90, "rail"),
    "Twill": (286, 0.59, 1.47, "rail"),
    "Satin": (287, 0.59, 1.68, "rail"),
    "Stitchery": (288, 0.52, 1.90, "rail"),
    "Fennel": (150, .33, 1.48, "rail"),
    "Rushwick": (151, .33, 1.79, "latch"),
    "Medlar": (143, .33, 1.67, "split"),
    "Stave": (95, .53, 1.91, "latch"),
    "Spade": (91, .61, 1.63, "pales"),
    "Tread": (56, .39, 2.17, "split"),
    "Hank": (53, .58, 1.82, "rail"),
    "Cartman": (52, .35, 2.01, "pales"),
    "Rawskin": (51, .42, 1.79, "latch"),
    "Dowel": (88, .53, 2.1, "rail"),
    "Curdpan": (89, .41, 1.86, "split"),
    "Beeswax": (61, .48, 1.54, "pales"),
    "Cleatpin": (27, .7, 2.26, "rail"),
    "Yarnball": (99, .32, 1.91, "pales"),
    "Shank": (359, .49, 1.78, "latch"),
    "Turnpin": (11, .35, 2.06, "split"),
    "Trestle": (12, .38, 1.73, "rail"),
    "Baldric": (358, .48, 2.15, "pales"),
    "Wickend": (13, .64, 1.87, "latch"),
}


@lru_cache
def paths():
    from quarter import ledger

    sys.path.insert(0, str(ROOT))
    from art.strassen.winkel.check_plan import blocks

    city = ledger()
    routes = [(b["label"], b["door"]) for b in city["buildings"] if b.get("door")]
    routes.extend((p["id"], p) for p in city["passages"])
    routes.extend(city["drives"].items())
    free = [(k, LineString(p["path"]), p["width"]/2) for k, p in routes if len(p["path"]) > 1]
    free.extend((y["id"], LineString(g), 0.) for y in city["yards"] for g in y["openings"])
    return blocks(), free, {b["label"]: b for b in city["buildings"]}


def survey(s, origin, uv):
    """Пересечение двух торцов на заданной глубине в местных координатах."""
    number, setback, top, style = SITES[s["asset"]]
    blocks, free, buildings = paths()
    label = f"Haus_{number:03}"
    other = buildings[label]
    q = np.array(s["corners"])
    # У пекаря вход на другой улице, к нам повёрнут длинный бок.
    edge = 1 if s["asset"] == "Mortise" else other["door"]["edge"]
    r = (np.roll(other["outline"], -edge, axis=0) - origin) @ uv
    if r[0, 0] > r[1, 0]:
        r = r[[1, 0, 3, 2]]
    if r[:2, 0].mean() < 0:
        q, r = r, q
    y = max(q[1, 1], r[0, 1]) + setback

    def x(a, b):
        t = (y-a[1]) / (b[1]-a[1])
        assert 0 < t < 1
        return float(a[0] + t*(b[0]-a[0]))

    a, b = x(q[1], q[2]), x(r[0], r[3])
    assert .18 < b-a < 5
    footprint = Polygon(np.array([[a,y-.12], [b,y-.12], [b,y+.14], [a,y+.14]]) @ uv.T + origin)
    conflicts = [k for k, path, width in free if path.distance(footprint) < width+.09]
    assert not conflicts and blocks.covers(footprint), (s["asset"], conflicts, footprint)
    s["wicket"] = dict(neighbor=label, left=a, right=b, depth=y, height=top, style=style)


def build(m, s):
    site = s["wicket"]
    a, b, y, h, style = (site[k] for k in ("left", "right", "depth", "height", "style"))
    m.part = "Wicket"
    p = Plane(m, "infill", (a, y, 0))
    w = b - a
    if m.lod == 2:
        p.block("door", OAK, -.022, w+.022, -.36, h, -.04, .072, grain=(0, 1))
        return
    bed = .12 if style == "latch" else .45 if style == "rail" else .32
    p.block("wall", STONE, -.019, w+.019, -.36, bed, -.078, .116)
    p.block("back", BOARD, -.025, w+.025, bed, h-.084, .029, .066, grain=(0, 1), tone=.74)
    p.block("head", BOARD, -.026, w+.026, h-.084, h, -.053, .086)
    if m.lod:
        return
    if w < .42:
        # В щели под капелью нет места для двух стоек с петлями.
        # Плахи лежат в пазах по обе стороны от забутовки.
        edges = np.linspace(bed, h-.084, round((h-.084-bed)/.182)+1)
        for i, (start, end) in enumerate(zip(edges, edges[1:])):
            p.block(f"slat{i}", BOARD, -.012, w+.012, start+.003, end-.002,
                    -.047+.007*(i%2), .028, tone=.78+.062*(i%5))
        return
    # В узком углу идут поперечные плахи. В широком есть средние столбы.
    count = int(np.ceil(w/1.62))
    for j in range(count+1):
        u = .054 + j*(w-.108)/count
        p.block(f"upright{j}", BOARD, u-.054, u+.054, bed, h-.084, -.071, .027, grain=(0, 1))
    for j in range(count):
        left = .108 + j*(w-.108)/count
        right = (j+1)*(w-.108)/count
        horizontal = style == "rail" or (style == "split" and j == 0)
        n = max(2, round((h-.084-bed if horizontal else right-left)/.195))
        edges = np.linspace(bed, h-.084, n+1) if horizontal else np.linspace(left, right, n+1)
        for i, (start, end) in enumerate(zip(edges, edges[1:])):
            u, v, lo, hi = ((left, right, start+.004, end-.003) if horizontal
                            else (start+.003, end-.004, bed, h-.084))
            p.block(f"board{j}_{i}", BOARD, u, v, lo, hi, -.012-.006*(i%3), .028,
                    grain=(1, 0) if horizontal else (0, 1), tone=.81+.055*((i+3*j)%5))
        if not horizontal:
            for i, z in enumerate((bed+.19, h-.34)):
                p.block(f"batten{j}_{i}", BOARD, left, right, z, z+.097, -.059, -.012)
            if style == "latch":
                for i, z in enumerate((bed+.21, h-.32)):
                    p.block(f"strap{j}_{i}", IRON, left-.047, left+(right-left)*.37, z, z+.042, -.078, -.058)
                p.block("latch", BOARD, right-.22, right+.055, .92, .986, -.085, -.018)
