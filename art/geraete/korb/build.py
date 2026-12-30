"""Сборка, повторное открытие, обмер и GLB. Запуск из Blender."""

import json, sys, struct
from pathlib import Path
import bpy, numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "art/buergerhaeuser/konstruktor"))
import export as builder

out = Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "00_Game"


def add(key, part):
    ob = bpy.data.objects.new(key, builder.mesh(part, key))
    sc.collection.objects.link(ob)
    smooth = (
        np.char.startswith(part["part"], "Weft")
        | np.char.startswith(part["part"], "Rim")
        | (part["mat"] == "Rope")
    )
    ob.data.polygons.foreach_set("use_smooth", smooth)
    ob["piece"] = True
    ob.hide_render = ob.hide_viewport = not key.endswith("LOD0")
    return ob


for i in range(3):
    data = dict(np.load(out / f"mesh{i}.npz"))
    mask = np.cumsum(data["part"] == "Drop") > 0
    for name, pick in [("Support", ~mask), ("Basket", mask)]:
        add(f"SM_Schandkorb_{name}_LOD{i}", {k: v[pick] for k, v in data.items()})
    if not i:
        source = data
        exploded = bpy.data.scenes.new("01_Assembly")
        for n, names in enumerate(
            [
                ("Post", "Shoe", "Moss", "Bank"),
                ("Knee", "Arm", "Pin"),
                ("Wheel", "Axle", "Packing", "Cheek"),
                ("Return", "Stem", "Tail", "Whip", "Cleat"),
                ("Tie", "Bind", "Eye", "Drop", "Seizing"),
                ("Rim", "Weft", "Stake", "Floor", "Bed"),
            ]
        ):
            pick = np.array([s.startswith(names) for s in source["part"]])
            label = "Assembly_" + names[0]
            ob = bpy.data.objects.new(label, builder.mesh({k: v[pick] for k, v in source.items()}, label))
            exploded.collection.objects.link(ob)
            ob.location = [
                (0, 0, 0),
                (0, 0, 0.81),
                (1.2, 0, 0.12),
                (0, -1.23, 0),
                (1.65, 0, -0.55),
                (1.65, 0, -0.86),
            ][n]

# Один простой закрытый объём перекрывает столб и нижние подпорки.
verts = [
    (x, y, z)
    for z, x0, x1, w in [
        (-0.22, -0.82, 0.213, 1.24),
        (1.36, -0.193, 0.193, 0.19),
        (4.27, -0.17, 0.17, 0.17),
    ]
    for x, y in [(x0, -w), (x1, -w), (x1, w), (x0, w)]
]
faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
for k in (0, 4):
    for j in range(4):
        faces.append((k + j, k + (j + 1) % 4, k + 4 + (j + 1) % 4, k + 4 + j))
me = bpy.data.meshes.new("PostHull")
me.from_pydata(verts, [], faces)
me.update()
ob = bpy.data.objects.new("COL_Schandkorb", me)
sc.collection.objects.link(ob)
ob.display_type = "WIRE"
ob.hide_render = True
bpy.context.preferences.filepaths.save_version = 0
path = out / "Schandkorb.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
bpy.ops.wm.open_mainfile(filepath=str(path))
sc = bpy.context.scene
for i in range(3):
    objects = [o for o in sc.objects if o.name.endswith("LOD" + str(i))]
    assert len(objects) == 2
    for o in objects:
        o.hide_viewport = o.hide_render = False
        assert o.data.uv_layers["Piece"] and o.data.color_attributes["Wear"]
        assert not o.data.validate()
    print("REOPEN", i, sum(len(o.data.polygons) for o in objects))
    assert sum(len(o.data.polygons) for o in objects) <= (6000, 1200, 150)[i]


def points(tag):
    return np.array([v.co[:] for v in sc.objects["SM_Schandkorb_" + tag + "_LOD0"].data.vertices])


s, b = points("Support"), points("Basket")
assert abs(s[:, 2].min() + 0.92) < 0.001 and abs(s[:, 2].max() - 4.27) < 0.001
assert abs(b[:, 2].max() - 3.54) < 0.001
assert np.linalg.norm(b[:, :2] - [3.582, -0.201], axis=1).max() < 0.65
for label in ("Shoe0", "Shoe1", "Shoe2"):
    vertices = source["xyz"][source["part"] == label]
    assert vertices[..., 2].min() < -0.085 and vertices[..., 2].max() > 0.96
for label in ("Cheek1", "Cheek-1"):
    side = source["xyz"][source["part"] == label][..., 1]
    wheel = source["xyz"][source["part"] == "Wheel"][..., 1]
    assert max(side.min() - wheel.max(), wheel.min() - side.max()) > 0.002
h = json.loads((out / "site.json").read_text())["h"]
assert 1 < h + b[:, 2].min() - 0.875 < 1.5
print("BOTTOM", h + b[:, 2].min() - 0.875)
collision = sc.objects["COL_Schandkorb"]
assert len(collision.data.edges) == 20 and len(collision.data.polygons) == 10
collision.hide_render = False
builder.asset.triangulate(collision.data)
builder.asset.collision_uv(collision.data)
target = out / "Schandkorb.glb"
bpy.ops.export_scene.gltf(
    filepath=str(target),
    export_format="GLB",
    use_active_scene=True,
    export_materials="VIEWPORT",
    export_vertex_color="ACTIVE",
    export_tangents=True,
    export_animations=False,
    export_extras=True,
)
with target.open("rb") as f:
    f.seek(12)
    size = struct.unpack("<I", f.read(4))[0]
    f.read(4)
    doc = json.loads(f.read(size))
    assert len(doc["meshes"]) == 7
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            if "material" in p:
                assert {"TANGENT", "COLOR_0", "TEXCOORD_1"} <= set(p["attributes"])
print("PASS Schandkorb")
