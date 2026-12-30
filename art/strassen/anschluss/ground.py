"""Два примыкания к существующим дорогам. В плане x,z, высота последняя."""

import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "burg"))
from road import BASE, WORK, ROOT, TOWN, Mesh, border, sample, Surface
from kies import flake
from paving import paving
from ochsen import doors, axis
from finish import channel, drift

LANES = json.loads((ROOT / "art/stadtmodell/lanes.json").read_text())["streets"]
WALL = np.array([p for p in LANES["15"] if 26 < p[1] < 66])
AREA = geo.Polygon([(-150, 27.5), (-150, 82), (-199.1, 64.7), (-212.1, 46.6), (-222.5, 27.7), (-220, 24)])
TOWER = json.loads((ROOT / "art/stadtbefestigung/sanzen.json").read_text())[0]["origin"]
SILLS = [*doors(TOWN, AREA), ("tower_09", *TOWER)]
CENTER = np.array([24.919, -84.594244])
EAST = np.array([30.228700, CENTER[1]])
WEST = np.array([19.0, CENTER[1]])
U = (EAST - WEST) / np.linalg.norm(EAST - WEST)
V = np.array([-U[1], U[0]])
ORIGIN = [*CENTER, BASE.height(CENTER)]
FILE = "art/strassen/anschluss/Anschluss.blend"


def deck(lod=0):
    """Плахи вдоль движения, два каменных устоя, пандусы и непрерывная опора."""
    mesh = Mesh()
    rng = np.random.default_rng(1289)
    water = TOWN.floor("SM_stadtbach-east")

    def coords(u, v):
        return CENTER + u * U + v * V

    def level(u, v):
        return BASE.height(coords(u, v)) + 0.167 * np.interp(
            u, [-1.42, -0.49, 0.49, 0.87], [0, 1, 1, 0.135]
        )

    def slab(u, w, v, t, material, depth, lift, role):
        corners = [(u, v), (w, v), (w, t), (u, t)]
        stone = material == "Limestone" and not lod
        if stone:
            # Скалываем углы и оставляем узкий неровный пояс вдоль верхнего ребра.
            ring = np.array(corners)
            corners = []
            for j, c in enumerate(ring):
                for neighbor in (j - 1, (j + 1) % 4):
                    corners.append(c + (ring[neighbor] - c) * rng.uniform(0.067, 0.17))
        xy = np.array([coords(a, b) for a, b in corners])
        h = np.array([level(a, b) for a, b in corners]) + lift
        top = np.c_[xy, h]
        low = top - [0, 0, depth]
        tone = (rng.uniform(0.77, 1.08), rng.uniform(2, 2.95))
        wear = (0.28, 0.06, 0.42, 0.52)
        uv = np.array(corners) + rng.uniform(0, 2, 2)
        edge = top
        if stone:
            center = xy.mean(axis=0)
            edge = top.copy()
            edge[:, 2] -= rng.uniform(0.011, 0.026, len(edge))
            top[:, :2] = center + (xy - center) * rng.uniform(0.88, 0.96, (len(edge), 1))
            top[:, 2] += rng.uniform(-0.003, 0.003, len(edge))
            for j in range(len(top)):
                q = [j - 1, j]
                mesh.add(material, np.vstack([top[q], edge[q[::-1]]]), role, wear, piece=tone)
        mesh.add(material, top, role, wear, uv, piece=tone)
        mesh.add(material, low, role, wear, uv, piece=tone)
        for j in range(len(top)):
            q = [j - 1, j]
            side = np.vstack([low[q], edge[q[::-1]]])
            mesh.add(material, side, role, wear, side[:, [j % 2, 2]], piece=tone)

    boards = [6, 4, 1][lod]
    for i in range(boards):
        a = -0.6 + i * 1.2 / boards
        slab(
            -0.49,
            0.49,
            a + 0.003,
            a + 1.2 / boards - 0.003,
            "Oak_Old",
            0.071,
            rng.uniform(-0.002, 0.002),
            "Board",
        )
    for sign in (-1, 1):
        supports = [5, 2, 1][lod]
        for i in range(supports):
            a = -0.68 + 1.36 * i / supports
            slab(
                0.425 * sign - 0.061,
                0.425 * sign + 0.061,
                a,
                a + 1.36 / supports - 0.002,
                "Limestone",
                0.134,
                -0.070,
                "Paving",
            )
        if not lod:

            def world(q):
                return np.array([[*coords(a, b), level(a, b)] for a, b in q])

            a, b = (-1.42, -0.49) if sign < 0 else (0.49, 0.87)
            slab(a, b, -0.576, 0.576, "Limestone", 0.143, -0.019, "Paving")
            paving(mesh, (a, -0.62, b, 0.62), world, 1284 + sign, landing=True)
            continue
        length = 0.93 if sign < 0 else 0.38
        a = -1.42 if sign < 0 else 0.49
        limits = np.linspace(-0.61, 0.61, 3 if lod == 1 else 2)
        for v, w in zip(limits, limits[1:]):
            slab(
                a + 0.002,
                a + length - 0.002,
                v + 0.002,
                w - 0.002,
                "Limestone",
                0.17,
                rng.uniform(-0.003, 0),
                "Paving",
            )
    if lod:
        return mesh
    for u, w in [(-1.42, -0.49), (-0.49, 0.49), (0.49, 0.87)]:
        top = np.array(
            [[*coords(a, b), level(a, b)] for a, b in [(u, -0.6), (w, -0.6), (w, 0.6), (u, 0.6)]]
        )
        bottom = top.copy()
        bottom[:, 2] = ORIGIN[2] - 0.09
        mesh.add("COL", top, "Board")
        mesh.add("COL", bottom, "Board")
        for k in [1, 3] + ([0] if u == -1.42 else []) + ([2] if w == 0.87 else []):
            mesh.add("COL", [top[k - 1], top[k], bottom[k], bottom[k - 1]], "Board")
    under = []
    for a in np.arange(-0.49, 0.50, 0.01):
        for b in np.linspace(-0.60, 0.60, 15):
            p = coords(a, b)
            if water.tree.query(geo.Point(p), predicate="intersects").size:
                under.append(level(a, b) - 0.073 - water.height(p))
    print("water clear mm", min(under) * 1000)
    assert min(under) > 0.014
    return mesh


