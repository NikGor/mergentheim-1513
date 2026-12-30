"""Дорожный бут. Общий шов до скола углов, просадка и натёртая середина после."""

import numpy as np
import shapely as geo


def paving(mesh, bounds, world, seed, landing=False):
    """world переводит местные (ход, поперечник) в точки на готовой постели."""
    rng = np.random.default_rng(seed)
    rand = rng.uniform
    x, y, a, b = bounds
    box = geo.box(*bounds)
    # Неравномерная набивка. Мелкий камень занимает промежутки между плитами.
    points = []
    for p in rand([x, y], [a, b], (int(box.area * 31) + 3, 2)):
        if not points or np.min(np.linalg.norm(points - p, axis=1)) > rand(0.105, 0.373):
            points.append(p)
    cells = geo.get_parts(geo.voronoi_polygons(geo.MultiPoint(points)))
    stones = []
    for cell in cells:
        part = cell.intersection(box).buffer(-rand(0.002, 0.009), join_style="mitre")
        if part.area < 0.006:
            continue
        c = np.array(part.centroid.coords[0])
        if not landing and (c[0] - x < rand(-0.16, 0.41) or (abs(c[1]) > 1.41 and rand() < 0.3)):
            continue
        stones.append((c, part))
    overturned = set(rng.choice(len(stones), 1 if landing else 3, replace=False))
    for j, (center, part) in enumerate(stones):
        vertices = geo.get_coordinates(part.simplify(0.018))[:-1]
        # Известняковые плиты, местами окатанные до округлой гальки.
        clip = rand(0.06, 0.32)
        ring = []
        for k, q in enumerate(vertices):
            for m in (k - 1, (k + 1) % len(vertices)):
                ring.append(q + rand(0.56, 1.31) * clip * (vertices[m] - q))
        ring = np.array(ring)
        top = center + (ring - center) * rand(0.72, 0.93, (len(ring), 1))
        cap = world(top)
        root = world(ring)
        root[:, 2] -= 0.055 if landing else 0.012
        slope = rand(-0.04, 0.04, 2)
        lift = rand(-0.004, 0.012) if landing else rand(0.008, 0.028)
        if not landing and y < 0 < b:
            # В разреженном наборе у восточных ворот земля чаще перекрывает камень.
            lift -= 0.007 + 0.005 * np.sin(23 * center[0] + 5 * center[1])
            if center[0] > a - 0.42 or abs(center[1]) > 1.31:
                lift -= 0.014 * (0.5 + 0.5 * np.cos(17 * center[1] + 13 * center[0]))
        if j in overturned:
            slope[0] = 0.14
            lift -= 0.013
        cap[:, 2] += lift + (top - center) @ slope + rand(-0.003, 0.003, len(top))
        mid = world(center[None, :])[0]
        mid[2] += lift + rand(0.002, 0.008)
        tone = (rand(0.70, 1.11), rand(2, 2.95))
        wet = rand(0.4, 0.69) if abs(center[1]) < 1.03 else rand(0.16, 0.39)
        for k in range(len(ring)):
            mesh.add(
                "Limestone",
                [root[k - 1], root[k], cap[k], cap[k - 1]],
                "Paving",
                (0.66, 0.21, 0.46, 0.58),
                piece=tone,
            )
            mesh.add("Limestone", [cap[k - 1], cap[k], mid], "Paving", (0.31, 0.09, wet, 0.32), piece=tone)


def passage(mesh, route, skin, start, end, split=False):
    def world(q):
        s = route.stop + q[:, 0]
        xy = route.along(s) + route.normal(s) * q[:, 1, None]
        return np.c_[xy, [skin.height(p) for p in xy]]

    limits = [(-1.59, -0.615), (0.615, 1.59)] if split else [(-1.56, 1.56)]
    for i, (l, r) in enumerate(limits):
        paving(mesh, (start, l, end, r), world, 1484 + i)
