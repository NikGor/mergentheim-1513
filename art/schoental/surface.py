"""K3. Известь, вода с крыш и продолжение колеи Muehlwehr."""

from random import Random
import math
import numpy as np
from shapely import box, get_parts, MultiPoint, delaunay_triangles, constrained_delaunay_triangles
from frame import X, Y, Z, STONE, TILE, OAK

COAT = "Lime_Rubble"


def facing(p, n, area, level):
    """Покоординатная маска общей извести. Единственное лицо на месте утраты."""
    m = p.mesh
    m.part = p.name + "Wash"
    step = (0.52, 0.98, 3.8)[m.lod]
    roots = np.linspace(0, n, 1 + math.ceil(n / step))
    high = level > 3.0
    a = 1.6 if high else 0.49
    samples = []
    for x in roots:
        h = level + a * (
            0.52 * math.sin(1.02 * x + n) + 0.26 * math.sin(2.84 * x) + 0.14 * math.cos(4 * x + n)
        )
        for z in [-0.71, 0.71] if m.lod == 2 else [-0.83, -0.2, 0.35, 0.76]:
            samples.append((x, h + z))
        if high and m.lod != 2:
            samples.extend([(x, 1.08), (x, 3.46), (x, 5.0)])
    samples.extend(list(box(*area.bounds).exterior.coords))
    for piece in get_parts(delaunay_triangles(MultiPoint(samples))):
        for g in get_parts(area.intersection(piece)):
            if g.geom_type == "Polygon" and g.area > 0.000001:
                p.solid("wash", COAT, g, 0, None)
    m.coats[m.part] = (p.o, p.u, level, n)


def guards(mesh, ground, height):
    mesh.part = "Guards"
    for x, z, r, h, lean in [
        (-119.29, -41.05, 0.252, 0.762, -0.042),
        (-115.69, -40.94, 0.228, 0.633, 0.032),
    ]:
        base = np.array([x, -z, ground.height([x, z]) - height])
        ring = None
        for ht, scale in [
            (-0.28, 1.07),
            (0.19, 1),
            (0.348, 0.762),
            (0.444, 0.849),
            (h - 0.12, 0.737),
            (h, 0.498),
        ]:
            edge = [
                base
                + np.array(
                    [
                        lean * ht + r * scale * math.cos(i * math.tau / 7),
                        r * scale * math.sin(i * math.tau / 7),
                        ht + 0.014 * math.sin(i * 7.7),
                    ]
                )
                for i in range(7)
            ]
            if ring:
                for i in range(7):
                    mesh.face("wheel", "Limestone", [ring[i - 1], ring[i], edge[i], edge[i - 1]], Z)
            ring = edge
        mesh.face("cap", "Limestone", edge, X)


def herbs(mesh, ground, height, uv):
    # Две пересекающиеся карточки на корень. Ячейки травы из art/gruen/game_mesh.py.
    mesh.part = "Grass"
    rnd = Random(1367)
    for start, length in [
        (-109.1, 1.39),
        (-106.87, 0.64),
        (-104.88, 1.84),
        (-100.34, 1.41),
        (-98.94, 0.41),
    ]:
        for i in range(int(length * 10)):
            x = start + rnd.random() * length
            z = -41.277 + (x + 110) * 0.077 / 13 + rnd.uniform(0.07, 0.38)
            root = np.array([x, -z, ground.height([x, z]) - height - 0.036])
            h = rnd.uniform(0.18, 0.48)
            for theta in [rnd.uniform(-0.6, 0.6), rnd.uniform(0.81, 2.24)]:
                k = rnd.choice([12, 13])
                side = (X * math.cos(theta) + Y * math.sin(theta)) * h * 0.84
                a = root - side * 0.5
                t = Z * h - Y * rnd.uniform(0.015, 0.083)
                startface = len(mesh.faces)
                mesh.face("tuft", "Foliage", [a, a + side, a + side + t, a + t], side)
                tex = np.array(
                    [
                        [(k % 4 * 256 + 9 + 238 * u) / 1024, 1 - (768 + 233.75 - 224 * v) / 1024]
                        for u, v in [(0, 0), (1, 0), (1, 1), (0, 1)]
                    ]
                )
                uv[startface] = tex[[0, 1, 2]]
                uv[startface + 1] = tex[[0, 2, 3]]


