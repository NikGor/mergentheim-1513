"""Marktplatz. Оси L72, входы из привязок трёх домов, остальное — реконструкция C."""

import json
import sys
from pathlib import Path

import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import ost
from layout import PLAN
from ochsen import sample
from stadtaufbau.geometry import Surface, axes
from surface import CACHE, ROOT, Mesh, Model, border

WORK = CACHE / "markt"
AREA = geo.Polygon(
    [
        (-17, -29),
        (17, -29),
        (22.55, -28.8),
        (22.55, -10),
        (17, -4),
        (17, 69),
        (-17, 69),
        (-17, 1),
        (-19.1, -5),
        (-19.1, -20),
    ]
)
CROSS = np.array([-4, 64])
WELL = np.array([12, -6])
RIVERS = [
    np.array(s["subs"][0][0])[::-1]
    for key in ["west", "east"]
    for s in PLAN["L72"]
    if s["id"] == "stadtbach-" + key
]
HOUSES = json.loads((ROOT / "art/rathaus/city.json").read_text())["items"]
DOORS = []
for row, dx in zip(HOUSES, [0, -3.33, -2.89]):
    origin = np.array(row["origin"])
    mat = axes(row["street"] - origin[:2])
    DOORS.append((origin[:2] + mat @ [dx, 0.193], origin[2], mat))
BRIDGES = [
    (0, DOORS[1][0][1], 1.53),
    (0, DOORS[2][0][1], 1.4),
    (0, 1.8, 3.8),
    (1, -7.2, 3.85),
    (1, -20.3, 2.25),
    (0, 66.4, 3.9),
    (1, 52.0, 3.2),
]
ALL_BRIDGES = BRIDGES + ost.CROSSINGS
# Мокрые пятна, сор под прилавками и вокруг колодца.
TRADE = [
    (-11.4, -16),
    (-12.2, -12),
    (-11.9, -8.6),
    (-16.1, -10),
    (-13.7, 11.4),
    (14.2, -8.6),
    (14.6, -5.7),
    (11, -7.5),
    (10.7, -5),
    (19, -9.6),
    (20, -17),
    (-4, 3),
    (5, -9),
    (-5, 17),
    (5, 26),
    (-1, 43),
    (4, 53),
    (-8, 60),
    (-2, 61),
]


def river(i, z):
    x, t = RIVERS[i].T
    # В пределах допуска края лотка оставить место наружному борту на повороте.
    axis = np.interp(z, t, x)
    if i:
        axis = np.minimum(axis, 16.31 + 0.02 * np.sin(z * 0.45))
    return axis


def water(i, z):
    return np.interp(
        z,
        [-29, -16, -8, 0, 15, 28, 51, 69],
        [-0.262, -0.178, -0.146, -0.091, -0.019, 0.051, 0.141, 0.231]
        if i == 0
        else [-0.176, -0.116, -0.094, -0.078, -0.031, 0.02, 0.132, 0.231],
    )


def wheel(z):
    return np.interp(z, [-30, -14, 0, 13, 39, 69], [6, 4, 0.3, -1, -0.6, 0.45]) + 0.15 * np.sin(z * 0.43)


def lane(z):
    return -10.52 + 0.28 * np.sin(0.22 * z) + 0.045 * z - 1.14 * np.exp(-(((z + 11) / 10) ** 2))


def gutter(z):
    return -7.75 + 0.17 * np.sin(z * 0.31) + 0.03 * z - 2.65 * np.clip((z - 39) / 20, 0, 1)


def tracks(z):
    return [
        (route(z) + sign * (0.79 + 0.046 * np.sin(0.54 * z)) + sway, fade)
        for route, fade in [(wheel, 1.0), (lane, np.clip((30 - z) / 4, 0, 1))]
        for sign in (-1, 1)
        for sway in [0.036 * np.cos(z * 1.12 + sign)]
    ]


