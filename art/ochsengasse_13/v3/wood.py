"""Joinery in world metres. Exact bearing planes and profiled plumb/level shoulders."""

from contextlib import contextmanager
from random import Random

import bpy

import joinery as j
from joinery import V, X, Y, Z

rng = Random(344)
u = rng.uniform
D = 12.95
ground = 0.024
X0 = 0.041
Y1, Y2 = 4.78, 8.35
# Lower girder top, joist top, walking surface. One value per interface.
BEAR = 2.7765
FIRST = 2.9765
FLOOR = 3.0225
TIE = 5.501
ATTIC = 5.667
LOFT = 5.711
HIP = 11.46
PITCH = 1.735
BASE = 11.982
SKIN = BASE + 0.348
CAP = 7.923
COLLAR = 8.105
UPPER = 8.264
GARRET = 8.304
HEAD = 9.934
TOP = 10.10
HIGH = 10.248
WALL = 3.681
GABLE = -0.186
STATIONS = (
    [0.266 + i * (Y1 - 0.266) / 6 for i in range(6)]
    + [Y1 + i * (Y2 - Y1) / 5 for i in range(5)]
    + [Y2 + i * (HIP - Y2) / 4 for i in range(4)]
    + [HIP, 12.15, 12.684]
)
BENTS = [STATIONS[i] for i in (0, 6, 11, 15)]
ROWA = (-1.89, X0, 1.89)
HOLE1 = (-2.115, -0.835, 9.055, 11.67)
HOLE2 = (0.492, 1.710, 8.44, STATIONS[15] - 0.09)
HOLE3 = (-1.318, -0.389, STATIONS[8] + 0.079, STATIONS[11] - 0.079)
TINT = (1.34, 1.20, 1.10)


def obj(label):
    return bpy.data.objects["SM_" + label]


@contextmanager
def part(label, group):
    assert not j.batch
    assert not bpy.data.objects.get("SM_" + label), label
    j.start(label, group)
    yield
    j.finish()


def stock(a, b, w, h, c=1.35, n=None, edge=0.0035, mat="oak", cut=False):
    if n is None:
        n = Y if abs((V(b) - V(a)).normalized().y) < 0.92 else Z
    j.beam(a, b, w, h, c, mat, edge, n, facets=2 if not cut else 1, rough=0)


def plank(x0, x1, y0, y1, z0, z1, c=1.26, mat="oak", edge=0.0028):
    assert x1 > x0 and y1 > y0 and z1 > z0, (x0, x1, y0, y1, z0, z1)
    if max(x1 - x0, y1 - y0) < z1 - z0:
        stock(
            ((x0 + x1) / 2, (y0 + y1) / 2, z0),
            ((x0 + x1) / 2, (y0 + y1) / 2, z1),
            x1 - x0,
            y1 - y0,
            c,
            Y,
            edge,
            mat,
            True,
        )
    elif x1 - x0 > y1 - y0:
        stock(
            (x0, (y0 + y1) / 2, (z0 + z1) / 2),
            (x1, (y0 + y1) / 2, (z0 + z1) / 2),
            z1 - z0,
            y1 - y0,
            c,
            Y,
            edge,
            mat,
            True,
        )
    else:
        stock(
            ((x0 + x1) / 2, y0, (z0 + z1) / 2),
            ((x0 + x1) / 2, y1, (z0 + z1) / 2),
            x1 - x0,
            z1 - z0,
            c,
            Z,
            edge,
            mat,
            True,
        )


def profile(points, axis, a, b, c=1.4, mat="oak", grain=None):
    """Prism in XZ (or YZ if axis X), arbitrary concave profile, mapped along the stock."""

    def vec(x, z, t):
        return V((x, t, z)) if axis == Y else V((t, x, z))

    pts = [vec(x, z, a) for x, z in points]
    if sum((p.cross(q).dot(axis) for p, q in zip(pts, pts[1:] + pts[:1]))) < 0:
        pts.reverse()
    n = len(pts)
    pts += [p + (b - a) * axis for p in pts]
    if grain is None:
        grain = (max(pts, key=lambda p: (p - pts[0]).length) - pts[0]).normalized()
    g = V(grain).normalized()
    side = axis.cross(g)
    uv = [(p.dot(g) * 0.719, p.dot(side) * 1.2 + p.dot(axis) * 0.94 + 0.19) for p in pts]
    j.batch.solid(pts, j.bridge(n, 2), mat, c, uv)


