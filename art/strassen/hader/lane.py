"""Два рынка и скотопрогон. Земля, вода и тонкие следы с общей опорой."""

import json
import numpy as np
import shapely as geo
from north import ROUTE as r, BASE, HERE, CHANNELS, TOWN
from road import Mesh, border, sample, Surface
from ground import save
from paving import passage
from traces import covers, drive, flock, shore

FILE = "art/strassen/hader/Hadergasse.blend"
POND = np.array([-20.98, -152.4])
LEVEL = BASE.height(POND) - 0.019
# Расстояние от начала каждой оси L72. Под воротами крышкой служит бут.
CROSSINGS = {
    "east": [(224, 234), (254, 267.45), (286, 296), (344, 355)],
    "west": [],
    "outlet": [(106, 128)],
}


def move(s):
    return 0.091 * np.sin(0.53 * s) + 0.114 * np.cos(0.27 * s)


def position(line, t):
    return geo.get_coordinates(geo.line_interpolate_point(line, np.atleast_1d(t)))


def across(line, t):
    d = position(line, t + 0.15) - position(line, t - 0.15)
    return np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]


def stage(key, t):
    if key == "east":
        return np.interp(
            t,
            [
                215,
                216.41,
                224,
                234,
                254,
                268,
                270,
                276.1,
                278,
                286,
                296,
                308,
                321,
                344,
                CHANNELS[key].length,
            ],
            [
                -0.173,
                -0.176,
                -0.237,
                -0.269,
                -0.322,
                -0.3543,
                -0.3721,
                -0.4251,
                -0.4429,
                -0.662,
                -0.774,
                -0.906,
                -0.979,
                -1.092,
                -1.154,
            ],
        )
    if key == "west":
        return -1.154 + 0.006 * (CHANNELS[key].length - t)
    return np.interp(
        t,
        [0, 30, 43.04, 63.65, 82.79, 100.12, 112.93, 119.73, 127.85, 132.35],
        [-1.154, -1.205, -1.236, -1.271, -1.305, -1.346, -1.469275, -1.479476, -1.96, -1.983],
    )


def bed(mesh, rng):
    area = r.area
    edge = np.array(border(BASE, geo.segmentize(area, 0.42)))
    cloud = []
    for key, line in CHANNELS.items():
        t = np.arange(0.01, line.length, 0.39)
        q, n = position(line, t), across(line, t)
        for d in [-0.94, -0.55, -0.39, -0.315, -0.22, 0, 0.22, 0.315, 0.39, 0.55, 0.94]:
            cloud.extend(q + n * d)
    s = np.arange(4, r.stop + 8.6, 0.386)
    q, n = r.along(s), r.normal(s)
    for d in [-3.1, -2.36, -1.62, -1.12, -0.79, -0.56, -0.27, 0, 0.31, 0.55, 0.79, 1.12, 1.63, 2.4, 3.2]:
        cloud.extend(q + n * (d + move(s))[:, None] + rng.uniform(-0.041, 0.041, q.shape))
    for x, z, _ in r.doors:
        for i in [-0.4, 0, 0.4]:
            for j in [-0.4, 0, 0.4]:
                cloud.append([x + i, z + j])
    cloud.extend(POND + rng.uniform([-1.61, -2.3], [1.61, 2.3], (530, 2)))
    cloud.extend(rng.uniform(area.bounds[:2], area.bounds[2:], (18000, 2)))
    p = np.asarray(cloud)
    p = p[geo.contains_xy(area.buffer(-0.048), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.039)
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    x, z = p.T
    s, d = r.locate(p)
    raw = sample(BASE, p)
    margin = np.clip(geo.distance(geo.points(p), area.boundary) / 0.38, 0, 1)
    noise = (
        0.46 * np.sin(1.93 * x - 0.79 * z)
        + 0.27 * np.cos(x * 0.94 + z * 2.7)
        + 0.27 * np.sin(0.87 * x + z * 0.51)
    )
    speck = rng.uniform(-1, 1, len(p))
    square = np.clip((s - 103) / 14, 0, 1) * np.clip((174 - s) / 8, 0, 1)
    cattle = (
        np.clip((s - 164) / 11, 0, 1)
        * np.clip((r.stop - s - 1) / 5, 0, 1)
        * np.clip((4.2 - abs(d)) / 1.76, 0, 1)
    )
    lane = d - move(s)
    rut = (
        np.exp(-(((abs(lane) - 0.79) / 0.195) ** 2))
        * (1 - square)
        * np.clip((r.stop - s - 1) / 4, 0, 1)
        * np.clip(0.67 + 0.34 * noise + 0.24 * speck, 0.15, 1)
    )
    h = (
        raw
        + 0.009 * noise
        + 0.005 * speck
        + cattle * (0.011 * speck + 0.007 * noise)
        - rut * (0.018 - 0.011 * cattle)
    )
    water = np.zeros_like(x)
    for key, line in CHANNELS.items():
        dist = geo.distance(geo.points(p), line)
        t = geo.line_locate_point(line, geo.points(p))
        y = stage(key, t)
        # У обоих торцов мостка K2 сохраняется отметка исходной воды.
        if key == "east":
            idx = (t > 268) & (t < 278)
            y[idx] = sample(TOWN.floor("SM_stadtbach-east"), position(line, t[idx]))
        deck = np.zeros_like(x)
        for a, b in CROSSINGS[key]:
            deck = np.maximum(deck, np.clip(np.minimum(t - a + 0.84, b + 0.84 - t) / 0.8, 0, 1))
        shape = np.clip((1.06 - dist) / 0.6, 0, 1)
        rise = np.interp(
            dist, [0, 0.22, 0.315, 0.39, 0.55, 0.94], [-0.1, -0.078, 0.005, 0.037, 0.06, 0.076]
        )
        h += shape * (
            (y + rise + 0.004 * speck - h) * (1 - deck) + deck * (np.maximum(raw + 0.008, y + 0.046) - h)
        )
        water = np.maximum(water, shape * (1 - deck))
    for a, b, y in r.doors:
        h += (y - 0.004 - h) * np.clip((1.14 - np.hypot(x - a, z - b)) * 1.6, 0, 1)
    pool = np.hypot((x - POND[0] - 0.21 * noise) / 0.72, (z - POND[1]) / 1.47) + 0.14 * speck + 0.16 * noise
    h += (LEVEL + 0.052 * np.clip(pool - 1, -0.77, 0.68) - h) * np.clip((1.88 - pool) * 2, 0, 1)
    h = raw + margin * (h - raw)
    wetpool = np.clip(2 - pool, 0, 1)
    wet = (
        0.146
        + 0.12 * noise
        + 0.08 * speck
        + 0.116 * rut
        + 0.215 * cattle
        + 0.64 * water
        + 0.72 * wetpool
        - 0.074 * square
    )
    tone = (
        1
        + 0.16 * noise
        + 0.084 * speck
        + 0.066 * square
        - 0.09 * rut
        - 0.115 * cattle
        - 0.135 * water
        - 0.22 * wetpool
    )
    wear = np.clip(
        np.c_[
            0.31 + 0.17 * noise + 0.16 * cattle - 0.098 * square,
            0.029 + 0.02 * speck,
            wet,
            0.36 + 0.14 * cattle,
        ],
        0,
        1,
    )
    piece = np.c_[np.clip(tone, 0.69, 1.23), np.full(len(x), 2.0)]
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.contains(area, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - area.area) < 1e-5, (sum(geo.area(tris)), area.area)
    ids = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, h]
    for ix in ids:
        mesh.pair(pos[ix], "Earth", wear=wear[ix], piece=piece[ix])
    for ix in ids[(pool[ids].min(axis=1) < 1.02) & (pool[ids].max(axis=1) < 1.84)]:
        mesh.add("Water", np.c_[p[ix], np.full(3, LEVEL)], "Bed")
    for key, line in CHANNELS.items():
        stream = TOWN.floor("SM_stadtbach-" + key)
        for index in stream.tree.query(area, predicate="intersects"):
            part = area.intersection(stream.polygons[index])
            for tri in geo.get_parts(geo.constrained_delaunay_triangles(part)):
                if tri.area < 1e-8:
                    continue
                xy = geo.get_coordinates(tri)[:3]
                t = geo.line_locate_point(line, geo.points(xy))
                y = stage(key, t)
                if key == "east":
                    for k, at in enumerate(t):
                        if 268 < at < 278:
                            y[k] = stream.height(xy[k])
                mesh.add("Water", np.c_[xy, y], "Bed", uv=xy[:, ::-1] * [-1, 1])
    return Surface(pos[ids][:, :, [0, 2, 1]])


