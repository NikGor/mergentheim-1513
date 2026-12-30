"""Read-only mesh, texture and scale report for the exterior. Run on a saved file."""

import collections
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from math import isfinite
from statistics import median

from mathutils import Vector

import framing


def depth(name, x, z):
    """Intersect one object from the street, in world metres."""
    ob = bpy.data.objects["SM_" + name]
    inv = ob.matrix_world.inverted()
    hit, p, _, _ = ob.ray_cast(inv @ Vector((x, -1, z)), inv.to_3x3() @ Vector((0, 1, 0)))
    return (ob.matrix_world @ p).y if hit else None


def check_street_wall():
    """Below both upper windows, check the panel plane and the cutouts separately."""
    clay = "North_1_Clay"
    v2 = "SM_North_Upright_1" in bpy.data.objects
    for i, sign in enumerate((-1, 1)):
        bay = "North_Bay_" + str(i)
        measurements = collections.defaultdict(list)
        for z in (3.3, 3.4, 3.5, 3.6, 3.67):
            # Compare at panel centres, clear of the irregular shrinkage near the edges.
            x = 0.055 + sign * (0.99 + (z - 3.3) * 2)
            face = depth(clay, x, z)
            assert face is not None
            brace_x = 0.055 + sign * (4.02 - z) * 0.483 / 0.932
            if v2:
                brace_x = framing.axis_x(z, direction=sign)
            for kind, obj, tx, tz in (
                ("post", "North_Upright_1" if v2 else "North_Upper", 0.055, z),
                ("brace", f"North_Foot_{i}_centre" if v2 else bay, brace_x, z),
                ("rail", f"North_Rail_{i}" if v2 else bay, x, 4.029),
            ):
                wood = depth(obj, tx, tz)
                assert wood is not None and depth(clay, tx, tz) is None, (obj, tx, tz)
                measurements[kind].append((face - wood) * 1000)
        for kind, readings in measurements.items():
            print(
                bay,
                kind,
                "mm min/median/max",
                *(round(v, 1) for v in (min(readings), median(readings), max(readings))),
            )
            assert max(abs(v) for v in readings) < (10 if v2 else 22), readings


def check_seats(side):
    sign = 1 if side == "North" else -1

    def transform(name, pt, axis):
        ob = bpy.data.objects["SM_" + name.replace("North", side)]
        pt = Vector((sign * pt[0], sign * pt[1] + (12.95 if sign < 0 else 0), pt[2]))
        return ob, pt, Vector((axis.x * sign, axis.y * sign, axis.z))

    # Probe the cheek, socket floor and the tenon tip independently. A solid
    # beam passing through another solid beam would fail the first two rays.
    def probe(name, point, normal, expected):
        ob, point, normal = transform(name, point, normal)
        inv = ob.matrix_world.inverted()
        start = Vector(point) - normal * 0.14
        hit, pt, _, _ = ob.ray_cast(inv @ start, inv.to_3x3() @ normal)
        assert hit, (name, point)
        dist = ((ob.matrix_world @ pt) - Vector(point)).dot(normal)
        assert abs(dist - expected) < 0.0004, (name, dist, expected)

    def verify(host, part, x, z, nx, nz):
        n = Vector((nx, 0, nz))
        probe(host, (x, 0.061, z), n, framing.DEPTH + 0.003)
        probe(host, (x + 0.022 * n.z, 0.006, z + 0.022 * n.x), n, 0)
        probe(part, (x, 0.061, z), -n, -framing.DEPTH)
        probe(part, (x + 0.022 * n.z, 0.006, z + 0.022 * n.x), -n, 0)

        # Along the pin centreline both members must be bored through.
        seat = (x + nx * framing.BORE, -0.2, z + nz * framing.BORE)
        for obj in (host, part, "North_Pins"):
            ob, p, d = transform(obj, seat, Vector((0, 1, 0)))
            inv = ob.matrix_world.inverted()
            hit = ob.ray_cast(inv @ p, inv.to_3x3() @ d)[0]
            assert hit == (obj == "North_Pins"), (obj, p, "pin alignment")

    posts = (-framing.END, framing.CENTRE, framing.END)
    for i in range(2):
        for j, d in ((i, 1), (i + 1, -1)):
            post = f"North_Upright_{j}"
            x = posts[j]
            shoulder = x + d * framing.HALF
            suffix = "centre" if j == 1 else "outer"
            verify(post, f"North_Rail_{i}", shoulder, framing.RAIL, -d, 0)
            for name, height, rail, width, level, up in (
                ("Foot", framing.SHOULDER, "North_Sill", framing.SEAT, framing.LOW, -1),
                ("Head", 4.282, "North_Plate", 0.677, framing.HIGH, 1),
            ):
                part = f"North_{name}_{i}_{suffix}"
                verify(post, part, shoulder, height, -d, 0)
                verify(rail, part, x + width * d, level, 0, up)
    for i, x in enumerate(posts):
        verify("North_Sill", f"North_Upright_{i}", x, framing.LOW, 0, -1)
        verify("North_Plate", f"North_Upright_{i}", x, framing.HIGH, 0, 1)
    print(side, "26 sockets, shoulders, tenons and bores checked independently")


check_street_wall()
if "SM_North_Upright_1" in bpy.data.objects:
    check_seats("North")
    check_seats("South")

s = bpy.context.scene
totals = collections.Counter()
envelope = []
house_mats = set()
report = []
for ob in s.objects:
    if ob.type != "MESH":
        continue
    mesh = ob.data
    group = ob.users_collection[0].name
    n = len(mesh.loop_triangles)
    totals[group] += n
    if not ob.parent:
        continue
    owner = ob.parent
    if group == "COL_02_Fittings" and ob.name.endswith(("_eyes", "_sleeves")):
        assert owner in bpy.data.collections["COL_03_Shutters"].objects.values(), ob.name
        owner = owner.parent
    assert owner.name == "Ochsengasse_13" and ob.scale == Vector((1, 1, 1)), ob.name
    envelope.extend(ob.matrix_world @ Vector(v) for v in ob.bound_box)
    house_mats.update(mat.name for mat in mesh.materials)
    if any(n.type == "TEX_IMAGE" for m in mesh.materials for n in m.node_tree.nodes):
        assert mesh.uv_layers.active is not None, ob.name
    assert "Tint" in mesh.color_attributes
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(isfinite(a) for v in bm.verts for a in v.co)
    assert not any(v.is_wire for v in bm.verts)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    reversed_edges = sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous)
    zeros = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    if bad or reversed_edges or zeros:
        report.append((ob.name, bad, reversed_edges, zeros))
    bm.free()

print("TRIS", sorted(totals.items()))
print(
    "HOUSE",
    sum(
        n
        for g, n in totals.items()
        if g.startswith(("COL_01", "COL_02", "COL_03", "COL_04", "COL_05", "COL_06"))
    ),
)
print("BOUNDS", [(round(min(p), 3), round(max(p), 3)) for p in zip(*envelope)])
print("HOUSE SURFACES", sorted(house_mats))
print("BOUNDARY, WINDING, DEGENERATE", report)
print("SHUTTERS", len(bpy.data.collections["COL_03_Shutters"].objects))
print("CAMERA", s.camera.name, tuple(s.camera.location))
assert abs(s.camera.location.z - 1.65) < 0.001
for img in bpy.data.images:
    if img.source == "FILE":
        assert img.packed_file and img.size[0]
        print("PACKED", img.name, img.size[:], img.packed_file.size, "bytes")
print("TOTAL", len(s.objects), len(bpy.data.materials))
