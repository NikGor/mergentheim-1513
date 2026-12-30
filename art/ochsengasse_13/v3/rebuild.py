"""Blender background script. Use v2 as an immutable library of handcrafted exterior pieces."""

import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from wood import BEAR, FLOOR, LOFT, D, obj

import joinery as j


def islands(label, fn):
    ob = obj(label)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    kill = []
    for seed in bm.verts:
        if seed.tag:
            continue
        vs = [seed]
        seed.tag = True
        for v in vs:
            for e in v.link_edges:
                w = e.other_vert(v)
                if not w.tag:
                    w.tag = True
                    vs.append(w)
        a, b = [j.V([f(v.co[i] for v in vs) for i in range(3)]) for f in (min, max)]
        if fn(vs, a, b):
            kill += vs
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def qualify():
    assert j.root["iteration"] == 2
    j.root["iteration"] = 3
    for ob in list(j.root.children):
        if ob.type != "MESH":
            continue
        if (
            ob.name in ("SM_Joists", "SM_Loft_frames", "SM_North_Overhang")
            or ob.users_collection[0].name == "COL_04_Roof"
        ):
            bpy.data.objects.remove(ob, do_unlink=True)
            continue
        me = ob.data
        p = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", p)
        x, _, z = p.reshape(-1, 3).T
        x = x + ob.location.x
        z0 = z + ob.location.z
        t = np.clip((np.abs(x) - 0.831) / 2.12, 0, 1)
        bend = (0.5 - 0.5 * np.cos(2 * np.pi * t)) * np.where(x < 0, 0.023, 0.017)
        h = z0
        for _ in range(6):
            h = z0 + bend * np.clip((h - 2.43) / 0.38, 0, 1) * np.clip((10.02 - h) / 4.3, 0, 1)
        z[:] = h - ob.location.z
        me.vertices.foreach_set("co", p)
        me.update()

    # Keep orchard branches in the yard. Limit their reach towards both eaves.
    from math import tanh

    for ob in bpy.data.collections["COL_09_Set"].objects:
        if not ob.name.startswith("SM_Fruit_tree"):
            continue
        side = 1 if ob.data.vertices[0].co.x > 0 else -1
        if ob.data.vertices[0].co.y < 0:
            continue
        base = 5.20 if side > 0 else 6.15
        reach = base - 4.229
        for v in ob.data.vertices:
            p = v.co
            if side * p.x < base:
                p.x = side * (base - reach * tanh((base - side * p.x) / reach))
            if side > 0:
                p.y += 1.51
            if p.y > 12.42:
                p.y = 12.42 + 2.55 * tanh((p.y - 12.42) / 2.55)
        ob.data.update()

    def trim(vs, a, b):
        if b.x - a.x > 7 and a.z > 2.6:
            return True
        if b.z > 2.58:
            for v in vs:
                if v.co.z > 2.55:
                    v.co.z = 2.55 + (v.co.z - 2.55) * (BEAR - 0.182 - 2.55) / (b.z - 2.55)

    for label in (
        "Street_bed",
        "Yard_bed",
        "North_0_Clay",
        "South_0_Clay",
        "Entrance_Jambs",
        "Yard_door_Jambs",
        "Hatch",
    ):
        islands(label, trim)

    def side(vs, a, b):
        if a.z > 5.47 or b.y - a.y > 12:
            return True
        for v in vs:
            p = v.co
            if b.x < 0:
                p.y += 0.18 * min(1, max(0, (p.y - 0.17) / 3.3), max(0, (D - 0.17 - p.y) / 3.3))
            if a.z < 2.8 and b.z > 2.59 and p.z > 2.3:
                p.z = 2.3 + (p.z - 2.3) * (BEAR - 0.182 - 2.3) / (b.z - 2.3)
            if a.z > 3:
                p.z = (
                    p.z + max(0, 3.18 - a.z) + min(0, 5.302 - b.z)
                    if b.z - a.z < 0.4
                    else (
                        3.1655
                        + (p.z - a.z)
                        * (b.z - a.z + min(0, 5.311 - b.z) + min(0, a.z - 3.1655))
                        / (b.z - a.z)
                        if a.z < 3.1655
                        else a.z + (p.z - a.z) * (min(b.z, 5.311) - a.z) / (b.z - a.z)
                    )
                )
            if a.z > 0.3:
                if p.y < 0.56:
                    p.y = 0.158 + (0.56 - 0.158) * (p.y - a.y) / (0.56 - a.y)
                elif p.y > D - 0.56:
                    p.y = D - 0.158 - (0.56 - 0.158) * (b.y - p.y) / (b.y - D + 0.56)

    for label in ("West_Posts", "East_Posts", "East_Clay", "West_Clay"):
        islands(label, side)

    def gates(vs, a, b):
        if b.z > 2:
            return True
        for v in vs:
            v.co.x -= 0.056
            v.co.y += 0.112 if a.y > 6 else -0.112

    islands("Gate_bolts", gates)

    def work(vs, a, b):
        if a.z > 3.32 and 0.8 < a.y < 1.12:
            return True
        if a.x > -0.35 and b.x < 0.18 and b.z > 2.5 and b.y - a.y > 1.8:
            return True
        if 3 < a.z < 3.10:
            for v in vs:
                v.co.z -= 0.0285

    islands("Workroom", work)
    islands("Drying_stock", lambda vs, a, b: a.y > 10)
    for label, z in [("Drying_stock", LOFT), ("Shutter_room", FLOOR)]:

        def support(vs, a, b, z=z):
            if a.z < z + 0.1:
                for v in vs:
                    v.co.z = z + (v.co.z - a.z) * (b.z - z) / (b.z - a.z)

        islands(label, support)
    bpy.context.view_layer.update()


def main():
    dst = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    assert dst.suffix == ".blend" and not dst.exists(), dst
    j.root = bpy.data.objects["Ochsengasse_13"]
    j.rng.seed(15130719)
    j.collections.update({c.name[4:]: c for c in bpy.data.collections if c.name.startswith("COL_")})
    j.materials = {
        k: bpy.data.materials["MAT_" + v]
        for k, v in {
            "silver": "Exposed_oak",
            "oak": "Hewn_oak",
            "lime": "Lime_on_clay",
            "rock": "Rubble",
            "tile": "Fired_clay",
            "iron": "Forged",
            "water": "Puddle",
            "linen": "Linen",
            "lane": "Lane",
        }.items()
    }
    qualify()
    import structure

    structure.assemble()
    import ascent

    ascent.assemble()
    import truss

    truss.assemble()
    import tiling

    tiling.assemble()
    import fittings

    fittings.assemble(islands)
    import weave

    weave.weaving()
    weave.wet_corner()
    weave.workshop()
    bpy.context.view_layer.update()
    s = bpy.context.scene
    s.camera = bpy.data.objects["CAM_Street"]
    s.render.resolution_x = s.camera["width"]
    s.render.resolution_y = s.camera["height"]
    s.render.filepath = "//views/v3/street.png"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=False)


if __name__ == "__main__":
    main()
