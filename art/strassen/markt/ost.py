"""Восточная сторона. Два выреза, одна постель от ручья до цоколя."""

import json
from pathlib import Path
import numpy as np
import shapely as geo

ROOT = Path(__file__).resolve().parents[3]
RELIEF = ROOT / "art/buergerhaeuser/relief"
HOMES = [
    r
    for r in json.loads((RELIEF / "plots.json").read_text())
    if r["asset"] in ("Draper", "Cart", "Skillet", "Rein")
]
INN = json.loads((ROOT / "art/krone/city.json").read_text())
BURG = json.loads((ROOT / "art/strassen/burg/city.json").read_text())[0]
EAST = geo.box(17, 3, 31, 62).difference(geo.Polygon(BURG["cut"]))
CROSSINGS = [(1, 6.1, 1.52), (1, 24.3, 2.77), (1, 28.46, 1.35), (1, 40.6, 3.54)]


def face(r):
    n = np.asarray(r["street"]) - r["origin"][:2]
    n = n / np.linalg.norm(n)
    return np.array([[n[1], n[0]], [-n[0], n[1]]])


def steps():
    for r in HOMES:
        card = json.loads((RELIEF / (r["asset"] + ".json")).read_text())
        line = np.array([r["sill"] + face(r) @ [u, 0.595] for u in np.linspace(-0.32, 0.32, 17)])
        yield r["asset"], line, r["origin"][2] + card["step"], np.array(card["approach_mm"])


# Из общей переправы один след уходит прямо, второй заворачивает вдоль фасада.
def tracks():
    for path in [
        [(6, 40.08), (10.76, 40.6), (14.6, 40.94)],
        [(9.9, 40.5), (11.22, 41.42), (11.79, 43.04), (11.44, 46.6), (11.65, 48.88), (13.5, 50.05)],
        [(7.6, 52), (9.9, 51.93), (11.6, 50.48), (13.5, 50.05)],
        [(11.1, 23.72), (14.1, 24.3), (18.2, 25.18)],
    ]:
        for sign in (-1, 1):
            yield geo.offset_curve(geo.LineString(path), sign * 0.77, quad_segs=5)


def extra(area, pts):
    rng = np.random.default_rng(413)
    cloud = []
    for i, b, d in CROSSINGS:
        from platz import river

        for z in [b - d / 2 - 0.083, b - d / 2 + 0.009, b + d / 2 - 0.009, b + d / 2 + 0.083]:
            cloud.extend([[river(i, z) + v, z] for v in [-0.63, -0.43, -0.29, 0, 0.29, 0.43, 0.63]])
    for track in tracks():
        for offset in [-0.23, 0, 0.23]:
            cloud.extend(geo.get_coordinates(geo.segmentize(geo.offset_curve(track, offset), 0.27)))
    for r in [*HOMES, INN]:
        origin = np.asarray(r["origin"][:2])
        for u in np.arange(-4.9, 5, 0.34):
            for d in [-0.21, 0.22, 0.59, 0.9, 1.25, 1.75, 2.4]:
                cloud.append(
                    origin + face(r) @ [u + rng.uniform(-0.06, 0.06), d + rng.uniform(-0.04, 0.04)]
                )
    for name, line, top, rise in steps():
        cloud.extend(line)
    cloud.append(INN["origin"][:2])
    q = np.array(cloud)
    q = q[geo.contains_xy(area.buffer(-0.048), *q.T)]
    tree = geo.STRtree(geo.points(pts))
    q = np.delete(q, np.unique(tree.query(geo.points(q), predicate="dwithin", distance=0.029)[0]), axis=0)
    i, j = geo.STRtree(geo.points(q)).query(geo.points(q), predicate="dwithin", distance=0.029)
    return np.delete(q, np.unique(i[i < j]), axis=0)


