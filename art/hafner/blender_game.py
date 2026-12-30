"""Сборка дома гончара из деталей на трёх уровнях."""

import json
from pathlib import Path
import sys
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "buergerhaeuser/konstruktor"))
from export import mesh, asset

folder = Path(sys.argv[-1])


def finish_pots(bm, key):
    """Точёные пояски, разные пропорции, разворот ручек вокруг оси кувшина."""
    import bmesh
    from math import cos, sin
    from mathutils import Vector

    scale = {
        "FireA": (0.964, 0.943, 0.934),
        "FireB": (1.0, 0.876, 1.008),
        "RawA": (1.0, 0.982, 0.963),
        "RawB": (0.937, 0.907, 0.977),
        "Reserve": (0.973, 0.943, 1.0),
    }
    heights = {
        "FireA": (0.978, 1.169, 1.08),
        "FireB": (1.079, 0.793, 0.915),
        "RawA": (1.0, 0.871, 1.132),
        "RawB": (0.871, 1.145, 0.912),
        "Reserve": (1.14, 1.062, 0.971),
    }
    yaw = {"FireA": -0.879, "FireB": 0.194, "RawA": -0.699, "RawB": 1.427, "Reserve": -0.584}[key]
    centers = (-0.327, 0.0, 0.307)

    # Берём отдельную оболочку по связности. У миски и соседа экстремумы по X
    # пересекаются, поэтому обрезка по координате сдвинула бы часть венчика.
    def shells():
        bm.verts.index_update()
        unseen = set(bm.verts)
        while unseen:
            first = min(unseen, key=lambda v: v.index)
            unseen.remove(first)
            shell = {first}
            queue = [first]
            while queue:
                current = queue.pop()
                for edge in current.link_edges:
                    other = edge.other_vert(current)
                    if other in unseen:
                        unseen.remove(other)
                        queue.append(other)
                        shell.add(other)
            center = sum(v.co.x for v in shell) / len(shell)
            yield min(range(3), key=lambda j: abs(center - centers[j])), shell

    # Высота и радиус дополнительных кругов на штатных заготовках Pots.
    # Канты, ушко, впадина и все первоначальные ряды остаются на месте.
    profiles = [
        [
            (0.014, 0.104),
            (0.043, 0.123),
            (0.083, 0.144),
            (0.116, 0.153),
            (0.143, 0.155),
            (0.198, 0.141),
            (0.224, 0.122),
            (0.251, 0.091),
            (0.286, 0.076),
            (0.292, 0.082),
            (0.299, 0.082),
            (0.303, 0.078),
            (0.319, 0.082),
        ],
        [
            (0.012, 0.094),
            (0.045, 0.109),
            (0.102, 0.144),
            (0.122, 0.156),
            (0.129, 0.162),
            (0.137, 0.164),
            (0.141, 0.161),
            (0.152, 0.166),
        ],
        [
            (0.012, 0.086),
            (0.033, 0.107),
            (0.060, 0.126),
            (0.112, 0.141),
            (0.145, 0.1415),
            (0.182, 0.138),
            (0.213, 0.13),
            (0.248, 0.104),
            (0.263, 0.074),
            (0.287, 0.054),
            (0.302, 0.054),
            (0.306, 0.058),
            (0.313, 0.058),
            (0.317, 0.054),
            (0.351, 0.051),
        ],
    ]
    for i, verts in list(shells()):
        if min(v.co.z for v in verts) > 0.001:
            continue
        cx = centers[i]
        # Конец внутреннего профиля миски ниже пояса. Сохраняем толщину стенки.
        if i == 1:
            for v in verts:
                if abs(v.co.z - 0.094) < 0.0001:
                    v.co.xy *= 0.84
        for z, radius in profiles[i]:
            edges = [
                e
                for v in verts
                if v.co.z < z
                for e in v.link_edges
                if e.other_vert(v).co.z > z and abs(v.co.z - (0.274, 0.094, 0.319)[i]) > 0.0001
            ]
            assert len(edges) == 14, (i, z, len(edges))
            faces = {f for e in edges for f in e.link_faces}
            bm.edges.index_update()
            bm.faces.index_update()
            edges.sort(key=lambda e: e.index)
            faces = sorted(faces, key=lambda f: f.index)
            result = bmesh.ops.bisect_plane(
                bm, geom=edges + faces, plane_co=(0.0, 0.0, z), plane_no=(0.0, 0.0, 1.0)
            )
            for v in result["geom_cut"]:
                if not isinstance(v, bmesh.types.BMVert):
                    continue
                ray = Vector((v.co.x - cx, v.co.y, 0))
                v.co = Vector((cx, 0, z)) + ray.normalized() * radius
                verts.add(v)
    for i, verts in shells():
        angle = yaw if i == 2 else 0
        for v in verts:
            dx = (v.co.x - centers[i]) * scale[key][i]
            dy = v.co.y * scale[key][i]
            v.co.x = centers[i] + cos(angle) * dx - sin(angle) * dy
            v.co.y = sin(angle) * dx + cos(angle) * dy
            v.co.z *= heights[key][i]
    for f in bm.faces:
        f.smooth = abs(f.normal.z) < 0.965


