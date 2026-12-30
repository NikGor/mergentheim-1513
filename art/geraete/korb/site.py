"""Декорация испытания. Только чтение объектов из других сцен."""

from pathlib import Path
import sys, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "art/badstuben"))
from layout import UPPER as bath

sys.path.insert(0, str(Path(__file__).parent))
from bank import FEET, patches, tufts

out = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def read(path, keep):
    with bpy.data.libraries.load(str(ROOT / "art" / (path + ".blend"))) as (src, dst):
        dst.objects = [x for x in src.objects if keep(x)]
    return dst.objects


def attach(o):
    sc.collection.objects.link(o)
    return o


def top(o, x, z):
    tree = BVHTree.FromPolygons(
        [o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]
    )
    return tree.ray_cast((x, -z, 80), (0, 0, -1))[0].z


def material(name):
    key = "MAT_" + name
    return bpy.data.materials.get(key) or bpy.data.materials.new(key)


def dress(o, mat):
    m = o.data
    m.materials.clear()
    m.materials.append(material(mat))
    uv = m.uv_layers.new(name="Metres")
    scale = np.ptp([v.co[:] for v in m.vertices], axis=0)
    axis = Vector(np.eye(3)[np.argmax(scale)])
    for f in m.polygons:
        n = f.normal
        ref = axis if abs(axis.dot(n)) < 0.96 else n.orthogonal().normalized()
        v = n.cross(ref).normalized()
        u = v.cross(n)
        for j in f.loop_indices:
            p = m.vertices[m.loops[j].vertex_index].co
            uv.data[j].uv = (u.dot(p), v.dot(p))
    col = m.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
    col.data.foreach_set("color", np.tile(np.float32([0.21, 0.01, 0.16, 0.51]), len(m.loops)))
    attach(o)


def panel(name, points, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(points, [], [list(range(len(points)))])
    me.update()
    o = bpy.data.objects.new(name, me)
    dress(o, mat)
    return o


site = {}
for o in read("strassen/strassen", lambda s: s in ("COL_wette", "SM_wette_ground_LOD0")):
    if o.name == "COL_wette":
        site["h"] = top(o, -17.05, 149.15)
        site["bank"] = top(o, -21.6, 141.05)
        site["bath"] = top(o, -22.87, 154.65)
        site["close"] = top(o, -23.7, 143.22)
        tree = BVHTree.FromPolygons(
            [o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]
        )

        def surface(x, y):
            return tree.ray_cast((-17.05 - x, -149.15 - y, 80), (0, 0, -1))[0].z

        site["feet"] = [surface(*xy) for xy in FEET]
        site["mud"] = [[[x, y, surface(x, y) - site["h"]] for x, y in ring] for ring in patches()]
        site["tufts"] = [[x, y, max(0.875, surface(x, y)) - site["h"], h] for x, y, h in tufts()]
    else:
        attach(o)
for o in read("gruen/Gruen", lambda s: s.startswith("SM_Wette") and s.endswith("LOD0")):
    t = next(
        r
        for r in json.loads((ROOT / "art/gruen/city.json").read_text())["items"]
        if r["asset"] == o.name.split("_")[1]
    )["points"][0]
    o.location = (t[0], -t[1], t[2])
    attach(o)
    if "Pool" in o.name:
        assert abs(np.median([v.co.z + t[2] for v in o.data.vertices]) - 0.875) < 0.002

# Убираем из макета только участок, занятый готовой чашей.
for o in read("stadtmodell/Stadtmodell", lambda s: s == "SM_Boden_Stadt" or s.startswith("SM_Haus_")):
    if o.name != "SM_Boden_Stadt":
        if abs(o.location.x + 21) < 37 and abs(o.location.y + 148) < 43:
            tiles = [f.index for f in o.data.polygons if f.material_index]
            dress(o, "Lime")
            o.data.materials.append(material("Tile"))
            for i in tiles:
                o.data.polygons[i].material_index = 1
        continue
    site["lane"] = top(o, -22.4, 129.86)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(
        bm, geom=[v for v in bm.verts if abs(v.co.x + 21) > 64 or abs(v.co.y + 148) > 64], context="VERTS"
    )
    cut = json.loads((ROOT / "art/strassen/wette.json").read_text())["cut"]
    edges = []
    for a, b in zip(cut, cut[1:]):
        p = Vector((a[0], -a[1], 0))
        n = Vector((a[1] - b[1], a[0] - b[0], 0)).normalized()
        edges.append((p, n))
        bmesh.ops.bisect_plane(
            bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=p, plane_no=n, dist=0.0001
        )
    bmesh.ops.delete(
        bm,
        geom=[f for f in bm.faces if all((f.calc_center_median() - p).dot(n) > 0 for p, n in edges)],
        context="FACES",
    )
    bm.to_mesh(o.data)
    bm.free()
    dress(o, "Earth")
(out / "site.json").write_text(json.dumps(site, indent=2))
print("SURVEY", site)
theta = math.atan2(-bath.front[1], bath.front[0])


def pose(o):
    o.matrix_world = (
        Matrix.Translation((bath.origin[0], -bath.origin[1], bath.origin[2]))
        @ Matrix.Rotation(theta, 4, "Z")
        @ Matrix.Translation(o.location.copy())
    )


for o in read("badstuben/Oberbad", lambda s: s.startswith("F_")):
    mat = {"stone": "Rubble", "base": "Rubble", "cut": "Ashlar", "oven": "Rubble"}.get(o["job"], "Oak_Old")
    dress(o, mat)
    pose(o)
# Заполнение и скаты только для пробы, за геометрией остова.
x = bath.frames[-1]
h = bath.floor
z = bath.attic
d = bath.depth
for side in [-1, 1]:

    def end(y, t):
        return (side * x, y, t)

    pose(
        panel(
            "Render",
            [
                end(0.12, h - 0.18),
                end(d - 0.12, h - 0.18),
                end(d - 0.12, z),
                end(d / 2, z + d * 0.66),
                end(0.12, z),
            ][::side],
            "Lime",
        )
    )
    y = d / 2 + side * (d / 2 + 0.34)
    pose(
        panel(
            "Slope",
            [
                (-x - 0.53, y, z - 0.32),
                (x + 0.53, y, z - 0.32),
                (x + 0.53, d / 2, z + d * 0.66 + 0.1),
                (-x - 0.53, d / 2, z + d * 0.66 + 0.1),
            ][::-side],
            "Tile",
        )
    )
    y = d / 2 + side * (d / 2 - 0.29)
    pose(panel("Fill", [(-x, y, h - 0.2), (x, y, h - 0.2), (x, y, z), (-x, y, z)][::-side], "Lime"))
bpy.context.view_layer.update()
for o in sc.objects:
    me = o.data
    if any(len(p.vertices) > 4 for p in me.polygons):
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
    for i, slot in enumerate(me.materials):
        if slot and "." in slot.name:
            me.materials[i] = material(slot.name.split(".")[0][4:])
print("CONTEXT", len(sc.objects))
bpy.ops.export_scene.gltf(
    filepath=str(out / "Scene.glb"),
    export_format="GLB",
    export_materials="VIEWPORT",
    export_vertex_color="ACTIVE",
    export_tangents=True,
    export_animations=False,
    export_extras=False,
)
