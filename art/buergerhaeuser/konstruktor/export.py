"""Перенос проверенных треугольников в Blender, сборка деталей и экспорт."""

from pathlib import Path
import sys
import json
import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools/spielreife"))
import asset


def masonry(data):
    """Метрическая развёртка рядов после всех замен материала и сборки деталей."""
    slots = [i for i, mat in enumerate(data.materials) if mat.name == "MAT_Rubble"]
    if not slots:
        return
    metres = data.uv_layers["Metres"].data
    for face in data.polygons:
        if face.material_index not in slots or abs(face.normal.z) >= 1e-4:
            continue
        # U вдоль ряда, V вверх от общего нуля дома, включая откосы и цоколь.
        along = (-face.normal.y, face.normal.x)
        for corner in face.loop_indices:
            x, y, z = data.vertices[data.loops[corner].vertex_index].co
            metres[corner].uv = (x * along[0] + y * along[1], z)


def mesh(part, label):
    data = bpy.data.meshes.new(label)
    # Одинаковые координаты смежных треугольников используют одну вершину.
    points, indices = np.unique(part["xyz"].reshape(-1, 3), axis=0, return_inverse=True)
    data.from_pydata(points.tolist(), [], indices.reshape(-1, 3).tolist())
    names, ids = np.unique(part["mat"], return_inverse=True)
    for name in names:
        key = "MAT_" + name
        mat = bpy.data.materials.get(key)
        if mat is None:
            mat = bpy.data.materials.new(key)
            mat.diffuse_color = [v * c for v, c in zip(asset.KNOWN[key][1], (0.46, 0.42, 0.37))] + [1]
        data.materials.append(mat)
    data.polygons.foreach_set("material_index", ids.astype(np.int32))
    for name in ("Metres", "Piece"):
        uv = data.uv_layers.new(name=name, do_init=False)
        uv.data.foreach_set("uv", part[name].ravel())
    data.uv_layers.active_index = 0
    data.uv_layers[0].active_render = True
    wear = data.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
    wear.data.foreach_set("color", part["Wear"].ravel())
    data.color_attributes.active_color_index = 0
    data.update()
    assert not data.validate(verbose=True), label
    return data


def export_plot(folder, label, xy):
    """У косого дома центр фасада и центр AABB могут отстоять на метр."""
    scene = bpy.context.scene
    coldata = bpy.data.meshes.new("Footprint")
    custom = folder / (label + ".col.npy")
    if custom.is_file():
        pts, ids = np.unique(np.load(custom).reshape(-1, 3), axis=0, return_inverse=True)
        coldata.from_pydata(pts.tolist(), [], ids.reshape(-1, 3).tolist())
    else:
        verts = [(x, y, h) for h in (-1.56, 5.75) for x, y in xy]
        coldata.from_pydata(
            verts, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        )
    col = bpy.data.objects.new("COL_" + label, coldata)
    scene.collection.objects.link(col)
    col.display_type = "WIRE"
    col.hide_render = True
    assert np.allclose(xy[0] + xy[1], 0) and xy[1, 0] > 0 and min(xy[2:, 1]) > 1
    assert not coldata.validate() and (custom.is_file() or len(coldata.edges) == 12)
    write_plot(folder, label)


def write_plot(folder, label):
    scene = bpy.context.scene
    col = scene.objects["COL_" + label]
    coldata = col.data
    for ob in scene.objects:
        if ob.type == "MESH" and ob != col:
            masonry(ob.data)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (label + ".blend")), compress=True)
    spec = (
        json.loads((folder / (label + ".json")).read_text())
        if (folder / (label + ".json")).is_file()
        else next(s for s in json.loads((HERE / "plots.json").read_text()) if s["asset"] == label)
    )
    col["plot"] = json.dumps(
        dict(
            kind="house",
            x=spec["plot"][0],
            z=spec["plot"][1],
            sx=spec["street"][0],
            sz=spec["street"][1],
            width=spec["width"],
            depth=spec["depth"],
        )
    )
    asset.triangulate(coldata)
    asset.collision_uv(coldata)
    for lod in range(3):
        bpy.ops.object.select_all(action="DESELECT")
        parts = [o for o in scene.objects if o.name.endswith(f"_LOD{lod}")]
        for o in parts:
            o.hide_viewport = False
            o.hide_render = False
            o.select_set(True)
            asset.verify_surface(o)
            asset.keep_uv(o.data)
        target = parts[0]
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.join()
        target.name = f"SM_{label}_LOD{lod}"
        target["piece"] = True
        triangles, materials = asset.LIMITS["special" if spec.get("kind") == "special" else "house"]
        assert len(target.data.loop_triangles) <= triangles[lod]
        assert len(target.data.materials) <= materials[lod]
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=str(folder / (label + ".glb")),
        export_format="GLB",
        export_materials="VIEWPORT",
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_tangents=True,
        export_yup=True,
        export_extras=True,
        export_animations=False,
    )
    assert "FINISHED" in result


def build(folder, label, dims):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = label
    for level in range(3):
        part = np.load(folder / f"{label}{level}.npz")
        for key in np.unique(part["part"]):
            subset = {k: part[k][part["part"] == key] for k in part.files}
            name = f"SM_{label}_{key}_LOD{level}"
            ob = bpy.data.objects.new(name, mesh(subset, name))
            scene.collection.objects.link(ob)
            ob.hide_viewport = ob.hide_render = bool(level)
    if dims.shape == (4, 2):
        return export_plot(folder, label, dims)
    for ob in scene.objects:
        masonry(ob.data)
    width, depth = dims
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, depth / 2, 2.1))
    col = bpy.context.object
    col.name = "COL_" + label
    col.dimensions = (width, depth, 7.3)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    col.display_type = "WIRE"
    col.hide_render = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (label + ".blend")), compress=True)
    sys.argv[-2:] = [
        str(folder / (label + ".glb")),
        '{"asset":"' + label + '","kind":"house","anchors":[],"freeze":true}',
    ]
    asset.main()


if __name__ == "__main__":
    folder, *names = sys.argv[sys.argv.index("--") + 1 :]
    for label in names:
        build(Path(folder), label, np.load(Path(folder) / (label + ".npy")))