# У восточного края первая плита K2 начинается у x=25,789.
BANK = geo.Polygon([(18.2, -88.0), (25.749, -88.0), (25.749, -81.6), (17.65, -80.94)])


def channel_x(z):
    return 25 + np.minimum((z + 85) / 21, -(z + 85) / 5)


def bank(details):
    m = Mesh()
    rng = np.random.default_rng(1263)
    river = TOWN.floor("SM_stadtbach-east")
    edge = np.array(border(BASE, geo.segmentize(BANK, 0.19)))
    points = []
    for z in np.arange(-87.96, -81.52, 0.13):
        mid = channel_x(z)
        for d in [
            -0.71,
            -0.52,
            -0.41,
            -0.347,
            -0.316,
            -0.27,
            -0.15,
            0,
            0.15,
            0.27,
            0.316,
            0.347,
            0.41,
            0.52,
            0.71,
        ]:
            points.append([mid + d, z])
    points.extend(rng.uniform(BANK.bounds[:2], BANK.bounds[2:], (970, 2)))
    p = np.asarray(points)
    p = p[geo.contains_xy(BANK.buffer(-0.018), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.022)
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    x, z = p.T
    h = sample(BASE, p)
    mid = channel_x(z)
    level = sample(river, np.c_[mid, z])
    margin = np.clip(geo.distance(geo.points(p), BANK.boundary) / 0.21, 0, 1)
    dist = abs(x - mid)
    raw = rng.uniform(-1, 1, len(p))
    soil = h + 0.007 * raw
    rise = np.interp(
        dist, [0, 0.24, 0.31, 0.35, 0.42, 0.55, 1.08], [-0.11, -0.084, -0.014, 0.016, 0.029, 0.022, 0]
    )
    slope = np.clip((1.08 - dist) / 0.52, 0, 1)
    profile = soil + (level + rise + 0.005 * raw - soil) * slope
    # Под каменными сходами землю прячем под нижнюю грань плит.
    u, v = ((p - CENTER) @ np.column_stack([U, V])).T
    seat = np.clip((0.695 - abs(v)) / 0.11, 0, 1)
    profile -= seat * np.maximum(
        0, profile - (h + 0.12 * np.interp(u, [-1.42, -0.49, 0.49, 0.87], [0, 1, 1, 0.04]))
    )
    h += margin * (profile - h)
    wet = np.clip(0.14 + 0.18 * raw + 0.7 * np.exp(-((dist / 0.58) ** 2)), 0, 1)
    tone = np.c_[
        np.clip(0.95 + raw * 0.13 + 0.11 * np.sin(x * 3 + z * 2) - 0.14 * wet, 0.69, 1.23),
        np.full(len(x), 2.0),
    ]
    wear = np.c_[0.29 + 0.17 * raw, 0.06 + 0.05 * raw, wet, 0.36 + 0.17 * wet]
    pos = np.c_[p, h]
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.area(tris) > 1e-8]
    assert abs(sum(geo.area(tris)) - BANK.area) < 0.00001
    faces = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    for ids in faces:
        m.pair(pos[ids], "Earth", wear=wear[ids], piece=tone[ids])
    # Штатная лента ручья обрезается сборщиком. В вырезе сохраняем её план и уклон.
    for index in river.tree.query(BANK, predicate="intersects"):
        part = BANK.intersection(river.polygons[index])
        for tri in geo.get_parts(geo.constrained_delaunay_triangles(part)):
            if tri.area < 1e-8:
                continue
            xy = geo.get_coordinates(tri)[:3]
            m.add("Water", np.c_[xy, [river.height(q) for q in xy]], "Bed", uv=xy[:, ::-1] * [-1, 1])
    layer = Surface(pos[faces][:, :, [0, 2, 1]])
    for sign in [-1, 1]:
        z = -87.65
        while z < -82.1:
            span = rng.uniform(0.19, 0.46)
            if abs(z - CENTER[1]) > 0.84 and rng.random() < 0.72:
                xx = channel_x(z) + sign * 0.40
                r = rng.uniform(0.075, 0.104)
                shape = np.array(
                    [
                        [-0.76, -1],
                        [0.63, -1],
                        [1, -0.53],
                        [0.89, 0.8],
                        [0.44, 1],
                        [-0.86, 0.75],
                        [-1, -0.36],
                    ]
                )
                xy = [xx, z] + shape * [r, span * 0.48]
                top = [xx, z] + shape * [r * 0.72, span * 0.38]
                base = np.c_[xy, sample(layer, xy) - 0.028]
                cap = np.c_[
                    top,
                    sample(river, np.c_[channel_x(top[:, 1]), top[:, 1]]) + rng.uniform(0.028, 0.052, 7),
                ]
                for k in range(7):
                    details.add(
                        "Limestone",
                        [base[k - 1], base[k], cap[k], cap[k - 1]],
                        "Paving",
                        (0.42, 0.14, 0.67, 0.45),
                        piece=(0.79, 2.1),
                    )
                details.add("Limestone", cap, "Paving", (0.34, 0.08, 0.51, 0.51), piece=(0.84, 2.1))
            z += span
    chips = np.random.default_rng(1284)
    for _ in range(207):
        p = CENTER + U * rng.uniform(-2.44, -0.69) + V * rng.choice([-1, 1]) * rng.normal(0.81, 0.26)
        if not BANK.buffer(-0.1).covers(geo.Point(p)):
            continue
        r = rng.uniform(0.012, 0.042)
        flake(details, layer, p, r, chips)
    return m


