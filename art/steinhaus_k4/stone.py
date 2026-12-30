"""Узлы K4 и амбара. Рабочие координаты кровли идут от щипца."""

from random import Random
import numpy as np
from shapely import Polygon, MultiPoint, delaunay_triangles, get_parts
from frame import Mesh, TILE, STONE


def level(roof, eave, peak, y, z):
    # На каждом поперечнике общий коэффициент для обоих скатов.
    run = roof.r + (roof.k[1] - roof.k[-1]) * y / 2
    return eave + (z - eave) * (peak - eave) / (roof.pitch * run)


def cover(mesh, roof, eave, peak, transform, offset):
    mesh.part = "Tiles"
    local = Mesh(mesh.lod, mesh.seed)
    roof.roof(local)
    # Сетка на исходной развёртке. Без неё середина диагонали
    # отставала бы на четверть разности исходных отметок торцов.
    uv = {}
    for _, mat, pts, grain, tone, phase, angle, u, v, edge, center in local.faces:
        n = (7, 5, 3)[mesh.lod] if mat == TILE and np.ptp(pts[:, 0]) > 4 and np.ptp(pts[:, 1]) > 4 else 1
        a, b, c = pts

        def add(*vertices):
            p = np.array(vertices)
            if n > 1:
                norm = np.cross(b - a, c - a)
                across = np.cross(norm, grain)
                uv[len(mesh.faces)] = np.stack([p @ grain, p @ (across / np.linalg.norm(across))], axis=1)
            p[:, 2] = level(roof, eave, peak, p[:, 1], p[:, 2])
            mesh.faces.append(
                (
                    mesh.part,
                    mat,
                    p @ transform.T + offset,
                    transform @ grain,
                    tone,
                    phase,
                    angle,
                    u,
                    v,
                    edge,
                    transform @ center + offset,
                )
            )

        if n == 1:
            add(a, b, c)
            continue

        def at(i, j):
            return ((n - i - j) * a + i * b + j * c) / n

        for i in range(n):
            for j in range(n - i):
                add(at(i, j), at(i + 1, j), at(i, j + 1))
                if i + j < n - 1:
                    add(at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))
    return uv


def quoins(p, i, half, lo, hi, phase):
    # Общая постель на обеих гранях угла, ложок чередуется с тычком.
    for side in (-1, 1):
        rand = Random((i + (side > 0)) % 4 + phase * 10)
        t = lo
        j = 0
        while t < hi - 0.00001:
            z = min(hi, t + rand.uniform(0.29, 0.55))
            if hi - z < 0.21:
                z = hi
            w = rand.uniform(0.68, 0.92) if (j % 2) == (side > 0) else rand.uniform(0.38, 0.57)
            depth = rand.uniform(0.011, 0.025)
            k, b, c, d = [rand.uniform(0.014, 0.064) for _ in range(4)]
            ring = [
                (0, t + 0.004),
                (w - k, t + 0.006),
                (w, t + b),
                (w - 0.012, z - c),
                (w - d, z - 0.009),
                (0, z - 0.004),
            ]
            g = Polygon([(side * (half - x), h) for x, h in ring])
            p.solid(
                f"quoin{side}_{j}", "Limestone", g, -depth, 0.03, bevel=0, tone=rand.uniform(0.745, 0.94)
            )
            t = z
            j += 1


def front(p, area, i, half, lo, hi, marks=False):
    """Добавляем вершины только на лице в полосе брызг и под люком."""
    from shapely import get_coordinates

    rand = Random(601 + i)
    pts = list(get_coordinates(area))
    if lo < 0:
        for x in np.linspace(-half + 0.16, half - 0.16, 33):
            lip = 0.59 + 0.19 * np.sin(x * 2.7 + 2 * i) + rand.uniform(-0.16, 0.19)
            for z in (0.03, lip * 0.56, lip, lip + 0.29):
                pts.append((x + rand.uniform(-0.099, 0.099), z))
    if i == 0 and marks:
        for x in [0.083, 1.899]:
            for z in np.arange(1.38, 3.52, 0.17):
                for dx in [-0.22, -0.07, 0, 0.065, 0.19]:
                    pts.append((x + dx + rand.uniform(-0.025, 0.025), z))
        for x, z, rx, rz in [
            (1.02, 2.77, 0.68, 0.59),
            (-3.87, 4.76, 0.94, 0.55),
            (3.85, 3.28, 0.84, 0.64),
            (-0.78, 0.85, 0.25, 0.6),
        ]:
            for _ in range(68):
                pts.append((x + rand.uniform(-rx, rx), z + rand.uniform(-rz, rz)))
    for tri in get_parts(delaunay_triangles(MultiPoint(pts))):
        for piece in get_parts(area.intersection(tri)):
            if piece.area > 1e-5:
                p.solid("skin", STONE, piece, 0, None)
