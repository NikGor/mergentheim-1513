"""Form each bay around the projected post, rail, brace and opening contours.

The inside of the clay volume stands in for the buried willow and straw. A narrow
bedding tolerance under the hewn arrises keeps shrinkage from opening light leaks.
"""

from math import ceil, cos, sin

from mathutils import Vector as V
from mathutils import geometry

import joinery as j

outline = None


def rectangle(left, right, bottom, top):
    return [(left, bottom), (right, bottom), (right, top), (left, top)]


def begin(contour):
    global outline
    outline = [contour]


def hole(left, right, bottom, top):
    outline.append(rectangle(left, right, bottom, top))


def member(x, z, dx, dz, width):
    if outline is None:
        return
    a, b = V((x, z)), V((x + dx, z + dz))
    n = V((-dz, dx)).normalized() * (width * 0.5 - 0.006)
    outline.append([a - n, b - n, b + n, a + n])


def build(label, shade=1.0, y=0):
    global outline
    vertices, loops = [], []
    # Constrained Delaunay triangulation splits the infill at every timber, even
    # at oblique brace intersections. Keep only the interior of the first loop.
    for loop in outline:
        path = []
        for i, p in enumerate(loop):
            a, b = V(p), V(loop[(i + 1) % len(loop)])
            n = ceil((a - b).length / 0.21)
            for k in range(n):
                path.append(len(vertices))
                vertices.append(a.lerp(b, k / n))
        loops.append(path)
    xs, zs = zip(*outline[0])
    for i in range(1, ceil((max(xs) - min(xs)) / 0.19)):
        for k in range(1, ceil((max(zs) - min(zs)) / 0.18)):
            vertices.append(
                V((min(xs) + i * 0.19 + j.u(-0.051, 0.051), min(zs) + k * 0.18 + j.u(-0.05, 0.05)))
            )
    verts, _, faces, _, _, membership = geometry.delaunay_2d_cdt(vertices, [], loops, 1, 0.00023)
    outline = None
    j.start(label + "_Clay", "05_Infill")
    triangles = [tuple(f) for f, m in zip(faces, membership) if m == [0]]
    lookup = {}
    for i, f in enumerate(triangles):
        for k, v in enumerate(f):
            lookup[(v, f[(k + 1) % 3])] = i
    marked = set()
    for i in range(len(triangles)):
        if i in marked:
            continue
        queue = [i]
        fs, edge = [], []
        while queue:
            t = queue.pop()
            if t in marked:
                continue
            marked.add(t)
            f = triangles[t]
            fs.append(f)
            for k, a in enumerate(f):
                b = f[(k + 1) % 3]
                if (b, a) in lookup:
                    queue.append(lookup[(b, a)])
                else:
                    edge.append((a, b))
        area = sum(abs(geometry.area_tri(verts[a], verts[b], verts[c])) for a, b, c in fs)
        if area < 0.002:
            continue
        border = {i for e in edge for i in e}
        ids = {v: q for q, v in enumerate(sorted({i for f in fs for i in f}))}
        mesh, uv, colors = [], [], []
        scale = j.u(0.928, 1.052) * shade
        du, dv = j.u(0, 2), j.u(0, 2)
        n = len(ids)
        for inside in (False, True):
            for k in ids:
                x, z = verts[k]
                dist = (
                    0.151
                    if inside
                    else (-0.033 + 0.0029 * sin(x * 5 + 0.31) * cos(z * 6.92) + j.u(-0.0029, 0.0029))
                )
                c = scale * (0.86 if z < 1.38 else 1)
                if k in border and not inside:
                    dist += j.u(0.0015, 0.005)
                    c *= j.u(0.516, 0.885)
                if z > 9.2 and label.startswith("North"):
                    c *= 1.108
                mesh.append((x, dist + y, z))
                colors.append(c * j.u(0.965, 1.04))
                uv.append((du + x * 0.68, dv + z * 0.68))
        front = [tuple(ids[k] for k in f) for f in fs]
        back = [tuple(k + n for k in reversed(f)) for f in front]
        rims = [(ids[a], ids[a] + n, ids[b] + n, ids[b]) for a, b in edge]
        j.batch.solid(mesh, front + back + rims, "lime", scale, uv, colors)