def west():
    rng = np.random.default_rng(1984)
    m = Mesh()
    s = np.arange(-204.3, -150.19, 0.224)
    points = []
    for offset in [
        -4.6,
        -3.3,
        -2.36,
        -2.17,
        -1.34,
        -1.09,
        -0.94,
        -0.79,
        -0.64,
        -0.47,
        0,
        0.47,
        0.64,
        0.79,
        0.94,
        1.1,
        1.6,
        2.15,
        3.2,
        4.6,
    ]:
        d = drift(s) if abs(offset) < 1.17 else 0
        points.extend(np.c_[s, axis(s) + offset + d] + rng.uniform(-0.016, 0.016, (len(s), 2)))
    for k in [0, -0.093, 0.093, -0.18, 0.18]:
        points.extend(np.c_[s, channel(s, axis) + k])
    for key, x, z, h in SILLS:
        points.extend(
            [[x + i, z + j] for i in [-0.54, -0.22, 0, 0.22, 0.54] for j in [-0.53, -0.24, 0, 0.24, 0.53]]
        )
    for p in geo.get_coordinates(geo.segmentize(geo.LineString(WALL), 0.34)):
        points.extend(p + rng.uniform(-1.55, 1.55, (9, 2)))
    points.extend(rng.uniform(AREA.bounds[:2], AREA.bounds[2:], (6100, 2)))
    p = np.asarray(points)
    p = p[geo.contains_xy(AREA.buffer(-0.095), *p.T)]
    i, j = geo.STRtree(geo.points(p)).query(geo.points(p), predicate="dwithin", distance=0.052)
    edge = np.array(border(BASE, geo.segmentize(AREA, 0.48)))
    p = np.vstack([edge[:, :2], np.delete(p, np.unique(j[i < j]), axis=0)])
    x, z = p.T
    h = sample(BASE, p)
    margin = np.clip(geo.distance(geo.points(p), AREA.boundary) / 1.2, 0, 1)
    wall = geo.distance(geo.points(p), geo.LineString(WALL))
    track = np.clip((x + 205) / 5, 0, 1)
    d = z - axis(x)
    wheel = abs(abs(d - drift(x)) - 0.79)
    rut = np.exp(-((wheel / 0.096) ** 2)) * track
    lip = np.exp(-(((wheel - 0.156) / 0.065) ** 2)) * track
    groove = np.exp(-(((z - channel(x, axis)) / 0.139) ** 2)) * track
    noise = 0.45 * np.cos(1.7 * x - 0.82 * z) + 0.27 * np.sin(3 * x + 1.9 * z) + 0.28 * np.cos(0.74 * x + z)
    grit = rng.uniform(-1, 1, len(x))
    # Лоток уходит на восток к старому участку, западнее тупика исчезает.
    end = BASE.height([-150, channel(-150, axis)])
    floor = end + 0.00115 * (-150 - x)
    crest = np.clip((4.1 - abs(d)) * 0.54, 0, 1) * track
    bed = h + (floor + 0.036 - h) * crest + 0.008 * noise + 0.004 * grit - 0.022 * rut + 0.005 * lip
    bed += (floor - bed) * groove
    bed -= 0.012 * np.exp(-((wall / 0.96) ** 2))
    for _, a, b, y in SILLS:
        radius = np.hypot(x - a, z - b)
        bed += (y - 0.003 - 0.018 * radius - bed) * np.clip((1.48 - radius) * 1.25, 0, 1)
    # Ложе между рядами на ±93 мм. Убираем шум непосредственно на дне.
    core = (abs(z - channel(x, axis)) < 0.072) & (x > -200) & (x < -151.21)
    bed[core] = floor[core]
    h += (bed - h) * margin
    visible = h + margin * (-0.016 * rut + 0.009 * lip + 0.004 * grit - 0.009 * groove)
    visible[core] = floor[core] - 0.009
    tone = np.c_[
        np.clip(
            1.04 + 0.17 * noise + 0.11 * grit - 0.21 * rut - 0.18 * groove - 0.13 * np.exp(-(wall**2)),
            0.69,
            1.23,
        ),
        np.full(len(h), 2.0),
    ]
    wear = np.clip(
        np.c_[
            0.35 + 0.24 * noise + 0.3 * groove,
            0.04 + 0.04 * grit,
            0.1 + 0.16 * noise + 0.42 * rut + 0.65 * groove,
            0.3 + 0.2 * groove,
        ],
        0,
        1,
    )
    lookup = {tuple(q): i for i, q in enumerate(p)}
    tris = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(p)))
    tris = tris[geo.contains(AREA, geo.centroid(tris)) & (geo.area(tris) > 1e-8)]
    assert abs(sum(geo.area(tris)) - AREA.area) < 0.00001
    ix = np.array([lookup[tuple(q)] for q in geo.get_coordinates(tris)]).reshape(-1, 4)[:, :3]
    pos = np.c_[p, h]
    top = np.c_[p, visible]
    for ids in ix:
        m.pair(pos[ids], "Earth", visible=top[ids], wear=wear[ids], piece=tone[ids])
    chips = np.random.default_rng(1533)
    skin = Surface(top[ix][:, :, [0, 2, 1]])
    for center in [
        *[np.array([a, axis(a) + rng.uniform(-2.2, 2.2)]) for a in np.arange(-204, -151, 1.39)],
        *WALL,
        *[np.array([x, z]) for _, x, z, h in SILLS],
    ]:
        for j in range(36):
            q = center + rng.normal(0, [0.61, 0.49])
            if not geo.contains_xy(AREA.buffer(-0.24), *q):
                continue
            if abs(q[1] - channel(q[0], axis)) < 0.15:
                continue
            a = rng.uniform(0, 6.28)
            u = np.array([np.cos(a), np.sin(a)])
            v = np.array([-u[1], u[0]])
            if j % 3 == 0:
                u *= rng.uniform(0.047, 0.23)
                v *= rng.uniform(0.005, 0.014)
                xy = np.array([q, q + u, q + u + 0.6 * v, q + v])
                m.add(
                    "Straw",
                    np.c_[xy, sample(skin, xy) + 0.004],
                    "Earth",
                    (0.17, 0.14, 0.1, 0.33),
                    piece=(0.94, 2.0),
                )
            else:
                r = rng.uniform(0.012, 0.062)
                flake(m, skin, q, r, chips)
    return m