def cloud(rand):
    pts = []
    for z in np.arange(-29, 69, 1.23):
        for x in np.arange(-19, 23, 1.27):
            pts.append([x + rand(-0.4, 0.4), z + rand(-0.45, 0.45)])
    for z in np.arange(-28.9, 69, 0.62):
        for i in [0, 1]:
            for d in [-0.76, -0.397, -0.306, -0.231, 0, 0.231, 0.306, 0.397, 0.76]:
                pts.append([river(i, z) + d + rand(-0.008, 0.008), z])
        for track, fade in tracks(z):
            if fade:
                for v in [-0.295, 0, 0.295]:
                    pts.append([track + v + rand(-0.024, 0.024), z + rand(-0.076, 0.076)])
                if -22 < z < 5:
                    for side in (-1, 1):
                        pts.append([track + side * (0.153 + 0.018 * np.sin(2.24 * z)), z])
        for d in (-0.26, 0, 0.26):
            pts.append([gutter(z) + d, z])
    for p, h, mat in DOORS:
        for x in np.arange(-7, 8, 0.49):
            for d in [-0.26, 0, 0.32, 0.69, 1.29, 1.76, 2.3]:
                pts.append(p + mat @ [x + rand(-0.09, 0.09), d])
    for p in TRADE:
        pts.extend(p + rand(-1.25, 1.25, (28, 2)))
    for i, b, d in BRIDGES:
        for z in [b - d / 2 - 0.08, b - d / 2 + 0.01, b + d / 2 - 0.01, b + d / 2 + 0.08]:
            pts.extend([[river(i, z) + v, z] for v in [-0.61, -0.3, 0, 0.3, 0.61]])
    for r in [1.5, 1.53, 1.77]:
        angle = np.arange(48) * np.pi / 24
        pts.extend(CROSS + r * np.c_[np.sin(angle), np.cos(angle)])
    pts.append(CROSS)
    pts.extend(r["origin"][:2] for r in HOUSES)
    pts.extend(p for p, _, _ in DOORS)
    pts = np.array(pts)
    pts = pts[geo.contains_xy(AREA.buffer(-0.065), *pts.T)]
    i, j = geo.STRtree(geo.points(pts)).query(geo.points(pts), predicate="dwithin", distance=0.044)
    return np.delete(pts, np.unique(i[i < j]), axis=0)


