"""Burgstraße. Улица между вырезами Marktplatz и SchlossCourt, в координатах макета."""

from pathlib import Path
import json
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "markt"))
from platz import AREA as MARKET, WORK as WORK, ROOT, Model, axes, border, sample, Surface
from surface import Mesh
from layout import PLAN

TOWN = Model(ROOT / "game/assets/stadt.glb")
BASE = TOWN.floor("SM_Boden_Stadt")
COURT = json.loads((ROOT / "art/schloss/city.json").read_text())["items"]
CASTLE = geo.Polygon(COURT[0]["outline"])
HOUSES = [json.loads((ROOT / f"art/steinhaus_k{i}/city.json").read_text()) for i in [4, 6]]
# Вдоль ратуши, затем к K4, между цоколями, вокруг угла до площади перед мостом.
AREA = (
    geo.Polygon(
        [
            (17, -14),
            (56, -14),
            (68, -16.8),
            (93, -19.5),
            (129, -20),
            (126, -40),
            (129, -51),
            (143, -63),
            (156, -63),
            (156, -25),
            (152, -13),
            (144, -3),
            (139, 1),
            (101, -1),
            (76, 1.5),
            (60, 3),
            (17, 4),
        ]
    )
    .difference(MARKET)
    .difference(CASTLE)
)
assert AREA.is_valid and AREA.geom_type == "Polygon"
DOORS = []
for r in HOUSES:
    x, z, h = r["origin"]
    DOORS.append((np.array([x, z]), h, axes(np.subtract(r["street"], [x, z]))))
# Номера 6 и 8 остаются коробками. Двери вправо по фото (к западу).
for n, offset in [(6, 1.04), (8, 2.85)]:
    name = "SM_burggasse-" + str(n)
    p, mat = TOWN.pose(name)
    face = np.array(next(r["subs"][0][0] for r in PLAN["L70"] if r["id"] == name[3:]))
    a, b = face[[0, -1] if n == 6 else [4, 3]]
    frame = axes([a[1] - b[1], b[0] - a[0]])
    if frame[1, 1] > 0:
        frame = -frame
    DOORS.append(((a + b) / 2 + frame[:, 0] * offset, p[2], frame))

# Земля заходит под шесть новых цоколей, в том числе под отступивший Page.
RELIEF = ROOT / "art/buergerhaeuser/relief"
NORTH = [
    row
    for row in json.loads((RELIEF / "plots.json").read_text())
    if row["asset"] in {"Booth", "Sill", "Tenon", "Stall", "Balance", "Page"}
]
for row in NORTH:
    door = json.loads((RELIEF / (row["asset"] + ".json")).read_text())["door"]
    p, street = np.array(door["path"][:2])
    DOORS.append((p, row["origin"][2], axes(street - p)))

FILM = [
    [40, -5],
    [107, -8],
    [134, -10],
    [133, -38],
    [135, -45],
    [140.5, -47.6],
    [144.7, -53],
    [148.9, -57],
    [149.6, -62],
    [153.4, -70.9],
    [159.476046, -74.360132],
    [169.21, -79.9],
]


# Гладкая линия хода задней оси. Дышло выносит вперёд более пяти метров.
def curve():
    pts = np.array(
        [
            [9, -8.93],
            [21, -7.35],
            [41, -5.95],
            [68, -6.84],
            [98, -8.08],
            [120, -9.6],
            [134.3, -10.35],
            [133.2, -34],
            [133.5, -44],
            [141, -47.5],
            [149.45, -56.6],
            [150.6, -66.8],
            [154, -71.24],
            [174, -82.63],
        ]
    )
    result = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = (b - a) / np.linalg.norm(b - a)
        v = (c - b) / np.linalg.norm(c - b)
        arc = np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v)
        radius = 7.15
        shift = radius * np.tan(abs(arc) / 2)
        start = b - shift * u
        offset = radius * np.sign(arc) * np.array([-u[1], u[0]])
        center = start + offset
        assert (start - result[-1]) @ u > 0
        for t in np.linspace(0, arc, 1 + max(2, int(abs(arc) * 90))):
            result.append(center - np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) @ offset)
    return geo.LineString([*result, pts[-1]])


