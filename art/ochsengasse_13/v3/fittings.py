"""Separate masonry and jamb anchors from moving leaves. All hinges use local axes."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Matrix
from wood import D, V, X, Y, Z, cut, j, obj, part, plank, stock

# Closed azimuth of the wall and original v2 leaf angles in radians.
LEAVES = {
    "North_Light_0": (0, (3.036, 2.64), 0.953, 1.610),
    "North_Light_1": (0, (0.006, 2.968), 0.953, 1.425),
    "South_Light_0": (pi, (0, 0), 0.953, 1.225),
    "South_Light_1": (pi, (2.59, 2.95), 0.953, 1.225),
    "North_Loft_left": (0, (0, 0), 1.074, 0.836),
    "North_Loft_right": (0, (2.775, 0), 1.074, 0.836),
    "Peak": (0, (2.827, 3.037), 0.922, 0.861),
    "South_Loft_left": (pi, (0, 0), 1.074, 0.836),
    "South_Loft_right": (pi, (0, 0), 1.074, 0.836),
    "Yard_light": (pi, (2.98, 2.81), 0.911, 1.21),
    "Entrance": (0, (0, 0.015), 2.205, 1.594),
    "Yard_door": (pi, (0, 0.015), 2.205, 1.346),
    "West_Gate": (pi / 2, (0.002, 0.01), 2.655, 3.37),
}


def eye(p, r, w, l, axis):
    # Closed annular extrusion, genuine central bore.
    a, b = (X, Y) if axis == Z else (Y, Z)
    verts = []
    faces = []
    n = 14
    for i in range(n):
        rad = a * cos(tau * i / n) + b * sin(tau * i / n)
        for t, h in [(r, -l), (r + w, -l), (r + w, l), (r, l)]:
            verts.append(V(p) + rad * t + axis * h)
        for k in range(4):
            q = 4 * ((i + 1) % n)
            faces.append((4 * i + k, q + k, q + (k + 1) % 4, 4 * i + (k + 1) % 4))
    j.batch.solid(verts, faces, "iron", 1.14)


def movable(label, host):
    child = obj(label)
    child.parent = host
    child.matrix_parent_inverse = Matrix.Identity(4)
    child.location = (0, 0, 0)


def swing(name, wall, opening, h, width, i, islands):
    gate = name == "West_Gate"
    door = h > 2
    inward = door and not gate
    d = [1, -1][i]
    leaf = name + ("_L" if not i else "_R")
    ob = obj(leaf)
    mat = Matrix.Rotation(wall, 3, "Z")
    angle = wall - d * opening[i]
    ob.data.transform(Matrix.Rotation(-angle, 4, "Z"))
    offset = -0.14 if inward else 0
    move = 0.103 if inward else (-0.241 if gate else -0.075)
    # Clear the stone threshold and the timber under the portal.
    lift = 0.014 if inward else 0 if gate else 0.011
    factor = 2.515 / h if gate else (h - lift - (0.014 if inward else 0)) / h

    def clean(vs, a, b):
        if max(abs(a.x), abs(b.x)) < 0.032 and b.y - a.y > 0.002:
            return True
        for v in vs:
            v.co.y += offset
            v.co.z *= factor
            v.co.x *= 1 - (0.023 if inward else 0.008) / width

    islands(leaf, clean)
    ob.location += mat @ (Y * move + X * d * (0.008 if inward else 0)) + Z * lift
    ob.rotation_euler.z = wall if door else angle
    ob["closed_angle"] = wall
    ob["travel"] = d * (1.566 if inward else -1.636 if gate else -3.04)
    ob["axis"] = "Z"
    h *= factor
    r = 0.0125 if door else 0.0082
    length = 0.037 if door else 0.021
    black = "02_Fittings"
    with part(leaf + "_hooks", black), j.local(ob.location, wall):
        for m in (0.135, 0.844):
            z = h * m
            reach = -0.136 if inward else 0.225 if gate else 0.198
            p = V((0, 0, z - length - 0.014))
            j.rod(p, (0, 0, z + length + 0.009), r, 1.29, "iron", 12)
            j.rod(p, (-d * 0.042, reach, p.z), r * 1.04, 1.04, "iron", 10, r * 0.77)
            j.hoop((0, 0, z - length - 0.004), r + 0.0028, 0.0034, 1.59, "iron", Z, 12)
            j.rod(
                (-d * 0.038, reach * 0.83, p.z - 0.048),
                (-d * 0.038, reach * 0.83, p.z + 0.05),
                r * 0.69,
                1.1,
            )
    with part(leaf + "_eyes", black):
        for m in (0.135, 0.844):
            z = h * m
            eye((0, 0, z), r + 0.001, r * 0.643, length, Z)
            if inward:
                j.box((d * 0.012, -0.069, z), (0.014, 0.148, 0.045), 1.37, "iron", 0.002)
        if not door:
            edge = d * (width * 0.5 - 0.056)
            j.rod((edge, 0.039, h * 0.51), (edge, 0.077, h * 0.51), 0.0077, 1.13)
            j.hoop((edge, 0.082, h * 0.51), 0.016, 0.004, 1.35, "iron", X, 12)
            if i == 0:
                j.rod((edge, 0.082, h * 0.51), (edge, 0.082, h * 0.51 - 0.107), 0.006, 1.11)
                j.rod((edge, 0.082, h * 0.51 - 0.107), (edge + 0.017, 0.082, h * 0.51 - 0.107), 0.005, 1.15)
    movable(leaf + "_eyes", ob)


def shutter_bars():
    for name in ("Entrance", "Yard_door", "West_Gate"):
        angle, _, _h, w = LEAVES[name]
        p = obj(name + "_L").location
        gate = name == "West_Gate"
        reach = 0.145 if gate else 0.019
        depth = 0.077 if gate else 0.058
        with part(name + "_keeps", "02_Fittings"), j.local(p, angle):
            for x in (-0.078, w + 0.078):
                j.box((x, reach - 0.075, 0.986), (0.089, 0.207, 0.086), 0.825)
                j.box((x, reach + depth + 0.014, 1.051), (0.076, 0.03, 0.203), 1.26)
                j.rod((x, reach + depth + 0.039, 0.989), (x, reach - 0.15, 0.989), 0.012, 1.02)
        with part(name + "_dropbar", "02_Fittings"), j.local(p, angle):
            plank(-0.179, w + 0.179, reach, reach + depth, 1.029, 1.137, 1.67)


def counter(islands):
    ob = obj("Lifted_counter_shutter")
    ob.data.transform(Matrix.Rotation(-0.31, 4, "X"))

    def short(vs, a, b):
        if a.y > -0.04 and b.x - a.x > 0.15:
            return True
        for v in vs:
            v.co.y *= 0.932
            if v.co.y > -0.032 and b.x - a.x > 0.091:
                v.co.y = -0.035 + v.co.y * 0.34

    islands("Lifted_counter_shutter", short)
    ob.location.y = -0.132
    ob.location.z = 2.34
    ob.rotation_euler.x = 0.31
    ob["closed_angle"] = pi / 2
    ob["axis"] = "X"
    ob["travel"] = 0.31 - pi / 2
    with part("Shop_sleeves", "02_Fittings"):
        for x in (-0.87, 0.85):
            eye((x, 0, 0), 0.0145, 0.009, 0.038, X)
        # Bar runs between the rails, caught in two loops, reachable from inside.
        for x in (-0.884, 0.884):
            j.rod((x, -1.055, -0.023), (x, -1.055, -0.099), 0.008, 1.27)
            j.rod((x, -1.055, -0.099), (x, -0.971, -0.099), 0.008, 1.27)
            j.rod((x, -0.971, -0.099), (x, -0.971, -0.022), 0.008, 1.27)
    movable("Shop_sleeves", ob)
    with part("Shop_anchors", "02_Fittings"), j.local(ob.location):
        for x in (-0.87, 0.85):
            j.rod((x - 0.093, 0, 0), (x + 0.093, 0, 0), 0.013, 1.49, "iron", 14)
            for dx in (-0.059, 0.059):
                eye((x + dx, 0, 0), 0.0134, 0.009, 0.016, X)
                j.rod((x + dx, 0, 0), (x + dx, 0.213, 0.082), 0.014, 1.18)
    # Store removed props in a pair of open cradles on the workshop return wall.
    with part("Shop_cradles", "02_Fittings"):
        for z in (0.749, 1.412):
            for x in (-0.433, -0.625):
                j.rod((x, 2.286, z), (x, 2.422, z), 0.015, 1.01, "oak")
                j.rod((x, 2.422, z), (x, 2.422, z + 0.058), 0.014, 1.27, "oak")
    bpy.data.objects.remove(obj("Shutter_props"), do_unlink=True)
    with part("Shop_stops", "02_Fittings"):
        for s in (-1, 1):
            x = -1.89 + s * 1.147
            plank(x - 0.056, x + 0.056, -0.164, -0.034, 1.367, 1.464, 1.24)
    with part("Shop_brackets", "02_Fittings"):
        for s in (-1, 1):
            x = -1.89 + s * 1.147
            j.rod((x, -0.171, 1.403), (x, 0.023, 1.403), 0.0093, 1.35)
            j.box((x, -0.076, 1.334), (0.039, 0.133, 0.121), 1.26, "iron", 0.003)
    cut("Shop_stops", [((-1.89 + s * 1.147, -0.129, 1.454), (0.056, 0.057, 0.044)) for s in (-1, 1)])
    with part("Shutter_props", "02_Fittings"):
        for s, r in [(-1, -0.87), (1, 0.85)]:
            x = -1.89 + s * 1.147
            tip = ob.location + Matrix.Rotation(0.31, 3, "X") @ V((r, -1.058, -0.084))
            stock((x, -0.129, 1.431), tip, 0.043, 0.039, (1.89, 1.69, 1.37), X, 0.004)
    with part("Shop_bar_rack", "02_Fittings"):
        for x in (-3.095, -1.236):
            j.rod((x, 2.287, 1.12), (x, 2.462, 1.12), 0.019, 1.17, "oak")
            j.rod((x, 2.462, 1.12), (x, 2.462, 1.198), 0.016, 1.15, "oak")
        for x in (-3.017, -0.763):
            j.rod((x, 0.035, 1.277), (x, -0.059, 1.277), 0.009, 1.07)
            j.rod((x, -0.059, 1.277), (x, -0.059, 1.355), 0.009, 1.07)
    with part("Shop_bar", "02_Fittings"):
        plank(-3.304, -0.879, 2.365, 2.399, 1.139, 1.198, 1.45)

    # Separate removable wares from fixed benches in the conserved source.
    def split(label, filter_fn):
        original = obj(label)
        copy = original.copy()
        copy.data = original.data.copy()
        copy.name = "SM_Display_" + label
        original.users_collection[0].objects.link(copy)
        islands("Display_" + label, lambda vs, a, b: not filter_fn(a, b))
        islands(label, lambda vs, a, b: filter_fn(a, b))

    split("Outside_bench", lambda a, b: a.z > 1.068 and b.x < -0.75 and b.y < 0.03)
    split("Last_order", lambda a, b: b.y < 0.12)


def assemble(islands):
    for name, args in LEAVES.items():
        for i in (0, 1):
            swing(name, *args, i, islands)
    for name in ("Entrance_Jambs", "Yard_door_Jambs"):

        def knees(vs, a, b, name=name):
            if a.z > 1.9 and a.z < 2.1 and b.z > 2.42 and b.x - a.x > 0.24:
                for v in vs:
                    v.co.y = (
                        0.005 + (v.co.y - 0.068) * 0.405
                        if name[0] == "E"
                        else D - 0.005 + (v.co.y - D + 0.068) * 0.405
                    )

        islands(name, knees)
    shutter_bars()
    counter(islands)
    bpy.context.view_layer.update()