def ground(mesh: Mesh, rand):
    base = Model(ROOT / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
    edge = np.array(border(base, geo.segmentize(AREA, 0.43)))
    pts = np.vstack([edge[:, :2], cloud(rand)])
    original = len(pts)
    pts = np.vstack([pts, ost.extra(AREA, pts)])
    x, z = pts.T
    raw = sample(base, pts)
    a, b = river(0, z), river(1, z)
    bank = np.minimum(abs(x - a), abs(x - b))
    near = np.clip(geo.distance(geo.points(pts), AREA.boundary) / 0.50, 0, 1)
    near *= np.clip((np.hypot(x + 4, z - 64) - 1.53) * 4, 0, 1)
    noise = (
        0.46 * np.sin(x * 1.63 + z * 0.74)
        + 0.33 * np.cos(2.42 * z - x)
        + 0.21 * np.sin(0.83 * x - 0.96 * z)
    )
    rut = 0.0
    for track, fade in tracks(z):
        rut += np.exp(-(((x - track) / (0.17 + 0.03 * np.cos(1.45 * z))) ** 2)) * fade
    trampled = np.clip(0.92 + 0.26 * np.sin(0.59 * z) + 0.21 * np.cos(1.93 * z + 0.34 * x), 0.26, 1)
    dirt = np.exp(-(((x - gutter(z)) / 0.153) ** 2))
    wet = np.exp(-((bank / 0.59) ** 2))
    trade = sum(np.exp(-(((x - u) / 0.95) ** 2) - ((z - v) / 1.32) ** 2) for u, v in TRADE)
    warp = (
        0.016 * noise
        + np.r_[
            rand(-0.008, 0.008, original),
            np.random.default_rng(42).uniform(-0.006, 0.006, len(x) - original),
        ]
    )
    hump = 0.069 * np.clip(np.minimum(x - a, b - x) / 8, 0, 1)
    surface = raw + hump + warp - 0.053 * rut * trampled - 0.012 * trade
    drain = np.interp(z, [-29, -15, 0, 25, 48, 69], [-0.172, -0.049, 0.021, 0.131, 0.223, 0.319])
    surface += (drain - surface) * dirt
    for p, h, mat in DOORS:
        u, v = ((pts - p) @ mat).T
        blend = np.clip((8.5 - abs(u)) * 1.6, 0, 1) * np.clip((2.3 - abs(v)) * 0.76, 0, 1)
        surface += (h - 0.035 - 0.012 * v + 0.006 * noise - surface) * blend
    # У оси фасада сборщик сверяет пол, перед носком порога уже есть спуск.
    for row in HOUSES:
        u, v, h = row["origin"]
        surface += (h - 0.006 - surface) * np.clip(1 - np.hypot(x - u, z - v) / 0.183, 0, 1)
    deck = np.zeros_like(x)
    for i, axis in enumerate([a, b]):
        level = water(i, z)
        f = abs(x - axis)
        surface += (level + 0.071 + 0.003 * noise - surface) * np.clip((1.1 - f) / 0.72, 0, 1)
        surface -= (0.103 + 0.007 * noise) * np.clip((0.349 - f) / 0.112, 0, 1)
        for k, t, width in ALL_BRIDGES:
            if k == i:
                deck += np.clip((width / 2 + 0.045 - abs(z - t)) / 0.055, 0, 1) * np.clip(
                    (0.69 - f) / 0.14, 0, 1
                )
        # Обрезать зеркало по стороне выреза, не перекрывать старый ручей.
        last = None
        for t in np.linspace(-29, 69, 215):
            mid = river(i, t)
            pair = [[mid + q, t] for q in (-0.343, 0.343)]
            if last:
                poly = geo.Polygon([*last, *pair[::-1]]).intersection(AREA)
                if poly.area > 1e-8:
                    xy = np.array(poly.exterior.coords[:-1])
                    mesh.add("Water", np.c_[xy, water(i, xy[:, 1])], "Bed", uv=xy[:, ::-1] * [-1, 1])
            last = pair
    surface = raw + near * (surface - raw)
    collision = (
        surface
        + deck * (np.where(abs(x - a) < abs(x - b), water(0, z), water(1, z)) + 0.094 - surface) * near
    )
    grit = np.sin(12.2 * x + 7.8 * z) * np.cos(8.7 * z - 3.9 * x)
    wear = np.clip(
        np.c_[
            0.29 + 0.18 * noise + 0.15 * rut,
            0.022 + 0.07 * noise,
            0.113
            + 0.115 * grit
            + 0.235 * noise
            + 0.245 * rut * trampled
            + 0.78 * wet
            + 0.36 * dirt
            + 0.21 * trade * (0.78 + 0.7 * noise + 0.28 * grit),
            0.31 + 0.19 * wet,
        ],
        0,
        1,
    )
    tone = np.c_[
        np.clip(1.02 - 0.17 * grit - 0.30 * noise - 0.19 * dirt - 0.17 * rut - 0.09 * trade, 0.69, 1.23),
        np.full(len(x), 2.0),
    ]
    pos_before_finish = surface.copy()
    ost.finish(pts, raw, surface, wear, tone, b, AREA)
    collision += surface - pos_before_finish
    lookup = {tuple(p): i for i, p in enumerate(pts)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(pts)))
    tris = tris[geo.contains(AREA, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - AREA.area) < 1e-5
    idx = np.array([lookup[tuple(p)] for p in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[pts, surface]
    solid = np.c_[pts, collision]
    for ix in idx:
        mesh.add("Earth", pos[ix], "Earth", wear[ix], piece=tone[ix])
        mesh.add("COL", solid[ix], "Earth")
    return Surface(pos[idx][:, :, [0, 2, 1]])