def save(mesh, name, shift):
    print(name, dict(mesh.counts))
    data = {}
    for key, rows in mesh.data.items():
        a = np.array([t for t, _ in rows])
        a[:, :, :3] -= shift
        data[key] = a.astype("f")
    np.savez(WORK / (name + ".npz"), **data)


if __name__ == "__main__":
    detail = deck()
    save(bank(detail), "JohanniterUfer", [0, 0, 0])
    save(detail, "JohanniterSteg", ORIGIN)
    for lod in [1, 2]:
        save(deck(lod), "Steg" + str(lod), ORIGIN)
    road = west()
    detail = Mesh()
    for k in ["Limestone", "Straw"]:
        detail.data[k] = road.data.pop(k)
        detail.counts[k] = road.counts.pop(k)
    anchor = [-179.0, 44.0, 0.83]
    save(detail, "OchsenKies", anchor)
    save(road, "OchsenWest", [0, 0, 0])
    rows = [
        dict(
            id="johanniter_steg",
            asset="JohanniterSteg",
            scene="JohanniterSteg",
            kind="prop",
            points=[ORIGIN],
            distance=114,
            blend=FILE,
            status="accepted",
        ),
        dict(
            id="johanniter_ufer",
            asset="JohanniterUfer",
            scene="JohanniterUfer",
            kind="street",
            cut=list(BANK.exterior.coords),
            blend=FILE,
            status="accepted",
            probes=[[23, CENTER[1]], CENTER.tolist()],
        ),
        dict(
            id="ochsen_kies",
            asset="OchsenKies",
            scene="OchsenKies",
            kind="prop",
            points=[anchor],
            collision=False,
            distance=104,
            blend=FILE,
            status="accepted",
        ),
        dict(
            id="ochsen_west",
            asset="OchsenWest",
            scene="OchsenWest",
            kind="street",
            cut=list(AREA.exterior.coords),
            blend=FILE,
            status="accepted",
            sills=[[x, z, h] for _, x, z, h in SILLS],
            probes=[[-187, 44], [-205.4, 44.1], [-158, 47]],
        ),
    ]
    (HERE / "city.json").write_text(json.dumps(rows, indent=2) + "\n")
