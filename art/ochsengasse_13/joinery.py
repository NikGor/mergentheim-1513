"""Direct mesh construction. Work in a local elevation (X across, -Y outside, Z up)."""

import random as rng
from array import array
from contextlib import contextmanager
from math import ceil, cos, pi, sin, tau

import bpy
from mathutils import Matrix
from mathutils import Vector as V

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
u = rng.uniform
M = Matrix.Identity(4)
materials = {}
collections = {}
batch = None
group = "01_Frame"
pivot = None
root = None


def collection(name):
    if name not in collections:
        c = collections[name] = bpy.data.collections.new("COL_" + name)
        bpy.context.scene.collection.children.link(c)
    return collections[name]


def mult(c, k):
    if type(c) in (float, int):
        c = (c, c, c)
    return tuple(i * k for i in c)


def tint(c):
    return (c, c, c) if type(c) in (float, int) else c


@contextmanager
def local(p=(0, 0, 0), a=0, axis="Z"):
    global M
    prev = M
    M = prev @ Matrix.Translation(p) @ Matrix.Rotation(a, 4, axis)
    try:
        yield
    finally:
        M = prev


class Mesh:
    def __init__(self, name, centre):
        self.name = name
        self.v, self.f = [], []
        self.uv, self.color = array("f"), array("f")
        self.p = V(centre)
        self.slot = {}
        self.ids = array("i")
        self.ends = []

    def solid(self, verts, faces, mat, c, uv=None, tones=None, end_grain=False):
        offset = len(self.v)
        self.v.extend(tuple(M @ V(v) - self.p) for v in verts)
        self.f.extend(tuple(i + offset for i in f) for f in faces)
        if end_grain and mat == "oak":
            self.ends.extend((len(self.f) - 2, len(self.f) - 1))
        if (
            mat == "oak"
            and group[:2] in ("01", "02", "03", "04")
            and len(verts) >= 16
            and max(tint(c)) < 1.78
        ):
            mat = "silver"
        self.ids.extend([self.slot.setdefault(mat, len(self.slot))] * len(faces))
        if uv is not None:
            self.uv.extend(q for pair in uv for q in pair)
        else:
            self.uv.extend([0.0, 0.0] * len(verts))
        if tones is not None:
            for t in tones:
                self.color.extend((*tint(t), 1))
        else:
            self.color.extend([*tint(c), 1] * len(verts))

    def flush(self):
        if not self.v:
            return
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        for k in self.slot:
            mesh.materials.append(materials[k])
        mesh.polygons.foreach_set("material_index", self.ids)
        colors = mesh.color_attributes.new(name="Tint", type="FLOAT_COLOR", domain="POINT")
        colors.data.foreach_set("color", self.color)
        if "silver" in self.slot or "oak" in self.slot or "lime" in self.slot or "lane" in self.slot:
            uv = mesh.uv_layers.new(name="Grain")
            import numpy as np

            indices = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.loops.foreach_get("vertex_index", indices)
            coords = np.frombuffer(self.uv, np.float32).reshape(-1, 2)[indices]
            if self.ends:
                # On a crosscut, project the section in metres around a slightly
                # off-centre pith. Keep this seam independent of the long grain.
                for face_id in self.ends:
                    face = mesh.polygons[face_id]
                    points = [V(self.v[i]) for i in self.f[face_id]]
                    origin = sum(points, V()) / len(points)
                    radial = (points[1] - points[0]).normalized()
                    across = radial.cross(points[len(points) // 2] - origin).normalized().cross(radial)
                    for loop, point in zip(face.loop_indices, points):
                        d = point - origin
                        coords[loop] = (d.dot(radial) + 0.026 * sin(face_id // 2), d.dot(across) + 0.021)
                mask = mesh.attributes.new("Endgrain", "FLOAT", "FACE")
                weights = np.zeros(len(mesh.polygons), dtype=np.float32)
                weights[self.ends] = 1
                mask.data.foreach_set("value", weights)
                uv = mesh.uv_layers["Grain"]
            uv.data.foreach_set("uv", coords.ravel())
        mesh.update()
        if self.name in ("Work_linen", "Room_linen", "Last_order", "Rutted_lane") or self.name.endswith(
            "_Clay"
        ):
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
            mesh.set_sharp_from_angle(angle=0.99)
        elif "rock" in self.slot or "iron" in self.slot:
            ids = {self.slot[mat] for mat in ("iron", "rock") if mat in self.slot}
            mesh.polygons.foreach_set("use_smooth", [k in ids for k in self.ids])
            mesh.set_sharp_from_angle(angle=0.754)
        if mesh.validate(verbose=True):
            raise ValueError(self.name + " failed topology check")
        obj = bpy.data.objects.new("SM_" + self.name, mesh)
        collection(group).objects.link(obj)
        obj.location = self.p
        if group[:2] in ("01", "02", "03", "04", "05", "06"):
            obj.parent = root
            obj.matrix_parent_inverse = Matrix.Translation(-root.location)
        return obj


def start(name, section=None, hinge=None):
    global batch, group
    if batch:
        batch.flush()
    if section:
        group = section
    batch = Mesh(name, M @ V(hinge) if hinge is not None else (0, 0, 0))


def finish():
    global batch
    if batch:
        batch.flush()
    batch = None


def bridge(n, layers, caps=True):
    faces = [
        (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
        for j in range(layers - 1)
        for i in range(n)
    ]
    if caps:
        faces.extend([tuple(reversed(range(n))), tuple(range((layers - 1) * n, layers * n))])
    return faces


def basis(a, b, normal=None):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    if normal is None:
        normal = Y if abs(d.y) < 0.96 else Z
    r = V(normal).cross(d).normalized()
    return a, b, d, r, d.cross(r)


def beam(a, b, w, h=None, c=1.0, mat="oak", edge=0.009, n=None, bend=0.0, facets=None, rough=1):
    """Eight-sided hewn member, fibres follow its length. h is the depth along n."""
    a, b, _d, r, s = basis(a, b, n)
    length = (b - a).length
    h = h if h is not None else w
    x, y = w * 0.5, h * 0.5
    e = min(edge, x * 0.37, y * 0.37)
    count = facets or (min(18, ceil(length / 0.32)) if mat == "oak" and w > 0.072 else 1)
    if e:
        profile = [
            (x - e, y),
            (-x + e, y),
            (-x, y - e),
            (-x, -y + e),
            (-x + e, -y),
            (x - e, -y),
            (x, -y + e),
            (x, y - e),
        ]
    else:
        profile = [(x, y), (-x, y), (-x, -y), (x, -y)]
    k = rough * min(e * 0.39, 0.004)
    verts, uv, colors = [], [], []
    du, dv = u(0, 2), u(0.12, 0.87)
    rate = u(0.526, 0.769)
    for i in range(count + 1):
        t = i / count
        off = sin(t * pi)
        center = a.lerp(b, t) + V((0, 0, -bend * off)) + s * (u(-k, k) * off)
        for j, (xx, yy) in enumerate(profile):
            verts.append(center + r * (xx + u(-k * 1.6, k * 1.6)) + s * (yy + u(-k, k)))
            uv.append((du + length * t * rate, dv + (xx + (yy if abs(yy) < y else yy * 0.38)) * 1.36))
            colors.append(mult(c, u(0.915, 1.04)))
    batch.solid(verts, bridge(len(profile), count + 1), mat, c, uv, colors, end_grain=True)


def box(p, dims, c=1, mat="oak", e=0.006):
    p = V(p)
    axis = dims.index(max(dims))
    normal = (Y, Z, Y)[axis]
    w, h = ((dims[2], dims[1]), (dims[0], dims[2]), (dims[0], dims[1]))[axis]
    v = (X, Y, Z)[axis] * dims[axis] * 0.5
    beam(p - v, p + v, w, h, c, mat, e, normal, facets=1)


def rod(a, b, r, c=0.85, mat="iron", steps=8, tip=None):
    a, b, _d, dx, dy = basis(a, b)
    tip = tip if tip is not None else r
    circ = [dx * cos(t * tau / steps) + dy * sin(t * tau / steps) for t in range(steps)]
    batch.solid(
        [a + r * v for v in circ] + [b + tip * v for v in circ],
        bridge(steps, 2),
        mat,
        c,
        [(i * 0.036, j * 0.075) for j in range(2) for i in range(steps)],
        end_grain=True,
    )


def hoop(p, r, t, c=1, mat="oak", axis=Z, N=32, ratio=1, half=False):
    """Bent wood hoop, wire eye or hanging loop."""
    a, _b, d, dx, dy = basis(p, V(p) + V(axis))
    verts, uv, faces = [], [], []
    for i in range(N + int(half)):
        phi = (pi if half else tau) * i / N
        v = dx * cos(phi) + dy * sin(phi) * ratio
        for j in range(6):
            q = tau * j / 6
            verts.append(a + (r + t * cos(q)) * v + t * sin(q) * d)
            uv.append((r * phi, j * t * 0.85))
            k = i * 6 + j
            l = i * 6 + (j + 1) % 6
            if half:
                if i < N:
                    faces.append((k, k + 6, l + 6, l))
            else:
                faces.append((k, (k + 6) % (N * 6), (l + 6) % (N * 6), l))
    if half:
        faces.extend([tuple(range(6)), tuple(reversed(range(6 * N, 6 * N + 6)))])
    batch.solid(verts, faces, mat, c, uv)


def panel(x0, x1, z0, z1, y=0, c=1, thick=0.152, top=None):
    """Uneven lime infill, recessed edges and a softer, dustier lower margin."""
    if x1 - x0 < 0.008 or z1 - z0 < 0.008:
        return
    m, n = max(3, ceil((x1 - x0) / 0.39)), max(3, ceil((z1 - z0) / 0.35))
    verts, uv, tones, faces = [], [], [], []
    du, dv = u(0, 2), u(0, 2)
    for i in range(m + 1):
        x = x0 + (x1 - x0) * i / m
        for j in range(n + 1):
            z = z0 + ((top(x) if top else z1) - z0) * j / n
            margin = i in (0, m) or j in (0, n)
            verts.append((x, y + u(-0.008, 0.005) + (0.002 if margin else -0.012), z))
            tones.append(mult(c, u(0.57, 0.94) if margin else u(0.96, 1.04)))
            uv.append((du + x * 0.71, dv + z * 0.71))
            k = i * (n + 1) + j
            if i < m and j < n:
                faces.append((k, k + n + 1, k + n + 2, k + 1))
    border = (
        [i * (n + 1) for i in range(m)]
        + [m * (n + 1) + j for j in range(n)]
        + [i * (n + 1) + n for i in range(m, 0, -1)]
        + list(range(n, 0, -1))
    )
    start = len(verts)
    for i, k in enumerate(border):
        x, _, z = verts[k]
        verts.append((x, y + thick, z))
        uv.append((du + x * 0.71, dv + z * 0.71))
        tones.append(mult(c, 0.7))
        j = (i + 1) % len(border)
        faces.append((k, start + i, start + j, border[j]))
    faces.append(tuple(reversed(range(start, len(verts)))))
    batch.solid(verts, faces, "lime", c, uv, tones)


def block(p, w, d, h, c=1, rot=0):
    """Roughly dressed stone with a broken arris, lower bed and irregular upper face."""
    from craft import pebble

    pebble(p, w, d, h, c, rot)
