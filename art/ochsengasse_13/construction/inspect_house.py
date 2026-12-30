"""Audit v2 in the assembled position, before any movement for the illustration."""

import sys
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from functools import cache

from disassemble import islands


@cache
def triangles(obj):
    lookup = defaultdict(list)
    for tri in obj.data.loop_triangles:
        ids = tuple(tri.vertices)
        lookup[ids[0]].append(ids)
    return lookup


class Piece:
    def __init__(self, obj, verts):
        self.points = [obj.matrix_world @ v.co for v in verts]
        self.lo, self.hi = [Vector([fn(d) for d in zip(*self.points)]) for fn in (min, max)]
        self.mid = (self.hi + self.lo) * 0.5
        self.w, self.d, self.h = self.hi - self.lo
        idx = {v.index: i for i, v in enumerate(verts)}
        self.faces = [[idx[k] for k in tri] for i in idx for tri in triangles(obj)[i]]
        self.bvh = None

    def span(self, x, y):
        if self.bvh is None:
            self.bvh = BVHTree.FromPolygons(self.points, self.faces)
        hits = [self.bvh.ray_cast((x, y, z), (0, 0, dz), 30)[0] for z, dz in ((-1, 1), (20, -1))]
        assert all(hit is not None for hit in hits)
        return tuple(v.z for v in hits)


def pieces(name):
    obj = bpy.data.objects["SM_" + name]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    result = [Piece(obj, chunk) for chunk in islands(bm)]
    bm.free()
    return result


def mm(z):
    return round(z * 1000, 1)


def inspect():
    joists = pieces("Joists")
    posts = [p for p in joists if p.h > 5]
    decks = sorted((p for p in joists if p.w > 4 and p.d > 9), key=lambda p: p.mid.z)
    lengths = [p for p in joists if p.w < 0.24 and p.d > 13]
    sides = [p for p in joists if p.w < 0.24 and 12 < p.d < 13]
    assert len(posts) == 2 and len(decks) == 3 and len(lengths) == 22 and len(sides) == 4
    for p in decks:
        # A horizontal slab, with just an outer contour and solid top/bottom.
        assert len(p.points) == 16
        print("Closed proxy", *[mm(k) for k in (p.w, p.d, p.h)])
    for post in posts:
        x, y = post.mid.xy
        beam = min(lengths, key=lambda p: abs(p.mid.x - x) + abs(p.mid.z - 2.93))
        solids = [post.span(x, y), beam.span(x, y), decks[0].span(x, y)]
        low, high = max(t[0] for t in solids), min(t[1] for t in solids)
        print("Post", *[mm(a) for a in (x, y, post.h)], "shared Z interval", mm(low), mm(high), "mm")
        assert low < high
    for p in sides:
        x, y, z = p.mid
        b = min(lengths, key=lambda k: abs(k.mid.x - x) + abs(k.mid.z - z))
        a, c = p.span(x, y), b.span(x, y)
        length = min(a[1], c[1]) - max(a[0], c[0])
        print("Edge timber", mm(x), mm(z), "at midpoint overlap in Z", mm(length), "mm")
        assert length > 0.09
    loft = pieces("Loft_frames")
    low = [p for p in loft if 2.3 < p.h < 2.6 and p.w < 0.21]
    high = [p for p in loft if 1.8 < p.h < 2.25 and p.w < 0.21]
    assert len(low) == 12 and len(high) == 4
    gaps = []
    for p in low:
        x, y = p.mid.xy
        gap = p.span(x, y)[0] - decks[1].span(x, y)[1]
        gaps.append(mm(gap))
    print("Stool feet to proxy top, measured vertically on axis", gaps, "mm")
    roof = pieces("Rafter_pairs")
    legs = [p for p in roof if p.h > 4 and 0.14 < p.d < 0.18]
    sheathing = [p for p in roof if p.d > 10 and p.h < 0.4 and p.w > 0.18]
    print("Spar legs", len(legs), "boards", len(sheathing))
    assert len(legs) == 38 and len(sheathing) == 50
    for line in [p for p in loft if p.w > 4 and p.h < 0.22]:
        gap = min(max(p.lo.y - line.hi.y, line.lo.y - p.hi.y) for p in legs)
        print(
            "Collar Z=8.15, Y=",
            mm(line.mid.y),
            "nearest rafter, Y clearance between bounding boxes",
            mm(gap),
            "mm",
        )
    print(
        "Moving iron included in doors and shutters",
        sum(
            any(m.name == "MAT_Forged" for m in o.data.materials)
            for o in bpy.data.collections["COL_03_Shutters"].objects
            if o.type == "MESH"
        ),
    )


def points(o):
    v = np.empty(3 * len(o.data.vertices), np.float32)
    o.data.vertices.foreach_get("co", v)
    m = np.asarray(o.matrix_world)
    return (v.reshape(-1, 3) @ m[:3, :3].T) + m[:3, 3]


def ordered(x):
    return x[np.lexsort(x.T)]


def compare(file):
    base = {
        o.name: points(o)
        for c in bpy.context.scene.collection.children
        if c.name[:6] in {f"COL_0{i}" for i in range(1, 6)}
        for o in c.objects
        if o.type == "MESH"
    }
    bpy.ops.wm.open_mainfile(filepath=str(file.resolve()))
    scene = bpy.context.scene
    scene.frame_set(1)
    groups = defaultdict(list)
    for o in scene.objects:
        if o.type == "MESH":
            groups[o["source"]].append(points(o))
    assert base.keys() == groups.keys()
    deviations = [
        np.max(np.abs(ordered(base[k]) - ordered(np.concatenate(parts)))) for k, parts in groups.items()
    ]
    print(
        "Source mesh count",
        len(base),
        "vertices",
        sum(map(len, base.values())),
        "max coordinate error m",
        max(deviations),
    )
    assert max(deviations) < 1e-5
    assert all(im.packed_file for im in bpy.data.images if im.source == "FILE")
    scene.frame_set(97)
    print("Travel at 97", bpy.data.objects["MOVE_12_Ridge"].location.z)
    assert bpy.data.objects["MOVE_12_Ridge"].location.z > 30


if __name__ == "__main__":
    inspect()
    if "--" in sys.argv:
        triangles.cache_clear()
        compare(Path(sys.argv[sys.argv.index("--") + 1]))
