"""Oak bracing. Work from bearing faces, not intersections of infinite axes.

The same shoulder planes drive the clay boundary, the tenon and its blind socket.
Dimensions in metres. Only the two upper transverse frames are detailed internally.
"""

import itertools
from math import pi, sin
from random import Random

import infill as fill
import joinery as j
from joinery import V, X, Y, Z, mult

HALF = 0.102
SILL = 3.071
WALLPLATE = 5.406
RAIL = 4.029
LOW, HIGH = SILL + 0.0945, WALLPLATE - 0.095
DEPTH = 0.063
GAUGE = 0.058
BORE = 0.035
CENTRE = 0.055
END = 3.681
BRACE = 0.146
SEAT = 0.604
SHOULDER = 3.810
rnd = Random(197)


def lower_line(x, direction):
    return (x + direction * HALF, SHOULDER), (x + direction * SEAT, LOW)


def axis_x(z, x=CENTRE, direction=1):
    return x + direction * (HALF + (SEAT - HALF) * (SHOULDER - z) / (SHOULDER - LOW))


def dowel(x, z, y=0, size=0.012):
    """Split and pared oak pin driven through the receiving timber, cut close."""
    y -= 0.036
    j.rod(
        (x, y + 0.201, z),
        (x, y - rnd.uniform(0.002, 0.006), z),
        size,
        rnd.uniform(0.81, 1.32),
        "oak",
        10,
        size * 0.901,
    )


class Stock:
    """Continuous post or plate. Recess each seat only on the correct cheek."""

    def __init__(self, x, z, length, width, vertical=False, tone=1.0):
        self.start = V((x, 0.061, z))
        self.length = length
        self.d, self.r = (Z, X) if vertical else (X, -Z)
        self.width = width
        self.c = tone
        self.pockets = []
        # Extend the projected upright through the bedding allowance of
        # both plates. Otherwise a 6 mm sliver of daub can cross a shoulder.
        lap = 0.011 if vertical else 0
        fill.member(x, z - lap, self.d.x * length, self.d.z * length + 2 * lap, width)

    def cut(self, centre, inward, half):
        offset = centre - self.start
        t = round(offset.dot(self.d), 5)
        side = -int(inward.dot(self.r))
        assert abs(offset.dot(self.r) - side * self.width * 0.5) < 0.0001
        half = round(half, 4)
        self.pockets.append((side, round(t - half - 0.001, 5), round(t + half + 0.001, 5)))

    def emit(self, base=None, top=None):
        w = self.width * 0.5
        a, b = 0.097, GAUGE * 0.5 + 0.001
        u = rnd.uniform
        c = 0.005
        profile = [
            (w - c, a),
            (-w + c, a),
            (-w, a - c),
            (-w, b),
            (-w, -b),
            (-w, -a + c),
            (-w + c, -a),
            (w - c, -a),
            (w, -a + c),
            (w, -b),
            (w, b),
            (w, a - c),
        ]
        # Split the side only at the two limits of each mortise. Its back and
        # four cheeks are real polygons, continuous with the rest of the stock.
        cuts = sorted(set([0.0, self.length] + [t for _, lo, hi in self.pockets for t in (lo, hi)]))
        assert cuts[0] == 0 and cuts[-1] == self.length
        stations = []
        for lo, hi in itertools.pairwise(cuts):
            n = max(1, round((hi - lo) / 0.28))
            stations.extend(lo + (hi - lo) * i / n for i in range(n))
        stations.append(self.length)
        verts, uv, tones, faces = [], [], [], []
        du, dv = u(0, 2), u(0, 2)
        n = len(profile)
        for k, t in enumerate(stations):
            ripple = sin(t * 5 + dv) * 0.0012 + u(-0.001, 0.001)
            for i, (l, h) in enumerate(profile):
                arris = i not in (3, 4, 9, 10)
                # Retain exact side and socket planes under the shoulders.
                l += u(-0.0017, 0.0017) if i in (0, 1, 6, 7) else 0
                h += ripple + u(-0.001, 0.001) if arris else 0
                verts.append(self.start + self.d * t + self.r * l + Y * h)
                uv.append((du + t * 0.609, dv + (l + h * 0.62) * 1.59))
                tones.append(mult(self.c, u(0.916, 1.05)))
                if k:
                    a0 = (k - 1) * n + i
                    a1 = (k - 1) * n + (i + 1) % n
                    side = {3: -1, 9: 1}.get(i)
                    if any(s == side and lo < (stations[k - 1] + t) / 2 < hi for s, lo, hi in self.pockets):
                        continue
                    faces.append((a0, a1, a1 + n, a0 + n))
        ends = [tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))]
        for s, lo, hi in self.pockets:
            a = stations.index(lo) * n + (3 if s < 0 else 9)
            assert abs(stations[stations.index(lo) + 1] - hi) < 1e-5, (stations, self.pockets)
            rim = [a, a + 1, a + n + 1, a + n]
            k = len(verts)
            for i in rim:
                verts.append(verts[i] - self.r * s * (DEPTH + 0.003))
                uv.append(uv[i])
                tones.append(mult(self.c, 0.55))
            for i in range(4):
                t = (i + 1) % 4
                faces.append((rim[i], rim[t], k + t, k + i))
            faces.append(tuple(range(k, k + 4)))
        if base:
            for index, (seat, normal) in enumerate(((base, -Z), (top, Z))):
                centre = self.start + self.d * self.length * index
                seat.cut(centre, normal, 0.055)
                rim = ends[index]
                for depth in (0, DEPTH):
                    k = len(verts)
                    for i in rim:
                        if depth:
                            v = verts[i] + normal * depth
                        else:
                            l, h = profile[i % n]
                            v = centre + self.r * (l * 0.055 / w) + Y * (h * GAUGE / (2 * a))
                        verts.append(v)
                        uv.append(uv[i])
                        tones.append(mult(self.c, 0.74))
                    for i in range(n):
                        q = (i + 1) % n
                        faces.append((rim[i], rim[q], k + q, k + i))
                    rim = tuple(range(k, k + n))
                ends[index] = rim
        j.batch.solid(verts, faces + ends, "oak", self.c, uv, tones, end_grain=True)