AXIS = curve()


def along(s):
    return geo.get_coordinates(geo.line_interpolate_point(AXIS, s))


def normal(s):
    delta = along(s + 0.03) - along(s - 0.03)
    return np.c_[-delta[:, 1], delta[:, 0]] / np.linalg.norm(delta, axis=1)[:, None]


def locate(xy):
    s = geo.line_locate_point(AXIS, geo.points(xy))
    return s, np.sum((xy - along(s)) * normal(s), axis=1)


def gutter(s):
    return 2.12 + 0.17 * np.sin(0.22 * s) + 0.06 * np.cos(1.34 * s)


def drift(s):
    return 0.13 * np.sin(s * 0.43) + 0.049 * np.sin(s * 1.41)


def bed(mesh, rng):
    rand = rng.uniform
    edge = np.array(border(BASE, geo.segmentize(AREA, 0.48)))
    s = np.arange(8.15, AXIS.length - 3, 0.465)
    q, n = along(s), normal(s)
    clouds = []
    for d in [
        -5.9,
        -4.25,
        -3.18,
        -2.27,
        -1.59,
        -1.12,
        -0.93,
        -0.79,
        -0.64,
        -0.46,
        0,
        0.46,
        0.64,
        0.79,
        0.93,
        1.12,
        1.59,
        3.04,
        4.36,
        5.93,
    ]:
        offset = d + (drift(s) if abs(d) < 1.3 else 0)
        clouds.append(
            q + n * (offset + rand(-0.019, 0.019, len(s)))[:, None] + rand(-0.043, 0.043, q.shape)
        )
    for d in [-0.27, -0.11, 0, 0.11, 0.27]:
        clouds.append(q + n * (gutter(s) + d)[:, None])
    broad = rand(AREA.bounds[:2], AREA.bounds[2:], (5500, 2))
    clouds.append(broad)
    for p, h, frame in DOORS:
        clouds.append(
            [
                p + frame @ [u, v]
                for u in np.arange(-3, 3.1, 0.3)
                for v in [-0.48, 0, 0.13, 0.34, 0.87, 1.45, 2.2]
            ]
        )
    pts = np.vstack(clouds)
    pts = pts[geo.contains_xy(AREA.buffer(-0.086), *pts.T)]
    i, j = geo.STRtree(geo.points(pts)).query(geo.points(pts), predicate="dwithin", distance=0.05)
    pts = np.vstack([edge[:, :2], np.delete(pts, np.unique(j[i < j]), axis=0)])
    s, d = locate(pts)
    x, z = pts.T
    raw = sample(BASE, pts)
    taper = np.clip(geo.distance(geo.points(pts), AREA.boundary) / 0.7, 0, 1)
    noise = (
        0.45 * np.sin(x * 1.82 + z * 0.87)
        + 0.28 * np.cos(z * 2.52 - x * 0.86)
        + 0.27 * np.cos(x * 0.64 - z * 0.83)
    )
    grit = np.sin(9.8 * x - 6 * z) * np.cos(8 * z + 3.1 * x)
    rut = np.exp(-(((abs(d - drift(s)) - 0.79) / (0.145 + 0.024 * np.sin(0.91 * s))) ** 2))
    rut *= np.clip(0.85 + 0.26 * np.sin(0.29 * s) + 0.19 * np.sin(s * 1.81 + d), 0.34, 1)
    groove = np.exp(-(((d - gutter(s)) / 0.152) ** 2))
    crown = np.clip(1 - abs(d) / 3.3, 0, 1)
    track = np.clip((3.7 - abs(d)) * 0.91, 0, 1)
    # Подсыпка выравнивает колёсный ход на переломе склона. Низ телеги
    # должен проходить всюду, включая выступ дышла за переднюю ось.
    grade = np.interp(
        s,
        [9, 15, 34, 60, 78, 100, 119, 124, 145, 157, 166, 174, 179],
        [0.018, 0.067, 0.193, 0.461, 0.652, 0.909, 1.116, 1.155, 0.978, 0.925, 0.879, 0.83, 0.797],
    )
    flat = np.clip((4.7 - abs(d)) / 2.7, 0, 1) * np.clip((s - 10) / 3, 0, 1)
    rise = 0.044 * crown - 0.039 * rut + 0.010 * noise + 0.005 * grit
    height = raw + flat * (grade - raw) + rise
    # Вода с гребня на повороте уходит на две стороны.
    target = grade - 0.031
    height += (target - height) * groove
    for p, h, frame in DOORS:
        u, v = ((pts - p) @ frame).T
        blend = np.clip((1.45 - abs(u)) * 1.4, 0, 1) * np.clip((2.25 - abs(v)) * 0.69, 0, 1)
        height += (h - 0.004 - 0.026 * np.clip(v, 0, 1) - height) * blend
    # Сход на поперечный уклон старой площадки. Снимаем бугор на восточной стороне.
    height -= 0.065 * np.exp(-(((x - 150.25) / 1.02) ** 2) - ((z + 56.12) / 1.32) ** 2)
    height = raw + taper * (height - raw)
    soak = sum(
        np.exp(-(((x - u) / 0.95) ** 2) - ((z - v) / 0.73) ** 2)
        for u, v in [
            (21, -7.8),
            (28, -5),
            (31, -6),
            (44, -7.4),
            (49, -11.2),
            (59, -5.8),
            (71, -4.3),
            (90, -8),
            (117, -8),
            (134, -20),
            (139, -45),
        ]
    )
    mud = np.clip(1 - s / 200, 0.09, 1)
    wet = 0.035 + 0.17 * noise + 0.1 * grit + 0.48 * rut + 0.53 * groove + 0.42 * soak
    wear = np.clip(
        np.c_[
            0.21 + 0.29 * mud + 0.17 * noise,
            0.025 + 0.05 * grit,
            wet * (0.25 + 0.75 * track) * (0.65 + 0.45 * mud),
            0.21 + 0.19 * groove,
        ],
        0,
        1,
    )
    tone = np.c_[
        np.clip(1.06 - 0.22 * noise - 0.14 * grit - 0.31 * rut - 0.20 * groove - 0.12 * soak, 0.69, 1.23),
        np.full(len(x), 2.0),
    ]
    # У K6 сводим тон, загрязнение и сырость к исходным вершинам двора.
    distance = geo.distance(geo.points(pts), CASTLE)
    fade = np.clip(distance / (4.0 + 0.68 * noise), 0, 1)
    fade *= fade * (3.0 - 2.0 * fade)
    tone[:, 0] = 1.0 + (tone[:, 0] - 1.0) * fade
    wear = wear * fade[:, None] + np.outer(1.0 - fade, [0, 0, 0, 0.27])
    lookup = {tuple(p): i for i, p in enumerate(pts)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(pts)))
    tris = tris[geo.contains(AREA, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - AREA.area) < 1e-5, (sum(geo.area(tris)), AREA.area)
    idx = np.array([lookup[tuple(p)] for p in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[pts, height]
    for ix in idx:
        mesh.pair(pos[ix], "Earth", wear=wear[ix], piece=tone[ix])
    return Surface(pos[idx][:, :, [0, 2, 1]])


if __name__ == "__main__":
    print(AREA.area, AXIS.length, DOORS)
    print(geo.simplify(AREA, 0.01))
    mesh = Mesh()
    skin = bed(mesh, np.random.default_rng(1513))
    print(mesh.counts, [(p, h - skin.height(p)) for p, h, f in DOORS if AREA.covers(geo.Point(p))])
