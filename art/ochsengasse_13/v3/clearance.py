"""Interference tests against the saved meshes, with bars lifted clear and goods taken in."""

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from wood import obj


def bvh(ob, matrix=None):
    if matrix is None:
        matrix = ob.matrix_world
    return BVHTree.FromPolygons(
        [matrix @ v.co for v in ob.data.vertices], [p.vertices[:] for p in ob.data.polygons]
    )


def sweep():
    conflicts = {}
    trials = 0
    for leaf in bpy.data.collections["COL_03_Shutters"].objects:
        label = leaf.name[3:]
        group = label[:-2]
        shop = label.startswith("Lifted")
        if shop:
            targets = [
                "Hatch",
                "Shop_stops",
                "Shop_brackets",
                "Shop_anchors",
                "Outside_bench",
                "North_0_Clay",
                "Street_bed",
            ]
        elif group == "West_Gate":
            targets = [
                "Gate_bolts",
                "Portal_knees",
                "Long_plates",
                "West_Posts",
                "West_Clay",
                "Next_west",
                "Gate_pitch",
                "Drain_and_crossing",
            ]
        elif group in ("Yard_door", "Entrance"):
            front = group == "Entrance"
            targets = [
                group + "_Jambs",
                "Street_bed" if front else "Yard_bed",
                "North_0_Clay" if front else "South_0_Clay",
                "Workroom" if front else "Stacks",
                group + "_keeps",
            ]
        else:
            targets = [group + "_Frame"]
            if group.startswith("Yard"):
                targets += ["South_0_Clay", "Stacks"]
            else:
                side = "North" if group.startswith(("North", "Peak")) else "South"
                if "Light" in group:
                    targets += [
                        side + "_1_Clay",
                        side + "_Rail_0",
                        side + "_Rail_1",
                        side + "_Upright_0",
                        side + "_Upright_1",
                        side + "_Upright_2",
                    ]
                else:
                    targets += [side + "_gable_Clay", side + "_Gable"]
        fixed = {name: bvh(obj(name)) for name in targets}
        p = leaf.matrix_world.translation
        for i in range(25):
            mat = Matrix.Translation(p) @ Matrix.Rotation(
                leaf["closed_angle"] + leaf["travel"] * i / 24, 4, leaf["axis"]
            )
            tree = bvh(leaf, mat)
            trials += 1
            for name, other in fixed.items():
                hit = tree.overlap(other)
                if hit:
                    key = (label, name)
                    if key not in conflicts:
                        conflicts[key] = []
                    conflicts[key].append((i, len(hit)))
    for k, hits in conflicts.items():
        print("INTERFERENCE", k, len(hits), hits[0], hits[-1])
    print("SWEEP", trials, len(conflicts))
    return conflicts