def strut(a, b, width, tone, receiver_a=None, receiver_b=None, parallel=False):
    """Cut the first shoulder on the stile and the second on the plate.

    The short rail also uses this function, with parallel bearing surfaces.
    """
    ax, az = a
    bx, bz = b
    start, end = V((ax, 0.061, az)), V((bx, 0.061, bz))
    direction = (end - start).normalized()
    across = Y.cross(direction)
    inward_a = -X if bx > ax else X
    inward_b = -inward_a if parallel else (Z if bz > az else -Z)

    # Intersect a family of parallel fibres with the two seats. This is
    # what makes the end of a diagonal level at a sill and plumb at a post.
    def intercept(n):
        return across - direction * (across.dot(n) / direction.dot(n))

    ra, rb = intercept(inward_a), intercept(inward_b)
    x, y, e = width / 2, 0.0965, 0.0043
    # Unlike a rectangular projection this cuts the infill right up to each
    # shoulder. Allow 6 mm of bedding inside the chamfer for the earthen daub.
    lip = x - 0.006
    corners = [
        start - ra * lip + inward_a * 0.008,
        end - rb * lip + inward_b * 0.008,
        end + rb * lip + inward_b * 0.008,
        start + ra * lip + inward_a * 0.008,
    ]
    if fill.outline is not None:
        fill.outline.append([(p.x, p.z) for p in corners[::-1]])
    shape = [
        (x - e, y),
        (-x + e, y),
        (-x, y - e),
        (-x, -y + e),
        (-x + e, -y),
        (x - e, -y),
        (x, -y + e),
        (x, y - e),
    ]
    verts, uv, tones, faces = [], [], [], []
    u = rnd.uniform
    du, dv = u(0, 2), u(0, 2)

    def add(p, c):
        verts.append(p)
        d = p - start
        uv.append((du + d.dot(direction) * 0.67, dv + (d.dot(across) + d.y * 0.53) * 1.59))
        tones.append(mult(tone, c))

    distance = (end - start).length
    steps = max(4, round(distance / 0.205))
    for k in range(steps + 1):
        t = k / steps
        ripple = sin(pi * t)
        for i, (l, h) in enumerate(shape):
            l += ripple * u(-0.0023, 0.0023)
            h += u(-0.0012, 0.0012) + ripple * u(-0.0015, 0.0015)
            p = (start + ra * l).lerp(end + rb * l, t) + Y * h
            p += across * (0.0038 * ripple) + Y * (0.0012 * ripple)
            add(p, u(0.86, 1.045) if k in (0, steps) else u(0.93, 1.055))
    faces.extend(j.bridge(8, steps + 1, False))
    caps = []
    for first, stock, p, r, normal in (
        (True, receiver_a, start, ra, inward_a),
        (False, receiver_b, end, rb, inward_b),
    ):
        off = 0 if first else steps * 8
        rim = list(range(off, off + 8))
        if first:
            rim.reverse()
        if stock:
            half = min(0.053, r.length * x * 0.655)
            stock.cut(p, normal, half)
            # Two nested loops form the shoulder and the tenon, in the same mesh.
            for depth in (0, DEPTH):
                k = len(verts)
                for l, h in shape:
                    add(
                        p + r.normalized() * l * half / x + Y * (h * GAUGE / (2 * y)) + normal * depth, 0.80
                    )
                new = list(range(k, k + 8))
                if first:
                    new.reverse()
                for i in range(8):
                    q = (i + 1) % 8
                    faces.append((rim[i], rim[q], new[q], new[i]))
                rim = new
        caps.append(tuple(rim))
    j.batch.solid(verts, faces + caps, "oak", tone, uv, tones, end_grain=True)
    return [p + n * BORE for p, n in ((start, inward_a), (end, inward_b))]


