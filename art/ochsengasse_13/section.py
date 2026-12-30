"""One didactic cutaway under the street window. Only modifies the render session.

Usage: blender -b --factory-startup Ochsengasse_13_v2.blend --python-exit-code 1
       -P section.py -- review/section.png [percentage] [samples] [--intact] [--optix]
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import framing
import joinery as j
from joinery import u
from render import device
from surfaces import surface

args = sys.argv[sys.argv.index("--") + 1 :]
out = Path(args[0]).resolve()
if out.exists():
    raise FileExistsError(out)
scene = bpy.context.scene
if "--optix" in args:
    args.remove("--optix")
    device(scene, "OPTIX")


def reveal_bay():
    j.rng.seed(913)
    j.materials = {
        "lime": bpy.data.materials["MAT_Lime_on_clay"],
        "oak": bpy.data.materials["MAT_Hewn_oak"],
        "earth": surface("Daub", (0.285, 0.158, 0.078), 0.96, size=23, fine=243, relief=0.009),
        "straw": surface("Chaff", (0.64, 0.41, 0.157), 0.84, size=49, fine=373, relief=0.001),
    }
    # Remove only the connected volume that surrounds the point below the window.
    mesh = bpy.data.objects["SM_North_1_Clay"].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    p = V((-1.79, -0.032, 3.575))
    stack = [min(bm.verts, key=lambda v: (v.co - p).length_squared)]
    island = set()
    while stack:
        vertex = stack.pop()
        if vertex not in island:
            island.add(vertex)
            stack.extend(edge.other_vert(vertex) for edge in vertex.link_edges)
    assert min(v.co.z for v in island) > 3 and max(v.co.z for v in island) < 4.03
    print("OPENED", len(island), min(v.co.x for v in island), max(v.co.x for v in island))
    bmesh.ops.delete(bm, geom=list(island), context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    # Trapezoid bounded by the same two long braces, sill and rail as in house.upper.
    low, high = framing.LOW - 0.004, 3.972

    def left(z):
        return framing.axis_x(z, -framing.END) + 0.082

    def right(z):
        return min(-0.04, framing.axis_x(z, direction=-1) - 0.081)

    def edge(z, finish):
        offset = 0.114 * sin(z * 9.3) + 0.031 * sin(z * 37) + 0.019 * sin(z * 95) + 0.004 * cos(z * 272)
        return (-2.292 + (z - 3.51) * 0.269 - offset) if finish else (-1.285 - (z - 3.55) * 0.51 + offset)

    def relief(x, z):
        return -0.015 + 0.0041 * sin(x * 22 + z * 13) * cos(z * 24 - x * 4) + 0.003 * cos(x * 40 + z * 19)

    # Split stakes are let into opposing rails. Rods alternate sides at each stake.
    spacing, base = 0.158, -2.996
    j.start("Stakes", "Section")
    for i in range(18):
        x = base + spacing * i
        z = max(
            low - 0.01,
            framing.SHOULDER
            - (-0.132 - x) * (framing.SHOULDER - framing.LOW) / (framing.SEAT - framing.HALF),
        )
        j.beam(
            (x + u(-0.015, 0.015), 0.057, z - 0.012),
            (x + u(-0.013, 0.013), 0.057, high + 0.013),
            u(0.033, 0.051),
            0.032,
            u(1.11, 2.1),
            edge=0.005,
            facets=7,
            rough=1.36,
        )
    j.start("Wattle", "Section")
    for row in range(22):
        z0 = 3.186 + row * 0.0361 + u(-0.006, 0.005)
        radius = u(0.0071, 0.0115)
        verts, uv = [], []
        amp = 0.014 + radius
        for v in range(134):
            x = -1.85 + (right(z0) + 1.86) * v / 133
            y = 0.057 + amp * cos(pi * ((x - base) / spacing + row)) + u(-0.0013, 0.0013)
            z = z0 + 0.006 * sin(x * 9.7 + row * 1.7) + 0.003 * cos(x * 19 + row * 0.5)
            r = radius * u(0.946, 1.067) * (1 + 0.098 * sin(x * 4.8 + row * 2))
            for t in range(7):
                a = t * tau / 7
                verts.append((x, y + r * cos(a), z + r * sin(a)))
                uv.append((x * 0.73 + row * 0.1, 0.075 * row + t * 0.01))
        j.batch.solid(verts, j.bridge(7, 134), "oak", u(1.02, 2.07), uv)

    # Irregular finish boundary is a teaching cut through an intact wall.
    for finish in (False, True):
        j.start("Finish" if finish else "Daub", "Section")
        m, n = 70, 100
        verts, uv, colors, faces = [], [], [], []
        for k in range(n + 1):
            z = low + (high - low) * k / n
            end = edge(z, finish) + u(-0.022, 0.022)
            for i in range(m + 1):
                x = left(z) + (end - left(z)) * i / m
                distance = (
                    (-0.032 + 0.0026 * sin(x * 7 + z * 4) + u(-0.001, 0.001))
                    if finish
                    else relief(x, z) + u(-0.003, 0.003)
                )
                verts.append((x, distance, z))
                uv.append((x * 0.68, z * 0.68))
                colors.append(u(0.86, 1.03) if i not in (0, m) and k not in (0, n) else u(0.52, 0.91))
                f = k * (m + 1) + i
                if i < m and k < n:
                    faces.append((f, f + 1, f + m + 2, f + m + 1))
        # Return the cut edges around the earth core.
        rim = [k * (m + 1) + m for k in range(n + 1)]
        for depth in [-0.001] if finish else [0.012, 0.04, 0.07, 0.104, 0.152]:
            nxt = []
            for i in rim:
                x, y, z = verts[i]
                nxt.append(len(verts))
                verts.append((x + u(-0.013, 0.01), depth + u(-0.005, 0.004), z))
                uv.append(uv[i])
                colors.append(u(0.7, 1.05))
            faces.extend((a, c, d, b) for a, b, c, d in zip(rim, rim[1:], nxt, nxt[1:]))
            rim = nxt
        j.batch.solid(verts, faces, "lime" if finish else "earth", 1, uv, colors)
    j.start("Cut_straw", "Section")
    for i in range(1700):
        z = u(low + 0.01, high - 0.01)
        x = u(edge(z, True) - 0.02, edge(z, False) + 0.002)
        y = relief(x, z) + u(-0.003, 0.0035)
        a = u(0, tau)
        r = u(0.00072, 0.00199)
        size = V((cos(a), u(-0.095, 0.095), sin(a))) * u(0.007, 0.057)
        p = V((x, y, z))
        j.rod(p, p + size, r, u(0.46, 1.27), "straw", 4, tip=r * 0.47)
    j.finish()
    framing.camber(j.collection("Section").objects)


if "--intact" in args:
    args.remove("--intact")
else:
    reveal_bay()
cam = scene.camera
cam.location = (0.026, -3.96, 3.842)
cam.rotation_euler = (V((-1.599, 0, 3.586)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 44
cam.data.shift_y = 0
scene.render.resolution_x, scene.render.resolution_y = 1920, 970
scene.render.resolution_percentage = int(args[1]) if len(args) > 1 else 100
scene.cycles.samples = int(args[2]) if len(args) > 2 else 24
scene.cycles.adaptive_threshold = 0.02
scene.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