def finish(pts, raw, y, wear, tone, bank, area):
    x, z = pts.T
    valid = (z > 3) & (z < 62) & (x > bank + 0.42)
    p = pts[valid]
    g = geo.points(p)
    x, z = p.T
    mask = (
        np.clip((x - bank[valid] - 0.42) * 2.3, 0, 1) * np.clip((z - 3) * 1.5, 0, 1) * np.clip(62 - z, 0, 1)
    )
    noise = (
        np.sin(1.63 * x + 0.74 * z) * 0.46
        + 0.33 * np.cos(2.42 * z - x)
        + 0.21 * np.sin(0.83 * x - 0.96 * z)
    )
    rut = np.exp(
        -((np.minimum.reduce([geo.distance(t, g) for t in tracks()]) / (0.144 + 0.027 * noise)) ** 2)
    )
    drip = np.zeros_like(x)
    for r in [*HOMES, INN]:
        u, v = ((p - r["origin"][:2]) @ face(r)).T
        edge = np.exp(-(((v - 0.82 - 0.074 * np.sin(4.5 * u)) / 0.205) ** 2)) * np.clip(4.6 - abs(u), 0, 1)
        drip = np.maximum(drip, edge * (0.68 + 0.26 * np.sin(2 * u)))
    clean = np.exp(-(((x - 24.76) / 3.3) ** 2) - ((z - 6.1) / 2.64) ** 2)
    ash = np.exp(-(((x - 16.04) / 0.54) ** 2) - ((z - 30.3) / 0.93) ** 2)
    fall = np.clip(geo.distance(g, area.boundary) * 2.5, 0, 1)
    level = y[valid] - (0.017 * rut + 0.009 * drip) * fall * mask
    # Подходы паспортных домов измерены поперёк шага в 595 мм перед дверью.
    for name, line, top, rise in steps():
        s = (p - line[0]) @ (line[-1] - line[0]) / 0.64
        fixed = top - np.interp(s, np.linspace(0, 0.64, 17), rise) * 0.001
        level += (fixed - level) * np.clip((0.46 - geo.distance(g, geo.LineString(line))) / 0.36, 0, 1)
    a, b, h = INN["origin"]
    level += (h - level) * np.clip((1.05 - np.hypot(x - a, z - b)) / 0.68, 0, 1)
    y[valid] = np.where(fall < 1.0e-6, raw[valid], level)
    wear[valid, 2] = np.clip(
        wear[valid, 2] + mask * (0.28 * drip + 0.21 * rut - 0.42 * clean - 0.19 * ash), 0, 1
    )
    tone[valid, 0] = np.clip(
        tone[valid, 0] + mask * (-0.16 * drip - 0.16 * rut + 0.14 * clean + 0.26 * ash), 0.69, 1.23
    )


def strip():
    from platz import Mesh, Model, border, sample, Surface, river

    rng = np.random.default_rng(156)
    base = Model(ROOT / "game/assets/stadt.glb").floor("SM_Boden_Stadt")
    edge = np.array(border(base, geo.segmentize(EAST, 0.43)))[:, :2]
    p = rng.uniform([17, 3], [31, 62], (987, 2))
    p = p[geo.contains_xy(EAST.buffer(-0.085), *p.T)]
    p = np.vstack([edge, p])
    p = np.vstack([p, extra(EAST, p)])
    x, z = p.T
    raw = sample(base, p)
    noise = (
        0.46 * np.sin(x * 1.63 + z * 0.74)
        + 0.33 * np.cos(2.42 * z - x)
        + 0.21 * np.sin(0.83 * x - 0.96 * z)
    )
    grit = np.sin(12.2 * x + 7.8 * z) * np.cos(8.7 * z - 3.9 * x)
    wet = np.exp(-(((x - river(1, z)) / 0.59) ** 2))
    y = raw + np.clip(geo.distance(geo.points(p), EAST.boundary) * 2, 0, 1) * (
        0.012 * noise + rng.uniform(-0.005, 0.005, len(x))
    )
    wear = np.clip(
        np.c_[
            0.29 + 0.18 * noise,
            0.022 + 0.07 * noise,
            0.113 + 0.115 * grit + 0.235 * noise + 0.78 * wet,
            0.31 + 0.19 * wet,
        ],
        0,
        1,
    )
    tone = np.c_[np.clip(1.02 - 0.17 * grit - 0.30 * noise, 0.69, 1.23), np.full(len(x), 2.0)]
    finish(p, raw, y, wear, tone, river(1, z), EAST)
    y[: len(edge)] = raw[: len(edge)]
    mesh = Mesh()
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.contains(EAST, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - EAST.area) < 1e-5
    idx = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, y]
    for ix in idx:
        mesh.add("Earth", pos[ix], "Earth", wear[ix], piece=tone[ix])
        mesh.add("COL", pos[ix], "Earth")
    return mesh, Surface(pos[idx][:, :, [0, 2, 1]])


def kitchen(mesh, skin):
    from platz import sample

    rng = np.random.default_rng(232)
    for j in range(180):
        chip = j < 37
        p = rng.normal([16.06, 30.26], [0.32, 0.62])
        if not (15.13 < p[0] < 16.49 and 29.18 < p[1] < 31.97):
            continue
        a = rng.uniform(-2.8, 2.8)
        m = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        size = rng.uniform(0.016, 0.061) if chip else rng.uniform(0.006, 0.026)
        xy = p + np.array([[-1, -0.12], [0.72, -0.21], [1, 0.09], [-0.63, 0.18]]) @ [
            m[0] * size,
            m[1] * size * (1 if chip else 3),
        ]
        y = sample(skin, xy) + rng.uniform(0.001, 0.004, 4)
        mesh.add(
            "Oak_Fresh" if chip else "Lime",
            np.c_[xy, y],
            "Earth",
            (0.56, 0.08, 0.28, 0.45),
            uv=xy,
            piece=(rng.uniform(0.69, 1.08) if chip else rng.uniform(0.69, 0.78), 2.27),
        )