def track(mesh, court, ground, height):
    # Край улицы на Z −46 проходит через перелом DGM. Кромку земли двора
    # заводим на 22 см под подсыпку, чтобы не было светлой щели между сетками.
    edge = -45.78
    mesh.part = "Court"
    apron = court.difference(box(-129.4, -66.55, -124.56, -57.45)).union(
        box(-118.902, -52, -116.098, edge)
    )
    from shapely import Polygon

    zs = [edge, -46.8, -49.5, -50.8, -52, -53.3, -54.4, -55.2, -56.1, -56.9, -57.66, -58.3]
    xs = [-117.5 + 0.26 * max(0, -z - 53) ** 1.68 for z in zs]

    def vertex(x, z, rut=0):
        rise = min(1.0, max(0, (-z - 46) / 0.8))
        return np.array([x, -z, ground.height([x, z]) - height + 0.004 + rise * (0.020 - 0.017 * rut)])

    for side in (-0.79, 0.79):

        def station(i, shift):
            return (xs[i] + side + shift, zs[i])

        widths = [-0.205, -0.068, 0.049, 0.204]
        ribbon = Polygon(
            [
                station(i, w)
                for w, seq in [(-0.205, range(len(zs))), (0.204, reversed(range(len(zs))))]
                for i in seq
            ]
        )
        assert apron.buffer(0.001).covers(ribbon)
        apron = apron.difference(ribbon)
        for i in range(len(zs) - 1):
            for j in range(3):
                coords = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                a = [vertex(*station(k, widths[l]), float(l in (1, 2))) for k, l in coords]
                mesh.face("rut", "Earth", a, X)
    for tri in get_parts(constrained_delaunay_triangles(apron)):
        pts = np.array([vertex(x, z) for x, z in list(tri.exterior.coords)[:3]])
        if np.cross(pts[1] - pts[0], pts[2] - pts[0])[2] < 0:
            pts = pts[::-1]
        mesh.face("earth", "Earth", pts, X)


def weather(data, row, mesh):
    mat, part, wear, piece = (data[k] for k in ("mat", "part", "Wear", "Piece"))
    x, y, z = data["xyz"].transpose(2, 0, 1)
    for key, (o, u, level, n) in mesh.coats.items():
        sel = part == key
        a = (data["xyz"][sel] - o) @ u
        b = z[sel]
        deep = level > 3
        h = level + (1.6 if deep else 0.49) * (
            0.52 * np.sin(1.02 * a + n) + 0.26 * np.sin(2.84 * a) + 0.14 * np.cos(4 * a + n)
        )
        mask = np.clip(0.5 + (b - h) * 0.87, 0, 1)
        if deep:
            # Остатки прежнего слоя в защищённом поле над порталами.
            patch = np.exp(-(((b - 3.59) / 0.87) ** 2) - ((a - 3.6) / 1.69) ** 2)
            mask = np.maximum(mask, patch * (0.77 + 0.22 * np.cos(4 * a + n)))
        piece[sel, :, 0] = 1
        piece[sel, :, 1] = 2 + 0.98 * mask
        data["Metres"][sel] = np.stack([a, b], axis=2)
    rock = np.isin(mat, [COAT, STONE, "Limestone"])
    damp = np.clip(
        (0.77 + 0.14 * np.sin(2.26 * x + 0.91 * y) + 0.19 * np.sin(y * 3 - x * 4) - z) * 1.38, 0, 1
    )
    wear[rock, :, 2] = 0.785 * damp[rock]
    wear[rock, :, 0] = 0.062 + 0.466 * damp[rock]
    for name, eave, tint, runoff in [
        ("Tower", 8.99, 0.735, 0.81),
        ("Store", 4.96, 0.97, 0.15),
        ("Press", 4.58, 1.0, 0.165),
        ("Loft", 6.93, 1.09, 0.12),
        ("Chapel", 7.68, 1.12, 0.31),
        ("Cellar", 3.98, 0.93, 0.34),
    ]:
        sel = (part == name + "Roof") & (mat == TILE)
        if not sel.any():
            continue
        piece[sel, :, 0] *= tint
        wear[sel, :, 2] = (
            runoff
            * np.clip(1.0 - (z[sel] - eave) / 2.69, 0, 1)
            * (0.69 + 0.31 * np.sin(x[sel] + y[sel] * 0.82))
        )
    if row["asset"] == "Durchfahrt":
        piece[mat == OAK, :, 0] *= 1.16
        earth = mat == "Earth"
        depth = np.maximum(0, -46 + y[earth])
        center = -117.5 + np.interp(
            y[earth],
            [53, 53.3, 54.4, 55.2, 56.1, 56.9, 57.66, 58.3],
            [0.26 * v**1.68 for v in [0, 0.3, 1.4, 2.2, 3.1, 3.9, 4.66, 5.3]],
        )
        rut = (abs(abs(x[earth] - center) - 0.79) < 0.085) * (depth <= 12.31)
        # На стыке Mühlwehr использует мировые X/Z и раскладку Piece 2.0.
        data["Metres"][earth, :, 0] = x[earth]
        data["Metres"][earth, :, 1] = -y[earth]
        lane = np.clip((3.2 - depth) / 3.2, 0, 1)
        rut = rut * np.clip((12.3 - depth) / 3.0, 0, 1)
        piece[earth, :, 0] = 1.06 - 0.065 * lane - 0.09 * rut
        piece[earth, :, 1] = 2.0
        wear[earth, :, 2] = 0.104 + 0.14 * lane + rut * 0.235
        wear[earth, :, 0] = 0.132 + 0.21 * lane + rut * 0.063
        wear[earth, :, 3] = 0.16 + 0.16 * lane
    wear[mat == "Foliage"] = [0.0, 0.0, 0.0, 0.0]
    piece[:, :, 0] = np.where(piece[:, :, 0] > 0, np.clip(piece[:, :, 0], 0.69, 1.23), 0)