def refine(data, key):
    """Доработка библиотечных поленьев, наполнения корыта и посуды для близкого вида."""
    import bmesh
    from math import sin

    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.000035)
    if key == "Fuel":
        edges = [
            e
            for e in bm.edges
            if e.is_manifold
            and abs(e.verts[0].co.y - e.verts[1].co.y) > 0.54
            and e.calc_face_angle() > 0.65
        ]
        bmesh.ops.bevel(bm, geom=edges, offset=0.032, segments=2, profile=0.5, affect="EDGES")
        for v in bm.verts:
            if abs(v.co.y) > 0.24:
                v.co.y += 0.018 * sin(v.co.x * 13.0 + v.co.z * 59.0)
    elif key == "Pit":
        for f in bm.faces:
            if data.materials[f.material_index].name.startswith("MAT_Water"):
                for v in f.verts:
                    v.co.z = 0.466 + (0.019 if v.co.z > 0.31 else 0.003)
                    v.co.y *= 1.108
    else:
        finish_pots(bm, key)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()


def dress(scene, label):
    """Три типа из мастерской утвари. Все размеры и отметки от низа вещи."""
    plan = [
        ("Pots", "FireA", (-2.03, -0.076, 1.0), (0.742, 0.782, 0.863), 0.035),
        ("Pots", "FireB", (-1.149, -0.068, 1.0), (-0.764, 0.797, 1.083), -0.031),
        ("Pots", "Reserve", (-1.657, 0.389, 1.556), (0.834, 0.889, 0.85), -0.02),
        ("Pots", "RawA", (1.265, -0.351, 1.097), (0.93, 0.934, 1.03), -0.021),
        ("Pots", "RawB", (2.275, -0.353, 1.097), (-0.926, 0.918, 0.83), 0.065),
        ("Trough", "Pit", (2.126, -1.013, -0.039), (0.529, 0.873, 0.791), 0),
        ("Wood", "Fuel", (1.791, -0.343, -0.051), (0.958, 0.878, 1.0), 0),
    ]
    library = HERE.parent / "geraete" / "Geraete.blend"
    with bpy.data.libraries.load(str(library), link=False) as (source, target):
        target.objects = [
            "SM_" + item + "_LOD" + str(lod)
            for item, lod in [("Pots", 0), ("Pots", 2), ("Wood", 0), ("Trough", 0)]
        ]
    models = {x.name.split(".")[0]: x for x in target.objects}
    from mathutils import Matrix

    for name, key, xyz, scale, angle in plan:
        if key in ("FireA", "RawB"):
            distant = models["SM_Pots_LOD2"].data.copy()
            distant.transform(
                Matrix.Translation(xyz) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((*scale, 1.0))
            )
            if scale[0] < 0:
                distant.flip_normals()
            distant.materials[0] = bpy.data.materials["MAT_Oak_Old"]
            obj = bpy.data.objects.new(f"SM_{label}_{key}_LOD1", distant)
            scene.collection.objects.link(obj)
            obj.hide_render = True
            obj.hide_set(True)
        source = models["SM_" + name + "_LOD0"]
        data = source.data.copy()
        title = f"SM_{label}_{key}_LOD0"
        data.name = title
        refine(data, key)
        t = Matrix.Translation(xyz) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((*scale, 1.0))
        data.transform(t)
        if scale[0] < 0:
            data.flip_normals()
        for i, slot in enumerate(data.materials):
            material = slot.name.split(".")[0]
            # У встроенной поленницы тот же дуб, чтобы весь фасад уложился в восемь поверхностей.
            if material in ("MAT_Board", "MAT_SplitWood", "MAT_Bark"):
                material = "MAT_Oak_Old"
            if material == "MAT_Water":
                material = "MAT_Clay"
            if key.startswith("Raw"):
                material = "MAT_Lime"
            data.materials[i] = bpy.data.materials[material]
        data.uv_layers[0].name = "Metres"
        data.uv_layers.active_index = 0
        data.uv_layers[0].active_render = True
        wear = data.color_attributes.active_color
        if key.startswith(("Raw", "Fire", "Reserve")) or key == "Pit":
            # Обжиг разный, устоявшаяся глина в корыте мокрая.
            piece = data.uv_layers.get("Piece") or data.uv_layers.new(name="Piece")
            for i, corner in enumerate(piece.data):
                x = data.vertices[data.loops[i].vertex_index].co.x - xyz[0]
                height = (data.vertices[data.loops[i].vertex_index].co.z - xyz[2]) / scale[2]
                group = 0 if x / scale[0] < -0.173 else (1 if x / scale[0] < 0.174 else 2)
                if key == "Pit":
                    tint = 0.85
                else:
                    # У изделий одного обжига различается и цвет, и закопчённость.
                    tint = {
                        "FireA": [1.19, 0.783, 1.067],
                        "FireB": [0.728, 1.229, 0.794],
                        "RawA": [0.947, 1.148, 0.848],
                        "RawB": [1.064, 0.892, 0.993],
                        "Reserve": [0.867, 1.19, 1.181],
                    }[key][group]
                    if height < 0.05:
                        tint *= 0.83
                    if 0.131 < height < 0.156 and group == 1:
                        tint *= 0.61
                    if 0.264 < height < 0.307 and group == 0:
                        tint *= 1.32
                    if 0.287 < height < 0.332 and group == 2:
                        tint *= 0.66
                corner.uv = (min(1.23, max(0.69, tint)), 2.271)
                loop = wear.data[i]
                if key == "Pit":
                    loop.color = (0.23, 0, 0.81, 0.313)
                elif key.startswith("Raw"):
                    loop.color = (0.176, 0.062, 0.406, 0.138)
                else:
                    firing = {
                        "FireA": (0.03, 0.46, 0.217),
                        "FireB": (0.416, 0.073, 0.598),
                        "Reserve": (0.187, 0.47, 0.03),
                    }[key][group]
                    band = (group == 1 and 0.091 < height < 0.156) or (
                        group == 2 and 0.29 < height < 0.337
                    )
                    if key == "FireB" and group == 0:
                        band = 0.23 < height < 0.299
                    soot = min(0.84, firing + (0.29 if band else 0) + (0.189 if height < 0.05 else 0))
                    loop.color = (firing * 0.36, soot, 0.054, 0.08)
        data.update()
        assert not data.validate(verbose=True)
        ob = bpy.data.objects.new(title, data)
        scene.collection.objects.link(ob)
    for obj in models.values():
        bpy.data.objects.remove(obj, do_unlink=True)