def landing(rows):
    # Замкнуть внешний край готового мостка. Под двенадцатью плитами K2
    # сохранить каждый исходный треугольник рельефа вплоть до опоры цоколя.
    area = geo.Polygon([(31, -71), (25.749, -81.6), (25.749, -88), (31, -99), (32, -99), (32, -71)])
    mesh = Mesh()
    for i in BASE.tree.query(area, predicate="intersects"):
        part = area.intersection(BASE.polygons[i])
        for tri in geo.get_parts(geo.constrained_delaunay_triangles(part)):
            if tri.area < 1e-8:
                continue
            xy = geo.get_coordinates(tri)[:3]
            mesh.pair(
                np.c_[xy, [BASE.height(q) for q in xy]],
                "Earth",
                wear=(0.33, 0.038, 0.16, 0.34),
                piece=(1.0, 2.0),
            )
    name = "LederUfer"
    save(mesh, name, [0, 0, 0])
    rows.append(
        dict(
            id="leder_ufer",
            asset=name,
            scene=name,
            kind="street",
            cut=list(area.exterior.coords),
            blend=FILE,
            status="accepted",
            probes=[[28, -84.59]],
        )
    )


def build():
    rng = np.random.default_rng(1342)
    floor = Mesh()
    skin = bed(floor, rng)
    save(floor, r.asset, [0, 0, 0])
    rows = [
        dict(
            id="hadergasse",
            asset=r.asset,
            scene=r.asset,
            kind="street",
            cut=list(r.area.exterior.coords),
            blend=FILE,
            status="accepted",
            sills=r.doors,
            probes=[r.point.tolist(), [-16, -150], [22, -92]],
        )
    ]
    landing(rows)
    gate = Mesh()
    passage(gate, r, skin, -2.24, 7.99)
    props = [
        (gate, "Tor", r.point),
        (
            shore(
                covers(skin, rng, CROSSINGS, position, across),
                skin,
                np.random.default_rng(1400),
                CROSSINGS,
                position,
                across,
            ),
            "Stege",
            r.along(88)[0],
        ),
        (drive(skin, rng), "Herde", r.along(211)[0]),
        (flock(skin, rng, POND), "Gans", POND),
    ]
    for mesh, key, p in props:
        name = r.asset + key
        anchor = [*p, BASE.height(p)]
        save(mesh, name, anchor)
        rows.append(
            dict(
                id="hader_" + key.lower(),
                asset=name,
                scene=name,
                kind="prop",
                points=[anchor],
                collision=False,
                distance=165,
                blend=FILE,
                status="accepted",
            )
        )
    (HERE / "city.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    build()
