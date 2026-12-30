"""Закрытые тела по наружным граням. Ось проезда и спуск к погребу свободны."""

import numpy as np
from shapely import Polygon, box, LineString, constrained_delaunay_triangles, get_parts
from shapely.geometry.polygon import orient


def bounds(folder, row):
    ox, oz = row["origin"]
    faces = []

    def prism(g, lo, hi):
        shape = orient(g)

        def put(q, h):
            x, z = q
            return [x - ox, oz - z, h(q) if callable(h) else h]

        for cap in get_parts(constrained_delaunay_triangles(shape)):
            a, b, c, _ = orient(cap).exterior.coords
            faces.extend([[put(a, lo), put(b, lo), put(c, lo)], [put(a, hi), put(c, hi), put(b, hi)]])
        for a, b in zip(shape.exterior.coords, shape.exterior.coords[1:]):
            faces.extend([[put(a, hi), put(b, lo), put(a, lo)], [put(a, hi), put(b, hi), put(b, lo)]])

    if row["asset"] == "Kelter":
        prism(Polygon([(-137.6, -42.6), (-128.6, -42.071), (-128.6, -55), (-136.41, -55)]), -1.65, 8.99)
        prism(Polygon([(-136.41, -55), (-128.37, -55), (-127.90, -62.6), (-135.6, -63)]), -0.67, 4.96)
        # Вход в рабочее помещение закрыт для игрока. Створки стоят открыты.
        prism(box(-129.4, -66.55, -124.56, -57.45), -0.55, 4.58)
        for a, b in [((-124.41, -62.6), (-123.91, -60.99)), ((-124.41, -66), (-124.32, -67.68))]:
            prism(LineString([a, b]).buffer(0.04, cap_style="flat"), 0.05, 3.63)
        prism(box(-124.28, -59.96, -123.37, -58.14), -0.13, 1.01)
        prism(box(-123.66, -61.75, -123.18, -60.04), -0.18, 0.48)
    elif row["asset"] == "Durchfahrt":
        hull = Polygon([(-128.6, -42.071), (-110, -41.277), (-110, -50.51), (-128.6, -51.30)])
        for part in get_parts(hull.difference(box(-118.902, -52, -116.098, -39))):
            prism(part, -1.65, 6.93)
        prism(box(-118.913, -50.83, -116.087, -41.46), 3.75, 6.92)
        for x, z, h in [(-119.29, -41.05, 0.74), (-115.69, -40.94, 0.634)]:
            from shapely import Point

            prism(Point(x, z).buffer(0.231, quad_segs=2), -0.27, h)
    else:
        prism(Polygon([(-110.0, -41.277), (-97, -41.2), (-96.9, -50.46), (-110.0, -50.51)]), -1.65, 7.68)
        prism(
            Polygon(
                [
                    (-105.1, -50.30),
                    (-96.9, -50.46),
                    (-96.5, -62.7),
                    (-102.60, -62.8),
                    (-102.7, -59.7),
                    (-104.1, -54.9),
                    (-104.8, -54.9),
                ]
            ),
            -0.55,
            3.98,
        )
        for x in [-109.68, -105.77, -101.48, -97.39]:
            prism(box(x - 0.405, -41.33, x + 0.405, -40.21), -0.43, 6.41)
        for x in [-105.23, -107.35, -109.66]:
            prism(box(x - 0.405, -51.54, x + 0.405, -50.37), -0.43, 6.41)
        u = np.array([-1.4, 4.8])
        o = np.array([-102.70, -59.7]) + 0.49 * u
        u /= np.linalg.norm(u)
        v = np.array([-u[1], u[0]])

        def ramp(a, b, t):
            prism(
                Polygon([o + x * u + y * v for x, y in [(a, 0), (b, 0), (b, t), (a, t)]]),
                -0.12,
                lambda pt: 1.48 - 0.53 * ((pt - o) @ v),
            )

        for x in (-1.52, 1.52):
            ramp(x - 0.16, x + 0.16, 1.78)
        for a, b, h, s in [(0, 1.69, 0.049, 0.146 / 1.69), (1.69, 2.37, 0.195, -0.225 / 0.68)]:
            prism(
                Polygon(
                    [o + x * u + y * v for x, y in [(-1.355, a), (1.355, a), (1.355, b), (-1.355, b)]]
                ),
                -0.25 - a * 0.1,
                lambda pt: h + s * ((pt - o) @ v - a),
            )
    np.save(folder / (row["asset"] + "_col.npy"), np.array(faces))