def brace(xa, za, xb, zb, t, width=0.121, depth=0.128, axis=Y, c=1.34):
    # First end against an upright, other end under a horizontal member.
    from math import hypot

    dx = xb - xa
    dz = zb - za
    r = width * 0.5 * hypot(dx, dz)
    pts = [(xa, za - r / dx), (xb + r / dz, zb), (xb - r / dz, zb), (xa, za + r / dx)]
    profile(pts, axis, t - depth / 2, t + depth / 2, c, grain=(dx, 0, dz) if axis == Y else (0, dx, dz))


def cut(label, cutters, round_holes=False):
    """Apply a set of disjoint mortises in one pass."""
    if not cutters:
        return
    target = obj(label)
    name = "Tool_" + label
    with part(name, "Temporary"):
        if round_holes:
            for p, n, r, d in cutters:
                j.rod(V(p) - n * d, V(p) + n * d, r + 0.00032, 1, "oak", 12)
        else:
            for (x, y, z), (a, b, c) in cutters:
                j.box((x, y, z), (a, b, c), 1, e=0)
    tool = obj(name)
    bpy.context.view_layer.update()
    before = target.dimensions.copy()
    mod = target.modifiers.new("Mortises", "BOOLEAN")
    mod.solver = "EXACT"
    mod.operation = "DIFFERENCE"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)
    bpy.context.view_layer.update()
    assert len(target.data.vertices) > 0 and all(
        b >= a * 0.95 for a, b in zip(before, target.dimensions)
    ), (label, before, target.dimensions)


def peg(point, n=Y, length=0.198, r=0.012, material="oak"):
    p = V(point)
    j.rod(p - n * (length / 2 + 0.003), p + n * (length / 2 + 0.003), r, 1.87, material, 9, r * 0.92)


def tally(x, y, z, number, axis=Y):
    # Short matching ruddle marks for each bent. Recessed into the face by a millimetre.
    for i in range(number):
        p = V((x, y, z)) + (X if axis == Y else Y) * ((i - 0.5 * (number - 1)) * 0.014)
        d = Z * 0.042 + (X if axis == Y else Y) * 0.007
        j.rod(p - d, p + d, 0.0024, (1.25, 0.78, 0.59), "tile", 5)


def tenoned_post(x, y, bottom, top, a, b, head, foot=None, c=1.93):
    """Single chamfered oak blank. Each end is (half width, half depth, tenon length)."""
    rings = []

    def section(z, w, d, e):
        rings.append(
            [
                (xx, yy, z)
                for xx, yy in (
                    (w - e, d),
                    (-w + e, d),
                    (-w, d - e),
                    (-w, -d + e),
                    (-w + e, -d),
                    (w - e, -d),
                    (w, -d + e),
                    (w, d - e),
                )
            ]
        )

    if foot:
        w, d, h = foot
        section(bottom - h, w - 0.002, d - 0.002, 0.002)
        section(bottom - h + 0.004, w, d, 0.002)
        section(bottom, w, d, 0.002)
    section(bottom, a, b, 0.005)
    section(top, a, b, 0.005)
    w, d, h = head
    section(top, w, d, 0.002)
    section(top + h - 0.004, w, d, 0.002)
    section(top + h, w - 0.002, d - 0.002, 0.002)
    verts = []
    uv = []
    for ring in rings:
        for xx, yy, z in ring:
            verts.append((x + xx, y + yy, z))
            uv.append((0.651 * z + 0.273 * x + 0.097 * y, 1.34 * xx + 0.865 * yy + 0.162 * y))
    j.batch.solid(verts, j.bridge(8, len(rings)), "oak", c, uv, end_grain=True)