def upper_frame(label, posts):
    """Two bays share one unbroken centre post. Leave room for the rails."""
    j.start(label + "_Upper", "01_Frame")
    base = Stock(-3.78, SILL, 7.56, 0.189, False, 0.79)
    top = Stock(-3.78, WALLPLATE, 7.56, 0.19, False, 0.93)
    uprights = [Stock(x, LOW, HIGH - LOW, 2 * HALF, True, 0.98) for x in posts]
    pins = []
    for i, (left, right) in enumerate(itertools.pairwise(posts)):
        j.start(f"{label}_Rail_{i}", "01_Frame")
        pins.extend(
            strut(
                (left + HALF, RAIL), (right - HALF, RAIL), 0.122, 0.96, uprights[i], uprights[i + 1], True
            )
        )
        for x, sign, post in ((left, 1, uprights[i]), (right, -1, uprights[i + 1])):
            suffix = "centre" if x == CENTRE else "outer"
            j.start(f"{label}_Foot_{i}_{suffix}", "01_Frame")
            pins.extend(strut(*lower_line(x, sign), BRACE, 0.91, post, base))
            j.start(f"{label}_Head_{i}_{suffix}", "01_Frame")
            pins.extend(strut((x + sign * HALF, 4.282), (x + sign * 0.677, HIGH), 0.141, 0.96, post, top))
    for i, post in enumerate(uprights):
        j.start(f"{label}_Upright_{i}", "01_Frame")
        post.emit(base, top)
    j.start(label + "_Sill", "01_Frame")
    base.emit()
    j.start(label + "_Plate", "01_Frame")
    top.emit()
    j.start(label + "_Pins", "01_Frame")
    for x in posts:
        for z in (LOW - BORE, HIGH + BORE):
            dowel(x, z)
    for p in pins:
        dowel(p.x, p.z)


def brace(x, z, dx, dz, w=0.14, c=0.92, half=0.102, bed=0.085, gap=0.239):
    """Simplified lower, gable and side frame. Retain the same bearing planes."""
    sign = 1 if dx > 0 else -1
    up = 1 if dz > 0 else -1
    start = (x + sign * half, z + up * gap)
    end = (x + dx, z + dz - up * bed)
    pins = strut(start, end, w, c)
    for p in pins:
        dowel(p.x, p.z)


def bore():
    """Drive the same tapered pin through both timbers. Bake the bore once."""
    import bpy

    for end in ("North", "South"):
        pins = bpy.data.objects[f"SM_{end}_Pins"]
        for obj in tuple(bpy.data.objects):
            if not obj.name.startswith(
                tuple(f"SM_{end}_{kind}" for kind in ("Upright", "Foot", "Head", "Rail", "Sill", "Plate"))
            ):
                continue
            bpy.context.view_layer.objects.active = obj
            mod = obj.modifiers.new("Auger", "BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.solver = "EXACT"
            mod.object = pins
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.objects.active = None


def camber(objects):
    """Subtle deflection shared by connected frame, infill, openings and roof.

    The bearings at the centre, inner mortises and corners remain fixed. Let
    deformation taper out at the ridge and at the unprojected lower storey.
    """
    import numpy as np

    for ob in objects:
        if ob.type != "MESH":
            continue
        mesh = ob.data
        coord = np.empty(3 * len(mesh.vertices), np.float32)
        mesh.vertices.foreach_get("co", coord)
        x, y, z = coord.reshape(-1, 3).T
        x = x + ob.location.x
        y = y + ob.location.y
        height = z + ob.location.z
        t = np.clip((np.abs(x) - 0.831) / 2.12, 0, 1)
        bend = (0.5 - 0.5 * np.cos(2 * pi * t)) * np.where(x < 0, 0.023, 0.017)
        wall = np.clip((height - 2.43) / 0.38, 0, 1) * np.clip((10.02 - height) / 4.3, 0, 1)
        z -= bend * wall
        mesh.vertices.foreach_set("co", coord)
        mesh.update()
