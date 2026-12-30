"""Blender background audit of saved geometry. All rays use the assembled world coordinates."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from ascent import FLIGHTS
from clearance import bvh, sweep
from structure import BEAM, LINTEL
from truss import HIP_SLOPE
from weave import LOW, STAKES
from weave import TOP as RAIL
from wood import (
    ATTIC,
    BASE,
    BEAR,
    BENTS,
    CAP,
    COLLAR,
    FIRST,
    HEAD,
    HIP,
    PITCH,
    ROWA,
    SKIN,
    STATIONS,
    TIE,
    TOP,
    UPPER,
    X0,
    Y1,
    Y2,
    X,
    Y,
    Z,
    obj,
)


def ray(label, start, direction):
    ob = obj(label)
    inv = ob.matrix_world.inverted()
    hit, p, _, _ = ob.ray_cast(inv @ V(start), inv.to_3x3() @ direction)
    if hit:
        return (ob.matrix_world @ p - V(start)).dot(direction)
    return 1e4


def plane(label, p, d, offset=0, standoff=0.12):
    v = ray(label, V(p) - standoff * d, d) - standoff
    assert abs(offset - v) < 0.00045, (label, p, offset, v)


def bearing():
    for y in (Y1, Y2):
        for z, lo, hi in [
            (0.319, "Padstones", "Post_heads"),
            (LINTEL, "Post_heads", "Summer_beams"),
            (BEAR, "Summer_beams", "Long_joists"),
            (FIRST, "Long_joists", "Post_heads"),
            (BEAM, "Post_heads", "Spine"),
            (TIE, "Spine", "Transverse_ties"),
        ]:
            p = (X0 + 0.079, y + 0.072, z)
            plane(lo, p, -Z, standoff=0.06)
            plane(hi, p, Z, standoff=0.06)
        plane("Summer_beams", (X0, y, LINTEL), Z, 0.075)
        plane("Spine", (X0, y, BEAM), Z, 0.075)
        assert ray("Workshop_ceiling", (X0, y, FIRST - 0.2), Z) > 1
    print("Both stone to tie load paths checked")
    for x in (-3.708, 3.708):
        for y in (1, 5, 10):
            plane("Long_plates", (x, y, BEAR), -Z)
            plane("Long_joists", (x, y, BEAR), Z)
            plane("Long_joists", (x, y, FIRST), -Z)
            plane("Long_plates", (x, y, FIRST), Z)
            plane("Long_plates", (x, y, TIE), -Z)
        for y in (0.061, 12.889):
            p = (x + (0.031 if x < 0 else -0.031), y + 0.031, BEAR - 0.091)
            plane("Long_plates", p, -Z)
            plane("End_plates", p, Z)
    print("Rims and 4 complementary corner laps checked")
    for x in STAKES:
        plane("North_Rail_0", (x, 0.06, RAIL), Z, 0.045)
        plane("North_Sill", (x, 0.06, LOW), -Z, 0.021)
        plane("Wattle_staves", (x, 0.06, RAIL), -Z, -0.021)
        plane("Wattle_staves", (x, 0.06, LOW), Z, -0.016)
    print("15 staves in 30 opposed mortises")


def roof():
    for y in BENTS:
        tie = "First_tie" if y == BENTS[0] else "Transverse_ties"
        for x in ROWA:
            for z, label, d in [(ATTIC, tie, -Z), (CAP, "Stool_rails", Z)]:
                p = (x + 0.069, y + 0.053, z)
                plane(label, p, d, standoff=0.066)
                plane("Standing_stool", p, -d, standoff=0.066)
                plane(label, (x, y, z), d, 0.0565, standoff=0.066)
                plane("Standing_stool", (x, y, z), -d, -0.055, standoff=0.066)
            assert ray("Attic_floor", (x, y, ATTIC - 0.1), Z) > 1
        for z, label, d in [(UPPER, "Collars", -Z), (HEAD, "Stool_rails", Z)]:
            p = (X0 + 0.057, y + 0.053, z)
            plane(label, p, d)
            plane("Standing_stool", p, -d)
            plane(label, (X0, y, z), d, 0.0545)
            plane("Standing_stool", (X0, y, z), -d, -0.053)
        assert ray("Garret_floor", (X0, y, UPPER - 0.1), Z) > 1
    for i, y in enumerate(STATIONS):
        tie = "First_tie" if i == 0 else "Transverse_ties"
        for s in (-1, 1):
            label = "Rafters_" + str(s)
            p = (3.673 * s, y + 0.047, ATTIC)
            plane(label, p, Z)
            plane(tie, p, -Z, standoff=0.065)
            p = (3.703 * s, y, ATTIC)
            plane(tie, p, -Z, 0.0625)
            plane(label, p, Z, -0.061)
            for z, beam in [(COLLAR + 0.037, "Collars"), (TOP + 0.032, "Crown_collars")]:
                if y > HIP and beam == "Crown_collars":
                    continue
                q = (s * (BASE - z) / PITCH, y, z)
                plane(label, q, X * s, standoff=0.042)
                plane(beam, q, -X * s, standoff=0.042)
    print("16 posts, 32 shoulders and mortises, 36 heels, all collar ends checked")


def stairs():
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    for i, ((a, b, c, d), z0, z1, s, rises, run) in enumerate(FLIGHTS, 1):
        gap = 100
        label = f"Flight_{i}_Treads"
        for k in range(rises - 1):
            y = (d if s == 1 else c) - s * run * (1 - (k + 0.5) / (rises - 1))
            z = z0 + (k + 1) * (z1 - z0) / rises
            for offset in (-0.201, 0, 0.201):
                p = V(((a + b) / 2 + offset, y, z))
                plane(label, p, -Z, standoff=0.029)
                hit, pt, _, _, thing, _ = scene.ray_cast(deps, p + Z * 0.013, Z, distance=4)
                if hit:
                    gap = min(gap, pt.z - z)
                    assert pt.z - z > 1.82, (i, k, p, thing.name, pt.z - z)
        print("Flight", i, rises - 1, "treads. Minimum sampled clearance", round(gap, 4))


def overlap():
    # Project actual clay vertices into the local plane. Tops and backs have the same station.
    for sign in (-1, 1, 0):
        slope = PITCH if sign else HIP_SLOPE
        d = V((sign, 0 if sign else 1, -slope)).normalized()
        n = V((slope * sign, 0 if sign else slope, 1)).normalized()
        start = V((0, 0 if sign else HIP, SKIN))
        code = str(sign) if sign else "Back"
        verts = obj("Tiles_" + code).data.vertices
        rows = {}
        band = {}
        for v in verts:
            p = v.co - start
            t = p.dot(d)
            h = p.dot(n)
            if h < 0.034:
                continue
            key = round((t - 0.013 - (h - 0.038) * 0.165 / 0.016 - 0.025) / 0.165)
            if abs(h - (0.038 + (t - 0.013 - key * 0.165 - 0.025) * 0.016 / 0.165)) < 0.00005:
                rows.setdefault(key, []).append(t)
                if sign and 4.54 < p.y < 4.72:
                    band.setdefault(key, []).append(t)
        count = 49 if sign else 20
        assert all(k in rows for k in range(count)), (code, sorted(rows))
        laps = [max(rows[k]) - min(rows[k + 2]) for k in range(count - 2)]
        assert min(laps) > 0.039, (min(laps), max(laps))
        if sign:
            local = [max(band[k]) - min(band[k + 2]) for k in range(count - 2)]
            assert min(local) > 0.034, (min(local), max(local))
            print(
                "Long slope 180 mm band at Y=4.63 m. Laps in mm",
                round(min(local) * 1000, 2),
                round(max(local) * 1000, 2),
            )
        for k in range(count):
            if k == 0 and sign == 0:
                continue
            p = start + d * (0.013 + 0.165 * k + 0.044) + (Y * 4.6 if sign else V())
            plane("Batten_" + code + "_" + str(k), p, n, 0, standoff=0.036)
            plane("Batten_" + code + "_" + str(k), p, -n, -0.038, standoff=0.071)
        print(
            code,
            count,
            "rows. Overlap of course envelopes, mm",
            round(min(laps) * 1000, 2),
            round(max(laps) * 1000, 2),
        )


def pins():
    def clear(labels, p, axis, pin):
        start = V(p) - axis * 0.14
        for label in labels:
            assert ray(label, start, axis) > 0.269, (label, p, axis)
        depth = ray(pin, start, axis)
        assert 0.018 < depth < 0.086, (pin, p, depth)

    count = 0
    for y in BENTS:
        tie = "First_tie" if y == BENTS[0] else "Transverse_ties"
        for x in ROWA:
            clear([tie, "Standing_stool"], (x, y, ATTIC - 0.031), Y, "Ruddle")
            clear(["Standing_stool", "Stool_rails"], (x, y, CAP + 0.032), X, "Ruddle")
        clear(["Standing_stool", "Collars"], (X0, y, UPPER - 0.03), Y, "Ruddle")
        clear(["Standing_stool", "Stool_rails"], (X0, y, HEAD + 0.03), X, "Ruddle")
        count += 8
    for y in STATIONS:
        tie = "First_tie" if y == BENTS[0] else "Transverse_ties"
        for s in (-1, 1):
            label = "Rafters_" + str(s)
            clear([tie, label], (3.703 * s, y, ATTIC - 0.035), Y, "Rafter_pegs")
            count += 1
            for z in (COLLAR + 0.08, TOP + 0.075):
                if z > TOP and y > HIP:
                    continue
                clear([label, "Collar_tongues"], (s * ((BASE - z) / PITCH + 0.034), y, z), Y, "Rafter_pegs")
                count += 1
    for y in (Y1, Y2):
        clear(["Post_heads", "Summer_beams"], (X0, y, LINTEL + 0.04), Y, "Head_pegs")
        clear(["Post_heads", "Spine"], (X0, y, BEAM + 0.04), X, "Head_pegs")
        count += 2
    print(count, "new cross bores and inserted pins checked")


def freight():
    # A swept rectangular volume, width .90 m. Bar out and gate open.
    from use_house import open_pair

    open_pair("West_Gate")
    bpy.context.view_layer.update()
    corners = [
        (x, y, z)
        for z in (0.083, 1.683)
        for x, y in ((-1.98, 6.115), (5.85, 6.115), (5.85, 7.015), (-1.98, 7.015))
    ]
    box = BVHTree.FromPolygons(
        corners, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    )
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.hide_render:
            continue
        if not ob.users_collection[0].name.startswith(
            ("COL_01", "COL_02", "COL_03", "COL_05", "COL_06", "COL_08", "COL_09")
        ):
            continue
        pts = [ob.matrix_world @ V(v) for v in ob.bound_box]
        if any(
            max(p[k] for p in pts) < min(p[k] for p in corners)
            or min(p[k] for p in pts) > max(p[k] for p in corners)
            for k in range(3)
        ):
            continue
        assert not box.overlap(bvh(ob)), ob.name
        assert not any(
            -1.98 < p.x < 5.85 and 6.115 < p.y < 7.015 and 0.083 < p.z < 1.683
            for p in (ob.matrix_world @ v.co for v in ob.data.vertices)
        ), ob.name
    print("0.90 by 1.60 m freight envelope clear from lane to workbench")


bearing()
pins()
roof()
stairs()
overlap()
assert not sweep()
freight()
print("PASS")