def save(row):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    label = row["asset"]
    scene.name = label
    scene.unit_settings.system = "METRIC"
    with np.load(folder / (label + ".npz")) as parts:
        for part in np.unique(parts["part"]):
            name = f"SM_{label}_{part}_LOD0"
            bundle = {key: parts[key][parts["part"] == part] for key in parts.files}
            obj = bpy.data.objects.new(name, mesh(bundle, name))
            if part == "Kneading":
                for face in obj.data.polygons:
                    face.use_smooth = True
            scene.collection.objects.link(obj)
    dress(scene, label)
    for lod in (1, 2):
        name = f"SM_{label}_Shell_LOD{lod}"
        with np.load(folder / f"{label}_{lod}.npz") as arrays:
            obj = bpy.data.objects.new(name, mesh(arrays, name))
        scene.collection.objects.link(obj)
        obj.hide_render = True
        obj.hide_set(True)
    data = bpy.data.meshes.new("Footprint")
    pts, idx = np.unique(
        np.load(folder / (label + "_col.npy")).reshape(-1, 3), axis=0, return_inverse=True
    )
    data.from_pydata(pts.tolist(), [], idx.reshape(-1, 3).tolist())
    assert not data.validate(verbose=True)
    ob = bpy.data.objects.new("COL_" + label, data)
    scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    ob.hide_set(True)
    item = row
    for key in item["anchors"]:
        anchor = bpy.data.objects.new(key, None)
        scene.collection.objects.link(anchor)
        anchor.empty_display_type = "ARROWS"
        anchor.empty_display_size = 0.34
        anchor.location = (0, 0, 0.06)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (label + ".blend")), compress=True)
    sys.argv[-2:] = [
        str(folder / (label + ".glb")),
        json.dumps(dict(asset=label, kind="complex", anchors=item["anchors"], freeze=True, city=True)),
    ]
    asset.main()


save(json.loads((HERE / "city.json").read_text()))
